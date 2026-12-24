# Coffee Shop Wi-Fi

A **forensics** room (Easy). Slow Bean has good coffee, soft chairs and Wi-Fi without a password. The owner asks you whether her guests should worry. With her permission you recorded half an hour of a Saturday morning.

Most of it is encrypted. One website is not, and one guest typed a password into it. Find it in the recording and show the owner what a stranger could do with it.

## How the room works

`capture.py` writes a real pcap with a few thousand packets: DNS, connections that look like TLS, and plain HTTP to the loyalty site. One guest fails to log in twice, another one succeeds. The password contains `&` and `#`, so it is URL-encoded in the packet.

## Walkthrough (spoilers)

### What the air said

**What you see.** A file with everything that flew through the air. The page says that most connections are encrypted, that one website is not, and that a guest typed a password into it *that works*.

**What it tells you.** Three things narrow the search. Not encrypted means `http`, not `https`. A form with a password is sent with a `POST` request. And "that works" means that there are also passwords that do not, so you have to read the answers as well.

**What to do.**

1. Open the file in Wireshark (in Kali: `wireshark slowbean.pcap`).
2. Thousands of packets are too many to read, so filter: write `http.request.method == "POST"` in the bar at the top and press Enter. Three logins are left.
3. Right-click each one, `Follow`, `HTTP Stream`, and read what the shop answered. `Location: /login?wrong=1` is a wrong password, `Location: /card` the right one.
4. The source address of that packet is the device. The user name stands in the form data.

### The loyalty card

**What you see.** The password in the stream has signs like `%26` and `%23` in it, and it does not work if you copy it like that.

**What it tells you.** In a form that is sent, `&` separates the fields, so a real `&` has to be written in another way: `%` and the number of the character. It is a way of writing, not encryption.

**What to do.** In the packet details open `HTML Form URL Encoded`: Wireshark shows the password decoded there (`%26` is `&`, `%23` is `#`). Log in with it at the bottom of the page.

## Check and build

```powershell
python tools/build.py coffee-shop-wifi
python tools/check.py coffee-shop-wifi
```
