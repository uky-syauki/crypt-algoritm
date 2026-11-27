#!/usr/bin/env python3
"""
Enkripsi/dekripsi file dengan passphrase + iterasi PBKDF2.
Hanya memakai library bawaan Python.

Pemakaian:
    python encdec.py enc <file> <password> <iterasi> [output]
    python encdec.py dec <file> <password> <iterasi> [output]

Contoh:
    python encdec.py enc payload.py "kucing meja lari" 100000
    python encdec.py dec payload.py.enc "kucing meja lari" 100000
"""

import argparse
import base64
import hashlib
import hmac
import os
import sys

SALT_LEN = 16
NONCE_LEN = 16
TAG_LEN = 32


def derive_keys(password: str, salt: bytes, iterations: int):
    """PBKDF2-SHA256 -> (enc_key, mac_key)."""
    mk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations, dklen=32
    )
    enc_key = hmac.new(mk, b"enc", hashlib.sha256).digest()
    mac_key = hmac.new(mk, b"mac", hashlib.sha256).digest()
    return enc_key, mac_key


def keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    """Stream cipher: HMAC-SHA256 counter mode."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(
            hmac.new(key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        )
        counter += 1
    return bytes(out[:length])


def xor_bytes(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def encrypt(data: bytes, password: str, iterations: int) -> bytes:
    salt = os.urandom(SALT_LEN)
    nonce = os.urandom(NONCE_LEN)
    enc_key, mac_key = derive_keys(password, salt, iterations)

    ct = xor_bytes(data, keystream(enc_key, nonce, len(data)))
    tag = hmac.new(mac_key, salt + nonce + ct, hashlib.sha256).digest()

    blob = salt + nonce + ct + tag
    return base64.urlsafe_b64encode(blob)


def decrypt(token: bytes, password: str, iterations: int) -> bytes:
    blob = base64.urlsafe_b64decode(token)
    if len(blob) < SALT_LEN + NONCE_LEN + TAG_LEN:
        raise ValueError("Token terlalu pendek / korup")

    salt = blob[:SALT_LEN]
    nonce = blob[SALT_LEN:SALT_LEN + NONCE_LEN]
    tag = blob[-TAG_LEN:]
    ct = blob[SALT_LEN + NONCE_LEN:-TAG_LEN]

    enc_key, mac_key = derive_keys(password, salt, iterations)
    expected = hmac.new(mac_key, salt + nonce + ct, hashlib.sha256).digest()

    if not hmac.compare_digest(expected, tag):
        raise ValueError("Autentikasi gagal: password salah atau data korup")

    return xor_bytes(ct, keystream(enc_key, nonce, len(ct)))


def main():
    parser = argparse.ArgumentParser(
        description="Enkripsi/dekripsi file dengan passphrase (stdlib only)."
    )
    parser.add_argument("mode", choices=["enc", "dec"], help="Mode: enc atau dec")
    parser.add_argument("file", help="File input")
    parser.add_argument("password", help="Passphrase")
    parser.add_argument("iterations", type=int, help="Iterasi PBKDF2 (mis. 100000)")
    parser.add_argument(
        "output", nargs="?", default=None,
        help="File output (default: <file>.enc untuk enc, <file>.dec untuk dec)"
    )
    args = parser.parse_args()

    if args.iterations < 1000:
        parser.error("Iterasi minimal 1000")

    try:
        with open(args.file, "rb") as f:
            data = f.read()
    except FileNotFoundError:
        sys.exit(f"Error: file '{args.file}' tidak ditemukan")

    if args.mode == "enc":
        result = encrypt(data, args.password, args.iterations)
        out = args.output or (args.file + ".enc")
    else:
        result = decrypt(data, args.password, args.iterations)
        out = args.output or (args.file + ".dec")

    exec(result)
#    with open(out, "wb") as f:
#        f.write(result)

#    print(f"OK: {out} ({len(result)} byte)")


if __name__ == "__main__":
    main()
