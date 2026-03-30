# ── Colour palette ────────────────────────────────────────────────────────────
BG          = "#0F1117"
SURFACE     = "#1A1D27"
SURFACE2    = "#232636"
ACCENT      = "#4F8EF7"
ACCENT2     = "#6C63FF"
SUCCESS     = "#2ECC71"
WARNING     = "#F39C12"
DANGER      = "#E74C3C"
TEXT        = "#E8EAF0"
TEXT_DIM    = "#8B90A0"
BORDER      = "#2E3347"
WHITE       = "#FFFFFF"

# Status colours
STATUS_COLORS = {
    "Present":  SUCCESS,
    "Absent":   DANGER,
    "Late":     WARNING,
    "Half Day": "#9B59B6",
    "On Leave": ACCENT,
}

# ── Font stack ────────────────────────────────────────────────────────────────
FONT_FAMILY = "Helvetica"

FONTS = {
    "title":     (FONT_FAMILY, 22, "bold"),
    "heading":   (FONT_FAMILY, 14, "bold"),
    "subhead":   (FONT_FAMILY, 11, "bold"),
    "body":      (FONT_FAMILY, 10),
    "body_b":    (FONT_FAMILY, 10, "bold"),
    "small":     (FONT_FAMILY, 9),
    "mono":      ("Courier", 10),
}

# ── Common widget kwargs ──────────────────────────────────────────────────────
BTN_PRIMARY = dict(
    bg=ACCENT, fg=WHITE, font=FONTS["body_b"],
    relief="flat", cursor="hand2",
    padx=14, pady=6, bd=0, activebackground="#3A75E0", activeforeground=WHITE,
)
BTN_DANGER = dict(
    bg=DANGER, fg=WHITE, font=FONTS["body_b"],
    relief="flat", cursor="hand2",
    padx=14, pady=6, bd=0, activebackground="#C0392B", activeforeground=WHITE,
)
BTN_SUCCESS = dict(
    bg=SUCCESS, fg=WHITE, font=FONTS["body_b"],
    relief="flat", cursor="hand2",
    padx=14, pady=6, bd=0, activebackground="#27AE60", activeforeground=WHITE,
)
BTN_NEUTRAL = dict(
    bg=SURFACE2, fg=TEXT, font=FONTS["body_b"],
    relief="flat", cursor="hand2",
    padx=14, pady=6, bd=0, activebackground=BORDER, activeforeground=TEXT,
)

ENTRY_STYLE = dict(
    bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
    font=FONTS["body"], relief="flat",
    highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
)