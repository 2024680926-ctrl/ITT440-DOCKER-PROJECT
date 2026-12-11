"""
ITT440 Group Project - Python Socket Server (Person 3)

What this server does:
  1. Connects to the MySQL container (service name "db") on the Docker network.
  2. Every 30 seconds, adds 1 point to the user 'py_user' in USER_SCORES
     and sets datetime_stamp to the time of that update.
  3. Listens on TCP port 5001. A client asks for the latest points and the
     server reads them from the database before replying.

Pairing rule ("client and server can connect to specific pair only"):
  The client must start with the handshake "HELLO PY_CLIENT". Any other
  client (for example the C client) is refused, so this server serves only
  its Python client.
"""

import os
import socket
import threading
import time
from datetime import datetime

import mysql.connector
from mysql.connector import Error

# ---------------- Configuration (from environment, with defaults) ----------------
HOST = "0.0.0.0"                                  # listen on every interface in the container
PORT = int(os.getenv("SERVER_PORT", "5001"))      # > 1024, different from the C server (5002)
UPDATE_INTERVAL = int(os.getenv("UPDATE_INTERVAL", "30"))  # seconds between DB updates
DB_USERNAME = os.getenv("TARGET_USER", "py_user")  # the row this server owns

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD") or os.getenv("MYSQL_ROOT_PASSWORD", ""),
    "database": os.getenv("DB_NAME") or os.getenv("MYSQL_DATABASE") or "itt440_db",
}

HANDSHAKE = "HELLO PY_CLIENT"


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] [PY-SERVER] {msg}", flush=True)


# ---------------- Database helpers ----------------
def get_connection(retries=30, delay=2):
    """Connect to MySQL, retrying while the database container is still starting."""
    for attempt in range(1, retries + 1):
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except Error as e:
            log(f"Waiting for database ({attempt}/{retries}): {e}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database")


def update_points():
    """Add 1 point to py_user (create the row if missing) and stamp the current time."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO USER_SCORES (`user`, points, datetime_stamp)
            VALUES (%s, 1, NOW())
            ON DUPLICATE KEY UPDATE points = points + 1, datetime_stamp = NOW()
            """,
            (DB_USERNAME,),
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def read_points():
    """Read the latest points and timestamp for py_user from the database."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT `user`, points, datetime_stamp FROM USER_SCORES WHERE `user` = %s",
            (DB_USERNAME,),
        )
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()


def updater_loop():
    """Background thread: update the record every UPDATE_INTERVAL seconds."""
    while True:
        try:
            update_points()
            user, points, stamp = read_points()
            log(f"DB updated -> user={user}, points={points}, datetime_stamp={stamp}")
        except Exception as e:  # keep the loop alive if the DB briefly drops
            log(f"Update failed: {e}")
        time.sleep(UPDATE_INTERVAL)


# ---------------- Socket server ----------------
def handle_client(conn, addr):
    """Serve one client connection. The client may send several requests over it."""
    log(f"Connection from {addr[0]}:{addr[1]}")
    with conn:
        f = conn.makefile("r", encoding="utf-8")

        # 1. Pairing check
        first = f.readline().strip()
        if first != HANDSHAKE:
            conn.sendall(b"ERROR: this server only accepts the Python client\n")
            log(f"Rejected {addr[0]}:{addr[1]} (bad handshake: {first!r})")
            return
        conn.sendall(b"WELCOME PY_CLIENT\n")
        log(f"Paired with Python client {addr[0]}:{addr[1]}")

        # 2. Requests
        for line in f:
            cmd = line.strip().upper()
            if cmd == "GET_POINTS":
                row = read_points()  # server reads the DB before replying
                if row:
                    user, points, stamp = row
                    reply = f"user={user};points={points};datetime_stamp={stamp}\n"
                else:
                    reply = f"ERROR: no record for {DB_USERNAME}\n"
            elif cmd == "QUIT":
                conn.sendall(b"BYE\n")
                break
            else:
                reply = "ERROR: unknown command (use GET_POINTS or QUIT)\n"
            conn.sendall(reply.encode())
            log(f"Sent to {addr[0]}:{addr[1]} -> {reply.strip()}")
    log(f"Disconnected {addr[0]}:{addr[1]}")


def main():
    log(f"Connecting to MySQL at {DB_CONFIG['host']}:{DB_CONFIG['port']} "
        f"db={DB_CONFIG['database']} user={DB_CONFIG['user']}")
    get_connection().close()
    log("Database connection OK")

    threading.Thread(target=updater_loop, daemon=True).start()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, PORT))
        srv.listen(5)
        log(f"Python TCP server listening on port {PORT} "
            f"(updates '{DB_USERNAME}' every {UPDATE_INTERVAL}s)")
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()
