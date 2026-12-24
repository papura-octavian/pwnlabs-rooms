# Supply Run

A **pivoting** room (Hard). The harbour company's build server builds the website every night. For that it installs a small helper package, harbour-utils, from the company's own registry, and it always takes the newest version, without asking who published it.

The registry is "internal", so it trusts anybody who can reach it. You can reach it. Publish a version of your own and watch what the build server does with it.

## How the room works

The registry takes a new version of harbour-utils from anybody (no authentication). The `builder` companion polls the registry every few seconds, installs the newest version and runs its install steps in a tiny safe interpreter (no real shell). One step, `print-deploy-secret`, makes the build server print its own secret, which is the flag. The build log is sent back to the registry, where the player reads it.

## Walkthrough (spoilers)

### What the build server runs

**What you see.** An "internal" package registry. The build server installs the *newest* version of `harbour-utils` it finds, from anybody, and runs that package's install steps, without asking who published it. You can reach the registry. It understands a few install steps, including `print-deploy-secret`, "the one a careful team would never ship".

**What it tells you.** You cannot log in to the build server, but you decide what it installs. Because it always takes the highest version and trusts the publisher, you publish a version higher than the real one (1.4.0) with an install step that makes the server give something away. This is a supply-chain / dependency-confusion attack.

**What to do.**

1. Publish `harbour-utils` version `9.9.9` with the install steps:

   ```
   build
   print-deploy-secret
   ```

2. Wait a few seconds for the build server to pick it up (it checks every few seconds).
3. The latest build log shows the deploy secret: that is the flag. A safe build server would pin versions and verify the publisher.

## Check and build

```powershell
python tools/build.py supply-run
python tools/check.py supply-run
```
