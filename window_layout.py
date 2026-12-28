"""Fit application windows to the available desktop."""

import sys
import tkinter as tk
from tkinter import ttk


def scrollable_content(window, minimum_width=760, minimum_height=620, always_show_vertical=False, vertical_colors=None, mousewheel=False, arrows_only=False):
    """Fit content to the viewport, with scrolling as a fallback on small screens."""
    outer = ttk.Frame(window)
    outer.pack(fill="both", expand=True)
    outer.rowconfigure(0, weight=1)
    outer.columnconfigure(0, weight=1)
    canvas = tk.Canvas(outer, highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="nsew")
    if arrows_only:
        thumb, trough = vertical_colors or ("#45627B", "#D9E3EB")
        vertical = ttk.Frame(outer)
        step = 48 if mousewheel else 1
        up = tk.Button(
            outer, text="▲", bg=thumb, fg="white", activebackground="#20384F",
            relief="flat", borderwidth=0, width=2, repeatdelay=300, repeatinterval=60,
            command=lambda: canvas.yview_scroll(-step, "units"),
        )
        down = tk.Button(
            outer, text="▼", bg=thumb, fg="white", activebackground="#20384F",
            relief="flat", borderwidth=0, width=2, repeatdelay=300, repeatinterval=60,
            command=lambda: canvas.yview_scroll(step, "units"),
        )
        scale = window.winfo_fpixels("1i") / 96.0
        arrow_width = round(16 * scale)
        arrow_height = round(20 * scale)
        gap = max(1, round(2 * scale))
        canvas.grid_configure(padx=(0, arrow_width + gap))
        up.place(relx=1, x=0, y=0, anchor="ne", width=arrow_width, height=arrow_height)
        down.place(relx=1, rely=1, x=0, y=0, anchor="se", width=arrow_width, height=arrow_height)

        def set_vertical(first, last):
            up.configure(state="disabled" if float(first) <= 0 else "normal")
            down.configure(state="disabled" if float(last) >= 1 else "normal")
    elif vertical_colors is None:
        vertical = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    else:
        thumb, trough = vertical_colors
        vertical = tk.Scrollbar(
            outer, orient="vertical", command=canvas.yview,
            width=16, bg=thumb, activebackground="#20384F",
            troughcolor=trough, relief="flat", highlightthickness=0,
        )
    horizontal = ttk.Scrollbar(outer, orient="horizontal", command=canvas.xview)
    if not arrows_only:
        set_vertical = vertical.set
    canvas.configure(yscrollcommand=set_vertical, xscrollcommand=horizontal.set)
    content = ttk.Frame(canvas)
    item = canvas.create_window(0, 0, window=content, anchor="nw")

    def fit_content(event=None):
        viewport_width = event.width if event is not None else canvas.winfo_width()
        viewport_height = event.height if event is not None else canvas.winfo_height()
        width = max(minimum_width, viewport_width)
        min_height = minimum_height() if callable(minimum_height) else minimum_height
        height = max(min_height, viewport_height)
        canvas.itemconfigure(item, width=width, height=height)
        canvas.configure(scrollregion=(0, 0, width, height))
        if viewport_width < minimum_width:
            horizontal.grid(row=1, column=0, sticky="ew")
        else:
            horizontal.grid_remove()
            canvas.xview_moveto(0)
        if arrows_only:
            pass  # The arrows overlay the edge without reserving a column.
        elif always_show_vertical or viewport_height < min_height:
            vertical.grid(row=0, column=1, sticky="ns")
        else:
            vertical.grid_remove()
            canvas.yview_moveto(0)

    canvas.bind("<Configure>", fit_content)
    if mousewheel:
        canvas.configure(yscrollincrement=1)
        top = window.winfo_toplevel()
        bindings = []

        def scroll_with_wheel(event):
            target = top.winfo_containing(event.x_root, event.y_root)
            if target is None or not (str(target) == str(outer) or str(target).startswith(str(outer) + ".")):
                return
            if event.state & 0x0001:
                return
            if getattr(event, "num", None) in (4, 5):
                amount = -48 if event.num == 4 else 48
            else:
                delta = event.delta
                amount = -round(delta * (12 if sys.platform == "darwin" else 48 / 120))
                if delta and not amount:
                    amount = -1 if delta > 0 else 1
            if amount and canvas.yview() != (0.0, 1.0):
                canvas.yview_scroll(amount, "units")
                return "break"

        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            bindings.append((sequence, top.bind(sequence, scroll_with_wheel, add="+")))

        def remove_wheel_bindings(event):
            if event.widget is outer:
                for sequence, binding in bindings:
                    top.unbind(sequence, binding)

        outer.bind("<Destroy>", remove_wheel_bindings, add="+")
    content.refresh_viewport = fit_content
    return content

def fit_window(window):
    """Maximize while retaining the title bar and normal window controls."""
    try:
        window.state("zoomed")
    except tk.TclError:
        try:
            window.attributes("-zoomed", True)
        except tk.TclError:
            width = max(1, window.winfo_screenwidth() - 40)
            height = max(1, window.winfo_screenheight() - 80)
            window.geometry(f"{width}x{height}+0+0")
