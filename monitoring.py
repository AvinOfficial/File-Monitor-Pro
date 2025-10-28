import os, tkinter as tk
from tkinter import filedialog, messagebox
import smtplib, threading, time, json
from email.mime.text import MIMEText

EMAIL_SETTINGS_FILE = "email_settings.json"
CONFIG_FILE = "monitor_config.json"

# ---------------- EMAIL SETTINGS ----------------
def load_email_settings():
    if not os.path.exists(EMAIL_SETTINGS_FILE):
        return {
                "your_name": "",
                "email_address": "",
            "outgoing_server": "",
                "username": "",
                "password": "",
                "outgoing_port": 587,
                "encryption": "TLS",
                "subject": "⚠ File Count Alert",
                "body": "The folder:\n{folder}\n\nhas {count} files, exceeding the limit of {limit}."
            }
        with open(EMAIL_SETTINGS_FILE, "r") as f:
            return json.load(f)

def save_email_settings(data):
    with open(EMAIL_SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ---------------- MONITOR CONFIG ----------------

def load_monitor_config():
    if not os.path.exists(CONFIG_FILE):
        return []
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_monitor_config(configs):
    with open(CONFIG_FILE, "w") as f:
        json.dump(configs, f, indent=2)

# ---------------- EMAIL ALERT ----------------
def send_email_alert(to_email, folder, count, limit):
    settings = load_email_settings()
    try:
        subject = settings["subject"]
        body = settings["body"].format(folder=folder, count=count, limit=limit)

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = settings["email_address"]
        msg["To"] = to_email

        enc = settings["encryption"].upper()

        if enc == "SSL":
            with smtplib.SMTP_SSL(settings["outgoing_server"], settings["outgoing_port"]) as server:
                server.login(settings["username"], settings["password"])
                server.sendmail(settings["email_address"], to_email, msg.as_string())
        else:
            with smtplib.SMTP(settings["outgoing_server"], settings["outgoing_port"]) as server:
                if enc == "TLS" and server.has_extn("STARTTLS"):
                    server.starttls()
                server.login(settings["username"], settings["password"])
                server.sendmail(settings["email_address"], to_email, msg.as_string())

        print(f"✅ Email sent to {to_email}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# ---------------- MONITORING THREAD ----------------
def monitor_folder(folder, limit, to_email, stop_event):
    warned_missing = False
    alert_sent = False
    while not stop_event.is_set():
        try:
            if not os.path.exists(folder):
                if not warned_missing:
                    print(f"⚠ Warning: Folder '{folder}' not found.")
                    messagebox.showwarning("Folder Missing", f"The folder:\n{folder}\nwas not found!")
                    warned_missing = True
                time.sleep(10)
                continue

            warned_missing = False
            count = len([f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f))])

            if count > limit and not alert_sent:
                send_email_alert(to_email, folder, count, limit)
                alert_sent = True
            elif count <= limit and alert_sent:
                alert_sent = False

        except Exception as e:
            print(f"Error monitoring {folder}: {e}")
        time.sleep(10)

# ---------------- MAIN APP ----------------
class FileMonitorApp:
    def __init__(self, master):
        self.master = master
        self.master.title("📁 File Monitor Pro")
        self.master.configure(bg='#f0f0f0')

        self.center_window()
        self.setup_styles()

        main_frame = tk.Frame(master, bg='#f0f0f0', padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)

        header_frame = tk.Frame(main_frame, bg='#2c3e50', height=60)
        header_frame.pack(fill='x', pady=(0, 20))
        header_frame.pack_propagate(False)

        tk.Label(header_frame, text="📁 File Monitor Pro",
                 font=('Arial', 16, 'bold'),
                 fg='white', bg='#2c3e50').pack(expand=True)

        tk.Label(header_frame, text="Monitor folders and get email alerts",
                 font=('Arial', 9), fg='#bdc3c7', bg='#2c3e50').pack()

        control_frame = tk.Frame(main_frame, bg='#f0f0f0')
        control_frame.pack(fill='x', pady=(0, 15))

        self.add_btn = tk.Button(control_frame, text="➕ Add Folder",
                                 command=self.add_row, **self.button_style)
        self.add_btn.pack(side='left', padx=(0, 10))

        self.email_btn = tk.Button(control_frame, text="⚙️ Email Settings",
                                   command=self.open_email_settings, **self.button_style)
        self.email_btn.pack(side='left')

        self.save_btn = tk.Button(control_frame, text="💾 Save Config",
                                  command=self.save_config, **self.button_style)
        self.save_btn.pack(side='left', padx=(10, 10))

        self.load_btn = tk.Button(control_frame, text="📂 Load Config",
                                  command=self.load_config, **self.button_style)
        self.load_btn.pack(side='left', padx=(10, 10))

        canvas = tk.Canvas(main_frame, bg='#f0f0f0', highlightthickness=0)
        scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        self.scrollable_frame = tk.Frame(canvas, bg='#f0f0f0')

        self.scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.start_btn = tk.Button(main_frame, text="🚀 Start Monitoring",
                                   command=self.start_monitoring, **self.start_button_style)
        self.start_btn.pack(pady=(15, 0), fill='x')

        self.rows = []
        self.stop_events = []

        # auto-load last config on startup
        self.load_config()
        # auto-start monitoring if configs exist
        if self.rows:
            self.start_monitoring()

    def center_window(self):
        self.master.update_idletasks()
        width = 900
        height = 600
        x = (self.master.winfo_screenwidth() // 2) - (width // 2)
        y = (self.master.winfo_screenheight() // 2) - (height // 2)
        self.master.geometry(f'{width}x{height}+{x}+{y}')

    def setup_styles(self):
        self.button_style = {
            'font': ('Arial', 10, 'bold'),
            'bg': '#3498db',
            'fg': 'white',
            'relief': 'flat',
            'padx': 15,
            'pady': 8,
            'cursor': 'hand2'
        }
        self.start_button_style = {
            'font': ('Arial', 12, 'bold'),
            'bg': '#27ae60',
            'fg': 'white',
            'relief': 'flat',
            'padx': 20,
            'pady': 12,
            'cursor': 'hand2'
        }
        self.entry_style = {
            'font': ('Arial', 10),
            'relief': 'flat',
            'bd': 1,
            'highlightthickness': 1,
            'highlightcolor': '#3498db'
        }

    def add_row(self, folder_val="", limit_val=0, email_val=""):
        idx = len(self.rows)
        folder_var = tk.StringVar(value=folder_val)
        limit_var = tk.IntVar(value=limit_val)
        email_var = tk.StringVar(value=email_val)

        card_frame = tk.Frame(self.scrollable_frame, bg='white', relief='raised', bd=1)
        card_frame.pack(fill='x', padx=5, pady=5)

        header_frame = tk.Frame(card_frame, bg='#ecf0f1', height=30)
        header_frame.pack(fill='x', padx=10, pady=(10, 5))
        header_frame.pack_propagate(False)

        tk.Label(header_frame, text=f"📁 Folder {idx+1}", font=('Arial', 11, 'bold'),
                 fg='#2c3e50', bg='#ecf0f1').pack(side='left')

        tk.Button(header_frame, text="❌", command=lambda: self.remove_row(idx),
                  font=('Arial', 8), bg='#e74c3c', fg='white',
                  relief='flat', width=3, height=1).pack(side='right')

        content_frame = tk.Frame(card_frame, bg='white', padx=10, pady=5)
        content_frame.pack(fill='x')

        folder_row = tk.Frame(content_frame, bg='white')
        folder_row.pack(fill='x', pady=2)

        tk.Label(folder_row, text="📂 Folder Path:", font=('Arial', 9, 'bold'),
                 fg='#34495e', bg='white').pack(anchor='w')

        folder_entry_frame = tk.Frame(folder_row, bg='white')
        folder_entry_frame.pack(fill='x', pady=(2, 0))

        tk.Entry(folder_entry_frame, textvariable=folder_var,
                 **self.entry_style, width=35).pack(side='left', fill='x', expand=True, padx=(0, 5))

        tk.Button(folder_entry_frame, text="📁 Browse",
                  command=lambda v=folder_var: self.browse_folder(v),
                  font=('Arial', 8, 'bold'), bg='#95a5a6', fg='white',
                  relief='flat', padx=10, pady=5).pack(side='right')

        limit_email_row = tk.Frame(content_frame, bg='white')
        limit_email_row.pack(fill='x', pady=(10, 2))

        limit_frame = tk.Frame(limit_email_row, bg='white')
        limit_frame.pack(side='left', fill='x', expand=True, padx=(0, 10))

        tk.Label(limit_frame, text="🔢 File Limit:", font=('Arial', 9, 'bold'),
                 fg='#34495e', bg='white').pack(anchor='w')

        tk.Entry(limit_frame, textvariable=limit_var, **self.entry_style,
                 width=10).pack(anchor='w', pady=(2, 0))

        email_frame = tk.Frame(limit_email_row, bg='white')
        email_frame.pack(side='right', fill='x', expand=True)

        tk.Label(email_frame, text="📧 Notify Email:", font=('Arial', 9, 'bold'),
                 fg='#34495e', bg='white').pack(anchor='w')

        tk.Entry(email_frame, textvariable=email_var, **self.entry_style,
                 width=25).pack(anchor='w', pady=(2, 0))

        self.rows.append((folder_var, limit_var, email_var, card_frame))

    def remove_row(self, idx):
        if len(self.rows) > 1:
            _, _, _, card_frame = self.rows[idx]
            card_frame.destroy()
            self.rows.pop(idx)

    def browse_folder(self, var):
        folder = filedialog.askdirectory()
        if folder:
            var.set(folder)

    def start_monitoring(self):
        for ev in getattr(self, "stop_events", []):
            ev.set()
        self.stop_events = []

        for (folder_var, limit_var, email_var, _) in self.rows:
            if not folder_var.get() or not limit_var.get() or not email_var.get():
                continue
            ev = threading.Event()
            self.stop_events.append(ev)
            t = threading.Thread(target=monitor_folder,
                                 args=(folder_var.get(), limit_var.get(), email_var.get(), ev))
            t.daemon = True
            t.start()

    def save_config(self):
        configs = []
        for (folder_var, limit_var, email_var, _) in self.rows:
            configs.append({
                "folder": folder_var.get(),
                "limit": limit_var.get(),
                "email": email_var.get()
            })
        save_monitor_config(configs)
        messagebox.showinfo("Saved", "✅ Monitoring configuration saved.")

    def load_config(self):
        configs = load_monitor_config()
        if not configs:
            return
        for _, _, _, frame in self.rows:
            frame.destroy()
        self.rows.clear()
        for cfg in configs:
            self.add_row(cfg["folder"], cfg["limit"], cfg["email"])

    def open_email_settings(self):
        EmailSettingsWindow()

# ---------------- EMAIL SETTINGS WINDOW ----------------
class EmailSettingsWindow:
    def __init__(self):
        self.settings = load_email_settings()
        self.win = tk.Toplevel()
        self.win.title("⚙️ Email Settings")
        self.win.geometry("500x400")
        self.win.configure(bg='#f0f0f0')
        self.create_form_fields()

    def create_form_fields(self):
        tk.Label(self.win, text="Your Name:").grid(row=0, column=0, sticky="e")
        self.your_name = tk.StringVar(value=self.settings["your_name"])
        tk.Entry(self.win, textvariable=self.your_name, width=40).grid(row=0, column=1)

        tk.Label(self.win, text="Email Address:").grid(row=1, column=0, sticky="e")
        self.email_address = tk.StringVar(value=self.settings["email_address"])
        tk.Entry(self.win, textvariable=self.email_address, width=40).grid(row=1, column=1)

        tk.Label(self.win, text="SMTP Server:").grid(row=2, column=0, sticky="e")
        self.outgoing_server = tk.StringVar(value=self.settings["outgoing_server"])
        tk.Entry(self.win, textvariable=self.outgoing_server, width=40).grid(row=2, column=1)

        tk.Label(self.win, text="Username:").grid(row=3, column=0, sticky="e")
        self.username = tk.StringVar(value=self.settings["username"])
        tk.Entry(self.win, textvariable=self.username, width=40).grid(row=3, column=1)

        tk.Label(self.win, text="Password:").grid(row=4, column=0, sticky="e")
        self.password = tk.StringVar(value=self.settings["password"])
        tk.Entry(self.win, textvariable=self.password, show="*", width=40).grid(row=4, column=1)

        tk.Label(self.win, text="Port:").grid(row=5, column=0, sticky="e")
        self.outgoing_port = tk.IntVar(value=self.settings["outgoing_port"])
        tk.Entry(self.win, textvariable=self.outgoing_port, width=10).grid(row=5, column=1, sticky="w")

        tk.Label(self.win, text="Encryption:").grid(row=6, column=0, sticky="e")
        self.encryption = tk.StringVar(value=self.settings["encryption"])
        tk.OptionMenu(self.win, self.encryption, "None", "SSL", "TLS").grid(row=6, column=1, sticky="w")

        tk.Button(self.win, text="Save", command=self.save_settings).grid(row=7, column=0, columnspan=2, pady=10)

    def save_settings(self):
        s = {
            "your_name": self.your_name.get(),
            "email_address": self.email_address.get(),
            "outgoing_server": self.outgoing_server.get(),
            "username": self.username.get(),
            "password": self.password.get(),
            "outgoing_port": self.outgoing_port.get(),
            "encryption": self.encryption.get(),
            "subject": self.settings["subject"],
            "body": self.settings["body"]
        }
        save_email_settings(s)
        messagebox.showinfo("Saved", "💾 Email settings saved successfully!")
        self.win.destroy()

# ---------------- RUN ----------------
if __name__ == "__main__":
    root = tk.Tk()
    FileMonitorApp(root)
    root.mainloop()
