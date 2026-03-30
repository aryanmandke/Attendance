import sqlite3
import os
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attendance.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS departments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS shifts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL UNIQUE,
            start_time TEXT    NOT NULL,
            end_time   TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS employees (
            empcode          TEXT PRIMARY KEY,
            name             TEXT NOT NULL,
            address          TEXT,
            phone            TEXT,
            dob              TEXT,
            gender           TEXT CHECK(gender IN ('Male','Female','Other')),
            joining_date     TEXT NOT NULL,
            termination_date TEXT,
            photo_path       TEXT,
            salary           REAL,
            pan              TEXT,
            aadhar           TEXT,
            bank_details     TEXT,
            esic_no          TEXT,
            department_id    INTEGER REFERENCES departments(id) ON DELETE SET NULL,
            shift_id         INTEGER REFERENCES shifts(id) ON DELETE SET NULL,
            is_shift_assigned INTEGER NOT NULL DEFAULT 0,
            is_active        INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS shift_assignments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT    NOT NULL REFERENCES employees(empcode) ON DELETE CASCADE,
            shift_id    INTEGER REFERENCES shifts(id) ON DELETE SET NULL,
            start_date  TEXT    NOT NULL,
            end_date    TEXT    NOT NULL,
            weekly_off  TEXT,
            is_staggered INTEGER NOT NULL DEFAULT 0,
            UNIQUE(employee_id, shift_id, start_date, end_date)
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            empcode       TEXT    NOT NULL REFERENCES employees(empcode) ON DELETE CASCADE,
            date          TEXT    NOT NULL,
            time_in       TEXT,
            time_out      TEXT,
            shift_id      INTEGER REFERENCES shifts(id) ON DELETE SET NULL,
            department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
            is_present    INTEGER NOT NULL DEFAULT 0,
            recorded_at   TEXT    NOT NULL DEFAULT (datetime('now')),
            duration_min  INTEGER,
            overtime_min  INTEGER,
            late_min      INTEGER,
            notes         TEXT,
            UNIQUE(empcode, date)
        );

        CREATE TABLE IF NOT EXISTS admins (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    NOT NULL UNIQUE,
            password TEXT    NOT NULL
        );
    """)

    cur.execute("INSERT OR IGNORE INTO admins (username,password) VALUES (?,?)", ("admin","admin123"))
    for d in ["Engineering","Marketing","Human Resources","Finance","Operations","Sales"]:
        cur.execute("INSERT OR IGNORE INTO departments (name) VALUES (?)", (d,))
    for s in [("Morning","08:00","16:00"),("General","09:00","18:00"),
              ("Afternoon","12:00","20:00"),("Night","20:00","04:00")]:
        cur.execute("INSERT OR IGNORE INTO shifts (name,start_time,end_time) VALUES (?,?,?)", s)
    conn.commit()
    conn.close()


# ── Utilities ──────────────────────────────────────────────────────────────────

def _min(hhmm: str) -> int:
    """Convert HH:MM to total minutes."""
    try:
        h, m = map(int, str(hhmm).strip().split(":"))
        return h * 60 + m
    except Exception:
        return 0


def calc_duration_min(time_in, time_out):
    if not time_in or not time_out:
        return None
    ti = _min(time_in)
    to = _min(time_out)
    if to < ti:
        to += 1440
    return to - ti


def calc_overtime_min(time_out, shift_end):
    """
    Overtime rules (from Django views):
      - raw < 60 min → 0
      - remainder < 15  → round down to full hours
      - 15 <= rem <= 44 → full hours + 30 min
      - rem >= 45       → round up to next full hour
    """
    if not time_out or not shift_end:
        return 0
    to = _min(time_out)
    se = _min(shift_end)
    if to <= se:
        # check overnight shift
        to_overnight = to + 1440
        if to_overnight - se < 60:
            return 0
        raw = to_overnight - se
    else:
        raw = to - se
    if raw < 60:
        return 0
    full_h = raw // 60
    rem    = raw % 60
    if rem < 15:
        return full_h * 60
    elif rem <= 44:
        return full_h * 60 + 30
    else:
        return (full_h + 1) * 60


def calc_late_min(time_in, shift_start):
    """Minutes late (grace period: 5 min). Returns 0 if on time."""
    if not time_in or not shift_start:
        return 0
    late = _min(time_in) - _min(shift_start)
    return max(0, late - 5)   # 5-minute grace


def fmt_hhmm(minutes) -> str:
    if minutes is None:
        return "-"
    h, m = divmod(int(minutes), 60)
    return f"{h:02d}:{m:02d}"


def fmt_overtime(minutes) -> str:
    if not minutes:
        return "+00:00"
    h, m = divmod(int(minutes), 60)
    return f"+{h:02d}:{m:02d}"


def late_label(time_in, shift_start) -> str:
    if not time_in or not shift_start:
        return "-"
    lm = calc_late_min(time_in, shift_start)
    return f"Late {fmt_hhmm(lm)}" if lm > 0 else "On Time"


# ── Departments ────────────────────────────────────────────────────────────────

def get_departments():
    c = get_connection()
    r = c.execute("SELECT * FROM departments ORDER BY name").fetchall()
    c.close(); return r

def add_department(name):
    c = get_connection()
    try:
        c.execute("INSERT INTO departments (name) VALUES (?)", (name.strip(),))
        c.commit(); return True, "Department added."
    except sqlite3.IntegrityError:
        return False, "Already exists."
    finally:
        c.close()

def delete_department(dept_id):
    c = get_connection()
    try:
        c.execute("DELETE FROM departments WHERE id=?", (dept_id,))
        c.commit(); return True, "Deleted."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()


# ── Shifts ─────────────────────────────────────────────────────────────────────

def get_shifts():
    c = get_connection()
    r = c.execute("SELECT * FROM shifts ORDER BY name").fetchall()
    c.close(); return r

def add_shift(name, start_time, end_time):
    c = get_connection()
    try:
        c.execute("INSERT INTO shifts (name,start_time,end_time) VALUES (?,?,?)",
                  (name.strip(), start_time, end_time))
        c.commit(); return True, "Shift added."
    except sqlite3.IntegrityError:
        return False, "Name already exists."
    finally:
        c.close()

def update_shift(shift_id, name, start_time, end_time):
    c = get_connection()
    try:
        c.execute("UPDATE shifts SET name=?,start_time=?,end_time=? WHERE id=?",
                  (name, start_time, end_time, shift_id))
        c.commit(); return True, "Shift updated."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def delete_shift(shift_id):
    c = get_connection()
    try:
        c.execute("DELETE FROM shifts WHERE id=?", (shift_id,))
        c.commit(); return True, "Shift deleted."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()


# ── Employees ──────────────────────────────────────────────────────────────────

def _gen_empcode(dept_id):
    c = get_connection()
    dept = c.execute("SELECT name FROM departments WHERE id=?", (dept_id,)).fetchone()
    prefix = dept["name"][:3].upper() if dept else "EMP"
    # find max serial for this prefix
    rows = c.execute("SELECT empcode FROM employees WHERE empcode LIKE ?",
                     (f"{prefix}-%",)).fetchall()
    c.close()
    nums = []
    for r in rows:
        try:
            nums.append(int(r["empcode"].split("-")[1]))
        except Exception:
            pass
    nxt = max(nums) + 1 if nums else 1
    return f"{prefix}-{nxt:04d}"

def _dept_id_by_name(name):
    c = get_connection()
    r = c.execute("SELECT id FROM departments WHERE name=?", (name,)).fetchone()
    c.close()
    return r["id"] if r else None

def _shift_id_by_name(name):
    c = get_connection()
    r = c.execute("SELECT id FROM shifts WHERE name=?", (name,)).fetchone()
    c.close()
    return r["id"] if r else None

def add_employee(data: dict):
    c = get_connection()
    empcode = data.get("empcode") or _gen_empcode(data["department_id"])
    # if manually provided empcode, check unique
    if c.execute("SELECT 1 FROM employees WHERE empcode=?", (empcode,)).fetchone():
        empcode = _gen_empcode(data["department_id"])
    try:
        c.execute("""
            INSERT INTO employees
              (empcode,name,address,phone,dob,gender,joining_date,termination_date,
               salary,pan,aadhar,bank_details,esic_no,department_id,shift_id,is_shift_assigned)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            empcode,
            data.get("name",""), data.get("address",""),
            data.get("phone",""), data.get("dob",""), data.get("gender",""),
            data.get("joining_date", date.today().isoformat()),
            data.get("termination_date") or None,
            data.get("salary") or None,
            data.get("pan",""), data.get("aadhar",""),
            data.get("bank_details",""), data.get("esic_no",""),
            data["department_id"],
            data.get("shift_id") or None,
            1 if data.get("shift_id") else 0,
        ))
        c.commit()
        return True, f"Added — EmpCode: {empcode}"
    except sqlite3.IntegrityError as e:
        return False, str(e)
    finally:
        c.close()

def update_employee(empcode, data: dict):
    c = get_connection()
    try:
        c.execute("""
            UPDATE employees SET
              name=?,address=?,phone=?,dob=?,gender=?,
              joining_date=?,termination_date=?,
              salary=?,pan=?,aadhar=?,bank_details=?,esic_no=?,
              department_id=?,shift_id=?,is_shift_assigned=?,is_active=?
            WHERE empcode=?
        """, (
            data.get("name",""), data.get("address",""), data.get("phone",""),
            data.get("dob",""), data.get("gender",""),
            data.get("joining_date",""),
            data.get("termination_date") or None,
            data.get("salary") or None,
            data.get("pan",""), data.get("aadhar",""),
            data.get("bank_details",""), data.get("esic_no",""),
            data["department_id"],
            data.get("shift_id") or None,
            1 if data.get("shift_id") else 0,
            data.get("is_active", 1),
            empcode,
        ))
        c.commit(); return True, "Employee updated."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def deactivate_employee(empcode):
    c = get_connection()
    c.execute("UPDATE employees SET is_active=0,termination_date=? WHERE empcode=?",
              (date.today().isoformat(), empcode))
    c.commit(); c.close()

def get_employees(dept_id=None, active_only=True):
    c = get_connection()
    q = """
        SELECT e.*, d.name AS dept_name,
               s.name AS shift_name, s.start_time AS shift_start, s.end_time AS shift_end
        FROM employees e
        LEFT JOIN departments d ON e.department_id=d.id
        LEFT JOIN shifts       s ON e.shift_id=s.id
        WHERE 1=1
    """
    p = []
    if dept_id:
        q += " AND e.department_id=?"; p.append(dept_id)
    if active_only:
        q += " AND e.is_active=1"
    q += " ORDER BY e.name"
    r = c.execute(q, p).fetchall(); c.close(); return r

def get_employee(empcode):
    c = get_connection()
    r = c.execute("""
        SELECT e.*, d.name AS dept_name,
               s.name AS shift_name, s.start_time AS shift_start, s.end_time AS shift_end
        FROM employees e
        LEFT JOIN departments d ON e.department_id=d.id
        LEFT JOIN shifts       s ON e.shift_id=s.id
        WHERE e.empcode=?
    """, (empcode,)).fetchone()
    c.close(); return r


# ── Shift Assignments ──────────────────────────────────────────────────────────

def add_shift_assignment(empcode, shift_id, start_date, end_date, weekly_off="", is_staggered=0):
    c = get_connection()
    try:
        c.execute("""
            INSERT INTO shift_assignments
              (employee_id,shift_id,start_date,end_date,weekly_off,is_staggered)
            VALUES (?,?,?,?,?,?)
        """, (empcode, shift_id or None, start_date, end_date, weekly_off, is_staggered))
        if shift_id:
            c.execute("UPDATE employees SET shift_id=?,is_shift_assigned=1 WHERE empcode=?",
                      (shift_id, empcode))
        c.commit(); return True, "Assignment saved."
    except sqlite3.IntegrityError:
        return False, "Assignment already exists."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def get_shift_assignments(empcode=None):
    c = get_connection()
    q = """
        SELECT sa.*, e.name AS emp_name, s.name AS shift_name,
               s.start_time, s.end_time
        FROM shift_assignments sa
        JOIN employees e ON sa.employee_id=e.empcode
        LEFT JOIN shifts s ON sa.shift_id=s.id
        WHERE 1=1
    """
    p = []
    if empcode:
        q += " AND sa.employee_id=?"; p.append(empcode)
    q += " ORDER BY sa.start_date DESC"
    r = c.execute(q, p).fetchall(); c.close(); return r

def delete_shift_assignment(aid):
    c = get_connection()
    try:
        c.execute("DELETE FROM shift_assignments WHERE id=?", (aid,))
        c.commit(); return True, "Removed."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def get_employee_shift_for_date(empcode, target_date):
    """Return the shift assignment active on target_date, or None."""
    c = get_connection()
    r = c.execute("""
        SELECT sa.*, s.name AS shift_name, s.start_time, s.end_time
        FROM shift_assignments sa
        JOIN shifts s ON sa.shift_id=s.id
        WHERE sa.employee_id=?
          AND sa.start_date<=? AND sa.end_date>=?
          AND sa.is_staggered=0
        ORDER BY sa.start_date DESC LIMIT 1
    """, (empcode, target_date, target_date)).fetchone()
    c.close(); return r


# ── Attendance ─────────────────────────────────────────────────────────────────

def clock_in(empcode, att_date, time_in, shift_id=None, dept_id=None):
    """Record or update time_in; mark present."""
    c = get_connection()
    try:
        c.execute("""
            INSERT INTO attendance (empcode,date,time_in,shift_id,department_id,is_present,recorded_at)
            VALUES (?,?,?,?,?,1,datetime('now'))
            ON CONFLICT(empcode,date) DO UPDATE SET
                time_in=excluded.time_in,
                is_present=1,
                recorded_at=datetime('now')
        """, (empcode, att_date, time_in, shift_id or None, dept_id or None))
        c.commit(); return True, "Clocked in."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def clock_out(empcode, att_date, time_out):
    """Record time_out and compute duration/overtime/late."""
    c = get_connection()
    rec = c.execute("""
        SELECT a.time_in, a.shift_id, s.end_time AS shift_end, s.start_time AS shift_start
        FROM attendance a
        LEFT JOIN shifts s ON a.shift_id=s.id
        WHERE a.empcode=? AND a.date=?
    """, (empcode, att_date)).fetchone()
    if not rec:
        c.close()
        return False, "No clock-in record found. Clock in first."
    time_in     = rec["time_in"]
    shift_end   = rec["shift_end"]
    shift_start = rec["shift_start"]
    dur  = calc_duration_min(time_in, time_out)
    ot   = calc_overtime_min(time_out, shift_end)
    late = calc_late_min(time_in, shift_start)
    try:
        c.execute("""
            UPDATE attendance SET
                time_out=?, duration_min=?, overtime_min=?, late_min=?,
                recorded_at=datetime('now')
            WHERE empcode=? AND date=?
        """, (time_out, dur, ot, late, empcode, att_date))
        c.commit(); return True, "Clocked out."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def mark_attendance(empcode, att_date, time_in, time_out, is_present,
                    shift_id=None, dept_id=None, notes=""):
    """Upsert full attendance record (for bulk/manual save)."""
    sh_end   = None
    sh_start = None
    if shift_id:
        c2 = get_connection()
        sh = c2.execute("SELECT start_time,end_time FROM shifts WHERE id=?",
                        (shift_id,)).fetchone()
        c2.close()
        if sh:
            sh_end   = sh["end_time"]
            sh_start = sh["start_time"]
    dur  = calc_duration_min(time_in, time_out) if is_present else None
    ot   = calc_overtime_min(time_out, sh_end)  if is_present and sh_end else 0
    late = calc_late_min(time_in, sh_start)     if is_present and sh_start else 0
    c = get_connection()
    try:
        c.execute("""
            INSERT INTO attendance
              (empcode,date,time_in,time_out,shift_id,department_id,
               is_present,recorded_at,duration_min,overtime_min,late_min,notes)
            VALUES (?,?,?,?,?,?,?,datetime('now'),?,?,?,?)
            ON CONFLICT(empcode,date) DO UPDATE SET
                time_in=excluded.time_in, time_out=excluded.time_out,
                shift_id=excluded.shift_id, department_id=excluded.department_id,
                is_present=excluded.is_present, recorded_at=excluded.recorded_at,
                duration_min=excluded.duration_min, overtime_min=excluded.overtime_min,
                late_min=excluded.late_min, notes=excluded.notes
        """, (empcode, att_date, time_in or None, time_out or None,
              shift_id or None, dept_id or None,
              1 if is_present else 0,
              dur, ot, late, notes))
        c.commit(); return True, "Saved."
    except Exception as e:
        return False, str(e)
    finally:
        c.close()

def get_attendance_record(empcode, att_date):
    c = get_connection()
    r = c.execute("""
        SELECT a.*, s.name AS shift_name, s.start_time AS shift_start, s.end_time AS shift_end
        FROM attendance a
        LEFT JOIN shifts s ON a.shift_id=s.id
        WHERE a.empcode=? AND a.date=?
    """, (empcode, att_date)).fetchone()
    c.close(); return r

def get_attendance_by_date(att_date):
    c = get_connection()
    r = c.execute("""
        SELECT a.*, e.name AS emp_name, e.salary,
               d.name AS dept_name,
               s.name AS shift_name, s.start_time AS shift_start, s.end_time AS shift_end
        FROM attendance a
        JOIN employees e ON a.empcode=e.empcode
        LEFT JOIN departments d ON a.department_id=d.id
        LEFT JOIN shifts       s ON a.shift_id=s.id
        WHERE a.date=?
        ORDER BY d.name, e.name
    """, (att_date,)).fetchall()
    c.close(); return r

def get_attendance_by_employee(empcode, from_date=None, to_date=None):
    c = get_connection()
    q = """
        SELECT a.*, s.name AS shift_name, s.start_time AS shift_start, s.end_time AS shift_end
        FROM attendance a
        LEFT JOIN shifts s ON a.shift_id=s.id
        WHERE a.empcode=?
    """
    p = [empcode]
    if from_date: q += " AND a.date>=?"; p.append(from_date)
    if to_date:   q += " AND a.date<=?"; p.append(to_date)
    q += " ORDER BY a.date DESC"
    r = c.execute(q, p).fetchall(); c.close(); return r

def get_attendance_summary(from_date, to_date, dept_id=None):
    c = get_connection()
    q = """
        SELECT e.empcode, e.name, e.salary,
               d.name AS dept_name,
               SUM(CASE WHEN a.is_present=1 THEN 1 ELSE 0 END)  AS present,
               SUM(CASE WHEN a.is_present=0 THEN 1 ELSE 0 END)  AS absent,
               SUM(COALESCE(a.duration_min,0))                   AS total_dur_min,
               SUM(COALESCE(a.overtime_min,0))                   AS total_ot_min,
               SUM(COALESCE(a.late_min,0))                       AS total_late_min,
               COUNT(a.id)                                       AS total_marked
        FROM employees e
        LEFT JOIN departments d ON e.department_id=d.id
        LEFT JOIN attendance  a ON e.empcode=a.empcode
            AND a.date BETWEEN ? AND ?
        WHERE e.is_active=1
    """
    p = [from_date, to_date]
    if dept_id: q += " AND e.department_id=?"; p.append(dept_id)
    q += " GROUP BY e.empcode ORDER BY d.name, e.name"
    r = c.execute(q, p).fetchall(); c.close(); return r

def get_overtime_monthly(year, month):
    """Per-employee per-day overtime for a month (for salary report)."""
    from_d = f"{year}-{month:02d}-01"
    import calendar as _cal
    last = _cal.monthrange(year, month)[1]
    to_d  = f"{year}-{month:02d}-{last:02d}"
    c = get_connection()
    rows = c.execute("""
        SELECT a.empcode, e.name, e.salary,
               d.name AS dept_name,
               a.date, a.overtime_min, a.late_min, a.is_present,
               a.time_in, a.time_out, a.duration_min
        FROM attendance a
        JOIN employees e ON a.empcode=e.empcode
        LEFT JOIN departments d ON e.department_id=d.id
        WHERE a.date BETWEEN ? AND ?
        ORDER BY e.name, a.date
    """, (from_d, to_d)).fetchall()
    c.close(); return rows


# ── Admin ──────────────────────────────────────────────────────────────────────

def verify_admin(u, p):
    c = get_connection()
    r = c.execute("SELECT 1 FROM admins WHERE username=? AND password=?", (u,p)).fetchone()
    c.close(); return r is not None

def change_password(u, old, new):
    if not verify_admin(u, old):
        return False, "Current password incorrect."
    c = get_connection()
    c.execute("UPDATE admins SET password=? WHERE username=?", (new, u))
    c.commit(); c.close()
    return True, "Password changed."