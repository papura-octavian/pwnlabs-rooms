# Glimpse

A **Red Team** room: a photo-sharing app with **24 hidden flags** across one target account and the
server behind it. The flagship "find as many as you can" machine — recon and OSINT, four independent
ways into the victim's account, then the long tail: private messages, photos, a PIN-locked vault,
friends who trust her, a moderator, an admin, and finally root on the box.

- Category **Network** (a full engagement), `hiddenFlags: true`, `needsKali`, `needsRoot`.
- One main container (`glimpse`): the site on **8090** and **sshd on 22**. A `viewer` companion
  (`pwnlabs/page-reader`) is the victim/staff browser.
- Victim: **Dana Marin** (`@dana_m`). Every flag is per-lab, read from the environment at start-up.

The twenty-four flags, by stage:

| Stage | Flags |
|---|---|
| Recon (public) | `exif_gps`, `api_leak`, `doc_meta`, `wpa_psk` |
| Four ways in | `login_brute`, `login_wifi`, `login_xss`, `login_ssh` |
| Inside the account | `dm_note`, `dm_encoded`, `dm_photo_gps`, `steg_photo`, `vault_pin`, `vault_secret`, `deleted_dm`, `aes_blob` |
| Escalate → mod → admin → server | `friend_account`, `idor_reports`, `jwt_admin`, `admin_users`, `ssrf_internal`, `lfi_config`, `cmdi_tool`, `root` |

> Build in progress. A full walkthrough and `solve.py` land once every flag is wired and verified
> from a real Kali.

## Build & verify

```powershell
python tools/build.py glimpse
python tools/check.py glimpse
```
