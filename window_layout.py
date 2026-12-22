"""Fit application windows to the available desktop."""

import tkinter as tk
from tkinter import ttk


def scrollable_content(window, minimum_width=760):
    """Provide scrolling when controls and plots exceed the available height."""
    outer = ttk.Frame(window)
    outer.pack(fill="both", expand=True)
    canvas = tk.Canvas(outer, highlightthickness=0)
    scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    horizontal = ttk.Scrollbar(outer, orient="horizontal", command=canvas.xview)
    canvas.configure(yscrollcommand=scrollbar.set, xscrollcommand=horizontal.set)
    scrollbar.pack(side="right", fill="y")
    horizontal.pack(side="bottom", fill="x")
    canvas.pack(side="left", fill="both", expand=True)
    content = ttk.Frame(canvas)
    item = canvas.create_window(0, 0, window=content, anchor="nw")
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(
        item, width=max(minimum_width, event.width)))
    content.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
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
