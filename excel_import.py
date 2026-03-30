"""
Excel Import helpers for AttendX.

Employee import sheet columns (row 1 = headers):
  Name | Phone | DOB (YYYY-MM-DD) | Gender | Address |
  Joining Date | Salary | PAN | Aadhaar | Bank Details |
  ESIC No | Department | Shift | EmpCode (optional)

If EmpCode is blank the system auto-generates one.
If Department or Shift doesn't exist it is created on the fly.
"""

import tkinter as tk
from tkinter import filedialog, ttk
import openpyxl
import database as db
from styles import *
import widgets as W

REQUIRED_COLS = {"name", "department"}

TEMPLATE_HEADERS = [
    "Name", "Phone", "DOB (YYYY-MM-DD)", "Gender", "Address",
    "Joining Date (YYYY-MM-DD)", "Salary", "PAN", "Aadhaar",
    "Bank Details", "ESIC No", "Department", "Shift", "EmpCode (optional)"
]


def download_template():
    path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel", "*.xlsx")],
        initialfile="employee_import_template.xlsx",
        title="Save Template As"
    )
    if not path:
        return
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Employees"

    # Style header row
    from openpyxl.styles import Font, PatternFill, Alignment
    hdr_font  = Font(bold=True, color="FFFFFF")
    hdr_fill  = PatternFill("solid", fgColor="2F5496")
    hdr_align = Alignment(horizontal="center")

    ws.append(TEMPLATE_HEADERS)
    for cell in ws[1]:
        cell.font  = hdr_font
        cell.fill  = hdr_fill
        cell.alignment = hdr_align
        ws.column_dimensions[cell.column_letter].width = 22

    # Example row
    ws.append([
        "Ravi Kumar", "9876543210", "1990-05-15", "Male",
        "123 MG Road, Mumbai", "2022-01-10", "35000",
        "ABCDE1234F", "1234 5678 9012", "SBI Savings 001122334455",
        "ES1234567", "Engineering", "General", ""
    ])

    wb.save(path)
    W.msg_popup("Template", f"Template saved to:\n{path}", "success")


def import_employees_from_excel(parent_widget=None):
    path = filedialog.askopenfilename(
        filetypes=[("Excel files", "*.xlsx *.xls")],
        title="Select Employee Excel File"
    )
    if not path:
        return

    try:
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
    except Exception as e:
        W.msg_popup("Error", f"Could not open file:\n{e}", "error")
        return

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        W.msg_popup("Error", "File is empty.", "error")
        return

    # Normalise headers
    raw_headers = [str(h).strip().lower() if h else "" for h in rows[0]]
    # Map header → col index
    def _find(key):
        for i, h in enumerate(raw_headers):
            if key in h:
                return i
        return None

    col = {
        "name":         _find("name"),
        "phone":        _find("phone"),
        "dob":          _find("dob"),
        "gender":       _find("gender"),
        "address":      _find("address"),
        "joining_date": _find("joining"),
        "salary":       _find("salary"),
        "pan":          _find("pan"),
        "aadhar":       _find("aadhar") or _find("aadhaar"),
        "bank_details": _find("bank"),
        "esic_no":      _find("esic"),
        "department":   _find("department"),
        "shift":        _find("shift"),
        "empcode":      _find("empcode"),
    }

    if col["name"] is None or col["department"] is None:
        W.msg_popup("Error", "Sheet must have at least 'Name' and 'Department' columns.", "error")
        return

    results = []   # (row_num, empcode_or_error, status)
    added = skipped = errors = 0

    for ri, row in enumerate(rows[1:], start=2):
        def cell(key):
            idx = col.get(key)
            if idx is None:
                return ""
            v = row[idx]
            return str(v).strip() if v is not None else ""

        name = cell("name")
        dept_name = cell("department")
        if not name or not dept_name:
            skipped += 1
            results.append((ri, "—", "Skipped (blank Name or Dept)"))
            continue

        # Auto-create department if missing
        dept_id = db._dept_id_by_name(dept_name)
        if dept_id is None:
            ok, _ = db.add_department(dept_name)
            dept_id = db._dept_id_by_name(dept_name)

        # Auto-create shift if given
        shift_name = cell("shift")
        shift_id = None
        if shift_name:
            shift_id = db._shift_id_by_name(shift_name)

        try:
            sal_raw = cell("salary")
            salary  = float(sal_raw) if sal_raw else None
        except ValueError:
            salary = None

        data = dict(
            empcode      = cell("empcode") or None,
            name         = name,
            phone        = cell("phone"),
            dob          = cell("dob"),
            gender       = cell("gender"),
            address      = cell("address"),
            joining_date = cell("joining_date"),
            salary       = salary,
            pan          = cell("pan"),
            aadhar       = cell("aadhar"),
            bank_details = cell("bank_details"),
            esic_no      = cell("esic_no"),
            department_id = dept_id,
            shift_id      = shift_id,
        )

        ok, msg = db.add_employee(data)
        if ok:
            added += 1
            results.append((ri, msg.split(": ")[-1], "Added ✓"))
        else:
            errors += 1
            results.append((ri, "—", f"Error: {msg}"))

    # Show result window
    _show_import_results(parent_widget, results, added, skipped, errors)


def _show_import_results(parent, results, added, skipped, errors):
    win = tk.Toplevel(parent)
    win.title("Import Results")
    win.configure(bg=SURFACE)
    win.grab_set()
    win.geometry("640x480")

    # Summary bar
    bar = tk.Frame(win, bg=SURFACE2, pady=10)
    bar.pack(fill="x")
    for label, val, color in [("Added", added, SUCCESS), ("Skipped", skipped, WARNING), ("Errors", errors, DANGER)]:
        f = tk.Frame(bar, bg=color, padx=16, pady=6)
        f.pack(side="left", padx=8)
        tk.Label(f, text=str(val), bg=color, fg=WHITE, font=FONTS["heading"]).pack()
        tk.Label(f, text=label,   bg=color, fg=WHITE, font=FONTS["small"]).pack()

    # Table
    tbl_f = tk.Frame(win, bg=SURFACE)
    tbl_f.pack(fill="both", expand=True, padx=8, pady=8)
    cols = ["Row", "EmpCode", "Result"]
    W.table(tbl_f, cols, results, [60, 160, 380])

    tk.Button(win, text="Close", command=win.destroy, **BTN_PRIMARY).pack(pady=10)