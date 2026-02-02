import json
import time
import threading
import tkinter as tk
from tkinter import messagebox

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# ───────── CONFIG ─────────
LOGIN_WAIT = 60
PROFILE_PATH = r"C:\insta_selenium_profile"
# ─────────────────────────


# ───────── COUNTDOWN TIMER ─────────
def countdown(seconds, label, ui_callback):
    for i in range(seconds, 0, -1):
        ui_callback(f"⏳ {label}: {i}s remaining")
        time.sleep(1)


# ───────── DATA LOADERS ─────────
def load_followers(file_path):
    usernames = set()
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        for entry in item.get("string_list_data", []):
            if "value" in entry:
                usernames.add(entry["value"])
            elif "href" in entry:
                usernames.add(entry["href"].rstrip("/").split("/")[-1])

    return usernames


def load_following(file_path):
    usernames = set()
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data.get("relationships_following", []):
        if "title" in item and item["title"]:
            usernames.add(item["title"])
        for entry in item.get("string_list_data", []):
            if "value" in entry:
                usernames.add(entry["value"])
            elif "href" in entry:
                usernames.add(entry["href"].rstrip("/").split("/")[-1])

    return usernames


# ───────── SAFE INSTAGRAM LOGIN ─────────
def login_instagram(status_callback):
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_argument(f"--user-data-dir={PROFILE_PATH}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.get("https://www.instagram.com/")
    countdown(LOGIN_WAIT, "Login wait", status_callback)

    if "login" in driver.current_url:
        status_callback("❌ Login not detected. Please login once manually.")
        return driver

    status_callback("✅ Login detected")
    return driver


# ───────── GUI ─────────
class InstaGUI:
    def __init__(self, master):
        self.master = master
        master.title("🌌 Instagram Not-Following-Back Dashboard")
        master.configure(bg="#0f0f0f")
        master.geometry("650x550")

        self.driver = None

        tk.Label(
            master, text="💫 Users Not Following Back",
            fg="#39ff14", bg="#0f0f0f",
            font=("Orbitron", 16, "bold")
        ).pack(pady=10)

        self.frame = tk.Frame(master, bg="#0f0f0f")
        self.frame.pack(pady=10, fill=tk.BOTH, expand=True)

        self.scrollbar = tk.Scrollbar(self.frame)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            self.frame,
            font=("Consolas", 12),
            bg="#1a1a1a",
            fg="#39ff14",
            selectbackground="#ff1493",
            selectforeground="#ffffff",
            yscrollcommand=self.scrollbar.set
        )
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.scrollbar.config(command=self.listbox.yview)

        self.button_frame = tk.Frame(master, bg="#0f0f0f")
        self.button_frame.pack(pady=10)

        tk.Button(
            self.button_frame, text="🔑 Login to Instagram",
            bg="#39ff14", fg="#0f0f0f",
            font=("Orbitron", 12, "bold"),
            command=self.login_thread
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            self.button_frame, text="🚀 Open Selected Profile",
            bg="#ff1493", fg="#ffffff",
            font=("Orbitron", 12, "bold"),
            command=self.open_selected
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            self.button_frame, text="🔄 Refresh List",
            bg="#ff8c00", fg="#0f0f0f",
            font=("Orbitron", 12, "bold"),
            command=self.load_data_thread
        ).pack(side=tk.LEFT, padx=5)

        self.status = tk.Label(
            master, text="ℹ️ Ready",
            fg="#39ff14", bg="#0f0f0f",
            font=("Consolas", 12)
        )
        self.status.pack(pady=5)

        self.load_data_thread()
        master.protocol("WM_DELETE_WINDOW", self.on_close)

    # ───── Thread-safe status update ─────
    def status_update(self, message):
        self.master.after(0, lambda: self.status.config(text=message))

    def login_thread(self):
        threading.Thread(target=self.login, daemon=True).start()

    def login(self):
        self.status_update("⏳ Starting login…")
        self.driver = login_instagram(self.status_update)

    def load_data_thread(self):
        threading.Thread(target=self.load_data, daemon=True).start()

    def load_data(self):
        try:
            self.status_update("⏳ Loading followers & following…")
            followers = load_followers("followers.json")
            following = load_following("following.json")
            users = sorted(list(following - followers))

            self.listbox.delete(0, tk.END)
            for u in users:
                self.listbox.insert(tk.END, u)

            self.status_update(f"⚡ Loaded {len(users)} users not following back")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.status_update("❌ Failed to load data")

    def open_selected(self):
        if not self.driver:
            messagebox.showinfo("Info", "Please login first!")
            return

        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("Info", "Select a user first")
            return

        user = self.listbox.get(sel[0])
        threading.Thread(target=self.open_profile, args=(user,), daemon=True).start()

    def open_profile(self, user):
        self.status_update(f"🚀 Opening {user}…")
        self.driver.get(f"https://www.instagram.com/{user}/")
        countdown(5, "Profile open wait", self.status_update)
        self.status_update(f"✅ Opened {user}")

    def on_close(self):
        if self.driver:
            self.driver.quit()
        self.master.destroy()


# ───────── RUN APP ─────────
if __name__ == "__main__":
    root = tk.Tk()
    app = InstaGUI(root)
    root.mainloop()
