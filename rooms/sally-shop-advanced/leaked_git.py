"""Builds the shop's "leaked" git repository when the container starts.

The repository is served at /.git on purpose (see git_leak() in app.py). One of its
commit messages holds a flag, and flags are different for every lab, so the history
cannot be baked into the image: it is written here, at startup, into a writable folder
(the root filesystem is read-only, /tmp is a tmpfs).

Only the standard library is used. A git object is "<type> <size>\\0<content>",
compressed with zlib and stored under objects/<first 2 hex>/<other 38 hex> of its SHA-1.
"""

import hashlib
import os
import shutil
import struct
import zlib

AUTHOR = "Sally Dev <dev@sallys.shop>"
TIMEZONE = "+0200"

SEED_SQL = (
    "-- initial data for Sally's Shop\n"
    "-- TODO: move secrets out of the repo before go-live\n"
    "INSERT INTO users (username, password_hash, role, is_premium) VALUES\n"
    "  ('admin', '$2b$10$d9mKA4nxu73.6YIBLmwOD.wU1QYsQYy4uvrEl/837O2DpGYuSqK5i', 'admin', 1);\n"
)

STAGING_CONF = (
    "# Staging server for the shop review\n"
    "host = staging.sallys.shop\n"
    "port = 8350\n"
    "deploy_user = deploy\n"
)

GITIGNORE = "db/seed.sql\n"

CONFIG = (
    "[core]\n"
    "\trepositoryformatversion = 0\n"
    "\tfilemode = false\n"
    "\tbare = false\n"
    "\tlogallrefupdates = true\n"
    "\tsymlinks = false\n"
    "\tignorecase = true\n"
    "[user]\n"
    "\temail = dev@sallys.shop\n"
    "\tname = Sally Dev\n"
)


def _commits(history_flag):
    """The history, oldest first: (unix time, message, {path: content})."""
    return [
        (
            1797539151,
            "Add initial database seed",
            {"db/seed.sql": SEED_SQL},
        ),
        (
            1797582351,
            "Add staging deploy settings\n\n"
            "The review server checks this token on every deploy. Keeping it\n"
            "here until we have a secrets store:\n\n"
            "    DEPLOY_TOKEN=" + history_flag,
            {"db/seed.sql": SEED_SQL, "deploy/staging.conf": STAGING_CONF},
        ),
        (
            1797625551,
            "Stop committing the seed file with the real admin hash",
            {".gitignore": GITIGNORE, "deploy/staging.conf": STAGING_CONF},
        ),
    ]


class _Writer:
    def __init__(self, git_dir):
        self.git_dir = git_dir

    def write_object(self, kind, content):
        data = b"%s %d\x00" % (kind.encode(), len(content)) + content
        sha = hashlib.sha1(data).hexdigest()
        folder = os.path.join(self.git_dir, "objects", sha[:2])
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, sha[2:]), "wb") as f:
            f.write(zlib.compress(data))
        return sha

    def write_tree(self, files):
        """Writes the blobs and (nested) trees for {path: text}; returns the root tree id."""
        blobs = {path: self.write_object("blob", text.encode()) for path, text in files.items()}
        return self._tree_for(blobs)

    def _tree_for(self, blobs):
        entries = []
        folders = {}
        for path, sha in blobs.items():
            head, _, rest = path.partition("/")
            if rest:
                folders.setdefault(head, {})[rest] = sha
            else:
                entries.append((head, b"100644", sha))
        for name, children in folders.items():
            entries.append((name, b"40000", self._tree_for(children)))

        # Git sorts tree entries by name, comparing a folder as if its name ended in "/".
        entries.sort(key=lambda e: e[0] + ("/" if e[1] == b"40000" else ""))
        content = b"".join(
            mode + b" " + name.encode() + b"\x00" + bytes.fromhex(sha) for name, mode, sha in entries
        )
        return self.write_object("tree", content)

    def write_commit(self, tree, parent, when, message):
        lines = ["tree " + tree]
        if parent:
            lines.append("parent " + parent)
        stamp = "%s %d %s" % (AUTHOR, when, TIMEZONE)
        lines += ["author " + stamp, "committer " + stamp, "", message]
        return self.write_object("commit", ("\n".join(lines) + "\n").encode())

    def write_file(self, relative, text):
        path = os.path.join(self.git_dir, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="\n") as f:
            f.write(text)


def _index(files):
    """A version 2 index (the staging area) that matches the last commit's files."""
    entries = b""
    for path in sorted(files):
        content = files[path].encode()
        sha = hashlib.sha1(b"blob %d\x00" % len(content) + content).digest()
        name = path.encode()
        # ctime, mtime (s, ns), dev, ino, mode, uid, gid, size: zeros are fine, git re-checks.
        entry = struct.pack(">10I", 0, 0, 0, 0, 0, 0, 0o100644, 0, 0, len(content))
        entry += sha + struct.pack(">H", len(name)) + name
        entry += b"\x00" * (8 - len(entry) % 8)  # 1 to 8 NULs: entries are 8-byte aligned
        entries += entry
    body = b"DIRC" + struct.pack(">II", 2, len(files)) + entries
    return body + hashlib.sha1(body).digest()


def build(git_dir, history_flag):
    """(Re)creates the repository in git_dir with the flag in a commit message."""
    shutil.rmtree(git_dir, ignore_errors=True)
    writer = _Writer(git_dir)

    parent = None
    log = []
    commits = _commits(history_flag)
    for when, message, files in commits:
        sha = writer.write_commit(writer.write_tree(files), parent, when, message)
        subject = message.split("\n", 1)[0]
        action = "commit (initial)" if parent is None else "commit"
        log.append("%s %s %s %d %s\t%s: %s\n" % (
            parent or "0" * 40, sha, AUTHOR, when, TIMEZONE, action, subject))
        parent = sha

    writer.write_file("HEAD", "ref: refs/heads/main\n")
    writer.write_file("config", CONFIG)
    writer.write_file("description", "Unnamed repository; edit this file 'description' to name the repository.\n")
    writer.write_file("refs/heads/main", parent + "\n")
    writer.write_file("COMMIT_EDITMSG", commits[-1][1] + "\n")
    writer.write_file("logs/HEAD", "".join(log))
    writer.write_file("logs/refs/heads/main", "".join(log))
    writer.write_file("info/exclude", "# git ls-files --others --exclude-from=.git/info/exclude\n")
    os.makedirs(os.path.join(git_dir, "refs", "tags"), exist_ok=True)

    with open(os.path.join(git_dir, "index"), "wb") as f:
        f.write(_index(commits[-1][2]))
