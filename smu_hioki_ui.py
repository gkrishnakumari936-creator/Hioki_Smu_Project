import math
from current_units import CurrentEntry
import queue
import time

import tkinter as tk
from window_layout import fit_window
from tkinter import ttk, messagebox
from tkinter import font as tkfont

import numpy as np
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure
from matplotlib.ticker import FormatStrFormatter, FuncFormatter, MaxNLocator
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from auto_save import show_saved_popup

from smu_hioki_functionality import (
    DEFAULT_FREQUENCY_KHZ,
    DEFAULT_START_VOLTAGE,
    DEFAULT_STOP_VOLTAGE,
    DEFAULT_POINTS,
    DEFAULT_INTERVAL_MS,
    MIN_CONSTANT_INTERVAL_MS,
    DEFAULT_COMPLIANCE_UA,
    GRAPH_REDRAW_S,
    GUI_POLL_MS,
    SWEEP_TYPES,
    RUN_COLORS,
    INVALID_TEXT,
    is_valid_pf,
    Sheet2Logic,
)


PAGE       = "#eef2f7"   # window background (soft blue-grey)
CARD       = "#ffffff"   # panels / group boxes
BORDER     = "#d5dde8"
TEXT       = "#2b3a4a"
MUTED      = "#6b7c93"
HEADER     = "#2c4a6e"   # top title bar + section titles
HEADER_TXT = "#ffffff"


BLUE,  BLUE_HV  = "#3b7dd8", "#2f68b8"
GREEN, GREEN_HV = "#3d9b6e", "#318058"
RED,   RED_HV   = "#d9534f", "#bd4440"
GREY,  GREY_HV  = "#e6ebf2", "#d8dfe9"

DISABLED_BG = "#e9edf2"
DISABLED_FG = "#a3aebb"

FONT      = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")


# ------------------------------------------------------------
# DISPLAY UNITS
# smu_hioki_functionality gives Cs / Cp in pF. Keep that unit on
# the status line, graph, hover readout, and results table.
# ------------------------------------------------------------
CAP_UNIT = "pF"
GRAPH_FADE_WINDOW_S = 5.0

_PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


def format_engineering(raw, unit="F", digits=6):
    """raw in base SI units (F). -3.56266e-07 -> '-356.266 nF'."""
    if raw != raw:
        return "--"
    if abs(raw) >= 9e37:
        return "OVER"
    if raw == 0:
        return f"{0:.{digits - 1}f} {unit}"

    exp = max(-15, min(9, int(math.floor(math.log10(abs(raw)) / 3)) * 3))

    for _ in range(2):
        scaled = raw / (10 ** exp)
        decimals = max(0, digits - len(str(int(abs(scaled)))))
        text = f"{scaled:.{decimals}f}"
        if abs(float(text)) >= 1000 and exp < 9:
            exp += 3
        else:
            break

    return f"{text} {_PREFIX[exp]}{unit}"


def cap_text(pf_value):
    """Format the instrument's capacitance reading in pF."""
    return f"{pf_value:.4f} pF"


def to_pf(values):
    """Keep pF readings unchanged for plotting."""
    return [v if is_valid_pf(v) else v for v in values]


def pf_tick(value, _pos=None):
    """Show graph ticks in pF with the instrument's four decimals."""
    return f"{value:.4f}"


def apply_theme(root):

    try:
        root.configure(bg=PAGE)
    except tk.TclError:
        pass

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", background=PAGE, foreground=TEXT, font=FONT)
    style.configure("TFrame", background=PAGE)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)

    # cards
    style.configure(
        "TLabelframe", background=CARD, bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, relief="solid", borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label", background=CARD, foreground=HEADER,
        font=FONT_BOLD,
    )

    # buttons
    def button(name, bg, hover, fg="white"):
        style.configure(
            name, background=bg, foreground=fg, font=FONT_BOLD,
            padding=(14, 6), borderwidth=0, focuscolor=bg, relief="flat",
        )
        style.map(
            name,
            background=[("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)],
            foreground=[("disabled", DISABLED_FG)],
        )

    button("TButton", GREY, GREY_HV, fg=TEXT)
    button("Primary.TButton", BLUE, BLUE_HV)
    button("Success.TButton", GREEN, GREEN_HV)
    button("Danger.TButton", RED, RED_HV)
    button("ConnectionOff.TButton", RED, RED_HV)
    button("ConnectionOn.TButton", GREEN, GREEN_HV)
    style.map(
        "ConnectionOn.TButton",
        background=[("disabled", GREEN), ("pressed", GREEN_HV), ("active", GREEN_HV)],
        foreground=[("disabled", "white")],
    )

    # inputs
    style.configure(
        "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, padding=4,
    )
    style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])

    style.configure(
        "TCombobox", fieldbackground="#ffffff", background=GREY,
        bordercolor=BORDER, arrowcolor=TEXT, padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#ffffff")],
        bordercolor=[("focus", BLUE)],
    )

    style.configure("TCheckbutton", background=CARD, font=FONT)
    style.map("TCheckbutton", background=[("active", CARD)])

    # greyed-out ("blurred") look for a locked section
    style.map("TLabel", foreground=[("disabled", DISABLED_FG)])
    style.map("TCheckbutton", foreground=[("disabled", DISABLED_FG)])
    style.map(
        "TEntry",
        fieldbackground=[("disabled", DISABLED_BG)],
        foreground=[("disabled", DISABLED_FG)],
    )
    style.map(
        "TCombobox",
        fieldbackground=[("disabled", DISABLED_BG), ("readonly", "#ffffff")],
        foreground=[("disabled", DISABLED_FG)],
    )

    # radio buttons (graph style)
    style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
    style.map("TRadiobutton", background=[("active", CARD)],
              foreground=[("disabled", DISABLED_FG)])

    # table
    style.configure(
        "Treeview", background="#ffffff", fieldbackground="#ffffff",
        foreground=TEXT, rowheight=24, bordercolor=BORDER,
    )
    style.map(
        "Treeview",
        background=[("selected", "#dbe8fb")],
        foreground=[("selected", TEXT)],
    )
    style.configure(
        "Treeview.Heading", background="#e9eef5", foreground=HEADER,
        font=FONT_BOLD, relief="flat", padding=6,
    )
    style.map("Treeview.Heading", background=[("active", "#dde5f0")])

    style.configure("TScrollbar", background=GREY, troughcolor=PAGE, bordercolor=PAGE)

    return style


# ============================================================
# SHEET 2 APPLICATION  (UI = window, graph, table, hover)
# ============================================================

class Sheet2App(Sheet2Logic, tk.Frame):

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent

        # state, queues, instrument workers and CSV recorder
        # (all of this lives in smu_hioki_functionality.py)
        self.init_logic()

        # ---------------- UI ----------------
        self.build_ui()
        self.pack(fill="both", expand=True)

        self.after(GUI_POLL_MS, self.process_gui)

    # ========================================================
    # BUILD UI
    # ========================================================

    def add_field(self, parent, text, variable, row, column, width=12):
        ttk.Label(parent, text=text).grid(row=row, column=column, padx=5, pady=5)
        ttk.Entry(parent, textvariable=variable, width=width).grid(
            row=row, column=column + 1, padx=5
        )

    def build_ui(self):

        apply_theme(self.winfo_toplevel())
        self.configure(bg=PAGE)


        # ---------------- header bar ----------------
        header = tk.Frame(self, bg=HEADER)
        self.header = header
        header.pack(fill="x")

        tk.Label(
            header,
            text="CV Measurement",
            bg=HEADER, fg=HEADER_TXT,
            font=("Segoe UI", 14, "bold"),
            padx=16, pady=10,
        ).pack(side="left")

        connection_controls = ttk.Frame(header)
        connection_controls.pack(side="right", padx=12)
        ttk.Label(connection_controls, text="SMU IP:").pack(side="left", padx=(4, 2))
        self.smu_ip_entry = ttk.Entry(connection_controls, width=13)
        self.smu_ip_entry.pack(side="left", padx=3)
        ttk.Label(connection_controls, text="Hioki IP:").pack(side="left", padx=(4, 2))
        self.hioki_ip_entry = ttk.Entry(connection_controls, width=13)
        self.hioki_ip_entry.pack(side="left", padx=3)
        self.hioki_connect_button = ttk.Button(
            connection_controls, text="Connect Both", command=self.connect_hioki,
            style="ConnectionOff.TButton"
        )
        self.hioki_connect_button.pack(side="left", padx=4)
        self.hioki_disconnect_button = ttk.Button(
            connection_controls, text="Disconnect Both", command=self.disconnect_hioki,
            state="disabled", style="Danger.TButton"
        )
        self.hioki_disconnect_button.pack(side="left", padx=4)

        # Select which measurement controls are visible.
        self.mode_var = tk.StringVar(value="Sweep")
        self.mode_bars = []

        top_row = ttk.Frame(self)
        top_row.pack(fill="x", padx=12, pady=(6, 6))
        top_row.columnconfigure(0, weight=1)

        left_col = ttk.Frame(top_row)
        left_col.grid(row=0, column=0, sticky="ew")
        right_col = ttk.Frame(top_row)
        right_col.grid(row=0, column=0, sticky="ew")
        self.sweep_panel = left_col
        self.constant_panel = right_col
        right_col.grid_remove()

        self.add_mode_selector(left_col)

        # ---------------- sweep values and controls ----------------
        settings = ttk.LabelFrame(left_col, text="Sweep Control")
        settings.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        left_col.columnconfigure(0, weight=1)

        self.frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
        self.add_field(settings, "Frequency (kHz)", self.frequency_var, 0, 0)
        ttk.Button(
            settings, text="Set Frequency", command=self.set_frequency,
            style="Primary.TButton"
        ).grid(row=0, column=2, padx=5)

        self.start_voltage_var = tk.StringVar(value="0.001")
        self.add_field(settings, "Start Voltage (V)", self.start_voltage_var, 1, 0)

        self.stop_voltage_var = tk.StringVar(value=str(DEFAULT_STOP_VOLTAGE))
        self.add_field(settings, "Stop Voltage (V)", self.stop_voltage_var, 1, 2)

        self.points_var = tk.StringVar(value=str(DEFAULT_POINTS))
        self.add_field(settings, "Number of Points", self.points_var, 2, 0)

        self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
        ttk.Label(settings, text="Limit Compliance (mA)").grid(row=2, column=2, padx=5, pady=5)
        self.sweep_limit_entry = CurrentEntry(settings, self.compliance_var, width=8, fixed_unit="mA", show_unit=False, frame_style="Card.TFrame")
        self.sweep_limit_entry.grid(
            row=2, column=3, padx=5, pady=5)
        ttk.Button(
            settings, text="Set Limit", command=self.set_compliance,
            style="Primary.TButton"
        ).grid(row=2, column=4, padx=5, pady=5)

        ttk.Label(settings, text="Sweep Type").grid(row=3, column=0, padx=5, pady=5)
        self.sweep_type_var = tk.StringVar(value="LINEAR")
        ttk.Combobox(
            settings,
            textvariable=self.sweep_type_var,
            values=SWEEP_TYPES,
            state="readonly",
            width=18,
        ).grid(row=3, column=1, padx=5)

        ttk.Label(settings, text="Graph Parameter").grid(row=3, column=2, padx=5, pady=5)
        self.parameter_var = tk.StringVar(value="BOTH")
        parameter_box = ttk.Combobox(
            settings,
            textvariable=self.parameter_var,
            values=["CS", "CP", "BOTH"],
            state="readonly",
            width=18,
        )
        parameter_box.grid(row=3, column=3, padx=5)
        parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

        sweep_frame = ttk.Frame(settings, style="Card.TFrame")
        sweep_frame.grid(row=4, column=0, columnspan=5, sticky="ew", pady=(4, 0))

        self.start_button = ttk.Button(
            sweep_frame, text="▶ Start Sweep", command=self.start_sweep,
            style="Success.TButton"
        )
        self.start_button.grid(row=0, column=0, padx=5, pady=5)

        self.stop_button = ttk.Button(
            sweep_frame, text="■ Stop Sweep", command=self.stop_sweep,
            style="Danger.TButton"
        )
        self.stop_button.grid(row=0, column=1, padx=5, pady=5)

        self.clear_button = ttk.Button(
            sweep_frame, text="✕  Clear Graph", command=self.clear_graph_clicked
        )
        self.clear_button.grid(row=0, column=2, padx=5, pady=5)

        self.overlay_var = tk.BooleanVar(value=True)
        overlay_bar = tk.Frame(sweep_frame, bg=CARD)
        overlay_bar.grid(row=1, column=0, columnspan=4, sticky="w", padx=8, pady=(0, 5))
        ttk.Radiobutton(
            overlay_bar, text="Overlay new frequency on the same graph",
            value=True, variable=self.overlay_var,
        ).pack(side="left")
        ttk.Radiobutton(
            overlay_bar, text="No overlay",
            value=False, variable=self.overlay_var,
        ).pack(side="left", padx=(16, 0))

        self.add_mode_selector(right_col)

        # ---------------- constant values and controls ----------------
        constant_frame = ttk.LabelFrame(right_col, text="Constant Control")
        constant_frame.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        right_col.columnconfigure(0, weight=1)

        # row 0 : Frequency + Set Frequency
        self.const_frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
        self.add_field(constant_frame, "Frequency (kHz)", self.const_frequency_var, 0, 0)
        ttk.Button(
            constant_frame, text="Set Frequency", command=self.set_const_frequency,
            style="Primary.TButton"
        ).grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        # row 1 : Voltage + Set Voltage   |   Limit + Set Limit
        self.constant_voltage_var = tk.StringVar(value="0.001")
        self.add_field(constant_frame, "Voltage (V)", self.constant_voltage_var, 1, 0)
        ttk.Button(
            constant_frame, text="Set Voltage", command=self.set_voltage_clicked,
            style="Success.TButton"
        ).grid(row=1, column=2, padx=5, pady=5, sticky="ew")

        ttk.Label(constant_frame, text="Limit Compliance (mA)").grid(
            row=1, column=3, padx=5, pady=5)
        self.constant_limit_entry = CurrentEntry(constant_frame, self.compliance_var, width=8, fixed_unit="mA", show_unit=False, frame_style="Card.TFrame")
        self.constant_limit_entry.grid(
            row=1, column=4, padx=5, pady=5)
        ttk.Button(
            constant_frame, text="Set Limit", command=self.set_compliance,
            style="Primary.TButton"
        ).grid(row=1, column=5, padx=5, pady=5, sticky="ew")

        self.const_interval_var = tk.StringVar(value=str(MIN_CONSTANT_INTERVAL_MS))
        self.add_field(constant_frame, "Interval (ms)", self.const_interval_var, 2, 0)

        ttk.Label(constant_frame, text="Graph Parameter").grid(
            row=2, column=3, padx=5, pady=5
        )
        const_parameter_box = ttk.Combobox(
            constant_frame,
            textvariable=self.parameter_var,     
            values=["CS", "CP", "BOTH"],
            state="readonly",
            width=12,
        )
        const_parameter_box.grid(row=2, column=4, padx=5, pady=5)
        const_parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

        const_control = ttk.Frame(constant_frame, style="Card.TFrame")
        const_control.grid(row=3, column=0, columnspan=6, sticky="ew", pady=(4, 0))

        self.const_start_button = ttk.Button(
            const_control, text="▶ Start Constant", command=self.start_constant,
            style="Success.TButton"
        )
        self.const_start_button.grid(row=0, column=0, padx=5, pady=5)

        self.const_stop_button = ttk.Button(
            const_control, text="■ Stop", command=self.stop_sweep,
            style="Danger.TButton"
        )
        self.const_stop_button.grid(row=0, column=1, padx=5, pady=5)

        self.const_clear_button = ttk.Button(
            const_control, text="✕  Clear Graph", command=self.clear_graph_clicked
        )
        self.const_clear_button.grid(row=0, column=2, padx=5, pady=5)

        self.const_overlay_var = tk.BooleanVar(value=True)
        const_overlay_bar = tk.Frame(const_control, bg=CARD)
        const_overlay_bar.grid(row=1, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 5))
        ttk.Radiobutton(
            const_overlay_bar, text="Overlay new frequency on the same graph",
            value=True, variable=self.const_overlay_var,
        ).pack(side="left")
        ttk.Radiobutton(
            const_overlay_bar, text="No overlay",
            value=False, variable=self.const_overlay_var,
        ).pack(side="left", padx=(16, 0))

        # the four boxes that get locked / unlocked (see lock_for)
        self.settings_frame = settings
        self.sweep_frame = sweep_frame
        self.constant_frame = constant_frame
        self.const_control = const_control

        # ---------------- status + LIVE reading ----------------
        status_frame = ttk.LabelFrame(self, text="Status")
        status_frame.pack(fill="x", padx=12, pady=6)

        self.status_var = tk.StringVar(value="SMU and Hioki disconnected. Connect both to enable measurements.")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, justify="left")

        self.point_status_var = tk.StringVar(value="Points: 0 / 0")
        points_label = ttk.Label(status_frame, textvariable=self.point_status_var)
        scroll_hint = tk.Label(
            status_frame, text="Scroll for full graph ↓",
            bg=CARD, fg=HEADER, font=("Segoe UI", 9),
        )

        self.live_var = tk.StringVar(value="V = ---     Cs = ---     Cp = ---")
        live_label = tk.Label(
            status_frame,
            textvariable=self.live_var,
            font=("Consolas", 11, "bold"),
            bg=CARD, fg=BLUE, justify="left", anchor="w",
        )
        status_font = tkfont.Font(font=FONT)
        hint_font = tkfont.Font(font=("Segoe UI", 9))
        live_font = tkfont.Font(font=("Consolas", 11, "bold"))
        status_layout = {"mode": None, "pending": None}

        def fit_status():
            status_layout["pending"] = None
            if not status_frame.winfo_exists():
                return
            width = max(100, status_frame.winfo_width() - 24)
            first_width = status_font.measure(self.status_var.get()) + 20
            points_width = status_font.measure(self.point_status_var.get()) + 20
            hint_width = hint_font.measure("Scroll for full graph ↓") + 16
            live_width = live_font.measure(self.live_var.get()) + 20
            if first_width + points_width + hint_width + live_width <= width:
                mode = 1
            elif first_width + points_width + hint_width <= width:
                mode = 2
            else:
                mode = 3
            if mode != status_layout["mode"]:
                status_layout["mode"] = mode
                for label in (status_label, points_label, scroll_hint, live_label):
                    label.grid_forget()
                status_frame.columnconfigure(0, weight=1)
                status_label.grid(row=0, column=0, sticky="w", padx=10, pady=5,
                                  columnspan=1 if mode < 3 else 4)
                if mode < 3:
                    points_label.grid(row=0, column=1, padx=6)
                    scroll_hint.grid(row=0, column=2, padx=6)
                else:
                    points_label.grid(row=1, column=0, sticky="w", padx=10)
                    scroll_hint.grid(row=1, column=1, columnspan=3, sticky="w", padx=6)
                live_label.grid(row=0 if mode == 1 else (1 if mode == 2 else 2),
                                column=3 if mode == 1 else 0,
                                columnspan=1 if mode == 1 else 4,
                                sticky="e" if mode == 1 else "w", padx=10, pady=4)
            status_label.configure(wraplength=max(80, width - 20) if mode == 3 else 0)
            live_label.configure(wraplength=max(80, width - 20) if live_width > width else 0)

        def queue_status_fit(*_args):
            if status_layout["pending"] is None:
                status_layout["pending"] = status_frame.after_idle(fit_status)

        status_frame.bind("<Configure>", queue_status_fit, add="+")
        for variable in (self.status_var, self.point_status_var, self.live_var):
            variable.trace_add("write", queue_status_fit)
        queue_status_fit()

        # ---------------- graph ----------------
        graph_frame = ttk.LabelFrame(self, text="Cs / Cp vs Voltage")
        self.graph_frame = graph_frame
        graph_frame.pack(fill="both", expand=True, padx=12, pady=6)

        # Dots shows markers with connecting lines; Line hides the markers.
        self.graph_style = tk.StringVar(value="Dots")

        style_bar = tk.Frame(graph_frame, bg=CARD)
        style_bar.pack(fill="x", padx=8, pady=(4, 0))

        tk.Label(
            style_bar, text="Graph style:", bg=CARD, fg=TEXT, font=FONT_BOLD
        ).pack(side="left")

        ttk.Radiobutton(
            style_bar, text="Dots", value="Dots",
            variable=self.graph_style, command=self.apply_graph_style,
        ).pack(side="left", padx=(10, 4))

        ttk.Radiobutton(
            style_bar, text="Line", value="Line",
            variable=self.graph_style, command=self.apply_graph_style,
        ).pack(side="left", padx=4)

        self.figure = Figure(figsize=(8, 4), dpi=100)
        self.figure.subplots_adjust(left=0.12, right=0.88, bottom=0.20, top=0.87)
        self.ax = self.figure.add_subplot(111)     # LEFT  Y axis -> Cs
        self.ax2 = self.ax.twinx()                 # RIGHT Y axis -> Cp
        self._last_draw = 0.0
        self._graph_dirty = False

        self.ax.set_xlabel("Voltage (V)", fontsize=11)
        self.ax.set_ylabel(f"Cs ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][0])
        self.ax2.set_ylabel(f"Cp ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][1])
        self.ax.tick_params(axis="y", colors=RUN_COLORS[0][0])
        self.ax2.tick_params(axis="y", colors=RUN_COLORS[0][1])

        self.ax.set_title(
            "Capacitance vs Voltage", fontsize=14, fontweight="bold", color=HEADER
        )
        self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)

        for spine in list(self.ax.spines.values()) + list(self.ax2.spines.values()):
            spine.set_color(BORDER)

        # Show pF ticks to match the instrument and the results table.
        for axis in (self.ax, self.ax2):
            axis.yaxis.set_major_locator(MaxNLocator(nbins=6))
            axis.yaxis.set_major_formatter(FuncFormatter(pf_tick))

        # The Cs / Cp lines are created per sweep in new_run(), so every
        # frequency gets its own pair of lines on this same graph.

        self._legend_signature = None
        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        def fit_axis_margins(width=None):
            widget = self.canvas.get_tk_widget()
            width = width or widget.winfo_width()
            if width < 100:
                return
            scale = self.winfo_fpixels("1i") / 96.0
            renderer = self.canvas.get_renderer()

            def margin_for(axis):
                label_width = max(
                    (label.get_window_extent(renderer).width for label in axis.get_yticklabels()),
                    default=0,
                )
                return min(0.38, max(88 * scale, label_width + 42 * scale) / width)

            self.figure.subplots_adjust(left=margin_for(self.ax), right=1 - margin_for(self.ax2))

        self._fit_axis_margins = fit_axis_margins

        def fit_graph_to_canvas(event=None):
            # TkAgg resizes the figure with the widget. Adapt only the plot
            # margins and tick density to the actual available pixels.
            widget = self.canvas.get_tk_widget()
            width = event.width if event is not None else widget.winfo_width()
            height = event.height if event is not None else widget.winfo_height()
            if width < 100 or height < 80:
                return
            scale = self.winfo_fpixels("1i") / 96.0
            bottom = min(0.35, 50 * scale / height)
            top = 1 - min(0.25, 36 * scale / height)
            self.figure.subplots_adjust(bottom=bottom, top=top)
            for axis in (self.ax, self.ax2):
                axis.yaxis.set_major_locator(MaxNLocator(
                    nbins=max(2, min(8, int(height * (top - bottom) / (24 * scale))))
                ))
                axis.tick_params(axis="y", labelsize=9)
            self.ax.tick_params(axis="x", labelsize=9)
            fit_axis_margins(width)
            if getattr(self, "_legend_handles", None):
                self._last_legend_place = 0.0
                self.place_graph_legend(self._legend_handles)
            self.canvas.draw_idle()

        self.canvas.mpl_connect("resize_event", fit_graph_to_canvas)

        # Some Tk versions report a new scale only after a display change.
        # Refit if the reported scale changes while this page is open.
        last_scale = self.winfo_fpixels("1i")

        def check_display_scale():
            nonlocal last_scale
            current_scale = self.winfo_fpixels("1i")
            if not math.isclose(current_scale, last_scale, rel_tol=0.01):
                last_scale = current_scale
                fit_graph_to_canvas()
            self._scale_check_id = self.after(1500, check_display_scale)

        self._scale_check_id = self.after(1500, check_display_scale)

        def stop_scale_check(event):
            if event.widget is self:
                self.after_cancel(self._scale_check_id)

        self.bind("<Destroy>", stop_scale_check, add="+")

        # Hover tooltip (on the top axis so no line hides it)
        self.hover = self.ax2.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
            arrowprops=dict(arrowstyle="->"), zorder=10,
        )
        self.hover.set_visible(False)
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

        # ---------------- results table ----------------
        table_frame = ttk.LabelFrame(self, text="Results")
        # table_frame.pack(fill="both", padx=12, pady=(6, 12))

        columns = ("Point", "Voltage", "Frequency", f"Cs ({CAP_UNIT})", f"Cp ({CAP_UNIT})")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=8
        )
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")

        self.tree.tag_configure("odd", background="#f5f8fc")
        self.tree.tag_configure("even", background="#ffffff")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        

    # ========================================================
    # LOCK / UNLOCK SECTIONS  (grey out the part that is not in use)
    # ========================================================

    def set_enabled(self, widget, enabled):
        """Enable / disable every entry, list, button and label inside widget."""
        for child in widget.winfo_children():
            self.set_enabled(child, enabled)
            try:
                if isinstance(child, ttk.Combobox):
                    child.configure(state="readonly" if enabled else "disabled")
                elif isinstance(child, (ttk.Entry, ttk.Button,
                                        ttk.Checkbutton, ttk.Radiobutton,
                                        ttk.Label)):
                    child.state(["!disabled"] if enabled else ["disabled"])
            except tk.TclError:
                pass

    def add_mode_selector(self, parent):
        heading = ttk.LabelFrame(parent, text="Measurement Settings")
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        bar = ttk.Frame(heading, style="Card.TFrame")
        bar.pack(fill="x", padx=5, pady=5)
        self.mode_bars.append(bar)
        ttk.Label(bar, text="Measurement Mode").pack(side="left", padx=(0, 10))
        selector = ttk.Combobox(
            bar, textvariable=self.mode_var, values=("Sweep", "Constant"),
            state="readonly", width=14
        )
        selector.pack(side="left")
        selector.bind("<<ComboboxSelected>>", lambda event: self.show_measurement_mode())

    def show_measurement_mode(self):
        if self.running_sweep:
            return
        mode = self.mode_var.get()
        graph_mode = "SWEEP" if mode == "Sweep" else "CONSTANT"
        if mode == "Sweep":
            self.constant_panel.grid_remove()
            self.sweep_panel.grid()
        else:
            self.sweep_panel.grid_remove()
            self.constant_panel.grid()

        if self.runs and self.graph_mode != graph_mode:
            had_readings = any(run["voltages"] for run in self.runs)
            self.remove_all_runs()
            self.live_var.set("V = ---     Cs = ---     Cp = ---")
            self.point_status_var.set("Readings: 0")
            self.set_axes_mode(graph_mode)
            self.update_graph()
            if had_readings:
                self.status_var.set(f"{mode} mode selected. Graph cleared.")
                self.after_idle(lambda: messagebox.showinfo(
                    "Graph Cleared",
                    f"Previous graph cleared. {mode} mode is ready for a new measurement.",
                    parent=self.winfo_toplevel()))
        else:
            self.set_axes_mode(graph_mode)
            self.update_graph()

    def lock_for(self, mode):
        """Lock the mode selector and inactive controls during a run."""
        for bar in self.mode_bars:
            self.set_enabled(bar, mode is None)
        if mode == "SWEEP":
            self.set_enabled(self.constant_frame, False)
            self.set_enabled(self.const_control, False)
        elif mode == "CONSTANT":
            self.set_enabled(self.settings_frame, False)
            self.set_enabled(self.sweep_frame, False)
        else:
            for frame in (self.settings_frame, self.sweep_frame,
                          self.constant_frame, self.const_control):
                self.set_enabled(frame, True)

    def set_const_frequency(self):
        """Set Frequency button of the Constant Voltage box."""
        if self.validate_constant_field("frequency") is None:
            return
        self.frequency_var.set(self.const_frequency_var.get())
        self.set_frequency()
    # ========================================================
    # RUNS  (one run = one sweep at one frequency)
    # ========================================================

    def new_run(self, frequency_khz, settings, tag=None):
        """Create the Cs / Cp lines for a new run and make it the current one."""
        tag = tag or f"{frequency_khz:g} kHz"
        index = len(self.runs)
        cs_color, cp_color = RUN_COLORS[index % len(RUN_COLORS)]
        line_style = ("-", "--", "-.", ":")[index % 4]

        # Cs = clear line on top, Cp = wide faint line underneath,
        # so both stay visible even when they overlap.
        cs_line, = self.ax.plot(           # Cs -> LEFT axis
            [], [], color=cs_color, marker="None", markersize=3.0,
            linewidth=1.25, linestyle=line_style,
            label=f"Cs  {tag}",
        )
        cp_line, = self.ax2.plot(          # Cp -> RIGHT axis
            [], [], color=cp_color, marker="None", markersize=3.0,
            linewidth=1.25, linestyle=line_style,
            label=f"Cp  {tag}",
        )
        cs_points = self.ax.scatter([], [], s=8, marker="o", color=cs_color, zorder=3)
        cp_points = self.ax2.scatter([], [], s=10, marker="s", color=cp_color, zorder=3)

        run = {
            "freq": float(frequency_khz),
            "settings": settings,
            "time_origin": None,
            "voltages": [],
            "cs": [],
            "cp": [],
            "cs_line": cs_line,
            "cp_line": cp_line,
            "cs_points": cs_points,
            "cp_points": cp_points,
            "cs_color": cs_color,
            "cp_color": cp_color,
            "display_indices": [],
        }
        self.runs.append(run)
        self.attach_current_run(run)
        return run
    
    def current_marker(self):
        """Dots mode shows markers; Line mode draws connected readings."""
        return "o" if self.graph_style.get() == "Dots" else "None"

    def apply_graph_style(self):
        """Redraw data as separate dots or as connected lines."""
        self.update_graph()

    def set_axes_mode(self, mode):
        """X axis = time for constant runs, voltage for sweeps."""
        if mode == "CONSTANT":
            self.ax.set_xlabel("Time (s)", fontsize=11)
            self.ax.set_title("Capacitance vs Time", fontsize=14,
                              fontweight="bold", color=HEADER)
        else:
            self.ax.set_xlabel("Voltage (V)", fontsize=11)
            self.ax.set_title("Capacitance vs Voltage", fontsize=14,
                              fontweight="bold", color=HEADER)

    def remove_all_runs(self):
        """Remove every curve from the graph and forget all sweeps."""
        for run in self.runs:
            for key in ("cs_line", "cp_line", "cs_points", "cp_points"):
                try:
                    run[key].remove()
                except Exception:
                    pass
        self.runs.clear()
        self.voltages = []
        self.cs_values = []
        self.cp_values = []
        self.results.clear()
        self.sweep_range = None
        self.graph_mode = None
        self.const_lock = None
        self.set_axes_mode("SWEEP")
        self.hover.set_visible(False)

        for item in self.tree.get_children():
            self.tree.delete(item)

    def clear_graph_clicked(self):
        if self.running_sweep:
            messagebox.showwarning("Sweep Running", "Stop the sweep first.")
            return
        self.remove_all_runs()
        self.live_var.set("V = ---     Cs = ---     Cp = ---")
        self.point_status_var.set("Points: 0 / 0")
        self.status_var.set("Graph cleared")
        self.update_graph()

    # ========================================================
    # HOVER TOOLTIP
    # ========================================================

    def on_hover(self, event):
        if event.inaxes not in (self.ax, self.ax2) or event.x is None or not self.runs:
            if self.hover.get_visible():
                self.hover.set_visible(False)
                self.canvas.draw_idle()
            return

        best, best_dist = None, None
        for r_index, run in enumerate(self.runs):
            for key, axis, visible in (
                ("cs", self.ax,  run["cs_line"].get_visible() or run["cs_points"].get_visible()),
                ("cp", self.ax2, run["cp_line"].get_visible() or run["cp_points"].get_visible()),
            ):
                if not visible:
                    continue
                for i in run.get("display_indices", range(len(run[key]))):
                    c = run[key][i]
                    if not is_valid_pf(c):
                        continue
                    px, py = axis.transData.transform((run["voltages"][i], c))
                    dist = (px - event.x) ** 2 + (py - event.y) ** 2
                    if best_dist is None or dist < best_dist:
                        best_dist = dist
                        best = (r_index, i, px, py)

        if best is None:
            return

        r_index, i, px, py = best
        run = self.runs[r_index]
        volt = run["voltages"][i]
        cs = run["cs"][i]
        cp = run["cp"][i]
        cs_text = cap_text(cs) if is_valid_pf(cs) else INVALID_TEXT
        cp_text = cap_text(cp) if is_valid_pf(cp) else INVALID_TEXT

        # tooltip lives on ax2, so convert the pixel point to ax2 coordinates
        ax_x, ax_y = self.ax2.transData.inverted().transform((px, py))
        self.hover.xy = (ax_x, ax_y)

        if self.graph_mode == "CONSTANT":
            head = (f"{run['settings']['voltage']:g} V   Reading #{i + 1}\n"
                    f"At t = {volt:.2f} s:\n")
        else:
            head = (f"{run['freq']:g} kHz   Reading #{i + 1}\n"
                    f"At {volt:+.4f} V:\n")
        self.hover.set_text(head + f"Cs = {cs_text}   (left)\nCp = {cp_text}   (right)")
        self.hover.set_visible(True)
        self.canvas.draw_idle()

    # ========================================================
    # GUI PROCESS  (the ONLY place where worker threads reach the GUI)
    # ========================================================

    def process_gui(self):
        # Yield regularly so Tk can paint even when readings arrive faster
        # than the GUI can consume them.
        batch_end = time.perf_counter() + 0.020
        try:
            while time.perf_counter() < batch_end:
                try:
                    item = self.gui_results.get_nowait()
                except queue.Empty:
                    break

                kind = item[0]

                if kind == "OK":
                    if item[1] is None:
                        self.hioki_connect_button.config(state="normal")
                        self.hioki_disconnect_button.config(state="disabled")
                        self.status_var.set("Hioki disconnected and returned to local control.")
                    else:
                        self.hioki_connect_button.config(state="disabled")
                        self.hioki_disconnect_button.config(state="normal")
                        self.status_var.set("Hioki connected and in remote control.")
                elif kind == "ERROR":
                    self.hioki_connect_button.config(state="normal")
                    self.hioki_disconnect_button.config(state="disabled")
                    self.status_var.set(f"Hioki connection failed: {item[1]}")

                if kind == "measurement":
                    self.add_measurement(*item[1:])
                elif kind == "status":
                    self.status_var.set(item[1])
                elif kind == "points":
                    self.point_status_var.set(item[1])
                elif kind == "error":
                    self.pending_run_error = item[1]
                elif kind == "saved":
                    # Show the save dialog after the final graph redraw.
                    self.pending_saved_path = item[1]
                elif kind == "finished":
                    self.start_button.config(state="normal")
                    self.const_start_button.config(state="normal")
                    self.stop_button.config(state="normal")
                    self.lock_for(None)      # unlock every section
                    self.update_graph()      # final, complete redraw
                    self.canvas.draw()
                    saved_path = getattr(self, "pending_saved_path", None)
                    self.pending_saved_path = None
                    if saved_path:
                        self.after_idle(lambda path=saved_path: show_saved_popup(self, path))
                    error = getattr(self, "pending_run_error", None)
                    self.pending_run_error = None
                    if error:
                        self.after_idle(lambda message=error: messagebox.showerror(
                            "Sweep Error", message, parent=self.winfo_toplevel()))

            now = time.perf_counter()
            if self._graph_dirty and now - self._last_draw >= GRAPH_REDRAW_S:
                self._graph_dirty = False
                self._last_draw = now
                self.update_graph()

        except Exception as e:
            print("GUI polling error:", e)

        try:
            delay = GUI_POLL_MS if self.gui_results.empty() else 10
            self.after(delay, self.process_gui)
        except tk.TclError:
            pass

    def connect_hioki(self):
        self.applied_compliance_ua = None
        import ipaddress
        smu_ip = self.smu_ip_entry.get().strip()
        hioki_ip = self.hioki_ip_entry.get().strip()
        try:
            if not isinstance(ipaddress.ip_address(smu_ip), ipaddress.IPv4Address):
                raise ValueError
            if not isinstance(ipaddress.ip_address(hioki_ip), ipaddress.IPv4Address):
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Check instrument IP addresses",
                "Enter a valid IPv4 address for both the SMU and Hioki.",
                parent=self,
            )
            return
        self.smu_worker.ip = smu_ip
        self.hioki_worker.ip = hioki_ip
        self.hioki_connect_button.config(state="disabled")
        self.status_var.set("Connecting to SMU and Hioki...")
        self._connect_results = (queue.Queue(), queue.Queue())
        self._connect_results_received = [None, None]
        self.hioki_worker.commands.put(("connect", self._connect_results[0]))
        self.smu_worker.commands.put(("connect", self._connect_results[1]))
        self.after(50, self._poll_connect_both)

    def _poll_connect_both(self):
        for index, result_queue in enumerate(self._connect_results):
            if self._connect_results_received[index] is not None:
                continue
            try:
                self._connect_results_received[index] = result_queue.get_nowait()
            except queue.Empty:
                self.after(50, self._poll_connect_both)
                return
        results = self._connect_results_received
        if all(result[0] == "OK" for result in results):
            self.hioki_connect_button.config(
                text="Connected", state="disabled", style="ConnectionOn.TButton"
            )
            self.hioki_disconnect_button.config(state="normal")
            self.status_var.set("SMU and Hioki connected.")
        else:
            # Roll back a partial connection so the combined page has one state.
            self.smu_worker.commands.put(("disconnect", queue.Queue()))
            self.hioki_worker.commands.put(("disconnect", queue.Queue()))
            self.hioki_connect_button.config(
                text="Connect Both", state="normal", style="ConnectionOff.TButton"
            )
            self.hioki_disconnect_button.config(state="disabled")
            failures = [result[1] for result in results if result[0] != "OK"]
            failure_text = "; ".join(failures)
            self.status_var.set("Could not connect both instruments: " + failure_text)
            messagebox.showwarning(
                "Instrument connection failed",
                "Check the entered IP addresses, network connection, and instrument LAN settings.\n\n"
                + failure_text,
                parent=self,
            )

    def disconnect_hioki(self):
        if self.running_sweep or getattr(self, "constant_running", False):
            messagebox.showwarning("Measurement running", "Stop the measurement before disconnecting Hioki.", parent=self)
            return
        self.applied_compliance_ua = None
        self.hioki_disconnect_button.config(state="disabled")
        self.status_var.set("Disconnecting SMU and returning Hioki to local control...")
        self._disconnect_results = (queue.Queue(), queue.Queue())
        self._disconnect_results_received = [None, None]
        self.hioki_worker.commands.put(("disconnect", self._disconnect_results[0]))
        self.smu_worker.commands.put(("disconnect", self._disconnect_results[1]))
        self.after(50, self._poll_disconnect_both)

    def _poll_disconnect_both(self):
        for index, result_queue in enumerate(self._disconnect_results):
            if self._disconnect_results_received[index] is not None:
                continue
            try:
                self._disconnect_results_received[index] = result_queue.get_nowait()
            except queue.Empty:
                self.after(50, self._poll_disconnect_both)
                return
        results = self._disconnect_results_received
        self.hioki_connect_button.config(
            text="Connect Both", state="normal", style="ConnectionOff.TButton"
        )
        self.hioki_disconnect_button.config(state="disabled")
        if all(result[0] == "OK" for result in results):
            self.status_var.set("SMU and Hioki disconnected.")
        else:
            self.status_var.set("Disconnect completed with an instrument error.")

    # ========================================================
    # ADD MEASUREMENT  (called from process_gui, main thread)
    # ========================================================

    def add_measurement(self, point, voltage, frequency, cs_pf, cp_pf, timestamp=None):

        cs_ok = is_valid_pf(cs_pf)
        cp_ok = is_valid_pf(cp_pf)

        # NaN = gap in the graph (never a 1e34 spike)
        # Each constant run starts at zero so overlaid frequencies compare by
        # elapsed time, while every completed trace remains visible.
        if self.graph_mode == "CONSTANT":
            now = time.perf_counter()
            run = self.runs[-1]
            if run["time_origin"] is None:
                run["time_origin"] = now
            x = timestamp if timestamp is not None else now - run["time_origin"]
        else:
            x = float(voltage)
        self.voltages.append(x)
        self.cs_values.append(cs_pf if cs_ok else float("nan"))
        self.cp_values.append(cp_pf if cp_ok else float("nan"))

        item = self.tree.insert(
            "",
            "end",
            values=(
                point,
                f"{voltage:.9g}",
                f"{frequency:.6g}",
                f"{cs_pf:.4f}" if cs_ok else INVALID_TEXT,
                f"{cp_pf:.4f}" if cp_ok else INVALID_TEXT,
            ),
            tags=("odd" if point % 2 else "even",),
        )
        self.tree.see(item)

        cs_text = cap_text(cs_pf) if cs_ok else INVALID_TEXT
        cp_text = cap_text(cp_pf) if cp_ok else INVALID_TEXT
        self.live_var.set(
            f"{frequency:g} kHz   V = {voltage:+.3f} V     "
            f"Cs = {cs_text}     Cp = {cp_text}"
        )

        # Draw once per GUI batch, at the configured refresh rate.
        self._graph_dirty = True

    # ========================================================
    # UPDATE GRAPH
    # ========================================================

    def fit_axis(self, ax, values):
        """Fit one Y axis to all valid readings."""
        if not values:
            ax.set_ylim(0.0, 1.0)
            return
        ymin, ymax = min(values), max(values)
        if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
            margin = max(abs(ymin) * 0.01, 0.01)
        else:
            margin = (ymax - ymin) * 0.05
        ax.set_ylim(ymin - margin, ymax + margin)

    def place_graph_legend(self, handles):
        """Choose a quiet location inside the axes using both sets of curves."""
        legend = self.ax2.get_legend()
        if legend is None or self.ax.bbox.width < 100 or self.ax.bbox.height < 80:
            return
        now = time.monotonic()
        if now - getattr(self, "_last_legend_place", 0.0) < 0.8:
            return
        self._last_legend_place = now
        renderer = self.canvas.get_renderer()
        samples = []
        for line in handles:
            xy = line.get_xydata()
            if not len(xy):
                continue
            if len(xy) > 2000:
                xy = xy[np.linspace(0, len(xy) - 1, 2000, dtype=int)]
            points = line.get_transform().transform(xy)
            if len(points) > 1:
                points = np.concatenate((points, (points[:-1] + points[1:]) / 2))
            samples.append(points[np.isfinite(points).all(axis=1)])
        points = np.concatenate(samples) if samples else np.empty((0, 2))
        positions = (
            "upper right", "upper left", "lower right", "lower left",
            "center right", "center left", "upper center", "lower center",
        )
        current = getattr(self, "_legend_position", None)
        best_position, best_score = positions[0], float("inf")
        for position in positions:
            legend.set_loc(position)
            box = legend.get_window_extent(renderer).padded(3)
            if len(points):
                hits = np.count_nonzero(
                    (points[:, 0] >= box.x0) & (points[:, 0] <= box.x1) &
                    (points[:, 1] >= box.y0) & (points[:, 1] <= box.y1)
                )
            else:
                hits = 0
            # Prefer the current position on ties to prevent jumping.
            score = hits * 10 + (0 if position == current else 1)
            if score < best_score:
                best_position, best_score = position, score
        legend.set_loc(best_position)
        self._legend_position = best_position

    def update_graph(self):

        parameter = self.parameter_var.get()
        show_cs = parameter in ("CS", "BOTH")
        show_cp = parameter in ("CP", "BOTH")
        dots = self.graph_style.get() == "Dots"
        keep_overlay_history = self.graph_mode == "CONSTANT"

        # ---- every sweep (frequency) gets drawn on the same graph ----
        cs_shown, cp_shown, all_x_shown = [], [], []
        for run in self.runs:
            x_all = run["voltages"]
            cs_all = to_pf(run["cs"])
            cp_all = to_pf(run["cp"])

            indices = list(range(len(x_all)))
            # Keep readings at full strength so older points remain visible.
            alphas = [1.0] * len(indices)

            run["display_indices"] = indices
            x = [x_all[i] for i in indices]
            cs_y = [cs_all[i] for i in indices]
            cp_y = [cp_all[i] for i in indices]

            run["cs_line"].set_data(x, cs_y)
            run["cp_line"].set_data(x, cp_y)
            # Keep connecting lines with dots, matching the Hioki graph style.
            run["cs_line"].set_visible(show_cs)
            run["cp_line"].set_visible(show_cp)
            run["cs_points"].set_offsets(
                np.column_stack((x, cs_y)) if x else np.empty((0, 2))
            )
            run["cp_points"].set_offsets(
                np.column_stack((x, cp_y)) if x else np.empty((0, 2))
            )

            cs_rgba = to_rgba(run["cs_color"])
            cp_rgba = to_rgba(run["cp_color"])
            run["cs_points"].set_facecolors(
                [(*cs_rgba[:3], alpha) for alpha in alphas]
            )
            run["cs_points"].set_edgecolors(
                [(*cs_rgba[:3], alpha) for alpha in alphas]
            )
            run["cp_points"].set_facecolors(
                [(*cp_rgba[:3], alpha) for alpha in alphas]
            )
            run["cp_points"].set_edgecolors(
                [(*cp_rgba[:3], alpha) for alpha in alphas]
            )
            run["cs_points"].set_alpha(1.0)
            run["cp_points"].set_alpha(1.0)
            run["cs_points"].set_visible(show_cs and dots)
            run["cp_points"].set_visible(show_cp and dots)

            # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
            if show_cs:
                cs_shown.extend(
                    cs_y[j] for j, i in enumerate(indices)
                    if is_valid_pf(run["cs"][i])
                )
            if show_cp:
                cp_shown.extend(
                    cp_y[j] for j, i in enumerate(indices)
                    if is_valid_pf(run["cp"][i])
                )
            all_x_shown.extend(x)

        self.fit_axis(self.ax, cs_shown)       # left  = Cs
        self.fit_axis(self.ax2, cp_shown)      # right = Cp
        self.ax.get_yaxis().set_visible(show_cs)
        self.ax2.get_yaxis().set_visible(show_cp)
        self._fit_axis_margins()

        # ---- X axis: the whole sweep range, or the data if no sweep yet ----
        any_points = bool(all_x_shown)

        if self.graph_mode == "CONSTANT" and any_points:
            # All overlaid runs share elapsed-time zero; preserve the complete
            # history and extend the axis to the longest run.
            xmax = max(
                (max(run["voltages"]) for run in self.runs if run["voltages"]),
                default=max(all_x_shown),
            )
            self.ax.set_xlim(0.0, max(0.01, xmax * 1.05))
        elif self.sweep_range:
            self.ax.set_xlim(*self.sweep_range)
        elif any_points:
            xmin, xmax = min(all_x_shown), max(all_x_shown)
            if math.isclose(xmin, xmax):
                xmin, xmax = xmin - 1.0, xmax + 1.0
            self.ax.set_xlim(xmin, xmax)

        # ---- one legend for both axes ----
        handles = []
        for run in self.runs:
            if show_cs:
                handles.append(run["cs_line"])
            if show_cp:
                handles.append(run["cp_line"])

        signature = tuple(
            (line.get_label(), line.get_color(), line.get_linestyle())
            for line in handles
        )
        if signature != self._legend_signature:
            self._legend_signature = signature
            old_legend = self.ax2.get_legend()
            if old_legend is not None:
                old_legend.remove()
            if handles:
                legend = self.ax2.legend(
                    handles=handles, loc="upper right", fontsize=9,
                    ncol=max(1, math.ceil(len(handles) / 8)),
                    framealpha=0.85, facecolor="white",
                    edgecolor=BORDER, borderpad=0.4,
                    labelspacing=0.3, handlelength=2, borderaxespad=0.4,
                )
                legend.set_zorder(9)
                self._last_legend_place = 0.0

        self._legend_handles = handles
        if handles:
            self.place_graph_legend(handles)

        self.canvas.draw_idle()

    # ========================================================
    # CLEANUP
    # ========================================================

    def destroy(self):

        self.shutdown_logic()

        super().destroy()


# ============================================================
# OPEN SHEET 2
# ============================================================

def open_sheet2(parent):

    window = tk.Toplevel(parent)
    window.title("CV Measurement")
    fit_window(window)

    sheet2 = Sheet2App(window)

    def close_window():
        try:
            sheet2.destroy()
        except Exception:
            pass
        try:
            window.destroy() 
        except Exception:
            pass

    window.protocol("WM_DELETE_WINDOW", close_window)

    return window


if __name__ == "__main__":

    root = tk.Tk()
    root.title("Instrument Measurement Application")
    fit_window(root)

    open_sheet2(root)

    root.mainloop()


