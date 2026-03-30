import tkinter as tk
from tkinter import ttk
from styles import *
import database as db
from admin_panel import AdminPanel
from attendance_tab import AttendanceTab
from reports_tab import ReportsTab


class LoginScreen(tk.Toplevel):
    def __init__(self, master, on_success):
        super().__init__(master)
        self.on_success = on_success
        self.title("AttendX — Login")
        self.configure(bg=SURFACE)
        self.resizable(False, False)
        self.grab_set()
        self._center(340, 420)
        self._build()

    def _center(self, w, h):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self):
        # Brand header
        hdr = tk.Frame(self, bg=ACCENT, pady=28)
        hdr.pack(fill="x")
        tk.Label(hdr, text="AttendX", bg=ACCENT, fg=WHITE, font=(FONT_FAMILY, 28, "bold")).pack()
        tk.Label(hdr, text="Employee Attendance System", bg=ACCENT, fg="#D0E4FF",
                 font=FONTS["small"]).pack()

        body = tk.Frame(self, bg=SURFACE, padx=32)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Username", bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"],
                 anchor="w").pack(fill="x", pady=(28, 2))
        self.user_entry = tk.Entry(body, **ENTRY_STYLE, width=28)
        self.user_entry.pack(fill="x", ipady=6)
        self.user_entry.insert(0, "admin")

        tk.Label(body, text="Password", bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"],
                 anchor="w").pack(fill="x", pady=(16, 2))
        self.pw_entry = tk.Entry(body, show="•", **ENTRY_STYLE, width=28)
        self.pw_entry.pack(fill="x", ipady=6)
        self.pw_entry.bind("<Return>", lambda e: self._login())

        self.err_lbl = tk.Label(body, text="", bg=SURFACE, fg=DANGER, font=FONTS["small"])
        self.err_lbl.pack(pady=(8, 0))

        tk.Button(body, text="Sign In", command=self._login, **BTN_PRIMARY).pack(
            fill="x", pady=(12, 0), ipady=6)

        tk.Label(body, text="Default: admin / admin123", bg=SURFACE, fg=TEXT_DIM,
                 font=FONTS["small"]).pack(pady=(12, 0))

    def _login(self):
        u = self.user_entry.get().strip()
        p = self.pw_entry.get()
        if db.verify_admin(u, p):
            self.destroy()
            self.on_success(u)
        else:
            self.err_lbl.config(text="Invalid credentials. Try again.")
            self.pw_entry.delete(0, "end")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        db.init_db()
        self.title("AttendX")
        self.configure(bg=BG)
        self.withdraw()  # hide until login
        self._setup_style()
        self.after(100, self._show_login)

    def _setup_style(self):
        s = ttk.Style(self)
        s.theme_use("default")
        s.configure("TNotebook", background=BG)
        s.configure("TCombobox", fieldbackground=SURFACE2, background=SURFACE2,
                    foreground=TEXT, selectbackground=ACCENT, selectforeground=WHITE)
        s.map("TCombobox", fieldbackground=[("readonly", SURFACE2)],
              foreground=[("readonly", TEXT)])

    def _show_login(self):
        LoginScreen(self, on_success=self._launch)

    def _launch(self, username):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w, h = min(1200, sw - 40), min(780, sh - 60)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.deiconify()
        self._build_main(username)

    def _build_main(self, username):
        # Sidebar
        sidebar = tk.Frame(self, bg=SURFACE, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Logo area
        logo = tk.Frame(sidebar, bg=ACCENT, pady=22)
        logo.pack(fill="x")
        tk.Label(logo, text="AttendX", bg=ACCENT, fg=WHITE,
                 font=(FONT_FAMILY, 20, "bold")).pack()
        tk.Label(logo, text=f"👤 {username}", bg=ACCENT, fg="#D0E4FF",
                 font=FONTS["small"]).pack()

        # Navigation
        self.pages = {}
        self.nav_btns = {}
        main_area = tk.Frame(self, bg=BG)
        main_area.pack(side="left", fill="both", expand=True)

        pages_cfg = [
            ("📋  Attendance",   "attendance", AttendanceTab,  (main_area,)),
            ("📊  Reports",      "reports",    ReportsTab,     (main_area,)),
            ("🔧  Admin Panel",  "admin",      AdminPanel,     (main_area, username)),
        ]

        for label, key, cls, args in pages_cfg:
            frame = cls(*args)
            frame.place(in_=main_area, x=0, y=0, relwidth=1, relheight=1)
            self.pages[key] = frame

            btn = tk.Button(sidebar, text=label, bg=SURFACE, fg=TEXT,
                            font=FONTS["body_b"], relief="flat", anchor="w",
                            padx=20, pady=14, cursor="hand2",
                            activebackground=SURFACE2, activeforeground=ACCENT,
                            command=lambda k=key: self._show(k))
            btn.pack(fill="x")
            self.nav_btns[key] = btn

        # Bottom quit
        tk.Button(sidebar, text="⏻  Quit", bg=SURFACE, fg=DANGER,
                  font=FONTS["body_b"], relief="flat", anchor="w",
                  padx=20, pady=14, cursor="hand2",
                  activebackground=SURFACE2, activeforeground=DANGER,
                  command=self.quit).pack(side="bottom", fill="x")

        self._show("attendance")

    def _show(self, key):
        self.pages[key].lift()
        for k, btn in self.nav_btns.items():
            if k == key:
                btn.config(bg=ACCENT2, fg=WHITE)
            else:
                btn.config(bg=SURFACE, fg=TEXT)


if __name__ == "__main__":
    app = App()
    app.mainloop()