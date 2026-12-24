# Locksmith

A **defense** room (Medium). Four hundred years of locks stand in the glass cases of the Lock Museum. The login of its website was written by the nephew of the director.

Repair it. An inspector tries everything a burglar would: a stolen backup, endless guessing, copied passes. Honest visitors must still be able to register, log in, change their password and log out.

## How the room works

The player edits `login_app.py`, which runs in the `target` container (the image `pwnlabs/code-runner`, part of pwnlabs), never next to the flags. `inspector.py` tests it over HTTP: salted and slow password storage, one answer for unknown names and wrong passwords, a short lock after many failures, random tokens, and sessions that really end.

## Walkthrough (spoilers)

### The three groups

**What you see.** The museum's login was written by the director's nephew. It works, and that is the best one can say. You edit `login_app.py` and send for the inspector, who tries everything a burglar would, grouped into: the key cabinet (passwords), the patient burglar (guessing), the visitor's pass (sessions).

**What it tells you.** Each failing test names a real weakness. Read them, then fix the cause, not the symptom. The nephew's code hashes passwords with fast MD5, gives a different message for an unknown name and a wrong password, never slows down guessing, builds guessable tokens, and never forgets a token at logout.

**What to do.** The whole repair as replacements is in `solve.py`. The parts:

1. **Passwords.** `store` returns `generate_password_hash(password)` and `matches` returns `check_password_hash(stored, password)` (both from `werkzeug.security`): slow and salted, so a stolen backup is worthless.
2. **Guessing.** In `login`, keep the times of recent wrong tries per name; with five in the last three seconds, answer 429. Use the *same* message for an unknown name and a wrong password, so an attacker cannot tell which names exist. (Check the password even for an unknown name against a dummy hash, so the timing does not give it away either.)
3. **Sessions.** `new_token` returns `secrets.token_urlsafe(32)`. `logout` removes the token from `SESSIONS`. `change_password` removes *all* tokens of that name.

Deploy and send for the inspector; each group turns green when none of its attacks work and honest visitors can still register, log in, change the password and log out.

## Check and build

```powershell
python tools/build.py locksmith
python tools/check.py locksmith
```
