import socket
import threading
import datetime
import sys

HOST = "0.0.0.0"
PORT = 5000
ENCODING = "utf-8"

clients = []
session_log = []
log_file = None

def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    if log_file:
        log_file.write(line + "\n")
        log_file.flush()

def broadcast(message: str, sender_sock=None):
    """
    Send `message` to all connected clients EXCEPT `sender_sock`
    (if sender_sock is None, message will be sent to all).
    """
    # iterate over a copy to avoid modification-during-iteration problems
    for c in clients.copy():
        if sender_sock is not None and c is sender_sock:
            # skip sending back to the original sender
            continue
        try:
            c.sendall(message.encode(ENCODING))
        except Exception as e:
            # if send fails, remove the client
            try:
                clients.remove(c)
                c.close()
            except:
                pass
            log(f"Removed client due to send error: {e}")

def handle_client(conn: socket.socket, addr):
    """
    Called in a thread for each client.
    First recv: username handshake (client sends username immediately after connect).
    Then send session log to that client.
    After that, loop receiving messages from this client and broadcast them to others.
    """
    try:
        # first message from client should be their username
        username = conn.recv(1024).decode(ENCODING).strip()
        if not username:
            username = "Guest"

        log(f"{username} joined from {addr}")

        # send session log to this newly connected client
        if session_log:
            try:
                for entry in session_log:
                    # send previous lines without adding extra newline characters
                    conn.sendall(entry.encode(ENCODING))
            except:
                pass  # if sending the history fails, ignore

        # announce join to everyone (including the new client)
        broadcast(f"*** {username} joined the chat ***")

        # --- main receive loop from this client ---
        while True:
            data = conn.recv(4096)
            if not data:
                break
            msg = data.decode(ENCODING).rstrip()
            line = f"{username}: {msg}"

            # store to session log (no trailing newline stored; printing will add one)
            session_log.append(line)

            # log locally on server console
            log(line)

            # <-- IMPORTANT: broadcast to all OTHER clients, skip sender -->
            broadcast(line, sender_sock=conn)   # <--- put it here (inside the receive loop)

    except ConnectionResetError:
        pass
    except Exception as e:
        log(f"Exception in handle_client for {addr}: {e}")
    finally:
        if conn in clients:
            try:
                clients.remove(conn)
            except:
                pass
        log(f"{addr} disconnected")
        try:
            conn.close()
        except:
            pass

def main():
    global log_file
    log_file = open("chat_session.log", "a", encoding="utf-8")
    log("=== Chat server started ===")

    host_username = input("Enter a username for the host: ").strip() or "Host"

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((HOST, PORT))
    server_socket.listen()
    log(f"Listening on {HOST}:{PORT}")

    def accept_loop():
        while True:
            conn, addr = server_socket.accept()
            clients.append(conn)
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
            log(f"New connection from {addr}")

    threading.Thread(target=accept_loop, daemon=True).start()

    # Host input loop: host prints locally and server broadcasts to all clients
    try:
        while True:
            msg = input()
            if msg.strip() == "/quit":
                log("*** Server shutting down ***")
                break
            line = f"{host_username} (host): {msg}"
            session_log.append(line)
            #log(line)               # local server console shows host message  <-this was the cause of the echo
            broadcast(line)         # broadcast to all clients (sender_sock=None -> send to all)
    except KeyboardInterrupt:
        log("\n*** Keyboard interrupt – server shutting down ***")
    finally:
        for c in clients:
            try:
                c.close()
            except:
                pass
        server_socket.close()
        if log_file:
            log_file.close()

if __name__ == "__main__":
    main()

