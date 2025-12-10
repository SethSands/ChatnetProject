import tkinter as tk
import threading
import time
from server import main as start_server
from ui import start_ui


def launch_host(username):
    threading.Thread(target=start_server, daemon=False).start()
    time.sleep(0.5)
    start_ui(username, "127.0.0.1")


def launch_join(username, ip):
    start_ui(username, ip)


def main():
    root = tk.Tk()
    root.title("ChatNet Launcher")

    tk.Label(root, text="Username").pack()
    username_entry = tk.Entry(root)
    username_entry.pack()

    tk.Label(root, text="Server IP (for Join)").pack()
    ip_entry = tk.Entry(root)
    ip_entry.pack()
    ip_entry.insert(0, "127.0.0.1")

    def host():
        username = username_entry.get().strip() or "Host"
        root.destroy()
        launch_host(username)

    def join():
        username = username_entry.get().strip() or "Guest"
        ip = ip_entry.get().strip()
        root.destroy()
        launch_join(username, ip)

    tk.Button(root, text="Host Chat", command=host).pack(pady=5)
    tk.Button(root, text="Join Chat", command=join).pack(pady=5)

    root.mainloop()


if __name__ == "__main__":
    main()
