"""Stratus: a small cloud with users, roles, policies, storage with versions, and functions.

The names differ from the big providers, the rules do not: everything is forbidden until a policy allows it, a "Deny" always
wins, and whoever creates a function that runs as a role must be allowed to pass that role on."""
import fnmatch
import secrets
import threading
from dataclasses import dataclass, field


class Refused(Exception):
    """The answer to a call that was not carried out. The text goes to the caller."""


@dataclass
class Version:
    id: str
    time: str
    by: str
    data: str
    note: str = ""


@dataclass
class Function:
    name: str
    role: str
    steps: list[dict]
    schedule: str = "never"
    by: str = ""


@dataclass
class Key:
    id: str
    secret: str
    owner: str  # "user/<name>" or "role/<name>"
    token: str = ""  # only the short keys of a role have one


@dataclass
class Caller:
    owner: str
    key: str = ""


def new_key(owner: str) -> Key:
    short = owner.startswith("role/")
    return Key(("STMP" if short else "SKEY") + secrets.token_hex(8).upper(), secrets.token_urlsafe(30), owner, secrets.token_urlsafe(48) if short else "")


def as_list(value) -> list[str]:
    return [value] if isinstance(value, str) else list(value or [])


def matches(patterns, text: str) -> bool:
    return any(fnmatch.fnmatchcase(text.lower(), str(pattern).lower()) for pattern in as_list(patterns))


def allows(policy: list[dict], action: str, resource: str) -> bool:
    fitting = [s for s in policy if matches(s.get("Action"), action) and matches(s.get("Resource", "*"), resource)]
    return any(s.get("Effect") == "Allow" for s in fitting) and not any(s.get("Effect") == "Deny" for s in fitting)


def allow(*actions: str, on="*") -> dict:
    return {"Effect": "Allow", "Action": list(actions), "Resource": as_list(on)}


# Every action and what it needs. The first name, or the first two for an object, is what a policy calls the resource.
ACTIONS = {
    "identity:WhoAmI": (), "identity:ListUsers": (), "identity:ListRoles": (), "identity:GetPolicy": ("owner",), "identity:CreateKey": ("user",),
    "storage:ListBuckets": (), "storage:ListObjects": ("bucket",), "storage:ListVersions": ("bucket", "key"), "storage:GetObject": ("bucket", "key"),
    "storage:PutObject": ("bucket", "key", "data"),
    "functions:List": (), "functions:Create": ("name", "role", "steps"), "functions:Invoke": ("name",), "functions:Delete": ("name",),
}
MOST_STEPS, MOST_FUNCTIONS, MOST_TEXT = 10, 40, 20_000


class Cloud:
    def __init__(self, now=lambda: "", new_id=lambda: secrets.token_hex(4)):
        self.now, self.new_id = now, new_id
        self.policies: dict[str, list[dict]] = {}  # of "user/<name>" and "role/<name>"
        self.keys: dict[str, Key] = {}
        self.buckets: dict[str, dict[str, list[Version]]] = {}
        self.functions: dict[str, Function] = {}
        self.lock = threading.RLock()

    # ---- building ----

    def owner(self, name: str, *policy: dict) -> None:
        self.policies[name] = list(policy)

    def key(self, owner: str) -> Key:
        key = new_key(owner)
        self.keys[key.id] = key
        return key

    def put(self, bucket: str, key: str, data: str, by: str, time: str = "", note: str = "") -> str:
        version = Version(self.new_id(), time or self.now(), by, data, note)
        self.buckets.setdefault(bucket, {}).setdefault(key, []).append(version)
        return version.id

    # ---- calling ----

    def caller(self, key_id: str, secret: str, token: str = "") -> Caller:
        key = self.keys.get(key_id)
        if key is None or not secrets.compare_digest(key.secret.encode(), secret.encode()) or not secrets.compare_digest(key.token.encode(), token.encode()):
            raise Refused("The key, its secret or its session token is not valid.")
        return Caller(key.owner, key.id)

    def call(self, caller: Caller, action: str, values: dict) -> dict | list | str:
        """Checks the policy of the caller, then does it."""
        needs = ACTIONS.get(action)
        if needs is None:
            raise Refused(f"There is no action {action}.")
        missing = [name for name in needs if name not in values]
        if missing:
            raise Refused(f"{action} needs: {', '.join(missing)}.")
        for name in needs:
            if name != "steps" and (not isinstance(values[name], str) or len(values[name]) > MOST_TEXT):
                raise Refused(f"{name} must be a text.")
        resource = "/".join(values[name] for name in needs[:2 if "key" in needs else 1]) or "*"
        with self.lock:
            if action != "identity:WhoAmI":
                self.check(caller, action, resource)
            return getattr(self, "_" + action.partition(":")[2].lower())(caller, values)

    def check(self, caller: Caller, action: str, resource: str) -> None:
        if not allows(self.policies.get(caller.owner, []), action, resource):
            raise Refused(f"{caller.owner} is not allowed to do {action} on {resource}.")

    def _whoami(self, caller, values):
        return {"you": caller.owner}

    def _listusers(self, caller, values):
        return [{"user": name[5:], "keys": [key.id for key in self.keys.values() if key.owner == name]} for name in self.policies if name.startswith("user/")]

    def _listroles(self, caller, values):
        return [name for name in self.policies if name.startswith("role/")]

    def _getpolicy(self, caller, values):
        if values["owner"] not in self.policies:
            raise Refused(f"There is no {values['owner']}. Write user/<name> or role/<name>.")
        return self.policies[values["owner"]]

    def _createkey(self, caller, values):
        if "user/" + values["user"] not in self.policies:
            raise Refused(f"There is no user {values['user']}.")
        key = self.key("user/" + values["user"])
        return {"key": key.id, "secret": key.secret}

    def _listbuckets(self, caller, values):
        return list(self.buckets)

    def _bucket(self, values) -> dict[str, list[Version]]:
        if values["bucket"] not in self.buckets:
            raise Refused(f"There is no bucket {values['bucket']}.")
        return self.buckets[values["bucket"]]

    def _versions(self, values) -> list[Version]:
        versions = self._bucket(values).get(values["key"])
        if not versions:
            raise Refused(f"There is no object {values['key']} in {values['bucket']}.")
        return versions

    def _listobjects(self, caller, values):
        return [{"key": key, "size": len(versions[-1].data), "changed": versions[-1].time, "versions": len(versions)} for key, versions in self._bucket(values).items()]

    def _listversions(self, caller, values):
        return [{"version": v.id, "time": v.time, "by": v.by, "note": v.note, "size": len(v.data)} for v in self._versions(values)]

    def _getobject(self, caller, values):
        versions = self._versions(values)
        if not values.get("version"):
            return versions[-1].data
        for version in versions:
            if version.id == values["version"]:
                return version.data
        raise Refused(f"There is no version {values['version']} of {values['key']}.")

    def _putobject(self, caller, values):
        objects = self._bucket(values)
        if values["key"] not in objects and len(objects) >= 200:
            raise Refused("The bucket is full.")
        version = self.put(values["bucket"], values["key"], values["data"], caller.owner)
        del objects[values["key"]][:-20]
        return {"version": version}

    def _list(self, caller, values):
        return [{"name": f.name, "role": f.role, "schedule": f.schedule, "by": f.by, "steps": f.steps} for f in self.functions.values()]

    def _create(self, caller, values):
        role, steps = values["role"], values["steps"]
        role = role if role.startswith("role/") else "role/" + role
        if role not in self.policies:
            raise Refused(f"There is no {role}.")
        if not isinstance(steps, list) or not 0 < len(steps) <= MOST_STEPS or not all(isinstance(s, dict) and s.get("action") in ACTIONS for s in steps):
            raise Refused(f'steps must be a list of 1 to {MOST_STEPS} calls, for example [{{"action": "identity:WhoAmI"}}].')
        if any(step["action"].startswith("functions:") for step in steps):
            raise Refused("A function cannot create or start other functions.")
        self.check(caller, "identity:PassRole", role)
        old = self.functions.get(values["name"])
        if old and old.by != caller.owner:
            raise Refused(f"{old.name} belongs to {old.by}.")
        if len(self.functions) >= MOST_FUNCTIONS:
            raise Refused("Too many functions.")
        self.functions[values["name"]] = Function(values["name"], role, steps, str(values.get("schedule", "never"))[:40], caller.owner)
        return {"created": values["name"], "runs as": role}

    def _invoke(self, caller, values):
        function = self.functions.get(values["name"])
        if function is None:
            raise Refused(f"There is no function {values['name']}.")
        return self.run(function)

    def _delete(self, caller, values):
        function = self.functions.get(values["name"])
        if function is None or function.by != caller.owner:
            raise Refused(f"There is no function {values['name']} of yours.")
        del self.functions[values["name"]]
        return {"deleted": values["name"]}

    def run(self, function: Function) -> list[dict]:
        """A function does its steps as its role, not as the one who started it."""
        done = []
        for step in function.steps:
            values = {name: value for name, value in step.items() if name != "action"}
            try:
                done.append({"action": step["action"], "answer": self.call(Caller(function.role), step["action"], values)})
            except Refused as refused:
                done.append({"action": step["action"], "refused": str(refused)})
        return done
