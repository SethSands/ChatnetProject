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

# Put these near the top of server.py (module-level)
server_socket = None                # will hold the listening socket
server_running = threading.Event()  # event to control shutdown

def accept_loop():
    """Run accept loop until server_running is cleared."""
    global server_socket
    while server_running.is_set():
        try:
            conn, addr = server_socket.accept()
        except OSError:
            # socket was closed or other OS error — exit loop
            break
        except Exception as e:
            log(f"Accept loop error: {e}")
            break

        clients.append(conn)
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        log(f"New connection from {addr}")

def shutdown_server():
    """Stop server: clear running flag, close listening socket and all client sockets."""
    global server_socket
    server_running.clear()
    try:
        if server_socket:
            server_socket.close()
    except Exception:
        pass

    # close client sockets
    for c in clients.copy():
        try:
            c.close()
        except:
            pass
    clients.clear()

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
    global log_file, server_socket
    log_file = open("chat_session.log", "a", encoding="utf-8")
    log("=== Chat server started ===")

    # Prepare listening socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen()
    log(f"Listening on {HOST}:{PORT}")

    # mark running and start accept loop in a background thread
    server_running.set()
    accept_thread = threading.Thread(target=accept_loop, daemon=True)
    accept_thread.start()

    # Block here until server_running is cleared (graceful shutdown)
    try:
        # If you want to allow console shutdown while debugging, uncomment below:
        # print("Server running. Press Ctrl+C to stop.")
        while server_running.is_set():
            # Sleep small interval to remain responsive to shutdown requests
            threading.Event().wait(0.5)
    except KeyboardInterrupt:
        log("*** KeyboardInterrupt received; shutting down server ***")
    finally:
        # Ensure shutdown and cleanup
        log("*** Server shutting down ***")
        shutdown_server()
        try:
            accept_thread.join(timeout=1.0)
        except:
            pass

        if log_file:
            log_file.close()


def start_server():
    main()

if __name__ == "__main__":
    start_server()

