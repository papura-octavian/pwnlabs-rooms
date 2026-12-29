"""Builds a tiny .cap with a WPA2 four-way-handshake so aircrack-ng (or hashcat) can recover the
passphrase offline. One beacon (carries the ESSID) and messages 1 and 2 of the handshake (ANonce,
SNonce and a correct MIC) are enough. The passphrase is per-lab, so the capture is generated fresh.
"""
import hashlib
import hmac
import os
import struct

DLT_IEEE802_11 = 105
BSSID = bytes.fromhex("02aabbccdd01")   # the home router
STA = bytes.fromhex("02112233445566"[:12])  # Dana's phone


def _pmk(psk: str, ssid: str) -> bytes:
    return hashlib.pbkdf2_hmac("sha1", psk.encode(), ssid.encode(), 4096, 32)


def _prf512(pmk: bytes, aa: bytes, spa: bytes, anonce: bytes, snonce: bytes) -> bytes:
    a = b"Pairwise key expansion"
    b = min(aa, spa) + max(aa, spa) + min(anonce, snonce) + max(anonce, snonce)
    out, i = b"", 0
    while len(out) < 64:
        out += hmac.new(pmk, a + b"\x00" + b + bytes([i]), hashlib.sha1).digest()
        i += 1
    return out[:64]


def _dot11_data(fc2: int, addr1: bytes, addr2: bytes, addr3: bytes, payload: bytes) -> bytes:
    head = struct.pack("<H", fc2) + b"\x00\x00" + addr1 + addr2 + addr3 + b"\x00\x00"
    llc = bytes.fromhex("aaaa03000000888e")
    return head + llc + payload


def _eapol_key(key_info: int, replay: int, nonce: bytes, mic: bytes) -> bytes:
    body = struct.pack(">B", 2)                    # descriptor type: RSN
    body += struct.pack(">H", key_info)            # key information
    body += struct.pack(">H", 16)                  # key length
    body += struct.pack(">Q", replay)              # replay counter
    body += nonce                                  # key nonce (32)
    body += b"\x00" * 16                           # key IV
    body += b"\x00" * 8                            # key RSC
    body += b"\x00" * 8                            # key ID
    body += mic                                    # key MIC (16)
    body += struct.pack(">H", 0)                   # key data length
    header = struct.pack(">BBH", 1, 3, len(body))  # 802.1X: version 1, type EAPOL-Key, length
    return header + body


def _beacon(ssid: str) -> bytes:
    head = struct.pack("<H", 0x0080) + b"\x00\x00" + b"\xff\xff\xff\xff\xff\xff" + BSSID + BSSID + b"\x00\x00"
    fixed = b"\x00" * 8 + struct.pack("<H", 0x0064) + struct.pack("<H", 0x0411)
    ssid_ie = b"\x00" + bytes([len(ssid)]) + ssid.encode()
    rates_ie = bytes.fromhex("010482848b96")
    return head + fixed + ssid_ie + rates_ie


def _record(data: bytes, ts: int) -> bytes:
    return struct.pack("<IIII", ts, 0, len(data), len(data)) + data


def build_cap(path, ssid: str, psk: str) -> None:
    anonce = os.urandom(32)
    snonce = os.urandom(32)
    pmk = _pmk(psk, ssid)
    kck = _prf512(pmk, BSSID, STA, anonce, snonce)[:16]

    m1 = _dot11_data(0x0208, STA, BSSID, BSSID, _eapol_key(0x008a, 1, anonce, b"\x00" * 16))
    m2_zero = _dot11_data(0x0108, BSSID, STA, BSSID, _eapol_key(0x010a, 1, snonce, b"\x00" * 16))
    # The MIC is over the 802.1X part of M2 (after the 802.11 + LLC header) with the MIC field zeroed.
    eapol_offset = 2 + 2 + 6 + 6 + 6 + 2 + 8
    eapol_zero = m2_zero[eapol_offset:]
    mic = hmac.new(kck, eapol_zero, hashlib.sha1).digest()[:16]
    m2 = m2_zero[:eapol_offset] + _eapol_key(0x010a, 1, snonce, mic)

    with open(path, "wb") as cap:
        cap.write(struct.pack("<IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, DLT_IEEE802_11))
        cap.write(_record(_beacon(ssid), 1))
        cap.write(_record(m1, 2))
        cap.write(_record(m2, 3))
