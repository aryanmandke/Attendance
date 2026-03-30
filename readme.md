# AttendX — Employee Attendance System

Fully local Python desktop app. Zero external dependencies for core features.
Optional: `pip install openpyxl reportlab` for Excel/PDF export and Excel import.

## Quick Start
```bash
pip install openpyxl reportlab
python main.py
```
Default login: **admin / admin123**

---

## New in This Version

### 1. Excel Employee Import
- **Admin Panel → Employees → 📄 Download Template** — generates a pre-formatted `.xlsx` template
- **Admin Panel → Employees → 📥 Import Excel** — bulk-imports employees from the filled template
- Departments and Shifts that don't exist are auto-created on import
- Results shown in a summary popup (Added / Skipped / Errors)

**Template columns:**
`Name | Phone | DOB | Gender | Address | Joining Date | Salary | PAN | Aadhaar | Bank Details | ESIC No | Department | Shift | EmpCode (optional)`

---

### 2. Toggle-Based Attendance
Each employee row has a **3-state toggle button**:

| State | Colour | Meaning |
|---|---|---|
| **Absent** | 🔴 Red | Not present |
| **● Clocked In** | 🟡 Amber | Arrived, time_in stamped |
| **✓ Out** | 🟢 Green | Clocked out, OT/late computed |

- Clicking **Absent → Clocked In**: auto-stamps current time as Time In (when marking today)
- Clicking **Clocked In → Clocked Out**: auto-stamps current time as Time Out; duration/OT/late calculated instantly
- Clicking **Out → Absent**: marks absent
- Time In / Time Out fields remain editable for manual correction
- **Live labels** update as you type: Duration · Overtime · Late

---

### 3. Overtime Calculation Rules
Matches your Django `calculate_overtime` exactly:
- Extra time **< 60 min** → 0 (no overtime)
- Extra time ≥ 60 min, remainder **< 15 min** → round down to full hours
- Remainder **15–44 min** → full hours + 30 min
- Remainder **≥ 45 min** → round up to next full hour

### 4. Late Calculation Rules
- **Grace period: 5 minutes** — employees arriving ≤ 5 min after shift start = On Time
- Beyond 5 min → recorded as late (minutes stored for payroll deduction)

---

### 5. Overtime & Salary Report (Reports → 💰 OT / Salary)
- Select **Year + Month + Department**
- Shows per-employee: Days Present · Total OT (HH:MM) · Total Late · Base Salary · OT Hours (decimal)
- **Export Excel**: two sheets — Summary + Daily Detail (every attendance record)
- **Export PDF**: landscape A4 formatted report
- OT Hours in decimal format (e.g. 3.50 hrs) ready for salary multiplication

---

## All Export Formats

| Report | Excel | PDF |
|---|---|---|
| Daily Attendance | ✓ | ✓ |
| Employee Report | ✓ | ✓ |
| Summary Report | ✓ | ✓ |
| OT / Salary Report | ✓ (2 sheets) | ✓ |

---

## File Structure
```
attendance_app/
├── main.py            Entry point
├── database.py        SQLite schema + all helpers (clock_in, clock_out, late_min, overtime)
├── styles.py          Theme / colours
├── widgets.py         Reusable UI components
├── admin_panel.py     Employees + Excel Import, Shifts, Assignments, Departments
├── attendance_tab.py  Toggle attendance with live OT/duration/late
├── reports_tab.py     4 report types with Excel + PDF export
├── excel_import.py    Excel import logic + template generator
└── attendance.db      Auto-created on first run
```