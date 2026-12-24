# Leaky Pipeline

A **defense** room (Medium). Four volunteers keep the timetable of the island ferries. Everybody can read the code, the history and the build logs. This week somebody published a false timetable with the project's own key, and forty people missed the last boat.

Find the secrets that are out in the open and replace them. Then repair the pipeline that tests and publishes every change.

## How the room works

The repository, its history and its logs are invented in `repo.py`, with new secrets in every lab. The map key is in an old commit, the database password in the example settings, and the deploy token in a build log, as base64. The review of `pipeline.yml` reads the YAML and explains every risk that is left.

## Walkthrough (spoilers)

### Three open secrets

**What you see.** An open-source ferry timetable: the code, its history and its build logs are all public. Someone published a false timetable using the project's own key. Four tabs: History, Build logs, Secrets, pipeline.yml. You must find every secret that leaked and replace it.

**What it tells you.** A public repository remembers everything. A secret that was committed and then "deleted" is still in the earlier commit. A value hidden in a log is only hidden when it looks exactly like the secret the log masks. So look where developers leave secrets by accident: old commits, example settings, and build output.

**What to do.**

1. **History** tab, the commit *"show the piers on a map"*: the value of `KEY` is `MAP_KEY`.
2. **History** tab, *"example settings for new people"*: `DB_PASSWORD`.
3. **Build logs** tab, run 41: a line is base64. In Kali: `echo '<line>' | base64 -d` gives the `DEPLOY_TOKEN`.
4. Enter all three under **Secrets** to prove they leaked.

### A tight pipeline

**What you see.** `pipeline.yml` tests and publishes every change. Noor reviews it.

**What it tells you.** Ask three questions about each step: which secrets can it see, who can start it, and who decides what code it runs. The dangers: a secret shared with every step; a pipeline that runs strangers' code with your secrets (`pull_request_target`); an action pinned to a moving branch instead of a reviewed commit; a step that prints the environment into a public log; too-wide permissions.

**What to do.** Replace `pipeline.yml` with a tight version (use the reviewed commit shown on the page):

```yaml
on: [push, pull_request]
permissions: read-all
steps:
  - name: test
    run: python -m pytest
  - name: publish
    uses: harbour-tools/upload@<commit>
    env:
      DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
```

Only the publish step gets the token; tests get nothing; the action is pinned; permissions are read-only.

## Check and build

```powershell
python tools/build.py leaky-pipeline
python tools/check.py leaky-pipeline
```
