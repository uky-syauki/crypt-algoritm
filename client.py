#!/usr/bin/env python3
"""
Pengirim file. Jalankan di mesin lokal.
Pemakaian: python client.py <host> <port> <file>
Contoh:    python client.py 192.168.1.10 9000 laporan.pdf
"""

import hashlib
import os
import socket
import sys

CHUNK = 64 * 1024


def send_file(host: str, port: int, path: str):
    if not os.path.isfile(path):
        sys.exit(f"Error: '{path}' bukan file")

    filename = os.path.basename(path)
    size = os.path.getsize(path)

    # Hitung hash dulu
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            sha.update(chunk)
    digest = sha.digest()

    with socket.create_connection((host, port), timeout=30) as s:
        print(f"[*] Terhubung ke {host}:{port}")

        # 1. Kirim nama file
        name_bytes = filename.encode("utf-8")
        s.sendall(len(name_bytes).to_bytes(2, "big") + name_bytes)

        # 2. Kirim ukuran
        s.sendall(size.to_bytes(8, "big"))

        # 3. Kirim isi file
        sent = 0
        with open(path, "rb") as f:
            while True:
                chunk = f.read(CHUNK)
                if not chunk:
                    break
                s.sendall(chunk)
                sent += len(chunk)
                print(f"\r    {sent}/{size} byte", end="", flush=True)
        print()

        # 4. Kirim hash
        s.sendall(digest)

        # 5. Tunggu konfirmasi
        resp = s.recv(16)
        if resp == b"OK":
            print(f"[✓] Berhasil: {filename}")
        else:
            print(f"[!] Gagal: server menolak ({resp!r})")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Pemakaian: python client.py <host> <port> <file>")
    send_file(sys.argv[1], int(sys.argv[2]), sys.argv[3])
