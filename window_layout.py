"""Fit application windows to the available desktop."""

import tkinter as tk
from tkinter import ttk


def scrollable_content(window, minimum_width=760, minimum_height=620):
    """Fit content to the viewport, with scrolling as a fallback on small screens."""
    outer = ttk.Frame(window)
    outer.pack(fill="both", expand=True)
    outer.rowconfigure(0, weight=1)
    outer.columnconfigure(0, weight=1)
    canvas = tk.Canvas(outer, highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="nsew")
    vertical = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    horizontal = ttk.Scrollbar(outer, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    content = ttk.Frame(canvas)
    item = canvas.create_window(0, 0, window=content, anchor="nw")

    def fit_content(event):
        width = max(minimum_width, event.width)
        height = max(minimum_height, event.height)
        canvas.itemconfigure(item, width=width, height=height)
        canvas.configure(scrollregion=(0, 0, width, height))
        if event.width < minimum_width:
            horizontal.grid(row=1, column=0, sticky="ew")
        else:
            horizontal.grid_remove()
            canvas.xview_moveto(0)
        if event.height < minimum_height:
            vertical.grid(row=0, column=1, sticky="ns")
        else:
            vertical.grid_remove()
            canvas.yview_moveto(0)

    canvas.bind("<Configure>", fit_content)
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
