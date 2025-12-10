import socket
import threading
import tkinter as tk
from tkinter import scrolledtext

SERVER_PORT = 5000
ENCODING = "utf-8"


class ChatClientUI:
    def __init__(self, master, username, server_ip):
        self.master = master
        master.title(f"Chat - {username}")

        self.username = username
        self.server_ip = server_ip

        # --- UI LAYOUT ---
        self.chat_window = scrolledtext.ScrolledText(
            master, wrap=tk.WORD, state="disabled", width=60, height=20
        )
        self.chat_window.pack(padx=10, pady=10)

        self.entry_box = tk.Entry(master, width=50)
        self.entry_box.pack(side=tk.LEFT, padx=10, pady=10)
        self.entry_box.bind("<Return>", self.send_message)

        self.send_button = tk.Button(master, text="Send", command=self.send_message)
        self.send_button.pack(side=tk.LEFT, pady=10)

        # --- NETWORK ---
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client_socket.connect((self.server_ip, SERVER_PORT))

        # Send username immediately (handshake)
        self.client_socket.sendall(self.username.encode(ENCODING))

        # Start background receive thread
        threading.Thread(target=self.receive_messages, daemon=True).start()

    # Thread-safe display (runs on Tk main thread)
    def display(self, text):
        self.chat_window.config(state="normal")
        self.chat_window.insert(tk.END, text + "\n")
        self.chat_window.config(state="disabled")
        self.chat_window.yview(tk.END)

    def safe_display(self, text):
        self.master.after(0, self.display, text)

    # Send message
    def send_message(self, event=None):
        msg = self.entry_box.get().strip()
        if not msg:
            return

        # LOCAL ECHO FIRST (to chatbox)
        self.safe_display(f"You: {msg}")

        try:
            self.client_socket.sendall(msg.encode(ENCODING))
        except:
            self.safe_display("*** Send failed ***")

        self.entry_box.delete(0, tk.END)


    # Background receive loop
    def receive_messages(self):
        while True:
            try:
                data = self.client_socket.recv(4096)
                if not data:
                    break

                msg = data.decode(ENCODING)
                self.safe_display(msg)

            except:
                break

        self.safe_display("*** Disconnected ***")
        try:
            self.client_socket.close()
        except:
            pass


# --- UI launcher (imported by main.py) ---
def start_ui(username, server_ip):
    root = tk.Tk()
    ChatClientUI(root, username, server_ip)
    root.mainloop()


# --- Standalone test mode ---
if __name__ == "__main__":
    name = input("Username: ").strip() or "Guest"
    ip = input("Server IP: ").strip()
    start_ui(name, ip)
