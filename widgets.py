import tkinter as tk
from tkinter import ttk
from styles import *


def scrollable_frame(parent):
    """Return (outer_frame, inner_canvas_frame) pair with auto-scroll."""
    outer = tk.Frame(parent, bg=BG)
    canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
    sb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=BG)
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    outer.pack(fill="both", expand=True)

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    canvas.bind_all("<MouseWheel>", _on_mousewheel)
    return outer, inner


def section_label(parent, text):
    tk.Label(parent, text=text, bg=BG, fg=ACCENT, font=FONTS["heading"]).pack(anchor="w", pady=(18, 4))
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=(0, 10))


def card(parent, **kwargs):
    f = tk.Frame(parent, bg=SURFACE, relief="flat", bd=0,
                 highlightthickness=1, highlightbackground=BORDER, **kwargs)
    return f


def labeled_entry(parent, label, row, col=0, width=26, show=None):
    tk.Label(parent, text=label, bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(
        row=row, column=col, sticky="w", padx=(12, 4), pady=(8, 0))
    e = tk.Entry(parent, width=width, show=show or "", **ENTRY_STYLE)
    e.grid(row=row + 1, column=col, sticky="ew", padx=12, pady=(2, 8))
    return e


def labeled_combo(parent, label, values, row, col=0, width=24):
    tk.Label(parent, text=label, bg=SURFACE, fg=TEXT_DIM, font=FONTS["small"]).grid(
        row=row, column=col, sticky="w", padx=(12, 4), pady=(8, 0))
    combo = ttk.Combobox(parent, values=values, width=width, state="readonly",
                         font=FONTS["body"])
    combo.grid(row=row + 1, column=col, sticky="ew", padx=12, pady=(2, 8))
    return combo


def status_badge(parent, status):
    color = STATUS_COLORS.get(status, TEXT_DIM)
    lbl = tk.Label(parent, text=status, bg=color, fg=WHITE,
                   font=FONTS["small"], padx=6, pady=2, relief="flat")
    return lbl


def table(parent, columns, rows, col_widths=None):
    style = ttk.Style()
    style.theme_use("default")
    style.configure("Custom.Treeview",
                    background=SURFACE, foreground=TEXT,
                    fieldbackground=SURFACE, rowheight=28,
                    borderwidth=0)
    style.configure("Custom.Treeview.Heading",
                    background=SURFACE2, foreground=ACCENT,
                    font=FONTS["body_b"], relief="flat")
    style.map("Custom.Treeview",
              background=[("selected", ACCENT2)],
              foreground=[("selected", WHITE)])

    tree = ttk.Treeview(parent, columns=columns, show="headings",
                        style="Custom.Treeview")
    for i, col in enumerate(columns):
        w = (col_widths[i] if col_widths and i < len(col_widths) else 120)
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor="center")

    for r in rows:
        tree.insert("", "end", values=r)

    sb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return tree


def msg_popup(title, message, kind="info"):
    color = SUCCESS if kind == "success" else DANGER if kind == "error" else ACCENT
    win = tk.Toplevel()
    win.title(title)
    win.configure(bg=SURFACE)
    win.resizable(False, False)
    win.grab_set()
    tk.Label(win, text=message, bg=SURFACE, fg=TEXT, font=FONTS["body"],
             wraplength=320, justify="center", padx=20, pady=20).pack()
    tk.Button(win, text="OK", command=win.destroy,
              bg=color, fg=WHITE, font=FONTS["body_b"],
              relief="flat", padx=20, pady=6, cursor="hand2").pack(pady=(0, 16))
    win.after(100, lambda: win.focus_force())