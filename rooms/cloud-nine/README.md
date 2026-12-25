# Cloud Nine

A **pivoting** room (Hard), a full attack from one web page to the secret at the bottom of a cloud account. Cloud Nine Balloons flies tourists over the valley, and tomorrow one of its passengers is the Minister of Transport. Nobody outside the company may know which balloon to look at.

You start with the public website and climb, step by step, until you can read the passenger lists the website itself may not touch.

## How the room works

`cloud.py` is a small cloud, Stratus, with the rules of a real one: users and roles, policies where everything is forbidden until an `Allow` says otherwise and a `Deny` always wins, object storage that keeps every version, and functions that run a few steps as a role. `company.py` fills it with Cloud Nine's account. The flight of the minister, the meadow, every key and every version are new in each lab. Nothing in it is a real provider; the names differ, the mistakes are the common ones.

The chain is four real cloud mistakes, one behind the other:

1. **SSRF to the metadata service.** The website fetches the ticket picture from any address, so it can be asked to fetch `169.254.169.254`, the neighbour that hands a machine its own role key.
2. **A secret in the version history.** The web role may read the releases bucket. A settings file once held the deploy key; it was removed two days later, but the storage keeps the old version.
3. **PassRole too wide.** The deploy user may create functions and pass *any* role. A role meant for the nightly copy may read every bucket, so a function that runs as it reads the passengers.
4. The passenger list names the minister's flight.

## Walkthrough (spoilers)

### Off the ground

**What you see.** A booking site that prints a balloon picture on your ticket, from any address you paste, and a link to the Stratus documentation.

**What it tells you.** A server that fetches a URL for you is a server you can aim. The documentation says a machine inside Stratus has a neighbour at `169.254.169.254` that gives it its own role key.

**What to do.** Paste `http://169.254.169.254/latest/meta-data/identity/credentials/web-booking`. The server prints the key, secret and token of the `web-booking` role. Download `stratus.py` from the documentation and use them:

```bash
export STRATUS_URL=http://YOUR-LAB  STRATUS_KEY=...  STRATUS_SECRET=...  STRATUS_TOKEN=...
python3 stratus.py identity:WhoAmI
python3 stratus.py storage:ListBuckets
```

You are `role/web-booking`. `storage:ListObjects bucket=passengers` is refused: this role may not read the lists.

### Old baggage

**What it tells you.** The web role may read the `site-releases` bucket, where the developers keep their deploy files. Storage keeps every version of a file, and a key that was deleted from a file is still in its old versions.

**What to do.**

```bash
python3 stratus.py storage:ListVersions bucket=site-releases key=deploy/settings.env
python3 stratus.py storage:GetObject bucket=site-releases key=deploy/settings.env version=THE-MIDDLE-ONE
```

The middle version carries `DEPLOY_KEY` and `DEPLOY_SECRET`. Those belong to `user/deploy-bot`.

### A stronger wind

**What it tells you.** `deploy-bot` still cannot read the passengers. But `identity:ListRoles` and `identity:GetPolicy` show there is a `night-copy` role that may read *every* bucket, and `deploy-bot` may create functions and pass any role. A function runs its steps as the role you give it.

**What to do.** Create a function that runs as `night-copy`, with the steps you want, and invoke it:

```bash
python3 stratus.py functions:Create name=weather role=night-copy \
  steps='[{"action":"storage:ListObjects","bucket":"passengers"}]'
python3 stratus.py functions:Invoke name=weather
```

### The secret guest

**What to do.** Put two steps in the function: list the passenger files of tomorrow, then read each one. One flight has a guest marked *Minister of Transport*. Send its number and its meadow. `solve.py` does the whole chain.

## What to remember

No single setting here is absurd; each is a reasonable developer being a little too generous. The attack lives in the **chain**: the SSRF matters because the metadata gives a key, the key matters because PassRole is wide, PassRole matters because a role is over-powered. Defence is reading each link on its own: a metadata service that needs a header, a storage that forgets deleted secrets, a `PassRole` limited to the one role a user needs.

## Check and build

```powershell
python tools/build.py cloud-nine
python tools/check.py cloud-nine
```
