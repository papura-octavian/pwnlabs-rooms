# Night Shift

A **pivoting** room (Hard). NightGate lets the company's night workers reach its machines from home. Those machines sit on a closed network that your own computer cannot see. Anyone who gets through NightGate can.

Find your way through the gateway, then explore the network behind it until you open the document safe. It is not on the port you would expect.

## How the room works

NightGate is an authenticated tunnel: with the on-call key (leaked by the /status debug page) it fetches any host and port on the closed network. The `ops` dashboard lists the machines, including `safe` on port 9099. Both companions sit behind the gateway; your computer and Kali can reach them only through it. The key is new in every lab.

## Walkthrough (spoilers)

### Through the wall

**What you see.** NightGate lets night workers reach the company's closed machines from home. You have no key, but the page says "the gateway is talkative: look at `/status`."

**What it tells you.** The gateway guards itself with a key you do not have, but a debug page that nobody turned off prints it "for support". Debug and status pages are a classic place where secrets leak.

**What to do.**

1. Open `/status` on the gateway. It prints the current on-call key.
2. In the tunnel form put that key, host `ops`, port `8080`. The operations dashboard gives the first flag and names another machine, `safe`, on port `9099`.

### The document safe

**What it tells you.** Once inside, ask the dashboard what else is on the network. One machine sits on an unusual port. The gateway reaches any host and port on the closed network, so reach that one the same way you reached `ops`.

**What to do.** Tunnel to host `safe`, port `9099`. The sealed note is the second flag. From Kali the same works with a script against `/api/tunnel`, handy for trying ports.

## Check and build

```powershell
python tools/build.py night-shift
python tools/check.py night-shift
```
