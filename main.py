import math
import tkinter as tk
from window_layout import fit_window, scrollable_content
from pathlib import Path
from tkinter import messagebox, ttk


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

# Single-window measurement views
root = tk.Tk()
root.title("Instrument Measurement Suite")
root.geometry("1200x700")
root.minsize(640, 400)
root.configure(bg=CONTENT_BG)

header = tk.Frame(root, bg=SIDEBAR_BG)
header.pack(side="top", fill="x")
logo_image = load_logo(120, 48)
if logo_image is not None:
    root.logo_image = logo_image
    tk.Label(header, image=logo_image, bg="white").pack(side="left", padx=16, pady=8)

tk.Label(header, text="Instrument Measurement Suite", bg=SIDEBAR_BG,
         fg=SIDEBAR_TEXT, font=(FONT, 16, "bold")).pack(side="left", padx=12, pady=10)
tk.Frame(root, bg=ACCENT, height=3).pack(fill="x")
host = tk.Frame(root, bg=CONTENT_BG)
host.pack(fill="both", expand=True)

selection = tk.StringVar(root, value="CV Measurement")
SELECTOR_BG = "#EAF1F5"
SELECTOR_MUTED = "#466174"
selector = tk.Frame(host, bg=SELECTOR_BG)
selector.pack(fill="both", expand=True)

# Subtle background details scale with the available window.
decoration = tk.Canvas(selector, bg=SELECTOR_BG, highlightthickness=0, bd=0)
decoration.place(x=0, y=0, relwidth=1, relheight=1)
def draw_background(event):
    decoration.delete("detail")
    w, h = event.width, event.height
    for offset in range(0, 220, 22):
        decoration.create_arc(w - 300 + offset, -260 + offset,
                              w + 220 - offset, 260 - offset,
                              start=180, extent=90, style="arc",
                              outline="#D2E1E9", width=2, tags="detail")
    decoration.create_line(0, h - 3, w, h - 3, fill="#9CBCC7", width=3, tags="detail")

decoration.bind("<Configure>", draw_background)
shell = tk.Frame(selector, bg=SELECTOR_BG)
shell.place(relx=0.5, rely=0.10, anchor="n")
workspace_heading = tk.Frame(shell, bg=SELECTOR_BG)
heading_row = tk.Frame(workspace_heading, bg=SELECTOR_BG)
heading_row.pack(fill="x")
eyebrow = tk.Label(heading_row, text="Measurement Workspace", bg=SELECTOR_BG,
                   fg="#126B68", font=(FONT, 26, "bold"))
eyebrow.pack(side="left", anchor="w")
option_row = tk.Frame(heading_row, bg=SELECTOR_BG)
option_row.pack(side="right", anchor="e")
intro = tk.Frame(shell, bg=SELECTOR_BG)
hero_title = tk.Label(intro, text="CV Measurement", bg=SELECTOR_BG, fg="#173449",
                      font=(FONT, 32, "bold"), justify="left")
hero_title.pack(anchor="w")
intro_description = tk.Label(intro, bg=SELECTOR_BG, fg=SELECTOR_MUTED,
                             font=(FONT, 13), justify="left", wraplength=600)
intro_description.pack(anchor="w", pady=(12, 28))
tk.Label(option_row, text="Measurement type", bg=SELECTOR_BG, fg="#173449",
         font=(FONT, 12, "bold")).pack(side="left", padx=(0, 12))
tk.Frame(workspace_heading, bg="#C0D2DD", height=2).pack(fill="x", pady=(12, 22))
selector_style = ttk.Style(root)
selector_style.configure("Selector.TCombobox", font=(FONT, 12), padding=9)
dropdown = ttk.Combobox(option_row, textvariable=selection, state="readonly",
                        style="Selector.TCombobox", width=25,
                        values=("CV Measurement", "IV Measurement", "RLC Measurement"))
dropdown.pack(side="left")

SELECTOR_CARD = "#F7FAFC"
SELECTOR_CARD_TEXT = "#173449"
card_details = {
    "CV Measurement": ("SMU + LCR", "SOURCE MEASURE UNIT + LCR METER",
                       "Keysight source measure unit and Hioki LCR meter used together for combined measurements.",
                       PURPLE, PURPLE_DARK),
    "IV Measurement": ("SMU", "SOURCE MEASURE UNIT",
                       "Monitor current at a fixed voltage or sweep the voltage to measure the current–voltage (I–V) curve.",
                       TEAL, TEAL_DARK),
    "RLC Measurement": ("LCR", "LCR METER",
                        "Measure inductance, capacitance and resistance using the Hioki LCR meter.",
                        BLUE, BLUE_DARK),
}
card = tk.Frame(shell, bg=SELECTOR_CARD, highlightbackground="#C3D4DF", highlightthickness=1)
stripe = tk.Frame(card, bg=PURPLE, height=7)
stripe.pack(side="top", fill="x")
card_body = tk.Frame(card, bg=SELECTOR_CARD)
card_body.pack(fill="both", expand=True, padx=28, pady=24)
card_body.columnconfigure(0, weight=1)
card_details_frame = tk.Frame(card_body, bg=SELECTOR_CARD)
card_details_frame.grid(row=0, column=0, sticky="w")
tk.Label(card_details_frame, text="SELECTED MEASUREMENT", bg=SELECTOR_CARD, fg=SELECTOR_MUTED,
         font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 14))
badge = tk.Label(card_details_frame, bg=PURPLE, fg="white", font=(FONT, 13, "bold"),
                 padx=16, pady=7)
badge.pack(anchor="w", pady=(0, 12))
card_title = tk.Label(card_details_frame, bg=SELECTOR_CARD, fg=SELECTOR_CARD_TEXT,
                      font=(FONT, 21, "bold"), justify="left")
card_title.pack(anchor="w")
card_subtitle = tk.Label(card_details_frame, bg=SELECTOR_CARD, font=(FONT, 10, "bold"),
                         justify="left", wraplength=600)
card_subtitle.pack(anchor="w", pady=(5, 10))
card_description = tk.Label(card_details_frame, bg=SELECTOR_CARD, fg=SELECTOR_MUTED,
                            font=(FONT, 12), wraplength=600, justify="left")
card_description.pack(anchor="w", pady=(0, 20))
open_button = tk.Button(card_body, text="Open measurement  →", fg="white",
                        activeforeground="white", cursor="hand2", relief="flat",
                        font=(FONT, 11, "bold"), padx=18, pady=10,
                        command=lambda: show_measurement(selection.get()))
open_button.grid(row=0, column=1, sticky="e", padx=(16, 0), pady=(24, 0))


def arrange_selector(event):
    width = min(1150, max(530, event.width - 80))
    detail_width = max(150, width - 72 - open_button.winfo_reqwidth() - 16)
    card_description.configure(wraplength=detail_width)
    card_subtitle.configure(wraplength=detail_width)
    shell.place_configure(width=width, rely=0.06 if event.height < 650 else 0.10,
                          anchor="n")
    shell.columnconfigure(0, weight=1)
    workspace_heading.grid(row=0, column=0, sticky="ew")
    intro.grid(row=1, column=0, sticky="ew", pady=(0, 22))
    card.grid(row=2, column=0, sticky="ew")


def update_card(_event=None):
    badge_text, subtitle, description, color, dark = card_details[selection.get()]
    hero_title.configure(text="Choose a measurement")
    intro_description.configure(text="Choose a measurement type to view its details and open the controls.")
    eyebrow.configure(text="Measurement Workspace", fg="#126B68")
    stripe.configure(bg=color)
    badge.configure(text=badge_text, bg=color)
    card_title.configure(text=selection.get())
    card_subtitle.configure(text=subtitle, fg=dark)
    card_description.configure(text=description)
    open_button.configure(bg=dark, activebackground=color)


selector.bind("<Configure>", arrange_selector)
back_button = tk.Button(header, text="← Back to measurements", command=lambda: show_selector(),
                        relief="flat", bg=ACCENT, fg=SIDEBAR_BG, font=(FONT, 10, "bold"),
                        padx=12, pady=6)
page_host = tk.Frame(host, bg=CONTENT_BG)
views = {}
active_view = None

def create_view(name, frame):
    if name == "CV Measurement":
        import smu_hioki_ui
        # Tk reports pixels per inch after Windows display scaling.
        scale = frame.winfo_fpixels("1i") / 96.0
        combined = {}

        def minimum_combined_height():
            app = combined.get("app")
            current_scale = frame.winfo_fpixels("1i") / 96.0
            if app is None:
                return round(680 * current_scale)
            controls_height = sum(
                child.winfo_reqheight()
                for child in app.pack_slaves() if child is not app.graph_frame
            )
            # Reserve room for the graph, its title and the surrounding padding.
            return round(controls_height + (380 + 48) * current_scale)

        parent = scrollable_content(
            frame, minimum_width=round(900 * scale),
            minimum_height=minimum_combined_height, always_show_vertical=True,
            vertical_colors=("#45627B", "#D9E3EB"), mousewheel=True, arrows_only=True
        )
        app = smu_hioki_ui.Sheet2App(parent)
        combined["app"] = app
        parent.after_idle(parent.refresh_viewport)
        for child in app.pack_slaves():
            if child is not app.graph_frame:
                child.bind("<Configure>", lambda event: parent.after_idle(parent.refresh_viewport), add="+")
        return app, app.shutdown_logic
    if name == "IV Measurement":
        import smu_ui
        parent = scrollable_content(frame, minimum_width=1000)
        app = smu_ui.LiveVIApp(parent)
        return app, app.ctrl.shutdown
    import hioki_ui
    app = hioki_ui.HiokiApp(frame, embedded=True)
    return app, lambda: app.close()


def show_selector():
    global active_view
    if active_view:
        views[active_view][0].pack_forget()
    active_view = None
    back_button.pack_forget()
    page_host.pack_forget()
    selector.pack(fill="both", expand=True)


def show_measurement(name):
    global active_view
    if name not in views:
        frame = tk.Frame(page_host, bg=CONTENT_BG)
        try:
            app, cleanup = create_view(name, frame)
        except Exception as exc:
            frame.destroy()
            messagebox.showerror("Could not open measurement", str(exc), parent=root)
            return
        views[name] = (frame, app, cleanup)
    if active_view:
        views[active_view][0].pack_forget()
    selector.pack_forget()
    back_button.pack(side="right", padx=18, pady=8)
    page_host.pack(fill="both", expand=True)
    views[name][0].pack(fill="both", expand=True)
    active_view = name

def close_application():
    for frame, app, cleanup in views.values():
        try:
            cleanup()
        except Exception as exc:
            print("Measurement cleanup warning:", exc)
    root.destroy()


dropdown.bind("<<ComboboxSelected>>", update_card)

update_card()
root.protocol("WM_DELETE_WINDOW", close_application)
fit_window(root)
root.mainloop()
