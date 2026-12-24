# Half Price

A **web** room (Medium). A furniture shop has one sofa left and a voucher, SOFT50, that takes half off. The sofa costs 1600; you have 260.

Half of 1600 is still more than you have. But the voucher check and the crossing-out do not happen at the same instant.

## How the room works

Applying the voucher reads `used`, sleeps (a slow external call), halves the price, then sets `used=True`. Sending many requests at once (a race condition) lets several pass the check before any marks it used, halving the price repeatedly until it drops under the wallet.

## Walkthrough (spoilers)

### Delivered

**What you see.** The sofa costs 1600 EUR, you have 260. The voucher halves the price once. After you press the button, the page says "Asking whether your voucher is still good..." for a moment, and a second press is refused.

**What it tells you.** Look at the order of the steps: the shop checks whether the voucher was used, waits, lowers the price, and only then crosses the voucher out. Between the check and the crossing out there is a gap of almost half a second. A request that arrives in this gap still sees an unused voucher. The button is switched off while it waits, but this is only the page; the server takes requests from anywhere. This is a race condition.

How many do you need? 1600, 800, 400, 200: three times is enough.

**What to do.** Find the address first: open the developer tools (F12), tab Network, and press the voucher button. It sends `POST /api/voucher`. Start a new order. Then send several at the same time, either in the tab Console:

```js
for (let i = 0; i < 6; i++) fetch('/api/voucher', { method: 'POST' })
```

or in a terminal in Kali (`&` starts each one without waiting for the one before):

```bash
for i in 1 2 3 4 5 6; do curl -s -X POST http://half-price/api/voucher & done; wait
```

Load the page again: the price is far under 260. Buy the sofa.

## Check and build

```powershell
python tools/build.py half-price
python tools/check.py half-price
```
