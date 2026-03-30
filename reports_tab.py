"""
Reports Tab — four report types:
  1. Daily Attendance
  2. Employee Attendance (date range)
  3. Summary (date range, dept filter)
  4. Overtime / Salary Report (monthly, for payroll)

All exportable as Excel (.xlsx) and PDF.
"""
import tkinter as tk
from tkinter import ttk, filedialog
from datetime import date, timedelta
import calendar as _cal

from styles import *
import widgets as W
import database as db


def _require_openpyxl():
    try:
        import openpyxl
        return openpyxl
    except ImportError:
        W.msg_popup("Missing Library", "openpyxl is required for Excel export.\nRun: pip install openpyxl", "error")
        return None


def _require_reportlab():
    try:
        import reportlab
        return True
    except ImportError:
        W.msg_popup("Missing Library", "reportlab is required for PDF export.\nRun: pip install reportlab", "error")
        return False


# ── Excel export helpers ───────────────────────────────────────────────────────

def _xl_header_style(ws, row=1):
    from openpyxl.styles import Font, PatternFill, Alignment
    for cell in ws[row]:
        cell.font      = Font(bold=True, color="FFFFFF")
        cell.fill      = PatternFill("solid", fgColor="2F5496")
        cell.alignment = Alignment(horizontal="center")


def _xl_autowidth(ws, min_w=10, max_w=40):
    for col in ws.columns:
        width = min_w
        for cell in col:
            if cell.value:
                width = max(width, len(str(cell.value)) + 2)
        ws.column_dimensions[col[0].column_letter].width = min(width, max_w)


# ── PDF helpers ────────────────────────────────────────────────────────────────

def _build_pdf(path, title, headers, rows, col_widths=None):
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(path, pagesize=landscape(A4),
                            rightMargin=20, leftMargin=20,
                            topMargin=20, bottomMargin=20)
    elems = []
    heading_style = ParagraphStyle("H", fontSize=14, spaceAfter=8,
                                   textColor=colors.HexColor("#2c3e50"),
                                   alignment=1)
    elems.append(Paragraph(title, heading_style))
    elems.append(Spacer(1, 8))

    data = [headers] + rows
    n    = len(headers)
    if not col_widths:
        col_widths = [780 // n] * n

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),  (-1,0),  colors.HexColor("#2F5496")),
        ("TEXTCOLOR",     (0,0),  (-1,0),  colors.white),
        ("FONTNAME",      (0,0),  (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0),  (-1,-1), 8),
        ("ALIGN",         (0,0),  (-1,-1), "CENTER"),
        ("ROWBACKGROUNDS",(0,1),  (-1,-1), [colors.white, colors.HexColor("#f4f6fb")]),
        ("GRID",          (0,0),  (-1,-1), 0.3, colors.grey),
        ("BOTTOMPADDING", (0,0),  (-1,0),  8),
        ("VALIGN",        (0,0),  (-1,-1), "MIDDLE"),
    ]))
    elems.append(tbl)
    doc.build(elems)


# ═══════════════════════════════════════════════════════════════════════════════

class ReportsTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._build()

    def _build(self):
        nb = ttk.Notebook(self)
        style = ttk.Style()
        style.configure("Rep.TNotebook", background=BG, borderwidth=0)
        style.configure("Rep.TNotebook.Tab", background=SURFACE2, foreground=TEXT_DIM,
                        font=FONTS["body_b"], padding=[12, 6])
        style.map("Rep.TNotebook.Tab",
                  background=[("selected", SUCCESS)],
                  foreground=[("selected", WHITE)])
        nb.configure(style="Rep.TNotebook")
        nb.pack(fill="both", expand=True, padx=20, pady=16)

        tabs = [
            ("  📅 Daily  ",    tk.Frame(nb, bg=BG), self._build_daily),
            ("  👤 Employee  ", tk.Frame(nb, bg=BG), self._build_employee),
            ("  📊 Summary  ",  tk.Frame(nb, bg=BG), self._build_summary),
            ("  💰 OT / Salary  ", tk.Frame(nb, bg=BG), self._build_ot_salary),
        ]
        for label, frame, builder in tabs:
            nb.add(frame, text=label)
            builder(frame)

    def _stat_card(self, parent, label, value, color):
        c = tk.Frame(parent, bg=SURFACE, padx=18, pady=10,
                     highlightthickness=1, highlightbackground=color)
        c.pack(side="left", padx=5, pady=4)
        tk.Label(c, text=str(value), bg=SURFACE, fg=color, font=FONTS["title"]).pack()
        tk.Label(c, text=label,      bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).pack()

    # ═══════════════════════════ DAILY ════════════════════════════════════════

    def _build_daily(self, parent):
        ctrl = tk.Frame(parent, bg=BG)
        ctrl.pack(fill="x", pady=(12,8))
        tk.Label(ctrl, text="Daily Attendance Report", bg=BG, fg=TEXT,
                 font=FONTS["title"]).pack(side="left")

        right = tk.Frame(ctrl, bg=BG)
        right.pack(side="right")
        tk.Label(right, text="Date:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.d_date = tk.StringVar(value=date.today().isoformat())
        tk.Entry(right, textvariable=self.d_date, width=14,
                 **ENTRY_STYLE).pack(side="left", padx=4)
        tk.Button(right, text="Generate",   command=self._gen_daily,         **BTN_PRIMARY).pack(side="left", padx=4)
        tk.Button(right, text="Export Excel", command=self._daily_excel,     **BTN_NEUTRAL).pack(side="left", padx=2)
        tk.Button(right, text="Export PDF",   command=self._daily_pdf,       **BTN_NEUTRAL).pack(side="left", padx=2)

        self.d_stats = tk.Frame(parent, bg=BG); self.d_stats.pack(fill="x", pady=4)
        self.d_tbl_f = tk.Frame(parent, bg=BG); self.d_tbl_f.pack(fill="both", expand=True)
        self.d_data  = []
        self._gen_daily()

    def _gen_daily(self):
        for w in self.d_stats.winfo_children(): w.destroy()
        for w in self.d_tbl_f.winfo_children(): w.destroy()
        records = db.get_attendance_by_date(self.d_date.get())
        present = sum(1 for r in records if r["is_present"])
        absent  = len(records) - present
        self._stat_card(self.d_stats, "Present", present, SUCCESS)
        self._stat_card(self.d_stats, "Absent",  absent,  DANGER)
        self._stat_card(self.d_stats, "Total",   len(records), TEXT_DIM)
        cols   = ["EmpCode","Name","Department","Shift","Status",
                  "Time In","Time Out","Duration","Overtime","Late","Notes"]
        widths = [85,155,120,100,70,80,80,75,75,85,150]
        self.d_data = []
        for r in records:
            ls = db.late_label(r["time_in"], r["shift_start"])
            self.d_data.append((
                r["empcode"], r["emp_name"], r["dept_name"] or "",
                r["shift_name"] or "", "✓ Present" if r["is_present"] else "✗ Absent",
                r["time_in"] or "", r["time_out"] or "",
                db.fmt_hhmm(r["duration_min"]), db.fmt_overtime(r["overtime_min"]),
                ls, r["notes"] or "",
            ))
        W.table(self.d_tbl_f, cols, self.d_data, widths)

    def _daily_excel(self):
        self._gen_daily()
        ox = _require_openpyxl()
        if not ox: return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                filetypes=[("Excel","*.xlsx")], initialfile=f"daily_{self.d_date.get()}.xlsx")
        if not path: return
        wb = ox.Workbook(); ws = wb.active; ws.title = "Daily"
        headers = ["EmpCode","Name","Department","Shift","Status",
                   "Time In","Time Out","Duration","Overtime","Late (min)","Notes"]
        ws.append(headers); _xl_header_style(ws)
        for r in self.d_data: ws.append(list(r))
        _xl_autowidth(ws); wb.save(path)
        W.msg_popup("Export", f"Saved: {path}", "success")

    def _daily_pdf(self):
        self._gen_daily()
        if not _require_reportlab(): return
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                filetypes=[("PDF","*.pdf")], initialfile=f"daily_{self.d_date.get()}.pdf")
        if not path: return
        _build_pdf(path, f"Daily Attendance — {self.d_date.get()}",
                   ["EmpCode","Name","Dept","Shift","Status","In","Out","Dur","OT","Late","Notes"],
                   [list(r) for r in self.d_data],
                   [60,110,90,80,70,60,60,55,55,70,110])
        W.msg_popup("Export", f"PDF saved: {path}", "success")

    # ═══════════════════════════ EMPLOYEE ═════════════════════════════════════

    def _build_employee(self, parent):
        ctrl = tk.Frame(parent, bg=BG)
        ctrl.pack(fill="x", pady=(12,8))
        tk.Label(ctrl, text="Employee Attendance Report", bg=BG, fg=TEXT,
                 font=FONTS["title"]).pack(side="left")

        right = tk.Frame(ctrl, bg=BG)
        right.pack(side="right")
        tk.Label(right, text="Employee:", bg=BG, fg=TEXT_DIM,
                 font=FONTS["body"]).pack(side="left")
        self.e_code = tk.StringVar()
        vals = [f"{e['empcode']} — {e['name']}" for e in db.get_employees()]
        self.e_cb = ttk.Combobox(right, values=vals, textvariable=self.e_code,
                                  width=24, font=FONTS["body"])
        self.e_cb.pack(side="left", padx=6)

        tk.Label(right, text="From:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.e_from = tk.StringVar(value=(date.today()-timedelta(days=30)).isoformat())
        tk.Entry(right, textvariable=self.e_from, width=12, **ENTRY_STYLE).pack(side="left", padx=4)
        tk.Label(right, text="To:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.e_to = tk.StringVar(value=date.today().isoformat())
        tk.Entry(right, textvariable=self.e_to, width=12, **ENTRY_STYLE).pack(side="left", padx=4)

        tk.Button(right, text="Generate",     command=self._gen_employee,    **BTN_PRIMARY).pack(side="left", padx=4)
        tk.Button(right, text="Export Excel", command=self._emp_excel,       **BTN_NEUTRAL).pack(side="left", padx=2)
        tk.Button(right, text="Export PDF",   command=self._emp_pdf,         **BTN_NEUTRAL).pack(side="left", padx=2)

        self.e_info  = tk.Frame(parent, bg=BG); self.e_info.pack(fill="x", pady=4)
        self.e_stats = tk.Frame(parent, bg=BG); self.e_stats.pack(fill="x")
        self.e_tbl_f = tk.Frame(parent, bg=BG); self.e_tbl_f.pack(fill="both", expand=True)
        self.e_data  = []

    def _gen_employee(self):
        raw = self.e_code.get().split(" — ")[0].strip()
        if not raw:
            W.msg_popup("Error", "Select an employee.", "error"); return
        emp = db.get_employee(raw)
        if not emp:
            W.msg_popup("Error", "Not found.", "error"); return
        for w in self.e_info.winfo_children():  w.destroy()
        for w in self.e_stats.winfo_children(): w.destroy()
        for w in self.e_tbl_f.winfo_children(): w.destroy()

        c = W.card(self.e_info); c.pack(fill="x", padx=4, pady=4)
        tk.Label(c, bg=SURFACE, fg=TEXT, font=FONTS["body_b"], pady=10,
                 text=f"  {emp['empcode']}  |  {emp['name']}  |  {emp['dept_name'] or '—'}  "
                      f"|  Shift: {emp['shift_name'] or '—'}  |  Joined: {emp['joining_date']}  "
                      f"|  Salary: ₹{emp['salary']:,.0f}" if emp["salary"] else
                      f"  {emp['empcode']}  |  {emp['name']}  |  {emp['dept_name'] or '—'}  "
                      f"|  Shift: {emp['shift_name'] or '—'}  |  Joined: {emp['joining_date']}"
                 ).pack(anchor="w")

        records = db.get_attendance_by_employee(raw, self.e_from.get(), self.e_to.get())
        present   = sum(1 for r in records if r["is_present"])
        absent    = len(records) - present
        total_dur = sum(r["duration_min"] or 0 for r in records)
        total_ot  = sum(r["overtime_min"] or 0 for r in records)
        total_late= sum(r["late_min"]     or 0 for r in records)

        self._stat_card(self.e_stats, "Present",      present,                SUCCESS)
        self._stat_card(self.e_stats, "Absent",       absent,                 DANGER)
        self._stat_card(self.e_stats, "Total Hours",  db.fmt_hhmm(total_dur), ACCENT)
        self._stat_card(self.e_stats, "Total OT",     db.fmt_overtime(total_ot), WARNING)
        self._stat_card(self.e_stats, "Total Late",   db.fmt_hhmm(total_late), DANGER)

        cols   = ["Date","Shift","Status","Time In","Time Out",
                  "Duration","Overtime","Late","Notes"]
        widths = [100,110,80,80,80,80,80,80,180]
        self.e_data = []
        for r in records:
            ls = db.late_label(r["time_in"], r["shift_start"])
            self.e_data.append((
                r["date"], r["shift_name"] or "",
                "✓" if r["is_present"] else "✗",
                r["time_in"] or "", r["time_out"] or "",
                db.fmt_hhmm(r["duration_min"]),
                db.fmt_overtime(r["overtime_min"]),
                ls, r["notes"] or "",
            ))
        W.table(self.e_tbl_f, cols, self.e_data, widths)

    def _emp_excel(self):
        if not self.e_data: self._gen_employee()
        ox = _require_openpyxl()
        if not ox: return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                filetypes=[("Excel","*.xlsx")],
                initialfile=f"emp_{self.e_code.get().split(' — ')[0]}.xlsx")
        if not path: return
        wb = ox.Workbook(); ws = wb.active; ws.title = "Attendance"
        ws.append(["Date","Shift","Status","Time In","Time Out",
                   "Duration","Overtime","Late","Notes"])
        _xl_header_style(ws)
        for r in self.e_data: ws.append(list(r))
        _xl_autowidth(ws); wb.save(path)
        W.msg_popup("Export", f"Saved: {path}", "success")

    def _emp_pdf(self):
        if not self.e_data: self._gen_employee()
        if not _require_reportlab(): return
        code = self.e_code.get().split(" — ")[0]
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                filetypes=[("PDF","*.pdf")], initialfile=f"emp_{code}.pdf")
        if not path: return
        _build_pdf(path, f"Employee Report — {code}  ({self.e_from.get()} to {self.e_to.get()})",
                   ["Date","Shift","Status","In","Out","Duration","Overtime","Late","Notes"],
                   [list(r) for r in self.e_data],
                   [80,80,55,60,60,60,60,75,150])
        W.msg_popup("Export", f"PDF saved: {path}", "success")

    # ═══════════════════════════ SUMMARY ══════════════════════════════════════

    def _build_summary(self, parent):
        ctrl = tk.Frame(parent, bg=BG)
        ctrl.pack(fill="x", pady=(12,8))
        tk.Label(ctrl, text="Attendance Summary", bg=BG, fg=TEXT,
                 font=FONTS["title"]).pack(side="left")

        right = tk.Frame(ctrl, bg=BG)
        right.pack(side="right")
        tk.Label(right, text="From:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.s_from = tk.StringVar(value=(date.today()-timedelta(days=30)).isoformat())
        tk.Entry(right, textvariable=self.s_from, width=12, **ENTRY_STYLE).pack(side="left", padx=4)
        tk.Label(right, text="To:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.s_to = tk.StringVar(value=date.today().isoformat())
        tk.Entry(right, textvariable=self.s_to, width=12, **ENTRY_STYLE).pack(side="left", padx=4)
        tk.Label(right, text="Dept:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left", padx=(8,4))
        self.s_dept = tk.StringVar(value="All")
        self.s_dept_cb = ttk.Combobox(right, values=["All"]+[d["name"] for d in db.get_departments()],
                                       textvariable=self.s_dept, width=16, state="readonly",
                                       font=FONTS["body"])
        self.s_dept_cb.pack(side="left", padx=4)
        tk.Button(right, text="Generate",     command=self._gen_summary,     **BTN_PRIMARY).pack(side="left", padx=4)
        tk.Button(right, text="Export Excel", command=self._sum_excel,       **BTN_NEUTRAL).pack(side="left", padx=2)
        tk.Button(right, text="Export PDF",   command=self._sum_pdf,         **BTN_NEUTRAL).pack(side="left", padx=2)

        self.s_tbl_f = tk.Frame(parent, bg=BG); self.s_tbl_f.pack(fill="both", expand=True)
        self.s_data  = []

    def _gen_summary(self):
        for w in self.s_tbl_f.winfo_children(): w.destroy()
        sel = self.s_dept.get()
        dept_id = next((d["id"] for d in db.get_departments() if d["name"] == sel), None)
        rows = db.get_attendance_summary(self.s_from.get(), self.s_to.get(), dept_id)
        cols   = ["EmpCode","Name","Department","Present","Absent",
                  "Total Hours","Total OT","Total Late","Days Marked"]
        widths = [90,155,130,75,75,95,95,95,95]
        self.s_data = []
        for r in rows:
            self.s_data.append((
                r["empcode"], r["name"], r["dept_name"] or "",
                r["present"], r["absent"],
                db.fmt_hhmm(r["total_dur_min"]),
                db.fmt_overtime(r["total_ot_min"]),
                db.fmt_hhmm(r["total_late_min"]),
                r["total_marked"],
            ))
        W.table(self.s_tbl_f, cols, self.s_data, widths)

    def _sum_excel(self):
        self._gen_summary()
        ox = _require_openpyxl()
        if not ox: return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                filetypes=[("Excel","*.xlsx")],
                initialfile=f"summary_{self.s_from.get()}_to_{self.s_to.get()}.xlsx")
        if not path: return
        wb = ox.Workbook(); ws = wb.active; ws.title = "Summary"
        ws.append(["EmpCode","Name","Department","Present","Absent",
                   "Total Hours","Total OT","Total Late (HH:MM)","Days Marked"])
        _xl_header_style(ws)
        for r in self.s_data: ws.append(list(r))
        _xl_autowidth(ws); wb.save(path)
        W.msg_popup("Export", f"Saved: {path}", "success")

    def _sum_pdf(self):
        self._gen_summary()
        if not _require_reportlab(): return
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                filetypes=[("PDF","*.pdf")],
                initialfile=f"summary_{self.s_from.get()}.pdf")
        if not path: return
        _build_pdf(path, f"Attendance Summary  {self.s_from.get()} → {self.s_to.get()}",
                   ["EmpCode","Name","Dept","Present","Absent","Hrs","OT","Late","Marked"],
                   [list(r) for r in self.s_data],
                   [65,120,105,55,55,70,70,70,60])
        W.msg_popup("Export", f"PDF saved: {path}", "success")

    # ═══════════════════════════ OT / SALARY ══════════════════════════════════

    def _build_ot_salary(self, parent):
        tk.Label(parent, text="Overtime & Salary Report", bg=BG, fg=TEXT,
                 font=FONTS["title"]).pack(anchor="w", padx=4, pady=(12,6))

        # Description card
        desc = W.card(parent)
        desc.pack(fill="x", padx=4, pady=4)
        tk.Label(desc, bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"], justify="left", padx=14, pady=10,
                 text=(
                     "This report shows per-employee overtime for a selected month.\n"
                     "Overtime rules: <60 min extra = 0  |  rem<15 → floor  |  15≤rem≤44 → +30 min  |  rem≥45 → ceil\n"
                     "Late rules: grace period = 5 min. Late minutes shown for deduction reference.\n"
                     "Salary column shows base salary; OT column shows total overtime hours for the month."
                 )).pack(anchor="w")

        ctrl = tk.Frame(parent, bg=BG)
        ctrl.pack(fill="x", padx=4, pady=6)

        tk.Label(ctrl, text="Year:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left")
        self.ot_year = tk.StringVar(value=str(date.today().year))
        tk.Entry(ctrl, textvariable=self.ot_year, width=6, **ENTRY_STYLE).pack(side="left", padx=4)

        tk.Label(ctrl, text="Month:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left", padx=(8,4))
        self.ot_month = tk.StringVar(value=str(date.today().month))
        month_names = [f"{i} — {_cal.month_name[i]}" for i in range(1, 13)]
        ttk.Combobox(ctrl, values=month_names, textvariable=self.ot_month,
                     width=16, state="readonly", font=FONTS["body"]).pack(side="left", padx=4)

        tk.Label(ctrl, text="Dept:", bg=BG, fg=TEXT_DIM, font=FONTS["body"]).pack(side="left", padx=(8,4))
        self.ot_dept = tk.StringVar(value="All")
        self.ot_dept_cb = ttk.Combobox(ctrl,
                                        values=["All"]+[d["name"] for d in db.get_departments()],
                                        textvariable=self.ot_dept, width=16,
                                        state="readonly", font=FONTS["body"])
        self.ot_dept_cb.pack(side="left", padx=4)

        tk.Button(ctrl, text="Generate",     command=self._gen_ot,     **BTN_PRIMARY).pack(side="left", padx=8)
        tk.Button(ctrl, text="Export Excel", command=self._ot_excel,   **BTN_NEUTRAL).pack(side="left", padx=2)
        tk.Button(ctrl, text="Export PDF",   command=self._ot_pdf,     **BTN_NEUTRAL).pack(side="left", padx=2)

        # Per-employee summary table
        self.ot_tbl_f = tk.Frame(parent, bg=BG)
        self.ot_tbl_f.pack(fill="both", expand=True, padx=4, pady=4)
        self.ot_data     = []
        self.ot_meta     = {}  # month/year for exports

    def _get_ot_month(self):
        raw = self.ot_month.get()
        return int(raw.split(" — ")[0])

    def _gen_ot(self):
        for w in self.ot_tbl_f.winfo_children(): w.destroy()
        try:
            year  = int(self.ot_year.get())
            month = self._get_ot_month()
        except ValueError:
            W.msg_popup("Error", "Invalid year/month.", "error"); return

        self.ot_meta = {"year": year, "month": month}
        sel_dept = self.ot_dept.get()

        rows = db.get_overtime_monthly(year, month)

        # Aggregate per employee
        from collections import defaultdict
        emp_ot   = defaultdict(int)   # empcode → total OT min
        emp_late = defaultdict(int)   # empcode → total late min
        emp_pres = defaultdict(int)
        emp_meta = {}

        for r in rows:
            ec = r["empcode"]
            if sel_dept != "All" and r["dept_name"] != sel_dept:
                continue
            emp_ot[ec]   += r["overtime_min"] or 0
            emp_late[ec] += r["late_min"]     or 0
            emp_pres[ec] += 1 if r["is_present"] else 0
            emp_meta[ec]  = {"name": r["name"], "dept": r["dept_name"] or "",
                             "salary": r["salary"]}

        _, last_day = _cal.monthrange(year, month)

        cols   = ["EmpCode","Name","Department","Days Present",
                  "Total OT (HH:MM)","Total Late (HH:MM)",
                  "Base Salary (₹)","OT Hours","OT Rate Note"]
        widths = [85,150,120,90,110,110,110,85,160]

        self.ot_data = []
        for ec, meta in sorted(emp_meta.items(), key=lambda x: x[1]["name"]):
            tot_ot   = emp_ot[ec]
            tot_late = emp_late[ec]
            salary   = meta["salary"]
            ot_h, ot_m = divmod(tot_ot, 60)
            ot_hrs_dec = round(ot_h + ot_m / 60, 2)   # decimal hours for payroll
            sal_str  = f"₹{salary:,.0f}" if salary else "—"
            note     = f"{ot_hrs_dec} hrs OT" if tot_ot else "No OT"
            self.ot_data.append((
                ec, meta["name"], meta["dept"],
                emp_pres[ec],
                db.fmt_overtime(tot_ot),
                db.fmt_hhmm(tot_late),
                sal_str,
                f"{ot_hrs_dec:.2f}",
                note,
            ))

        W.table(self.ot_tbl_f, cols, self.ot_data, widths)

    def _ot_excel(self):
        self._gen_ot()
        ox = _require_openpyxl()
        if not ox: return
        year  = self.ot_meta.get("year",  date.today().year)
        month = self.ot_meta.get("month", date.today().month)
        path  = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel","*.xlsx")],
            initialfile=f"OT_Salary_{year}_{month:02d}.xlsx")
        if not path: return

        rows_m = db.get_overtime_monthly(year, month)
        wb = ox.Workbook()

        # ── Sheet 1: Per-employee summary ──
        ws1 = wb.active; ws1.title = "OT Summary"
        ws1.append(["EmpCode","Name","Department","Days Present",
                    "Total OT (HH:MM)","Total Late (HH:MM)",
                    "Base Salary","OT Hours (decimal)","OT Note"])
        _xl_header_style(ws1)
        for r in self.ot_data: ws1.append(list(r))
        _xl_autowidth(ws1)

        # ── Sheet 2: Daily detail ──
        ws2 = wb.create_sheet("Daily Detail")
        ws2.append(["EmpCode","Name","Department","Date","Status",
                    "Time In","Time Out","Duration","OT","Late (min)"])
        _xl_header_style(ws2)
        sel_dept = self.ot_dept.get()
        for r in rows_m:
            if sel_dept != "All" and r["dept_name"] != sel_dept:
                continue
            ws2.append([
                r["empcode"], r["name"], r["dept_name"] or "",
                r["date"],
                "Present" if r["is_present"] else "Absent",
                r["time_in"] or "", r["time_out"] or "",
                db.fmt_hhmm(r["duration_min"]),
                db.fmt_overtime(r["overtime_min"]),
                r["late_min"] or 0,
            ])
        _xl_autowidth(ws2)

        wb.save(path)
        W.msg_popup("Export", f"Excel saved:\n{path}", "success")

    def _ot_pdf(self):
        self._gen_ot()
        if not _require_reportlab(): return
        year  = self.ot_meta.get("year",  date.today().year)
        month = self.ot_meta.get("month", date.today().month)
        path  = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF","*.pdf")],
            initialfile=f"OT_Salary_{year}_{month:02d}.pdf")
        if not path: return
        mon_name = _cal.month_name[month]
        _build_pdf(
            path,
            f"Overtime & Salary Report — {mon_name} {year}",
            ["EmpCode","Name","Dept","Days","Total OT","Total Late",
             "Base Salary","OT Hrs","Note"],
            [list(r) for r in self.ot_data],
            [60,120,100,55,80,80,90,60,130],
        )
        W.msg_popup("Export", f"PDF saved: {path}", "success")