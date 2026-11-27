import math
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

# The shared connections live in hioki_functionality.py
import hioki_functionality as shared_connections

# ------------------------------------------------------------
# Paths  (put the logo inside an "images" folder next to main.py)
# ------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "images"
IMAGE_EXTS = (".png", ".gif", ".jpg", ".jpeg", ".bmp", ".webp")

# ------------------------------------------------------------
# Colours
# ------------------------------------------------------------
SIDEBAR_BG = "#0F2A43"     # deep navy
SIDEBAR_TEXT = "#FFFFFF"
SIDEBAR_MUTED = "#9FB3C8"
ACCENT = "#14B8A6"         # teal accent line

CONTENT_BG = "#F4F7FA"     # soft grey-blue
CARD_BG = "#FFFFFF"
BORDER = "#DDE5ED"
TEXT_DARK = "#14263A"
TEXT_MUTED = "#5F7285"

BLUE, BLUE_DARK = "#2563EB", "#1D4ED8"        # Hioki
TEAL, TEAL_DARK = "#0D9488", "#0F766E"        # SMU
PURPLE, PURPLE_DARK = "#7C3AED", "#6D28D9"    # SMU + Hioki

CONNECTED_GREEN = "#1B7F3B"
DISCONNECTED_RED = "#C0392B"

FONT = "Segoe UI"

# ------------------------------------------------------------
# Connection badge shown INSIDE every page window.
# Move it by changing these numbers:
#   top-right    : relx=1.0, rely=0.0, x=-14, y=6,  anchor="ne"
#   bottom-right : relx=1.0, rely=1.0, x=-14, y=-6, anchor="se"
#   top-left     : relx=0.0, rely=0.0, x=14,  y=6,  anchor="nw"
# ------------------------------------------------------------
BADGE_PLACE = {"relx": 1.0, "rely": 0.0, "x": -14, "y": 6, "anchor": "ne"}

# Names used in the popup messages
INSTRUMENT_NAMES = {
    "Hioki": "Hioki IM3536 LCR meter",
    "SMU": "Keysight B2912B SMU",
}


# ============================================================
# LOGO LOADING
# ============================================================

def _candidate_logos():
    """Image files in the images folder, files named '*logo*' first."""
    if not IMAGE_DIR.is_dir():
        return []

    files = sorted(
        p for p in IMAGE_DIR.iterdir() if p.suffix.lower() in IMAGE_EXTS
    )
    files.sort(key=lambda p: "logo" not in p.stem.lower())
    return files


def load_logo(max_w, max_h):
    """Return a PhotoImage of the logo (fits max_w x max_h) or None."""
    for path in _candidate_logos():
        try:
            from PIL import Image, ImageTk

            image = Image.open(path).convert("RGBA")
            resample = getattr(Image, "Resampling", Image).LANCZOS
            image.thumbnail((max_w, max_h), resample)
            return ImageTk.PhotoImage(image)
        except ImportError:
            pass
        except Exception:
            continue

        # 2) Plain tkinter (png / gif only)
        try:
            photo = tk.PhotoImage(file=str(path))
            factor = max(
                1,
                math.ceil(photo.width() / max_w),
                math.ceil(photo.height() / max_h),
            )
            return photo.subsample(factor, factor) if factor > 1 else photo
        except Exception:
            continue

    return None


# ============================================================
# CARD WIDGET
# ============================================================

class SheetCard(tk.Frame):
    """A clickable card: coloured top strip, badge, text, Open button."""

    def __init__(self, parent, badge, title, subtitle, description,
                 color, color_dark, command):
        super().__init__(
            parent, bg=CARD_BG, cursor="hand2",
            highlightthickness=2, highlightbackground=BORDER,
            highlightcolor=BORDER,
        )
        self.color = color
        self.command = command

        tk.Frame(self, bg=color, height=6).pack(fill="x")

        tk.Label(
            self, text=badge, bg=color, fg="white",
            font=(FONT, 12, "bold"), padx=14, pady=6,
        ).pack(anchor="w", padx=24, pady=(26, 14))

        tk.Label(
            self, text=title, bg=CARD_BG, fg=TEXT_DARK,
            font=(FONT, 16, "bold"), anchor="w",
        ).pack(fill="x", padx=24)

        tk.Label(
            self, text=subtitle.upper(), bg=CARD_BG, fg=color,
            font=(FONT, 9, "bold"), anchor="w",
        ).pack(fill="x", padx=24, pady=(2, 10))

        tk.Label(
            self, text=description, bg=CARD_BG, fg=TEXT_MUTED,
            font=(FONT, 10), justify="left", anchor="nw", wraplength=230,
        ).pack(fill="x", padx=24)

        self.button = tk.Button(
            self, text="Open  →", command=command,
            bg=color, fg="white", activebackground=color_dark,
            activeforeground="white", relief="flat", bd=0,
            font=(FONT, 11, "bold"), cursor="hand2", padx=22, pady=9,
        )
        self.button.pack(anchor="w", padx=24, pady=(22, 26), side="bottom")

        self._bind_all(self)

    def _bind_all(self, widget):
        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Leave>", self._on_leave, add="+")

        if widget is not self.button:
            widget.bind("<Button-1>", lambda _e: self.command(), add="+")

        for child in widget.winfo_children():
            self._bind_all(child)

    def _on_enter(self, _event=None):
        self.config(highlightbackground=self.color)

    def _on_leave(self, _event=None):
        # Ignore "leave" events caused by moving onto a child widget
        x, y = self.winfo_pointerxy()
        widget = self.winfo_containing(x, y)
        if widget is not None and str(widget).startswith(str(self)):
            return
        self.config(highlightbackground=BORDER)


# ============================================================
# CONNECTION STATUS TEXT
# ============================================================

def _status_text(connected, user):
    """('● Connected', green) / ('● Disconnected', red)  (+ who uses it)."""
    if connected:
        text = "● Connected"
        if user:
            text += f"  (in use: {user})"
        return text, CONNECTED_GREEN

    return "● Disconnected", DISCONNECTED_RED


# ============================================================
# OPEN THE SHEETS
# ------------------------------------------------------------
# All three pages can be open AT THE SAME TIME. Closing one page stops
# only that page's workers; the instrument connections stay open (they
# are closed only when the main window closes).
# Every page window gets a small Connected / Disconnected badge.
# ============================================================

PAGES = {}      # page key -> {"window": Toplevel, "cleanup": function}
BADGES = []     # [(window, badge_frame, {instrument: (dot, text)})]


def _add_status_badge(window):
    """Small green / red indicator for both instruments inside a page."""
    badge = tk.Frame(
        window, bg="white", highlightthickness=1,
        highlightbackground=BORDER,
    )

    labels = {}

    for key, name in (("Hioki", "Hioki"), ("SMU", "SMU")):
        box = tk.Frame(badge, bg="white")
        box.pack(side="left", padx=(8, 4), pady=3)

        tk.Label(
            box, text=name, bg="white", fg=TEXT_DARK,
            font=(FONT, 9, "bold"),
        ).pack(side="left")

        dot = tk.Label(
            box, text="●", bg="white", fg=DISCONNECTED_RED,
            font=(FONT, 11, "bold"),
        )
        dot.pack(side="left", padx=(4, 0))

        labels[key] = dot

    badge.place(**BADGE_PLACE)
    BADGES.append((window, badge, labels))


def _popup_parent():
    """The window the popup should appear on (the one in use)."""
    try:
        focused = root.focus_get()
        if focused is not None:
            return focused.winfo_toplevel()
    except Exception:
        pass

    return root


def _close_page(key):
    """Stop the page's workers, then close its window."""
    page = PAGES.pop(key, None)

    if page is None:
        return

    try:
        page["cleanup"]()
    except Exception as exc:
        print("Page cleanup warning:", exc)

    try:
        page["window"].destroy()
    except Exception:
        pass


def _open_page(key, title, geometry, build, cleanup, error_title):
    page = PAGES.get(key)

    # This page is already open -> just bring it to the front
    if page is not None:
        try:
            if page["window"].winfo_exists():
                page["window"].deiconify()
                page["window"].lift()
                page["window"].focus_force()
                return
        except Exception:
            pass

        PAGES.pop(key, None)

    window = tk.Toplevel(root)

    try:
        window.title(title)
        window.geometry(geometry)
        app = build(window)
    except Exception as exc:
        try:
            window.destroy()
        except Exception:
            pass
        messagebox.showerror(error_title, str(exc), parent=root)
        return

    PAGES[key] = {"window": window, "cleanup": lambda: cleanup(app)}
    window.protocol("WM_DELETE_WINDOW", lambda: _close_page(key))

    _add_status_badge(window)


def _cleanup_hioki(app):
    """Stop the Hioki page's worker (without closing the connection)."""
    for name in ("close", "on_close", "shutdown"):
        method = getattr(app, name, None)
        if callable(method):
            method()
            return

    for worker_name in ("worker", "hioki_worker"):
        worker = getattr(app, worker_name, None)
        if worker is not None and hasattr(worker, "shutdown"):
            worker.shutdown()
            return


def open_sheet1():
    try:
        import hioki_ui
    except Exception as exc:
        messagebox.showerror("Could not open Hioki", str(exc), parent=root)
        return

    _open_page(
        "hioki", "Hioki IM3536 - LCR Meter", "1100x700",
        lambda w: hioki_ui.HiokiApp(w),
        _cleanup_hioki,
        "Could not open Hioki",
    )


def open_sheet2():
    try:
        import smu_ui
    except Exception as exc:
        messagebox.showerror("Could not open SMU", str(exc), parent=root)
        return

    _open_page(
        "smu", "Keysight B2912B - Source Measure Unit", "1250x800",
        lambda w: smu_ui.LiveVIApp(w),
        lambda app: app.close(),
        "Could not open SMU",
    )


def open_sheet3():
    try:
        import smu_hioki_ui
    except Exception as exc:
        messagebox.showerror("Could not open SMU + Hioki", str(exc), parent=root)
        return

    _open_page(
        "smu_hioki", "Keysight B2912B SMU + Hioki IM3536 LCR Meter", "1250x800",
        lambda w: smu_hioki_ui.Sheet2App(w),
        lambda app: app.shutdown_logic(),
        "Could not open SMU + Hioki",
    )


# ============================================================
# MAIN WINDOW
# ============================================================

root = tk.Tk()
root.title("Instrument Measurement Application")
root.geometry("1200x700")
root.minsize(980, 600)
root.configure(bg=CONTENT_BG)

# ---------------- top header: logo + application name (right side kept empty) ----------------
header = tk.Frame(root, bg=SIDEBAR_BG, height=96)
header.pack(side="top", fill="x")
header.pack_propagate(False)

# left: logo + application name
header_left = tk.Frame(header, bg=SIDEBAR_BG)
header_left.pack(side="left", fill="y", padx=(28, 0))

logo_panel = tk.Frame(header_left, bg="white")
logo_panel.pack(side="left", pady=14)

logo_image = load_logo(150, 56)

if logo_image is not None:
    root.logo_image = logo_image          # keep a reference (else it vanishes)
    tk.Label(logo_panel, image=logo_image, bg="white").pack(padx=12, pady=8)

    try:
        root.iconphoto(True, logo_image)  # same logo as the window icon
    except Exception:
        pass
else:
    # No logo found -> neat text badge instead
    tk.Label(
        logo_panel, text="IM", bg="white", fg=SIDEBAR_BG,
        font=(FONT, 22, "bold"),
    ).pack(padx=16, pady=8)

tk.Label(
    header_left, text="Instrument Measurement Suite",
    bg=SIDEBAR_BG, fg=SIDEBAR_TEXT, font=(FONT, 22, "bold"),
).pack(side="left", padx=(22, 0))

# right: EMPTY on purpose - reserved for the customer's logo
customer_logo_area = tk.Frame(header, bg=SIDEBAR_BG)
customer_logo_area.pack(side="right", fill="y", padx=28)


def set_customer_logo(file_name):
    """Future use: show the customer's logo (a file inside the images folder)
    on the right side of the header, e.g.  set_customer_logo("customer.png")"""
    path = IMAGE_DIR / file_name
    try:
        from PIL import Image, ImageTk
        image = Image.open(path).convert("RGBA")
        resample = getattr(Image, "Resampling", Image).LANCZOS
        image.thumbnail((150, 56), resample)
        photo = ImageTk.PhotoImage(image)
    except ImportError:
        photo = tk.PhotoImage(file=str(path))

    root.customer_logo_image = photo      # keep a reference
    panel = tk.Frame(customer_logo_area, bg="white")
    panel.pack(pady=14)
    tk.Label(panel, image=photo, bg="white").pack(padx=12, pady=8)


# thin accent line under the header
tk.Frame(root, bg=ACCENT, height=3).pack(side="top", fill="x")

# ---------------- main content (cards) ----------------
content = tk.Frame(root, bg=CONTENT_BG)
content.pack(side="top", fill="both", expand=True)

tk.Label(
    content, text="Select an instrument", bg=CONTENT_BG,
    fg=TEXT_DARK, font=(FONT, 24, "bold"), anchor="w",
).pack(fill="x", padx=48, pady=(40, 4))

tk.Label(
    content, text="Choose the instrument or setup you want to work with.",
    bg=CONTENT_BG, fg=TEXT_MUTED, font=(FONT, 11), anchor="w",
).pack(fill="x", padx=48)

# ---------------- connection status (front page) ----------------
status_bar = tk.Frame(content, bg=CONTENT_BG)
status_bar.pack(fill="x", padx=48, pady=(16, 0))

status_labels = {}

for key, text in (("Hioki", "Hioki IM3536"), ("SMU", "Keysight B2912B SMU")):
    box = tk.Frame(status_bar, bg=CONTENT_BG)
    box.pack(side="left", padx=(0, 36))

    tk.Label(
        box, text=text + " :", bg=CONTENT_BG, fg=TEXT_DARK,
        font=(FONT, 11),
    ).pack(side="left")

    label = tk.Label(
        box, text="● Disconnected", bg=CONTENT_BG, fg=DISCONNECTED_RED,
        font=(FONT, 11, "bold"),
    )
    label.pack(side="left", padx=(8, 0))

    status_labels[key] = label


def refresh_status():
    """Updates the front page AND the badge inside every open page."""
    status = shared_connections.get_status()
    users = shared_connections.get_users()

    # front page
    for key, label in status_labels.items():
        text, color = _status_text(status.get(key), users.get(key))
        label.config(text=text, fg=color)

    # badges inside the pages
    alive = []

    for window, badge, labels in BADGES:
        try:
            if not window.winfo_exists():
                continue
        except Exception:
            continue

        for key, dot in labels.items():
            color = CONNECTED_GREEN if status.get(key) else DISCONNECTED_RED
            dot.config(fg=color)

        try:
            badge.lift()        # keep it above the page's own widgets
        except Exception:
            pass

        alive.append((window, badge, labels))

    BADGES[:] = alive

    root.after(500, refresh_status)


def check_disconnect_events():
    """Popup when an instrument is lost during the work."""
    events = shared_connections.pop_events()

    if events:
        # one popup per instrument (not one per event)
        reasons = {}
        for name, reason in events:
            reasons.setdefault(name, reason)

        lines = []
        for name, reason in reasons.items():
            lines.append(
                f"{INSTRUMENT_NAMES.get(name, name)} is DISCONNECTED.\n"
                f"Reason: {reason}"
            )

        messagebox.showwarning(
            "Instrument disconnected",
            "\n\n".join(lines)
            + "\n\nAny measurement running on it may have stopped.\n"
              "The program keeps trying to reconnect automatically.",
            parent=_popup_parent(),
        )

    root.after(300, check_disconnect_events)


refresh_status()

cards = tk.Frame(content, bg=CONTENT_BG)
cards.pack(fill="both", expand=True, padx=36, pady=(34, 20))

for column in range(3):
    cards.columnconfigure(column, weight=1, uniform="card")
cards.rowconfigure(0, weight=1)

card_data = [
    ("LCR", "Hioki IM3536", "LCR Meter",
     "Measure inductance (L), capacitance (C) and resistance (R) "
     "with the Hioki IM3536 LCR Meter.",
     BLUE, BLUE_DARK, open_sheet1),
    ("SMU", "Keysight B2912B", "Source Measure Unit",
     "Constant-voltage live reading and voltage sweep (I–V curve) "
     "with automatic Excel saving.",
     TEAL, TEAL_DARK, open_sheet2),
    ("SMU + LCR", "SMU + Hioki", "Source Measure Unit + LCR Meter",
     "Keysight B2912B Source Measure Unit and Hioki IM3536 LCR Meter "
     "used together in one combined measurement.",
     PURPLE, PURPLE_DARK, open_sheet3),
]

for column, (badge, title, subtitle, text, color, dark, command) in enumerate(
    card_data
):
    SheetCard(
        cards, badge, title, subtitle, text, color, dark, command
    ).grid(row=0, column=column, sticky="nsew", padx=12, pady=6)


# ============================================================
# CONNECT BOTH INSTRUMENTS AT START-UP, CLOSE ONLY AT EXIT
# ============================================================

# Connects both instruments now and keeps them connected
# (it reconnects by itself if one is switched off and on again).
shared_connections.start_monitor()

root.after(300, check_disconnect_events)


def on_app_close():
    for key in list(PAGES):
        _close_page(key)

    shared_connections.close_all()   # the ONLY place connections are closed
    root.destroy()


root.protocol("WM_DELETE_WINDOW", on_app_close)

root.mainloop()
