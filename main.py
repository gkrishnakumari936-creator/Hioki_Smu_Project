import math
import tkinter as tk
from window_layout import fit_window, scrollable_content
from pathlib import Path
from tkinter import messagebox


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

FONT = "Segoe UI"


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
            # Trim empty/white image margins so the visible logo, rather than
            # the source canvas, is what gets fitted into the header badge.
            from PIL import ImageChops
            background = Image.new("RGBA", image.size, "white")
            diff = ImageChops.difference(image, background).convert("RGB")
            # JPEG logos can have compression noise in their white margins;
            # ignore those near-white pixels when finding the artwork bounds.
            bbox = diff.point(lambda value: 0 if value < 42 else 255).getbbox()
            if bbox:
                image = image.crop(bbox)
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

        description_label = tk.Label(
            self, text=description, bg=CARD_BG, fg=TEXT_MUTED,
            font=(FONT, 10), justify="left", anchor="nw", wraplength=230,
        )
        description_label.pack(fill="x", padx=24)
        self.bind("<Configure>", lambda event: description_label.configure(
            wraplength=max(80, event.width - 48)), add="+")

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
# OPEN THE SHEETS
# ------------------------------------------------------------
# Each instrument page provides its own Connect and Disconnect controls.
# ============================================================

PAGES = {}      # page key -> {"window": Toplevel, "cleanup": function}


def _close_page(key):
    """Stop the page's workers and connections, then close its window."""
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

    try:
        root.deiconify()
        root.lift()
        root.focus_force()
    except Exception:
        pass


def _back_to_main(key):
    """Hide an instrument page while keeping its workers and connection alive."""
    page = PAGES.get(key)
    if page is None:
        return

    try:
        page["window"].withdraw()
        root.deiconify()
        root.lift()
        root.focus_force()
    except Exception:
        pass


def _open_page(key, title, geometry, build, cleanup, error_title):
    page = PAGES.get(key)

    # This page is already open -> just bring it to the front
    if page is not None:
        try:
            if page["window"].winfo_exists():
                root.withdraw()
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
        if key in ("smu", "smu_hioki"):
            parent = scrollable_content(window, minimum_width=1000)
        else:
            parent = window
        app = build(parent)
        fit_window(window)
        page_header = getattr(app, "header", None)
        if page_header is not None:
            children = page_header.winfo_children()
            back_button = tk.Button(
                page_header,
                text="← Back",
                command=lambda: _back_to_main(key),
                bg=SIDEBAR_BG,
                fg=SIDEBAR_TEXT,
                activebackground=SIDEBAR_BG,
                activeforeground=SIDEBAR_TEXT,
                relief="flat",
                borderwidth=0,
                cursor="hand2",
                font=(FONT, 10, "bold"),
                padx=12,
                pady=8,
            )
            if children:
                back_button.pack(side="left", before=children[0], padx=(8, 0))
            else:
                back_button.pack(side="left", padx=(8, 0))
    except Exception as exc:
        try:
            window.destroy()
        except Exception:
            pass
        messagebox.showerror(error_title, str(exc), parent=root)
        return

    PAGES[key] = {"window": window, "cleanup": lambda: cleanup(app)}
    window.protocol("WM_DELETE_WINDOW", lambda: _close_page(key))
    root.withdraw()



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
root.minsize(640, 400)
root.configure(bg=CONTENT_BG)

# ---------------- top header: logo + application name (right side kept empty) ----------------
header = tk.Frame(root, bg=SIDEBAR_BG, height=96)
header.pack(side="top", fill="x")
header.pack_propagate(False)

# left: logo + application name
header_left = tk.Frame(header, bg=SIDEBAR_BG)
header_left.pack(side="left", fill="y", padx=(28, 0))

logo_panel = tk.Frame(header_left, bg="white")
logo_panel.pack(side="left", pady=10)

logo_image = load_logo(150, 56)

if logo_image is not None:
    root.logo_image = logo_image          # keep a reference (else it vanishes)
    tk.Label(logo_panel, image=logo_image, bg="white").pack(padx=8, pady=5)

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

card_widgets = []
for column, (badge, title, subtitle, text, color, dark, command) in enumerate(
    card_data
):
    card = SheetCard(
        cards, badge, title, subtitle, text, color, dark, command
    )
    card.grid(row=0, column=column, sticky="nsew", padx=12, pady=6)
    card_widgets.append(card)


def arrange_cards(event):
    columns = 3 if event.width >= 950 else 2 if event.width >= 620 else 1
    if getattr(cards, "columns", None) == columns:
        return
    cards.columns = columns
    for index in range(3):
        cards.columnconfigure(index, weight=1 if index < columns else 0,
                              uniform="card" if index < columns else "")
        cards.rowconfigure(index, weight=1 if index < (3 + columns - 1) // columns else 0)
    for index, card in enumerate(card_widgets):
        card.grid_configure(row=index // columns, column=index % columns)


cards.bind("<Configure>", arrange_cards)


def on_app_close():
    for key in list(PAGES):
        _close_page(key)

    root.destroy()


root.protocol("WM_DELETE_WINDOW", on_app_close)

fit_window(root)
root.mainloop()
