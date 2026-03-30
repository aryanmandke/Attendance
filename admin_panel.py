"""
Admin Panel — 5 tabs:
  Employees | Shifts | Shift Assignments | Departments | Password
  + Excel Import / Download Template buttons on the Employees tab
"""
import tkinter as tk
from tkinter import ttk, messagebox
from styles import *
import widgets as W
import database as db
import excel_import as xi

DAYS    = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
GENDERS = ["Male","Female","Other"]


class AdminPanel(tk.Frame):
    def __init__(self, parent, username):
        super().__init__(parent, bg=BG)
        self.username = username
        self._build()

    def _build(self):
        nb = ttk.Notebook(self)
        s  = ttk.Style()
        s.configure("Admin.TNotebook", background=BG, borderwidth=0)
        s.configure("Admin.TNotebook.Tab", background=SURFACE2, foreground=TEXT_DIM,
                    font=FONTS["body_b"], padding=[12,6])
        s.map("Admin.TNotebook.Tab",
              background=[("selected", ACCENT)],
              foreground=[("selected", WHITE)])
        nb.configure(style="Admin.TNotebook")
        nb.pack(fill="both", expand=True, padx=20, pady=16)

        self.emp_tab    = tk.Frame(nb, bg=BG)
        self.shift_tab  = tk.Frame(nb, bg=BG)
        self.assign_tab = tk.Frame(nb, bg=BG)
        self.dept_tab   = tk.Frame(nb, bg=BG)
        self.pw_tab     = tk.Frame(nb, bg=BG)

        nb.add(self.emp_tab,    text="  👤 Employees  ")
        nb.add(self.shift_tab,  text="  🕐 Shifts  ")
        nb.add(self.assign_tab, text="  📅 Shift Assignments  ")
        nb.add(self.dept_tab,   text="  🏢 Departments  ")
        nb.add(self.pw_tab,     text="  🔒 Password  ")

        self._build_employees()
        self._build_shifts()
        self._build_assignments()
        self._build_departments()
        self._build_password()

    # ═══════════════════════════ EMPLOYEES ════════════════════════════════════

    def _build_employees(self):
        top = tk.Frame(self.emp_tab, bg=BG)
        top.pack(fill="x", padx=4, pady=(12,0))
        tk.Label(top, text="Employee Directory", bg=BG, fg=TEXT,
                 font=FONTS["title"]).pack(side="left")

        # Action buttons
        btn_f = tk.Frame(top, bg=BG)
        btn_f.pack(side="right")
        tk.Button(btn_f, text="＋ Add Employee",
                  command=self._add_emp_dialog, **BTN_PRIMARY).pack(side="left", padx=4)
        tk.Button(btn_f, text="📥 Import Excel",
                  command=self._import_excel,   **BTN_NEUTRAL).pack(side="left", padx=4)
        tk.Button(btn_f, text="📄 Download Template",
                  command=xi.download_template, **BTN_NEUTRAL).pack(side="left", padx=4)
        tk.Button(btn_f, text="Show Inactive",
                  command=lambda: self._load_employees(active_only=False),
                  **BTN_NEUTRAL).pack(side="left", padx=4)

        # Filter bar
        fbar = tk.Frame(self.emp_tab, bg=BG)
        fbar.pack(fill="x", padx=4, pady=6)
        tk.Label(fbar, text="Department:", bg=BG, fg=TEXT_DIM, font=FONTS["small"]).pack(side="left")
        self.dept_filter_var = tk.StringVar(value="All")
        depts = ["All"] + [d["name"] for d in db.get_departments()]
        self.dept_filter = ttk.Combobox(fbar, values=depts,
                                         textvariable=self.dept_filter_var,
                                         width=18, state="readonly", font=FONTS["body"])
        self.dept_filter.pack(side="left", padx=6)
        self.dept_filter.bind("<<ComboboxSelected>>", lambda e: self._load_employees())
        tk.Label(fbar, text="Search:", bg=BG, fg=TEXT_DIM, font=FONTS["small"]).pack(side="left", padx=(14,4))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *_: self._filter_emp_table())
        tk.Entry(fbar, textvariable=self.search_var, width=22, **ENTRY_STYLE).pack(side="left")

        # Table
        tbl_f = tk.Frame(self.emp_tab, bg=BG)
        tbl_f.pack(fill="both", expand=True, padx=4, pady=4)
        cols   = ["EmpCode","Name","Gender","Phone","DOB","Department",
                  "Shift","Joining","Salary","PAN","ESIC","Status"]
        widths = [95,150,70,110,100,120,100,100,90,110,110,70]
        self.emp_tree = W.table(tbl_f, cols, [], widths)
        self.emp_tree.bind("<Double-1>", self._on_emp_dbl)
        self._load_employees()

    def _import_excel(self):
        xi.import_employees_from_excel(self)
        self._load_employees()

    def _load_employees(self, active_only=True):
        sel = self.dept_filter_var.get()
        dept_id = next((d["id"] for d in db.get_departments() if d["name"] == sel), None)
        self._all_emp_rows = []
        for e in db.get_employees(dept_id, active_only=active_only):
            self._all_emp_rows.append((
                e["empcode"], e["name"], e["gender"] or "",
                e["phone"] or "", e["dob"] or "",
                e["dept_name"] or "", e["shift_name"] or "—",
                e["joining_date"] or "",
                f"₹{e['salary']:,.0f}" if e["salary"] else "",
                e["pan"] or "", e["esic_no"] or "",
                "Active" if e["is_active"] else "Inactive",
            ))
        self._filter_emp_table()

    def _filter_emp_table(self):
        q = self.search_var.get().lower()
        for r in self.emp_tree.get_children(): self.emp_tree.delete(r)
        for r in self._all_emp_rows:
            if q in " ".join(str(x) for x in r).lower():
                self.emp_tree.insert("", "end", values=r)

    def _on_emp_dbl(self, _):
        sel = self.emp_tree.selection()
        if not sel: return
        ec  = self.emp_tree.item(sel[0])["values"][0]
        emp = db.get_employee(ec)
        if emp: self._emp_dialog(emp)

    def _add_emp_dialog(self): self._emp_dialog(None)

    def _emp_dialog(self, emp=None):
        win = tk.Toplevel(self)
        win.title("Edit Employee" if emp else "Add Employee")
        win.configure(bg=SURFACE)
        win.grab_set(); win.resizable(True, True)

        canvas = tk.Canvas(win, bg=SURFACE, highlightthickness=0, width=720, height=600)
        sb     = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
        body   = tk.Frame(canvas, bg=SURFACE)
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        def section(text):
            r = body.grid_size()[1]
            tk.Label(body, text=text, bg=ACCENT2, fg=WHITE, font=FONTS["subhead"],
                     padx=10, pady=4, anchor="w").grid(
                row=r, column=0, columnspan=4, sticky="ew", padx=0, pady=(12,4))

        def le(label, row, col, width=22, show=None):
            tk.Label(body, text=label, bg=SURFACE, fg=TEXT_DIM,
                     font=FONTS["small"]).grid(row=row, column=col, sticky="w",
                                               padx=(12,4), pady=(6,0))
            e = tk.Entry(body, width=width, show=show or "", **ENTRY_STYLE)
            e.grid(row=row+1, column=col, sticky="ew", padx=12, pady=(2,4))
            return e

        def lc(label, values, row, col, width=20):
            tk.Label(body, text=label, bg=SURFACE, fg=TEXT_DIM,
                     font=FONTS["small"]).grid(row=row, column=col, sticky="w",
                                               padx=(12,4), pady=(6,0))
            var = tk.StringVar()
            cb  = ttk.Combobox(body, values=values, textvariable=var,
                               width=width, state="readonly", font=FONTS["body"])
            cb.grid(row=row+1, column=col, sticky="ew", padx=12, pady=(2,4))
            return var, cb

        section("👤  Personal")
        r = body.grid_size()[1]
        f_name  = le("Full Name *",                r, 0, 30)
        f_phone = le("Phone",                      r, 1)
        r += 2
        f_dob   = le("Date of Birth (YYYY-MM-DD)", r, 0)
        gv, _   = lc("Gender", GENDERS,            r, 1)
        r += 2
        f_addr  = le("Address",                    r, 0, 60)
        r += 2

        section("💼  Employment")
        r = body.grid_size()[1]
        f_join  = le("Joining Date (YYYY-MM-DD)",  r, 0)
        f_term  = le("Termination Date",           r, 1)
        r += 2
        f_sal   = le("Salary (₹)",                 r, 0)

        depts      = db.get_departments()
        dept_names = [d["name"] for d in depts]
        dv, _      = lc("Department *", dept_names, r, 1, 22)
        r += 2

        shifts      = db.get_shifts()
        shift_names = ["— None —"] + [s["name"] for s in shifts]
        sv, _       = lc("Default Shift", shift_names, r, 0, 22)
        r += 2

        section("📋  Legal & Payroll")
        r = body.grid_size()[1]
        f_pan  = le("PAN Number",    r, 0)
        f_aadh = le("Aadhaar",       r, 1)
        r += 2
        f_esic = le("ESIC Number",   r, 0)
        f_bank = le("Bank Details",  r, 1, 30)
        r += 2

        if emp:
            f_name.insert(0, emp["name"] or "")
            f_phone.insert(0, emp["phone"] or "")
            f_dob.insert(0, emp["dob"] or "")
            gv.set(emp["gender"] or "")
            f_addr.insert(0, emp["address"] or "")
            f_join.insert(0, emp["joining_date"] or "")
            f_term.insert(0, emp["termination_date"] or "")
            f_sal.insert(0, str(emp["salary"]) if emp["salary"] else "")
            dv.set(emp["dept_name"] or "")
            sv.set(emp["shift_name"] or "— None —")
            f_pan.insert(0, emp["pan"] or "")
            f_aadh.insert(0, emp["aadhar"] or "")
            f_esic.insert(0, emp["esic_no"] or "")
            f_bank.insert(0, emp["bank_details"] or "")

        def save():
            name = f_name.get().strip()
            dept_name = dv.get()
            if not name or not dept_name:
                W.msg_popup("Validation", "Name and Department required.", "error"); return
            dept_id  = next((d["id"] for d in depts if d["name"] == dept_name), None)
            sn       = sv.get()
            shift_id = next((s["id"] for s in shifts if s["name"] == sn), None) if sn != "— None —" else None
            try:
                sal = float(f_sal.get()) if f_sal.get().strip() else None
            except ValueError:
                sal = None
            import datetime
            data = dict(
                name=name, phone=f_phone.get().strip(),
                dob=f_dob.get().strip(), gender=gv.get(),
                address=f_addr.get().strip(),
                joining_date=f_join.get().strip() or datetime.date.today().isoformat(),
                termination_date=f_term.get().strip() or None,
                salary=sal,
                department_id=dept_id, shift_id=shift_id,
                pan=f_pan.get().strip(), aadhar=f_aadh.get().strip(),
                esic_no=f_esic.get().strip(), bank_details=f_bank.get().strip(),
            )
            if emp:
                data["is_active"] = emp["is_active"]
                ok, msg = db.update_employee(emp["empcode"], data)
            else:
                ok, msg = db.add_employee(data)
            if ok:
                win.destroy(); self._load_employees()
                W.msg_popup("Success", msg, "success")
            else:
                W.msg_popup("Error", msg, "error")

        def deactivate():
            if messagebox.askyesno("Confirm", f"Deactivate {emp['name']}?"):
                db.deactivate_employee(emp["empcode"])
                win.destroy(); self._load_employees()

        btn_row = tk.Frame(body, bg=SURFACE)
        btn_row.grid(row=body.grid_size()[1], column=0, columnspan=4,
                     sticky="e", padx=12, pady=16)
        tk.Button(btn_row, text="Save",   command=save,         **BTN_PRIMARY).pack(side="right", padx=(8,0))
        if emp:
            tk.Button(btn_row, text="Deactivate", command=deactivate, **BTN_DANGER).pack(side="right")
        tk.Button(btn_row, text="Cancel", command=win.destroy,  **BTN_NEUTRAL).pack(side="right", padx=(0,8))
        for col in range(4): body.columnconfigure(col, weight=1)

    # ═══════════════════════════ SHIFTS ═══════════════════════════════════════

    def _build_shifts(self):
        tk.Label(self.shift_tab, text="Shift Management",
                 bg=BG, fg=TEXT, font=FONTS["title"]).pack(anchor="w", padx=4, pady=12)
        add_f = W.card(self.shift_tab)
        add_f.pack(fill="x", padx=4, pady=4)
        tk.Label(add_f, text="Add New Shift", bg=SURFACE, fg=TEXT,
                 font=FONTS["subhead"], padx=12, pady=8).pack(anchor="w")
        row = tk.Frame(add_f, bg=SURFACE); row.pack(fill="x", padx=12, pady=(0,12))

        tk.Label(row, text="Name",          bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=0,sticky="w")
        tk.Label(row, text="Start (HH:MM)", bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=1,sticky="w")
        tk.Label(row, text="End (HH:MM)",   bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=2,sticky="w")
        self.sh_name  = tk.Entry(row, width=18, **ENTRY_STYLE); self.sh_name.grid(row=1,column=0,padx=(0,10))
        self.sh_start = tk.Entry(row, width=10, **ENTRY_STYLE); self.sh_start.grid(row=1,column=1,padx=(0,10))
        self.sh_end   = tk.Entry(row, width=10, **ENTRY_STYLE); self.sh_end.grid(row=1,column=2,padx=(0,10))
        tk.Button(row, text="Add", command=self._add_shift, **BTN_SUCCESS).grid(row=1,column=3,padx=8)

        self.shift_list = tk.Frame(self.shift_tab, bg=BG)
        self.shift_list.pack(fill="both", expand=True, padx=4, pady=8)
        self._load_shifts()

    def _load_shifts(self):
        for w in self.shift_list.winfo_children(): w.destroy()
        for s in db.get_shifts():
            row = W.card(self.shift_list); row.pack(fill="x", pady=3)
            tk.Label(row, text=f"🕐  {s['name']}", bg=SURFACE, fg=TEXT,
                     font=FONTS["body_b"], padx=14, pady=10).pack(side="left")
            tk.Label(row, text=f"{s['start_time']}  →  {s['end_time']}",
                     bg=SURFACE, fg=ACCENT, font=FONTS["body"]).pack(side="left", padx=20)
            tk.Button(row, text="Delete",
                      command=lambda sid=s["id"]: self._del_shift(sid),
                      **BTN_DANGER).pack(side="right", padx=12, pady=6)

    def _add_shift(self):
        name = self.sh_name.get().strip()
        st   = self.sh_start.get().strip()
        en   = self.sh_end.get().strip()
        if not name or not st or not en:
            W.msg_popup("Validation", "All shift fields required.", "error"); return
        ok, msg = db.add_shift(name, st, en)
        self.sh_name.delete(0,"end"); self.sh_start.delete(0,"end"); self.sh_end.delete(0,"end")
        self._load_shifts()
        W.msg_popup("Shift", msg, "success" if ok else "error")

    def _del_shift(self, sid):
        if messagebox.askyesno("Confirm","Delete this shift?"):
            ok, msg = db.delete_shift(sid)
            self._load_shifts()
            W.msg_popup("Shift", msg, "success" if ok else "error")

    # ═══════════════════════════ SHIFT ASSIGNMENTS ════════════════════════════

    def _build_assignments(self):
        tk.Label(self.assign_tab, text="Shift Assignments",
                 bg=BG, fg=TEXT, font=FONTS["title"]).pack(anchor="w", padx=4, pady=12)
        form = W.card(self.assign_tab); form.pack(fill="x", padx=4, pady=4)
        tk.Label(form, text="Assign Shift to Employee", bg=SURFACE, fg=TEXT,
                 font=FONTS["subhead"], padx=12, pady=8).pack(anchor="w")
        inner = tk.Frame(form, bg=SURFACE); inner.pack(fill="x", padx=12, pady=(0,12))

        tk.Label(inner, text="Employee",         bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=0,sticky="w")
        tk.Label(inner, text="Shift",            bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=1,sticky="w")
        tk.Label(inner, text="From (YYYY-MM-DD)",bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=2,sticky="w")
        tk.Label(inner, text="To (YYYY-MM-DD)",  bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=3,sticky="w")
        tk.Label(inner, text="Weekly Off",       bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(row=0,column=4,sticky="w")

        self.asgn_emp_var   = tk.StringVar()
        emps = [f"{e['empcode']} — {e['name']}" for e in db.get_employees()]
        self.asgn_emp_cb = ttk.Combobox(inner, values=emps, textvariable=self.asgn_emp_var,
                                         width=26, font=FONTS["body"])
        self.asgn_emp_cb.grid(row=1,column=0,padx=(0,8))

        self.asgn_shift_var = tk.StringVar()
        shifts = [s["name"] for s in db.get_shifts()]
        ttk.Combobox(inner, values=shifts, textvariable=self.asgn_shift_var,
                     width=14, state="readonly", font=FONTS["body"]).grid(row=1,column=1,padx=(0,8))

        self.asgn_from = tk.Entry(inner, width=14, **ENTRY_STYLE); self.asgn_from.grid(row=1,column=2,padx=(0,8))
        self.asgn_to   = tk.Entry(inner, width=14, **ENTRY_STYLE); self.asgn_to.grid(row=1,column=3,padx=(0,8))

        self.asgn_off_var = tk.StringVar()
        ttk.Combobox(inner, values=[""]+DAYS, textvariable=self.asgn_off_var,
                     width=12, state="readonly", font=FONTS["body"]).grid(row=1,column=4,padx=(0,8))

        self.asgn_stag = tk.IntVar()
        tk.Checkbutton(inner, text="Staggered", variable=self.asgn_stag,
                       bg=SURFACE, fg=TEXT, selectcolor=SURFACE2,
                       activebackground=SURFACE, font=FONTS["small"]).grid(row=1,column=5,padx=6)
        tk.Button(inner, text="Assign", command=self._do_assign,
                  **BTN_PRIMARY).grid(row=1,column=6,padx=8)

        tbl = tk.Frame(self.assign_tab, bg=BG); tbl.pack(fill="both", expand=True, padx=4, pady=8)
        cols   = ["ID","EmpCode","Employee","Shift","Start","End","Weekly Off","Staggered"]
        widths = [50,100,160,110,110,110,100,90]
        self.asgn_tree = W.table(tbl, cols, [], widths)
        self.asgn_tree.bind("<Double-1>", self._del_asgn_dbl)
        self._load_assignments()

    def _load_assignments(self):
        for r in self.asgn_tree.get_children(): self.asgn_tree.delete(r)
        for a in db.get_shift_assignments():
            self.asgn_tree.insert("","end", values=(
                a["id"], a["employee_id"], a["emp_name"],
                a["shift_name"] or "—",
                a["start_date"], a["end_date"],
                a["weekly_off"] or "—",
                "Yes" if a["is_staggered"] else "No",
            ))

    def _do_assign(self):
        raw = self.asgn_emp_var.get().split(" — ")[0].strip()
        if not raw:
            W.msg_popup("Error","Select an employee.","error"); return
        shifts   = db.get_shifts()
        sn       = self.asgn_shift_var.get()
        shift_id = next((s["id"] for s in shifts if s["name"] == sn), None)
        ok, msg  = db.add_shift_assignment(
            raw, shift_id,
            self.asgn_from.get().strip(),
            self.asgn_to.get().strip(),
            self.asgn_off_var.get(),
            self.asgn_stag.get()
        )
        self._load_assignments()
        W.msg_popup("Assignment", msg, "success" if ok else "error")

    def _del_asgn_dbl(self, _):
        sel = self.asgn_tree.selection()
        if not sel: return
        aid = self.asgn_tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Delete","Remove this assignment?"):
            ok, msg = db.delete_shift_assignment(aid)
            self._load_assignments()
            W.msg_popup("Assignment", msg, "success" if ok else "error")

    # ═══════════════════════════ DEPARTMENTS ══════════════════════════════════

    def _build_departments(self):
        tk.Label(self.dept_tab, text="Department Management",
                 bg=BG, fg=TEXT, font=FONTS["title"]).pack(anchor="w", padx=4, pady=12)
        add_f = W.card(self.dept_tab); add_f.pack(fill="x", padx=4, pady=4)
        tk.Label(add_f, text="Add Department", bg=SURFACE, fg=TEXT,
                 font=FONTS["subhead"], padx=12, pady=10).pack(anchor="w")
        row = tk.Frame(add_f, bg=SURFACE); row.pack(fill="x", padx=12, pady=(0,12))
        self.dept_entry = tk.Entry(row, width=30, **ENTRY_STYLE); self.dept_entry.pack(side="left")
        tk.Button(row, text="Add", command=self._add_dept, **BTN_SUCCESS).pack(side="left", padx=8)
        self.dept_list = tk.Frame(self.dept_tab, bg=BG); self.dept_list.pack(fill="both", expand=True, padx=4, pady=8)
        self._load_departments()

    def _load_departments(self):
        for w in self.dept_list.winfo_children(): w.destroy()
        for d in db.get_departments():
            row = W.card(self.dept_list); row.pack(fill="x", pady=3)
            tk.Label(row, text=d["name"], bg=SURFACE, fg=TEXT,
                     font=FONTS["body"], padx=16, pady=10).pack(side="left")
            tk.Button(row, text="Delete",
                      command=lambda dd=d: self._del_dept(dd),
                      **BTN_DANGER).pack(side="right", padx=12, pady=6)

    def _add_dept(self):
        name = self.dept_entry.get().strip()
        if not name: return
        ok, msg = db.add_department(name)
        self.dept_entry.delete(0,"end"); self._load_departments()
        self._refresh_dept_filter()
        W.msg_popup("Department", msg, "success" if ok else "error")

    def _del_dept(self, d):
        if messagebox.askyesno("Confirm", f"Delete '{d['name']}'?"):
            ok, msg = db.delete_department(d["id"])
            self._load_departments(); self._refresh_dept_filter()
            W.msg_popup("Department", msg, "success" if ok else "error")

    def _refresh_dept_filter(self):
        depts = ["All"] + [d["name"] for d in db.get_departments()]
        self.dept_filter["values"] = depts

    # ═══════════════════════════ PASSWORD ═════════════════════════════════════

    def _build_password(self):
        tk.Label(self.pw_tab, text="Change Admin Password",
                 bg=BG, fg=TEXT, font=FONTS["title"]).pack(anchor="w", padx=4, pady=12)
        c = W.card(self.pw_tab); c.pack(padx=4, pady=4, anchor="w")
        old = W.labeled_entry(c, "Current Password", 0, show="*", width=28)
        new = W.labeled_entry(c, "New Password",     2, show="*", width=28)
        con = W.labeled_entry(c, "Confirm Password", 4, show="*", width=28)

        def save():
            if new.get() != con.get():
                W.msg_popup("Error","Passwords don't match.","error"); return
            ok, msg = db.change_password(self.username, old.get(), new.get())
            W.msg_popup("Password", msg, "success" if ok else "error")
            if ok:
                old.delete(0,"end"); new.delete(0,"end"); con.delete(0,"end")

        tk.Button(c, text="Update Password", command=save,
                  **BTN_PRIMARY).grid(row=6, column=0, padx=12, pady=16, sticky="w")
        c.columnconfigure(0, weight=1)