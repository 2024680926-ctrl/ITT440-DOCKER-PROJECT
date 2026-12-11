"""
ITT440 Group Project - Python Socket Client (Person 3)

What this client does:
  1. Connects over TCP to the Python server (service name "python-server", port 5001).
     It binds its own local port to 6001 (> 1024, different from the other containers).
  2. Sends the handshake "HELLO PY_CLIENT" so the server knows it is its paired client.
  3. Every 30 seconds asks "GET_POINTS" and prints the latest points the server
     read from the database.
"""

import os
import socket
import time
from datetime import datetime

SERVER_HOST = os.getenv("SERVER_HOST", "python-server")
SERVER_PORT = int(os.getenv("SERVER_PORT", "5001"))
CLIENT_PORT = int(os.getenv("CLIENT_PORT", "6001"))
REQUEST_INTERVAL = int(os.getenv("REQUEST_INTERVAL", "30"))
MAX_REQUESTS = int(os.getenv("MAX_REQUESTS", "0"))  # 0 = keep asking forever

HANDSHAKE = "HELLO PY_CLIENT"


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [PY-CLIENT] {msg}", flush=True)


def connect():
    """Connect to the paired Python server, retrying until it is up."""
    while True:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", CLIENT_PORT))      # fixed client port
            sock.connect((SERVER_HOST, SERVER_PORT))
            return sock
        except OSError as e:
            sock.close()
            log(f"Server not ready ({e}), retrying in 3s...")
            time.sleep(3)


def main():
    sent = 0
    while True:
        sock = connect()
        log(f"Connected to {SERVER_HOST}:{SERVER_PORT} from local port {CLIENT_PORT}")
        f = sock.makefile("r", encoding="utf-8")
        try:
            sock.sendall((HANDSHAKE + "\n").encode())
            log(f"Handshake reply: {f.readline().strip()}")

            while True:
                sock.sendall(b"GET_POINTS\n")
                reply = f.readline().strip()
                if not reply:
                    raise ConnectionError("server closed the connection")
                log(f"Latest points from server: {reply}")
                sent += 1
                if MAX_REQUESTS and sent >= MAX_REQUESTS:
                    sock.sendall(b"QUIT\n")
                    log(f"Server: {f.readline().strip()}")
                    return
                time.sleep(REQUEST_INTERVAL)
        except (OSError, ConnectionError) as e:
            log(f"Connection lost ({e}), reconnecting...")
            time.sleep(3)
        finally:
            sock.close()


if __name__ == "__main__":
    main()
