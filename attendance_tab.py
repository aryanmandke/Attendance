"""
Attendance Tab — Toggle-based clock-in / clock-out with live OT, duration, late calculation.
Each employee row has:
  • A coloured toggle button  (Absent → Present / Clock In → Clock Out)
  • Auto-populated time fields from the active shift assignment
  • Live duration, overtime and late labels that update as times change
  • Notes field
"""
import tkinter as tk
from tkinter import ttk
from datetime import date, datetime
from styles import *
import widgets as W
import database as db


# ── Toggle button helper ───────────────────────────────────────────────────────

class ToggleButton(tk.Frame):
    """
    Three-state toggle: ABSENT → CLOCKED IN → CLOCKED OUT → (CLOCKED IN again)
    States:
        0 = Absent      (red,   "Absent")
        1 = Clocked In  (amber, "● In")
        2 = Clocked Out (green, "✓ Out")
    """
    STATES = [
        (0, "Absent",     DANGER,  "#C0392B"),
        (1, "● Clocked In", WARNING, "#D68910"),
        (2, "✓ Out",      SUCCESS, "#27AE60"),
    ]

    def __init__(self, parent, initial_state=0, on_change=None, **kwargs):
        super().__init__(parent, bg=parent["bg"])
        self._state = initial_state
        self._on_change = on_change
        self._btn = tk.Button(
            self, width=12, font=FONTS["small"], relief="flat",
            cursor="hand2", bd=0, command=self._toggle
        )
        self._btn.pack()
        self._render()

    def _render(self):
        _, lbl, bg, abg = self.STATES[self._state]
        self._btn.config(text=lbl, bg=bg, fg=WHITE, activebackground=abg, activeforeground=WHITE)

    def _toggle(self):
        self._state = (self._state + 1) % 3
        self._render()
        if self._on_change:
            self._on_change(self._state)

    def get_state(self):
        return self._state

    def set_state(self, s):
        self._state = s % 3
        self._render()


# ── Main Tab ───────────────────────────────────────────────────────────────────

class AttendanceTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._build()

    def _build(self):
        # ── Header bar ──
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=20, pady=(16, 0))
        tk.Label(hdr, text="Mark Attendance", bg=BG, fg=TEXT, font=FONTS["title"]).pack(side="left")

        self.clock_lbl = tk.Label(hdr, bg=BG, fg=ACCENT, font=FONTS["body_b"])
        self.clock_lbl.pack(side="right")
        self._tick()

        # ── Controls ──
        ctrl = tk.Frame(self, bg=BG)
        ctrl.pack(fill="x", padx=20, pady=8)

        tk.Label(ctrl, text="Date (YYYY-MM-DD):", bg=BG, fg=TEXT_DIM,
                 font=FONTS["body"]).pack(side="left")
        self.date_var = tk.StringVar(value=date.today().isoformat())
        tk.Entry(ctrl, textvariable=self.date_var, width=14,
                 **ENTRY_STYLE).pack(side="left", padx=6)

        tk.Label(ctrl, text="Dept:", bg=BG, fg=TEXT_DIM,
                 font=FONTS["body"]).pack(side="left", padx=(12, 4))
        self.dept_var = tk.StringVar(value="All")
        self._dept_cb = ttk.Combobox(ctrl, textvariable=self.dept_var,
                                     width=16, state="readonly", font=FONTS["body"])
        self._dept_cb.pack(side="left", padx=4)
        self._dept_cb.bind("<<ComboboxSelected>>", lambda e: self._load())

        tk.Button(ctrl, text="🔄 Load", command=self._load, **BTN_PRIMARY).pack(side="left", padx=8)
        tk.Button(ctrl, text="💾 Save All", command=self._save_all, **BTN_SUCCESS).pack(side="left")

        # Divider
        tk.Frame(ctrl, bg=BORDER, width=1).pack(side="left", fill="y", padx=14)

        # Bulk
        tk.Label(ctrl, text="Bulk:", bg=BG, fg=TEXT_DIM, font=FONTS["small"]).pack(side="left")
        tk.Button(ctrl, text="All Present", command=lambda: self._bulk(2),
                  bg=SUCCESS, fg=WHITE, font=FONTS["small"], relief="flat",
                  padx=8, pady=4, cursor="hand2").pack(side="left", padx=4)
        tk.Button(ctrl, text="All Absent", command=lambda: self._bulk(0),
                  bg=DANGER, fg=WHITE, font=FONTS["small"], relief="flat",
                  padx=8, pady=4, cursor="hand2").pack(side="left", padx=4)

        # Legend
        for text, color in [("Absent", DANGER), ("Clocked In", WARNING), ("Clocked Out", SUCCESS)]:
            tk.Label(ctrl, text=f"■ {text}", bg=BG, fg=color,
                     font=FONTS["small"]).pack(side="right", padx=6)

        # ── Column headers ──
        hdr2 = tk.Frame(self, bg=SURFACE2)
        hdr2.pack(fill="x", padx=20, pady=(4, 0))
        for text, w in [
            ("EmpCode", 10), ("Name", 20), ("Dept", 14), ("Shift", 11),
            ("Status", 13), ("Time In", 9), ("Time Out", 9),
            ("Duration", 9), ("OT", 9), ("Late", 10), ("Notes", 14),
        ]:
            tk.Label(hdr2, text=text, bg=SURFACE2, fg=ACCENT,
                     font=FONTS["small"], width=w, anchor="w").pack(side="left", padx=3, pady=5)

        # ── Scrollable rows ──
        _, self.rows_frame = W.scrollable_frame(self)
        self.rows_frame.configure(bg=BG)
        self.row_widgets = []
        self._refresh_depts()
        self._load()

    def _tick(self):
        self.clock_lbl.config(text=datetime.now().strftime("%H:%M:%S  %a %d %b %Y"))
        self.after(1000, self._tick)

    def _refresh_depts(self):
        depts = ["All"] + [d["name"] for d in db.get_departments()]
        self._dept_cb["values"] = depts

    def _load(self):
        for w in self.rows_frame.winfo_children():
            w.destroy()
        self.row_widgets.clear()

        sel = self.dept_var.get()
        dept_id = None
        for d in db.get_departments():
            if d["name"] == sel:
                dept_id = d["id"]

        employees = db.get_employees(dept_id=dept_id)
        today     = self.date_var.get()
        existing  = {r["empcode"]: r for r in db.get_attendance_by_date(today)}

        for i, emp in enumerate(employees):
            ec  = emp["empcode"]
            att = existing.get(ec)
            row_bg = SURFACE if i % 2 == 0 else SURFACE2
            self._build_row(emp, att, row_bg)

    def _build_row(self, emp, att, row_bg):
        ec = emp["empcode"]

        # Determine initial toggle state from saved record
        if att:
            if att["is_present"] and att["time_out"]:
                init_state = 2   # Clocked Out
            elif att["is_present"]:
                init_state = 1   # Clocked In
            else:
                init_state = 0   # Absent
        else:
            init_state = 0

        row = tk.Frame(self.rows_frame, bg=row_bg)
        row.pack(fill="x", pady=1)

        # Labels
        tk.Label(row, text=ec, bg=row_bg, fg=TEXT_DIM,
                 font=FONTS["mono"], width=11, anchor="w").pack(side="left", padx=6)
        tk.Label(row, text=emp["name"], bg=row_bg, fg=TEXT,
                 font=FONTS["body_b"], width=21, anchor="w").pack(side="left", padx=3)
        tk.Label(row, text=emp["dept_name"] or "—", bg=row_bg, fg=TEXT_DIM,
                 font=FONTS["small"], width=15, anchor="w").pack(side="left", padx=3)

        # Resolve shift for THIS date from assignments, fallback to employee's default shift
        shift_assign = db.get_employee_shift_for_date(ec, self.date_var.get())
        if shift_assign:
            shift_name  = shift_assign["shift_name"]
            shift_start = shift_assign["start_time"]
            shift_end   = shift_assign["end_time"]
            shift_id    = shift_assign["shift_id"]
        else:
            shift_name  = emp["shift_name"] or "—"
            shift_start = emp["shift_start"]
            shift_end   = emp["shift_end"]
            shift_id    = emp["shift_id"]

        sh_color = ACCENT if shift_name != "—" else TEXT_DIM
        tk.Label(row, text=shift_name, bg=row_bg, fg=sh_color,
                 font=FONTS["small"], width=12, anchor="w").pack(side="left", padx=3)

        # Time vars
        default_in  = shift_start or "09:00"
        default_out = shift_end   or "18:00"
        ci_var  = tk.StringVar(value=att["time_in"]  if att and att["time_in"]  else default_in)
        co_var  = tk.StringVar(value=att["time_out"] if att and att["time_out"] else default_out)
        note_var = tk.StringVar(value=att["notes"]   if att and att["notes"]    else "")

        # Live display vars
        dur_lbl  = tk.Label(row, text="—",      bg=row_bg, fg=TEXT_DIM, font=FONTS["small"], width=9)
        ot_lbl   = tk.Label(row, text="+00:00", bg=row_bg, fg=SUCCESS,  font=FONTS["small"], width=9)
        late_lbl = tk.Label(row, text="—",      bg=row_bg, fg=TEXT_DIM, font=FONTS["small"], width=10)

        def _update(ci_v=ci_var, co_v=co_var, dl=dur_lbl, ol=ot_lbl, ll=late_lbl,
                    se=shift_end, ss=shift_start):
            try:
                ti = ci_v.get().strip(); to = co_v.get().strip()
                dur  = db.calc_duration_min(ti, to)
                ot   = db.calc_overtime_min(to, se)   if se else 0
                late = db.calc_late_min(ti, ss)       if ss else 0
                dl.config(text=db.fmt_hhmm(dur))
                ol.config(text=db.fmt_overtime(ot),
                          fg=WARNING if ot and ot > 0 else SUCCESS)
                ll_text = db.fmt_hhmm(late) if late and late > 0 else "On Time"
                ll.config(text=ll_text, fg=WARNING if late and late > 0 else SUCCESS)
            except Exception:
                pass

        # Pre-fill from saved record
        if att:
            dur_lbl.config(text=db.fmt_hhmm(att["duration_min"]))
            ot_lbl.config(text=db.fmt_overtime(att["overtime_min"]),
                          fg=WARNING if att["overtime_min"] else SUCCESS)
            if att["late_min"] is not None and att["late_min"] > 0:
                late_lbl.config(text=db.fmt_hhmm(att["late_min"]), fg=WARNING)
            else:
                late_lbl.config(text="On Time", fg=SUCCESS)

        ci_var.trace("w", lambda *_, f=_update: f())
        co_var.trace("w", lambda *_, f=_update: f())

        # Toggle button
        def _on_toggle(state, ec_=ec, ci_v=ci_var, co_v=co_var,
                       sid=shift_id, did=emp["department_id"]):
            target_date = self.date_var.get()
            now_str = datetime.now().strftime("%H:%M")
            if state == 1:
                # Clocking IN → set time_in to now if it's today
                if target_date == date.today().isoformat():
                    ci_v.set(now_str)
                db.clock_in(ec_, target_date, ci_v.get(), shift_id=sid, dept_id=did)
            elif state == 2:
                # Clocking OUT → set time_out to now if today
                if target_date == date.today().isoformat():
                    co_v.set(now_str)
                db.clock_out(ec_, target_date, co_v.get())
                _update()
            elif state == 0:
                # Marking Absent
                db.mark_attendance(ec_, target_date, None, None, False,
                                   shift_id=sid, dept_id=did)

        toggle = ToggleButton(row, initial_state=init_state, on_change=_on_toggle)
        toggle.pack(side="left", padx=6)

        # Time entries
        ci_e = tk.Entry(row, textvariable=ci_var, width=9, **ENTRY_STYLE)
        co_e = tk.Entry(row, textvariable=co_var, width=9, **ENTRY_STYLE)
        ci_e.pack(side="left", padx=3)
        co_e.pack(side="left", padx=3)

        dur_lbl.pack(side="left", padx=3)
        ot_lbl.pack(side="left",  padx=3)
        late_lbl.pack(side="left", padx=3)

        note_e = tk.Entry(row, textvariable=note_var, width=14, **ENTRY_STYLE)
        note_e.pack(side="left", padx=3)

        self.row_widgets.append({
            "empcode":  ec,
            "toggle":   toggle,
            "time_in":  ci_var,
            "time_out": co_var,
            "notes":    note_var,
            "shift_id": shift_id,
            "dept_id":  emp["department_id"],
        })

    def _save_all(self):
        date_str = self.date_var.get().strip()
        saved = 0
        for rw in self.row_widgets:
            state = rw["toggle"].get_state()
            is_present = state in (1, 2)
            ti = rw["time_in"].get()  if is_present else None
            to = rw["time_out"].get() if state == 2  else None
            ok, _ = db.mark_attendance(
                rw["empcode"], date_str, ti, to, is_present,
                shift_id=rw["shift_id"],
                dept_id=rw["dept_id"],
                notes=rw["notes"].get(),
            )
            if ok: saved += 1
        W.msg_popup("Saved", f"Attendance saved for {saved} employee(s).", "success")
        self._load()

    def _bulk(self, state):
        for rw in self.row_widgets:
            rw["toggle"].set_state(state)