import socket
import threading
import sys
import datetime

ENCODING = "utf-8"
PORT = 5000

def receive_messages(sock):
    try:
        while True:
            data = sock.recv(4096)
            if not data:
                print("Connection closed by server.")
                break
            # print incoming messages (server sends other users' messages)
            #print(data.decode(ENCODING))
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{ts}] {data}"
            print(line)
    except OSError:
        pass

def start_client():
    host = input("Enter server IP address: ").strip()
    username = input("Choose a username: ").strip() or "Guest"

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((host, PORT))
    except Exception as e:
        print("Could not connect:", e)
        sys.exit(1)

    # send username handshake
    append_chat(f"You: {msg}")
    s.sendall(username.encode(ENCODING))

    # start receiving right away
    threading.Thread(target=receive_messages, args=(s,), daemon=True).start()

    print("Connected to chat. Type /quit to leave.")
    try:
        while True:
            msg = input()
            if msg.strip() == "/quit":
                break
            # send to server
            s.sendall(msg.encode(ENCODING))
            # locally print your own message (server will NOT echo it back)
            #print(f"{username}: {msg}")
    except KeyboardInterrupt:
        pass
    finally:
        try:
            s.close()
        except:
            pass

if __name__ == "__main__":
    start_client()
