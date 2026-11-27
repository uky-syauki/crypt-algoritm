#!/usr/bin/env python3
"""
Listener penerima file. Jalankan di Ubuntu Server.
Pemakaian: python3 server.py <port> <folder_tujuan>
Contoh:    python3 server.py 9000 /home/user/uploads
"""

import hashlib
import os
import socket
import sys

CHUNK = 64 * 1024  # 64 KB


def recv_exact(conn: socket.socket, n: int) -> bytes:
    """Terima tepat n byte, atau raise jika koneksi tertutup."""
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Koneksi tertutup sebelum data lengkap")
        buf += chunk
    return buf


def handle_client(conn: socket.socket, addr, dest_dir: str):
    print(f"[+] Koneksi dari {addr}")
    try:
        # 1. Terima nama file (panjang 2 byte + isi)
        name_len = int.from_bytes(recv_exact(conn, 2), "big")
        filename = recv_exact(conn, name_len).decode("utf-8")
        print(f"    File: {filename}")

        # 2. Terima ukuran file (8 byte)
        size = int.from_bytes(recv_exact(conn, 8), "big")
        print(f"    Ukuran: {size} byte")

        # 3. Terima isi file sambil hitung hash
        os.makedirs(dest_dir, exist_ok=True)
        out_path = os.path.join(dest_dir, os.path.basename(filename))
        sha = hashlib.sha256()
        received = 0

        with open(out_path, "wb") as f:
            while received < size:
                chunk = conn.recv(min(CHUNK, size - received))
                if not chunk:
                    raise ConnectionError("Koneksi terputus saat transfer")
                f.write(chunk)
                sha.update(chunk)
                received += len(chunk)

        # 4. Terima hash dari pengirim (32 byte)
        remote_hash = recv_exact(conn, 32)

        # 5. Verifikasi integritas
        if sha.digest() == remote_hash:
            conn.sendall(b"OK")
            print(f"[✓] Selesai: {out_path} ({received} byte, SHA256 cocok)")
        else:
            conn.sendall(b"FAIL")
            print(f"[!] Hash tidak cocok untuk {out_path}")

    except Exception as e:
        print(f"[!] Error: {e}")
        try:
            conn.sendall(b"FAIL")
        except Exception:
            pass
    finally:
        conn.close()


def main():
    if len(sys.argv) != 3:
        sys.exit("Pemakaian: python3 server.py <port> <folder_tujuan>")

    port = int(sys.argv[1])
    dest_dir = sys.argv[2]

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(5)
    print(f"[*] Listening di 0.0.0.0:{port} -> {dest_dir}")

    try:
        while True:
            conn, addr = srv.accept()
            handle_client(conn, addr, dest_dir)
    except KeyboardInterrupt:
        print("\n[*] Berhenti")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
