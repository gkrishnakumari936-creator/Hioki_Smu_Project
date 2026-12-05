# import tkinter as tk
# from tkinter import ttk, messagebox

# import queue
# import time

# import numpy as np

# from collections import deque

# from matplotlib.figure import Figure
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# from matplotlib.ticker import ScalarFormatter, FuncFormatter, FormatStrFormatter, MaxNLocator

# from auto_save import ReadingRecorder

# from hioki_functionality import (
#     HiokiWorker,
#     save_excel,
#     get_status,
#     start_monitor,
#     close_all,
#     DEFAULT_FREQUENCY_KHZ,
#     DEFAULT_INTERVAL_MS,
#     PARAMETERS,
#     DEFAULT_PARAMETERS,
#     MAX_POINTS,
#     HOVER_PIXELS,
#     GRAPH_UPDATE_MS,
#     START_TEXT,
#     STOP_TEXT
# )

# # ============================================================
# # THEME  -  soft, professional colours
# # ============================================================

# PAGE       = "#eef2f7"   # window background (soft blue-grey)
# CARD       = "#ffffff"   # panels / group boxes
# BORDER     = "#d5dde8"
# TEXT       = "#2b3a4a"
# MUTED      = "#6b7c93"
# HEADER     = "#2c4a6e"   # top title bar + section titles
# HEADER_TXT = "#ffffff"

# BLUE,  BLUE_HV  = "#3b7dd8", "#2f68b8"
# GREEN, GREEN_HV = "#3d9b6e", "#318058"
# RED,   RED_HV   = "#d9534f", "#bd4440"
# GREY,  GREY_HV  = "#e6ebf2", "#d8dfe9"

# DISABLED_BG = "#e9edf2"
# DISABLED_FG = "#a3aebb"

# FONT      = ("Segoe UI", 10)
# FONT_BOLD = ("Segoe UI", 10, "bold")

# BADGE_GREEN = GREEN
# BADGE_RED = RED

# CS_COLOR = "#2563eb"   # blue -> LEFT  axis
# CP_COLOR = "#ef4444"   # red  -> RIGHT axis

# # ============================================================
# # PARAMETER UNITS   name -> (unit shown, multiplier from instrument value)
# # The Hioki sends base SI units. Capacitance is shown in pF,
# # inductance in uH, everything else in its normal unit.
# # ============================================================

# PARAM_UNITS = {
#     "Z":   ("Ω",    1.0),
#     "Y":   ("S",    1.0),
#     "θ":   ("deg",  1.0),
#     "Cs":  ("nF",   1e9),
#     "Cp":  ("nF",   1e9),
#     "D":   ("",     1.0),
#     "Ls":  ("µH",   1e6),
#     "Lp":  ("µH",   1e6),
#     "Q":   ("",     1.0),
#     "Rs":  ("Ω",    1.0),
#     "Rp":  ("Ω",    1.0),
#     "G":   ("S",    1.0),
#     "X":   ("Ω",    1.0),
#     "B":   ("S",    1.0),
#     "Rdc": ("Ω",    1.0),
#     "σ":   ("S/m",  1.0),
#     "ε":   ("",     1.0),
# }

# # How the Hioki sends the values when a parameter is set to OFF:
# #   False -> OFF parameters are NOT sent (values come only for the active
# #            parameters, in order)  <- normal for the IM3536
# #   True  -> every slot is sent, even the OFF ones
# OFF_SLOTS_IN_OUTPUT = False

# GRAPH_CHOICES = ["Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4"]


# import math

# _BASE_UNIT = {
#     "Z": "Ω", "Y": "S", "θ": "°", "Cs": "F", "Cp": "F", "D": "", "Ls": "H",
#     "Lp": "H", "Q": "", "Rs": "Ω", "Rp": "Ω", "G": "S", "X": "Ω", "B": "S",
#     "Rdc": "Ω", "σ": "S/m", "ε": "",
# }
# _PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


# def format_engineering(raw, name, digits=6):
#     """raw = value exactly as sent by the Hioki (base SI units)."""
#     unit = _BASE_UNIT.get(name, "")
#     if raw != raw:
#         return "--"
#     if abs(raw) >= 9e37:
#         return "OVER"
#     if raw == 0:
#         return f"{0:.{digits - 1}f} {unit}".strip()

#     exp = max(-15, min(9, int(math.floor(math.log10(abs(raw)) / 3)) * 3))

#     for _ in range(2):
#         scaled = raw / (10 ** exp)
#         decimals = max(0, digits - len(str(int(abs(scaled)))))
#         text = f"{scaled:.{decimals}f}"
#         if abs(float(text)) >= 1000 and exp < 9:
#             exp += 3
#         else:
#             break

#     return f"{text} {_PREFIX[exp]}{unit}".strip()

# def unit_of(name):
#     return PARAM_UNITS.get(name, ("", 1.0))


# def label_of(name):
#     unit = unit_of(name)[0]
#     return f"{name} ({unit})" if unit else name


# def apply_theme(root, style):

#     try:
#         style.theme_use("clam")
#     except Exception:
#         pass

#     root.configure(bg=PAGE)

#     style.configure(".", background=PAGE, foreground=TEXT, font=FONT)
#     style.configure("TFrame", background=PAGE)
#     style.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)

#     # cards
#     style.configure(
#         "TLabelframe", background=CARD, bordercolor=BORDER,
#         lightcolor=BORDER, darkcolor=BORDER, relief="solid", borderwidth=1
#     )
#     style.configure(
#         "TLabelframe.Label", background=CARD, foreground=HEADER,
#         font=("Segoe UI", 10, "bold")
#     )

#     # buttons
#     def button(name, bg, hover, fg="white"):
#         style.configure(
#             name, background=bg, foreground=fg, font=FONT_BOLD,
#             padding=(14, 6), borderwidth=0, focuscolor=bg, relief="flat"
#         )
#         style.map(
#             name,
#             background=[("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)],
#             foreground=[("disabled", DISABLED_FG)]
#         )

#     button("TButton", GREY, GREY_HV, fg=TEXT)
#     button("Primary.TButton", BLUE, BLUE_HV)
#     button("Green.TButton", GREEN, GREEN_HV)      # Start
#     button("Red.TButton", RED, RED_HV)            # Stop

#     # inputs
#     style.configure(
#         "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
#         lightcolor=BORDER, darkcolor=BORDER, padding=4
#     )
#     style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])

#     style.configure(
#         "TCombobox", fieldbackground="#ffffff", background=GREY,
#         bordercolor=BORDER, arrowcolor=TEXT, padding=4
#     )
#     style.map(
#         "TCombobox",
#         fieldbackground=[("readonly", "#ffffff")],
#         bordercolor=[("focus", BLUE)]
#     )

#     # radio buttons (graph style)
#     style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
#     style.map("TRadiobutton", background=[("active", CARD)])

#     # live value read-outs
#     style.configure(
#         "Value.TLabel", background=CARD, foreground=BLUE,
#         font=("Segoe UI", 13, "bold")
#     )

#     # table
#     style.configure(
#         "Treeview", background="#ffffff", fieldbackground="#ffffff",
#         foreground=TEXT, rowheight=24, bordercolor=BORDER
#     )
#     style.map(
#         "Treeview",
#         background=[("selected", "#dbe8fb")],
#         foreground=[("selected", TEXT)]
#     )
#     style.configure(
#         "Treeview.Heading", background="#e9eef5", foreground=HEADER,
#         font=FONT_BOLD, relief="flat", padding=6
#     )
#     style.map("Treeview.Heading", background=[("active", "#dde5f0")])


# # ============================================================
# # GUI
# # ============================================================

# class HiokiApp:

#     def __init__(self, root):

#         self.root = root

#         self.root.title("Hioki IM3536 - Live Measurement")
#         self.root.geometry("1100x850")

#         self.root.protocol("WM_DELETE_WINDOW", self.close)

#         # QUEUE

#         self.result_queue = queue.Queue()

#         self.worker = HiokiWorker(self.result_queue)
#         self.worker.start()

#         # GRAPH DATA  (time, gap, and one list per parameter slot 1..4)

#         self.no_data = deque(maxlen=MAX_POINTS)
#         self.time_data = deque(maxlen=MAX_POINTS)
#         self.gap_data = deque(maxlen=MAX_POINTS)
#         self.slot_data = [deque(maxlen=MAX_POINTS) for _ in range(4)]

#         # which parameters are on the graph: (left axis slot, right axis slot)
#         self.graph_slots = (0, 1)

#         # Dots = dots + line (default), Line = straight line only
#         self.graph_style = tk.StringVar(value="Dots")

#         # parameter names / mapping used by the CURRENT run
#         self.run_names = list(DEFAULT_PARAMETERS)
#         self.enabled_slots = []
#         self.slot_to_index = {}
#         self.compute_run_setup(self.run_names)

#         # TIMING

#         self.start_time = None
#         self.last_perf = None

#         self.total_readings = 0

#         self.current_measurement_interval = (
#             DEFAULT_INTERVAL_MS / 1000.0
#         )

#         self.actual_intervals = deque(maxlen=1000)

#         # LIVE STATE

#         self.live_running = False

#         self.recorder = ReadingRecorder()

#         self.excel_headers = []
#         self.excel_rows = []

#         # STYLES

#         self.style = ttk.Style()

#         try:
#             self.style.theme_use("clam")
#         except Exception:
#             pass

#         # PROFESSIONAL THEME

#         apply_theme(self.root, self.style)

#         # BUILD GUI

#         self.build_gui()

#         self.update_connection_badge()

#         # PROCESS QUEUE

#         self.root.after(1, self.process_results)

#         # GRAPH UPDATE

#         self.root.after(GRAPH_UPDATE_MS, self.update_graph)

#     # ========================================================
#     # RUN SETUP  (which value in the instrument output = which parameter)
#     # ========================================================

#     def compute_run_setup(self, names):

#         self.run_names = list(names)

#         self.enabled_slots = [
#             k for k, name in enumerate(self.run_names) if name != "OFF"
#         ]

#         self.slot_to_index = {}

#         for position, slot in enumerate(self.enabled_slots):
#             self.slot_to_index[slot] = slot if OFF_SLOTS_IN_OUTPUT else position

#     def graph_problem(self, names, a, b):
#         """Return a message if the chosen graph parameters can't be drawn."""
#         if a == b:
#             return "Choose two different parameters for the graph."
#         if names[a] == "OFF" or names[b] == "OFF":
#             return (
#                 "A parameter that is set to OFF cannot be drawn.\n"
#                 "Choose parameters that are not OFF."
#             )
#         return None

#     # ========================================================
#     # AXIS TICK TEXT  (same style as the instrument: -594.663 nF)
#     # ========================================================

#     def tick_text(self, side):
#         """Tick label maker for the left or right Y axis.
#         It reads the CURRENT parameter, so it follows what you choose."""

#         def fmt(value, _pos=None):
#             a, b = self.graph_slots
#             name = self.run_names[a if side == "left" else b]
#             # the axis holds shown units (nF ...) -> back to the raw SI value
#             return format_engineering(value / unit_of(name)[1], name)

#         return fmt

#     # ========================================================
#     # BUILD GUI
#     # ========================================================

#     def build_gui(self):

#         # ---------------- HEADER BAR ----------------

#         header = tk.Frame(self.root, bg=HEADER)
#         header.pack(fill="x")

#         tk.Label(
#             header,
#             text="Hioki IM3536  |  Live Measurement",
#             bg=HEADER, fg=HEADER_TXT,
#             font=("Segoe UI", 14, "bold"),
#             padx=16, pady=10
#         ).pack(side="left")

#         row1 = ttk.Frame(self.root)
#         row1.pack(fill="x", padx=12, pady=(12, 6))

#         row1.columnconfigure(0, weight=3, uniform="row1")
#         row1.columnconfigure(1, weight=2, uniform="row1")

#         # ---------------- CONTROLS ----------------

#         control_frame = ttk.LabelFrame(
#             row1,
#             text="Hioki IM3536 Controls",
#             padding=10
#         )

#         control_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

#         control_frame.columnconfigure(5, weight=1)

#         # Frequency

#         ttk.Label(
#             control_frame, text="Frequency (kHz):"
#         ).grid(row=0, column=0, padx=5, pady=5, sticky="w")

#         self.frequency_entry = ttk.Entry(control_frame, width=12)
#         self.frequency_entry.insert(0, f"{DEFAULT_FREQUENCY_KHZ:.2f}")
#         self.frequency_entry.grid(row=0, column=1, padx=5, pady=5)

#         self.set_frequency_button = ttk.Button(
#             control_frame,
#             text="Set Frequency",
#             command=self.set_frequency,
#             style="Primary.TButton"
#         )
#         self.set_frequency_button.grid(row=0, column=2, padx=5, pady=5)

#         # Connection badge (right side)

#         self.connection_badge = tk.Label(
#             control_frame,
#             text="● Disconnected",
#             bg=BADGE_RED,
#             fg="white",
#             font=("Segoe UI", 10, "bold"),
#             padx=14,
#             pady=4
#         )
#         self.connection_badge.grid(
#             row=0, column=5, padx=5, pady=5, sticky="e"
#         )

#         # Interval + buttons

#         ttk.Label(
#             control_frame, text="Time Interval (ms):"
#         ).grid(row=1, column=0, padx=5, pady=5, sticky="w")

#         self.interval_entry = ttk.Entry(control_frame, width=12)
#         self.interval_entry.insert(0, str(DEFAULT_INTERVAL_MS))
#         self.interval_entry.grid(row=1, column=1, padx=5, pady=5)

#         self.reset_button = ttk.Button(
#             control_frame, text="↺  Reset", command=self.reset
#         )
#         self.reset_button.grid(row=1, column=2, padx=5, pady=5)

#         self.start_button = ttk.Button(
#             control_frame,
#             text=START_TEXT,
#             command=self.start_live,
#             style="Green.TButton"
#         )
#         self.start_button.grid(row=1, column=3, padx=5, pady=5)

#         self.stop_button = ttk.Button(
#             control_frame,
#             text=STOP_TEXT,
#             command=self.stop_live,
#             style="Red.TButton"
#         )
#         self.stop_button.grid(row=1, column=4, padx=5, pady=5)

#         # Connection text + status

#         self.connection_label = ttk.Label(
#             control_frame, text="Connection: Checking..."
#         )
#         self.connection_label.grid(
#             row=2, column=0, columnspan=3, padx=5, pady=5, sticky="w"
#         )

#         self.status_label = ttk.Label(
#             control_frame, text="Status: Ready"
#         )
#         self.status_label.grid(
#             row=2, column=3, columnspan=3, padx=5, pady=5, sticky="w"
#         )

#         # ---------------- PARAMETERS ----------------

#         parameter_frame = ttk.LabelFrame(
#             row1,
#             text="Measurement Parameters",
#             padding=10
#         )

#         parameter_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

#         self.parameter_boxes = []

#         for i in range(4):

#             ttk.Label(
#                 parameter_frame, text=f"Parameter {i + 1}:"
#             ).grid(
#                 row=i // 2,
#                 column=(i % 2) * 2,
#                 padx=5, pady=8, sticky="w"
#             )

#             combo = ttk.Combobox(
#                 parameter_frame,
#                 values=PARAMETERS,
#                 state="readonly",
#                 width=12
#             )

#             combo.set(DEFAULT_PARAMETERS[i])

#             combo.grid(
#                 row=i // 2,
#                 column=(i % 2) * 2 + 1,
#                 padx=5, pady=8
#             )

#             combo.bind(
#                 "<<ComboboxSelected>>",
#                 lambda event, number=i + 1:
#                 self.parameter_changed(number)
#             )

#             self.parameter_boxes.append(combo)

#         # which two parameters are drawn on the graph
#         self.graph_left_var = tk.StringVar(value=GRAPH_CHOICES[0])
#         self.graph_right_var = tk.StringVar(value=GRAPH_CHOICES[1])

#         ttk.Label(
#             parameter_frame, text="Graph left axis:"
#         ).grid(row=2, column=0, padx=5, pady=8, sticky="w")

#         left_box = ttk.Combobox(
#             parameter_frame, textvariable=self.graph_left_var,
#             values=GRAPH_CHOICES, state="readonly", width=12
#         )
#         left_box.grid(row=2, column=1, padx=5, pady=8)
#         left_box.bind("<<ComboboxSelected>>", self.graph_selection_changed)

#         ttk.Label(
#             parameter_frame, text="Graph right axis:"
#         ).grid(row=2, column=2, padx=5, pady=8, sticky="w")

#         right_box = ttk.Combobox(
#             parameter_frame, textvariable=self.graph_right_var,
#             values=GRAPH_CHOICES, state="readonly", width=12
#         )
#         right_box.grid(row=2, column=3, padx=5, pady=8)
#         right_box.bind("<<ComboboxSelected>>", self.graph_selection_changed)

#         row2 = ttk.Frame(self.root)
#         row2.pack(fill="x", padx=12, pady=6)

#         row2.columnconfigure(0, weight=1, uniform="row2")
#         row2.columnconfigure(1, weight=1, uniform="row2")

#         # ---------------- ACTUAL TIMING ----------------

#         timing_frame = ttk.LabelFrame(
#             row2,
#             text="Actual Measurement Timing",
#             padding=10
#         )

#         timing_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

#         self.actual_interval_label = ttk.Label(
#             timing_frame, text="Actual Interval: -- ms"
#         )
#         self.actual_interval_label.grid(row=0, column=0, padx=15, pady=5)

#         self.actual_rate_label = ttk.Label(
#             timing_frame, text="Actual Rate: -- readings/sec"
#         )
#         self.actual_rate_label.grid(row=0, column=1, padx=15, pady=5)

#         self.total_readings_label = ttk.Label(
#             timing_frame, text="Total Readings: 0"
#         )
#         self.total_readings_label.grid(row=0, column=2, padx=15, pady=5)

#         # ---------------- LIVE MEASUREMENT ----------------

#         live_frame = ttk.LabelFrame(
#             row2,
#             text="Live Measurement (graph parameters)",
#             padding=10
#         )

#         live_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

#         self.value1_label = ttk.Label(live_frame, text="--", style="Value.TLabel")
#         self.value1_label.grid(row=0, column=0, padx=20, pady=5)

#         self.value2_label = ttk.Label(live_frame, text="--", style="Value.TLabel")
#         self.value2_label.grid(row=0, column=1, padx=20, pady=5)

#         # ====================================================
#         # RECENT READINGS  (all 4 parameter slots)
#         # ====================================================

#         readings_frame = ttk.LabelFrame(
#             self.root,
#             text="Recent Readings",
#             padding=5
#         )

#         readings_frame.pack(fill="x", padx=12, pady=6)

#         columns = ("no", "time", "gap", "p1", "p2", "p3", "p4")

#         self.readings_tree = ttk.Treeview(
#             readings_frame,
#             columns=columns,
#             show="headings",
#             height=6
#         )

#         self.readings_tree.heading("no", text="No.")
#         self.readings_tree.heading("time", text="Time (ms)")
#         self.readings_tree.heading("gap", text="Actual Gap (ms)")

#         self.readings_tree.column("no", width=60, anchor="center")
#         self.readings_tree.column("time", width=120, anchor="center")
#         self.readings_tree.column("gap", width=120, anchor="center")

#         for k in range(4):
#             self.readings_tree.column(f"p{k + 1}", width=160, anchor="center")

#         self.update_table_headings()

#         self.readings_tree.tag_configure("odd", background="#f5f8fc")
#         self.readings_tree.tag_configure("even", background="#ffffff")

#         self.readings_tree.pack(fill="x", padx=5, pady=5)

#         # ====================================================
#         # GRAPH  (ONE plot: left Y axis and right Y axis)
#         # ====================================================

#         graph_frame = ttk.LabelFrame(
#             self.root,
#             text="Live Graph",
#             padding=5
#         )

#         graph_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

#         # ---- graph style option: Dots / Line ----
#         style_bar = tk.Frame(graph_frame, bg=CARD)
#         style_bar.pack(fill="x", padx=5, pady=(0, 4))

#         tk.Label(
#             style_bar, text="Graph style:", bg=CARD, fg=TEXT, font=FONT_BOLD
#         ).pack(side="left")

#         ttk.Radiobutton(
#             style_bar, text="Dots", value="Dots",
#             variable=self.graph_style, command=self.apply_graph_style,
#         ).pack(side="left", padx=(10, 4))

#         ttk.Radiobutton(
#             style_bar, text="Line", value="Line",
#             variable=self.graph_style, command=self.apply_graph_style,
#         ).pack(side="left", padx=4)

#         self.figure = Figure(
#             figsize=(10, 4.5),
#             dpi=100,
#             constrained_layout=True
#         )

#         self.ax = self.figure.add_subplot(111)     # LEFT  Y axis
#         self.ax2 = self.ax.twinx()                 # RIGHT Y axis

#         self.ax.set_title(
#             "Live readings", fontsize=12, fontweight="bold", color=HEADER
#         )
#         self.ax.set_xlabel("Time (ms)")

#         self.ax.grid(True, color="#d5dde8", linestyle="--", linewidth=0.7)

#         for spine in list(self.ax.spines.values()) + list(self.ax2.spines.values()):
#             spine.set_color(BORDER)

#         self.ax.tick_params(axis="y", colors=CS_COLOR)
#         self.ax2.tick_params(axis="y", colors=CP_COLOR)

#         self.line1, = self.ax.plot(
#             [], [], color=CS_COLOR, marker="o",
#             markersize=4, linewidth=1.3, label="Parameter 1"
#         )

#         self.line2, = self.ax2.plot(
#             [], [], color=CP_COLOR, marker="o",
#             markersize=4, linewidth=1.3, label="Parameter 2"
#         )

#         # many ticks, written like the instrument: 3 digits . 3 digits + unit
#         for axis in (self.ax, self.ax2):
#             axis.yaxis.set_major_locator(MaxNLocator(nbins=14))

#         self.ax.yaxis.set_major_formatter(FuncFormatter(self.tick_text("left")))
#         self.ax2.yaxis.set_major_formatter(FuncFormatter(self.tick_text("right")))

#         # X axis (time in ms): more ticks, 3 digits after the point
#         self.ax.xaxis.set_major_locator(MaxNLocator(nbins=20))
#         self.ax.xaxis.set_major_formatter(FormatStrFormatter("%.3f"))

#         self.apply_graph_labels()

#         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)

#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # HOVER TOOLTIP (on the top axis so no line hides it)

#         self.hover = self.ax2.annotate(
#             "",
#             xy=(0, 0),
#             xytext=(18, 18),
#             textcoords="offset points",
#             bbox=dict(boxstyle="round", fc="yellow", alpha=0.95),
#             arrowprops=dict(arrowstyle="->"),
#             zorder=10
#         )

#         self.hover.set_visible(False)

#         self.canvas.mpl_connect("motion_notify_event", self.on_hover)
#         self.canvas.mpl_connect("button_press_event", self.on_hover)

#     # ========================================================
#     # TABLE HEADINGS
#     # ========================================================

#     def update_table_headings(self):

#         for k in range(4):

#             name = self.run_names[k]

#             if name == "OFF":
#                 text = f"P{k + 1}: OFF"
#             else:
#                 text = f"P{k + 1}: {label_of(name)}"

#             self.readings_tree.heading(f"p{k + 1}", text=text)

#     # ========================================================
#     # GRAPH LABELS / STYLE / SELECTION
#     # ========================================================

#     def apply_graph_labels(self):
#         """Axis names, legend and colours follow the two chosen parameters."""
#         a, b = self.graph_slots

#         name_a = self.run_names[a]
#         name_b = self.run_names[b]

#         self.ax.set_ylabel(label_of(name_a), color=CS_COLOR)
#         self.ax2.set_ylabel(label_of(name_b), color=CP_COLOR)

#         self.line1.set_label(name_a)
#         self.line2.set_label(name_b)

#         self.update_legend()

#     def update_legend(self):
#         """One legend showing both lines."""
#         self.ax2.legend(handles=[self.line1, self.line2], loc="best")

#     def apply_graph_style(self):
#         """Dots = dots + line (current look). Line = straight line only."""
#         if self.graph_style.get() == "Dots":
#             for line in (self.line1, self.line2):
#                 line.set_marker("o")
#                 line.set_markersize(4)
#                 line.set_linewidth(1.3)
#         else:
#             for line in (self.line1, self.line2):
#                 line.set_marker("None")
#                 line.set_linewidth(1.8)

#         self.canvas.draw_idle()

#     def graph_selection_changed(self, event=None):
#         """User picked other parameters for the left / right axis."""
#         a = GRAPH_CHOICES.index(self.graph_left_var.get())
#         b = GRAPH_CHOICES.index(self.graph_right_var.get())

#         names = [box.get() for box in self.parameter_boxes]

#         problem = self.graph_problem(names, a, b)

#         if problem:
#             messagebox.showwarning("Graph parameters", problem)

#             # put the old choice back
#             self.graph_left_var.set(GRAPH_CHOICES[self.graph_slots[0]])
#             self.graph_right_var.set(GRAPH_CHOICES[self.graph_slots[1]])
#             return

#         self.graph_slots = (a, b)

#         self.hover.set_visible(False)

#         self.apply_graph_labels()
#         self.update_graph(reschedule=False)

#     # ========================================================
#     # CONNECTION BADGE (green = connected, red = disconnected)
#     # ========================================================

#     def update_connection_badge(self):

#         try:

#             if get_status().get("Hioki"):

#                 self.connection_badge.config(
#                     text="● Connected",
#                     bg=BADGE_GREEN
#                 )

#             else:

#                 self.connection_badge.config(
#                     text="● Disconnected",
#                     bg=BADGE_RED
#                 )

#             self.root.after(500, self.update_connection_badge)

#         except tk.TclError:
#             pass

#     # ========================================================
#     # HOVER TOOLTIP
#     # ========================================================

#     def on_hover(self, event):

#         if (
#             event.inaxes not in (self.ax, self.ax2)
#             or event.x is None
#             or not self.time_data
#         ):

#             if self.hover.get_visible():
#                 self.hover.set_visible(False)
#                 self.canvas.draw_idle()

#             return

#         a, b = self.graph_slots

#         name_a = self.run_names[a]
#         name_b = self.run_names[b]

#         scale_a = unit_of(name_a)[1]
#         scale_b = unit_of(name_b)[1]

#         x = np.array(self.time_data, dtype=float)

#         y1 = np.array(self.slot_data[a], dtype=float) * scale_a
#         y2 = np.array(self.slot_data[b], dtype=float) * scale_b

#         # left value measured on the LEFT axis, right value on the RIGHT axis
#         p1 = self.ax.transData.transform(np.column_stack((x, y1)))
#         p2 = self.ax2.transData.transform(np.column_stack((x, y2)))

#         d1 = np.hypot(p1[:, 0] - event.x, p1[:, 1] - event.y)
#         d2 = np.hypot(p2[:, 0] - event.x, p2[:, 1] - event.y)

#         # missing readings (NaN) can never be the nearest point
#         d1 = np.where(np.isnan(d1), np.inf, d1)
#         d2 = np.where(np.isnan(d2), np.inf, d2)

#         i1 = int(np.argmin(d1))
#         i2 = int(np.argmin(d2))

#         if d1[i1] <= d2[i2]:
#             i = i1
#             dist = d1[i1]
#             pixel = p1[i]
#         else:
#             i = i2
#             dist = d2[i2]
#             pixel = p2[i]

#         if not np.isfinite(dist) or dist > HOVER_PIXELS:

#             if self.hover.get_visible():
#                 self.hover.set_visible(False)
#                 self.canvas.draw_idle()

#             return

#         gap = self.gap_data[i]

#         gap_text = (
#             f"{gap:.3f} ms"
#             if self.no_data[i] > 1
#             else "-- (first reading)"
#         )

#         def fmt(value, name):
#             if np.isnan(value):
#                 return "--"
#             return format_engineering(value / unit_of(name)[1], name)

#         # the tooltip lives on the right axis, so convert the point to its coordinates
#         anchor = self.ax2.transData.inverted().transform(pixel)
#         self.hover.xy = (anchor[0], anchor[1])

#         self.hover.set_text(
#             f"Reading #{self.no_data[i]}\n"
#             f"Time = {x[i]:.3f} ms\n"
#             f"Gap from previous = {gap_text}\n"
#             f"{name_a} = {fmt(y1[i], name_a)}\n"
#             f"{name_b} = {fmt(y2[i], name_b)}"
#         )

#         self.hover.set_visible(True)
#         self.canvas.draw_idle()

#     # ========================================================
#     # SET FREQUENCY
#     # ========================================================

#     def set_frequency(self):

#         try:

#             frequency = float(self.frequency_entry.get())

#             if frequency <= 0:
#                 raise ValueError

#         except ValueError:

#             messagebox.showerror(
#                 "Invalid Frequency",
#                 "Please enter a valid frequency in kHz."
#             )

#             return

#         self.worker.command_queue.put(("frequency", frequency))

#         self.status_label.config(
#             text=f"Status: Setting frequency to {frequency:.3f} kHz..."
#         )

#     # ========================================================
#     # PARAMETER CHANGED
#     # ========================================================

#     def parameter_changed(self, parameter_no):

#         parameter = self.parameter_boxes[parameter_no - 1].get()

#         self.worker.command_queue.put(
#             ("parameter", parameter_no, parameter)
#         )

#         self.status_label.config(
#             text=f"Status: Setting Parameter {parameter_no} = {parameter}"
#         )

#     # ========================================================
#     # RESET
#     # ========================================================

#     def reset(self):

#         if self.live_running:
#             self.stop_live()

#         self.status_label.config(text="Status: Resetting Hioki...")

#         self.worker.command_queue.put(("reset",))

#     # ========================================================
#     # START LIVE
#     # ========================================================

#     def start_live(self):

#         if self.live_running:
#             return

#         # READ INTERVAL

#         try:

#             interval_ms = float(self.interval_entry.get())

#             if interval_ms < 1:

#                 messagebox.showerror(
#                     "Invalid Interval",
#                     "Minimum interval is 1 ms."
#                 )

#                 return

#         except ValueError:

#             messagebox.showerror(
#                 "Invalid Interval",
#                 "Please enter a valid interval in ms."
#             )

#             return

#         # CHECK THE TWO GRAPH PARAMETERS

#         names = [box.get() for box in self.parameter_boxes]

#         a = GRAPH_CHOICES.index(self.graph_left_var.get())
#         b = GRAPH_CHOICES.index(self.graph_right_var.get())

#         problem = self.graph_problem(names, a, b)

#         if problem:
#             messagebox.showerror("Graph parameters", problem)
#             return

#         self.graph_slots = (a, b)

#         self.current_measurement_interval = interval_ms / 1000.0

#         # CLEAR OLD DATA

#         self.no_data.clear()
#         self.time_data.clear()
#         self.gap_data.clear()

#         for data in self.slot_data:
#             data.clear()

#         self.actual_intervals.clear()

#         # RESET TIMING

#         self.start_time = None
#         self.last_perf = None

#         self.total_readings = 0

#         self.actual_interval_label.config(text="Average Interval: -- ms")
#         self.actual_rate_label.config(text="Average Rate: -- readings/sec")
#         self.total_readings_label.config(text="Total Readings: 0")

#         self.value1_label.config(text="--")
#         self.value2_label.config(text="--")

#         # CLEAR TABLE

#         for item in self.readings_tree.get_children():
#             self.readings_tree.delete(item)

#         # PARAMETER NAMES FOR THIS RUN

#         self.compute_run_setup(names)

#         self.update_table_headings()
#         self.apply_graph_labels()

#         self.ax.set_title(
#             f"Live readings — one reading every {interval_ms:g} ms",
#             fontsize=12, fontweight="bold", color=HEADER
#         )

#         self.hover.set_visible(False)

#         self.line1.set_data([], [])
#         self.line2.set_data([], [])

#         self.ax.relim()
#         self.ax.autoscale_view()
#         self.ax2.relim()
#         self.ax2.autoscale_view()

#         self.canvas.draw_idle()

#         # SEND INTERVAL TO WORKER

#         self.worker.command_queue.put(
#             ("set_measurement_interval", self.current_measurement_interval)
#         )

#         self.status_label.config(
#             text=(
#                 f"Status: Starting live measurement "
#                 f"(one reading every {interval_ms:g} ms)..."
#             )
#         )

#         # START RECORDING  (every active parameter, not only the graph ones)

#         self.excel_headers = (
#             ["No.", "Time (ms)", "Gap (ms)", "Frequency (kHz)"]
#             + [label_of(names[k]) for k in self.enabled_slots]
#         )

#         self.excel_rows = []

#         self.recorder.start(
#             ["No.", "Time (ms)", "Gap (ms)", "Frequency (kHz)"]
#             + [f"Value {k + 1} ({names[k]})" for k in self.enabled_slots]
#         )

#         self.live_running = True

#         self.worker.command_queue.put(("start",))

#     # ========================================================
#     # STOP LIVE
#     # ========================================================

#     def stop_live(self):

#         self.worker.command_queue.put(("stop",))

#         self.live_running = False

#         self.status_label.config(
#             text="Status: Stopping live measurement..."
#         )

#         self.start_button.config(style="Green.TButton")

#     # ========================================================
#     # PROCESS WORKER RESULTS
#     # ========================================================

#     def process_results(self):

#         try:

#             while True:

#                 result = self.result_queue.get_nowait()

#                 result_type = result[0]

#                 # CONNECTION

#                 if result_type == "connection":

#                     connected = result[1]
#                     message = result[2]

#                     if connected:

#                         self.connection_label.config(
#                             text="Connection: Hioki Connected",
#                             foreground="green"
#                         )

#                         self.status_label.config(
#                             text="Status: Connected - " + message
#                         )

#                     else:

#                         self.connection_label.config(
#                             text="Connection: Not Connected",
#                             foreground="red"
#                         )

#                         if not self.live_running:

#                             self.status_label.config(
#                                 text="Status: " + str(message)
#                             )

#                 # RESET COMPLETE

#                 elif result_type == "reset_done":

#                     self.status_label.config(
#                         text="Status: Reset complete. Ready."
#                     )

#                 # FREQUENCY

#                 elif result_type == "frequency_set":

#                     frequency = result[1]

#                     self.status_label.config(
#                         text=f"Status: Frequency set to {frequency:.3f} kHz"
#                     )

#                 # PARAMETER

#                 elif result_type == "parameter_set":

#                     parameter_no = result[1]
#                     parameter = result[2]

#                     self.status_label.config(
#                         text=f"Status: Parameter {parameter_no} = {parameter}"
#                     )

#                 # INTERVAL

#                 elif result_type == "interval_set":

#                     pass

#                 # LIVE STARTED

#                 elif result_type == "live_started":

#                     self.status_label.config(
#                         text=(
#                             "Status: Hioki automatic "
#                             "measurement output started..."
#                         )
#                     )

#                 # LIVE START FAILED

#                 elif result_type == "live_start_failed":

#                     error = result[1]

#                     self.recorder.finish()

#                     self.live_running = False

#                     self.start_button.config(style="Green.TButton")

#                     self.status_label.config(text="Status: Start failed")

#                     messagebox.showerror("Live Start Failed", error)

#                 # LIVE STOPPED

#                 elif result_type == "live_stopped":

#                     self.live_running = False

#                     self.start_button.config(style="Green.TButton")

#                     self.status_label.config(
#                         text="Status: Live measurement stopped."
#                     )

#                     self.save_run_file()

#                 # REAL MEASUREMENT  (a list with up to 4 values)

#                 elif result_type == "measurement":

#                     timestamp = result[1]
#                     values = result[2]

#                     self.handle_measurement(timestamp, values)

#                 # ERROR

#                 elif result_type == "error":

#                     error_message = result[1]

#                     self.live_running = False

#                     self.start_button.config(style="Green.TButton")

#                     self.status_label.config(text="Status: Error")

#                     messagebox.showerror("Hioki Error", error_message)

#                     self.save_run_file()

#         except queue.Empty:
#             pass

#         self.root.after(10, self.process_results)

#     # ========================================================
#     # HANDLE REAL MEASUREMENT
#     # ========================================================

#     def handle_measurement(self, timestamp, values):

#         # not enough numbers for the active parameters -> not a real reading
#         if self.slot_to_index:
#             needed = max(self.slot_to_index.values()) + 1
#             if len(values) < needed:
#                 return

#         # FIRST REAL READING

#         if self.start_time is None:

#             self.start_time = timestamp
#             self.last_perf = timestamp

#             self.live_running = True

#             self.start_button.config(style="Green.TButton")

#             self.status_label.config(
#                 text="Status: LIVE - receiving real Hioki measurements"
#             )

#         # ACTUAL GAP

#         actual_gap_ms = (timestamp - self.last_perf) * 1000.0

#         self.last_perf = timestamp

#         self.actual_intervals.append(actual_gap_ms)

#         # ACTUAL ELAPSED TIME

#         elapsed_ms = (timestamp - self.start_time) * 1000.0

#         # RAW VALUE OF EACH PARAMETER SLOT (NaN = not measured / OFF)

#         raw = [float("nan")] * 4

#         for slot, index in self.slot_to_index.items():
#             if index < len(values):
#                 raw[slot] = values[index]

#         scaled = [
#             raw[k] * unit_of(self.run_names[k])[1] for k in range(4)
#         ]

#         # SAVE EVERY ACCEPTED READING

#         self.total_readings += 1

#         self.no_data.append(self.total_readings)
#         self.time_data.append(elapsed_ms)
#         self.gap_data.append(actual_gap_ms)

#         for k in range(4):
#             self.slot_data[k].append(raw[k])

#         # AUTO SAVE CSV (raw instrument values)

#         self.recorder.add(
#             [
#                 self.total_readings,
#                 round(elapsed_ms, 3),
#                 round(actual_gap_ms, 3),
#                 self.worker.frequency_khz,
#             ]
#             + [raw[k] for k in self.enabled_slots]
#         )

#         # EXCEL ROW (shown units)

#         self.excel_rows.append(
#             [
#                 self.total_readings,
#                 round(elapsed_ms, 3),
#                 round(actual_gap_ms, 3),
#                 self.worker.frequency_khz,
#             ]
#             + [scaled[k] for k in self.enabled_slots]
#         )

#         # LIVE VALUE DISPLAY (the two parameters on the graph)

#         a, b = self.graph_slots

#         for label, slot in ((self.value1_label, a), (self.value2_label, b)):

#             name = self.run_names[slot]

#             label.config(
#                 text=f"{name}: {format_engineering(raw[slot], name)}"
#             )

#         # TIMING DISPLAY

#         if self.total_readings > 1 and elapsed_ms > 0:

#             avg_gap_ms = elapsed_ms / (self.total_readings - 1)
#             avg_rate = 1000.0 / avg_gap_ms

#             self.actual_interval_label.config(
#                 text=f"Average Interval: {avg_gap_ms:.3f} ms"
#             )

#             self.actual_rate_label.config(
#                 text=f"Average Rate: {avg_rate:.2f} readings/sec"
#             )

#         # TOTAL READINGS

#         self.total_readings_label.config(
#             text=f"Total Readings: {self.total_readings}"
#         )

#         # RECENT READINGS (all 4 slots)

#         def cell(value):
#             return "--" if value != value else f"{value:.6g}"

#         self.readings_tree.insert(
#             "",
#             "end",
#             values=(
#                 self.total_readings,
#                 f"{elapsed_ms:.3f}",
#                 f"{actual_gap_ms:.3f}",
#                 cell(scaled[0]),
#                 cell(scaled[1]),
#                 cell(scaled[2]),
#                 cell(scaled[3]),
#             ),
#             tags=("odd" if self.total_readings % 2 else "even",)
#         )

#         children = self.readings_tree.get_children()

#         if len(children) > 100:
#             self.readings_tree.delete(children[0])

#         # SCROLL TO NEWEST READING

#         children = self.readings_tree.get_children()

#         if children:
#             self.readings_tree.see(children[-1])

#     # ========================================================
#     # UPDATE GRAPH
#     # ========================================================

#     def update_graph(self, reschedule=True):
#         if self.time_data:
#             a, b = self.graph_slots

#             scale_a = unit_of(self.run_names[a])[1]
#             scale_b = unit_of(self.run_names[b])[1]

#             # Keep all readings in memory, but draw at most 2500 points.
#             x_all = np.asarray(self.time_data, dtype=float)
#             y1_all = np.asarray(self.slot_data[a], dtype=float) * scale_a
#             y2_all = np.asarray(self.slot_data[b], dtype=float) * scale_b

#             step = max(1, len(x_all) // 2500)
#             x = x_all[::step]
#             y1 = y1_all[::step]
#             y2 = y2_all[::step]

#             # Always include the newest reading.
#             if x[-1] != x_all[-1]:
#                 x = np.append(x, x_all[-1])
#                 y1 = np.append(y1, y1_all[-1])
#                 y2 = np.append(y2, y2_all[-1])

#             self.line1.set_data(x, y1)
#             self.line2.set_data(x, y2)

#             self.ax.relim()
#             self.ax.autoscale_view()
#             self.ax2.relim()
#             self.ax2.autoscale_view()

#             self.canvas.draw_idle()

#         if reschedule:
#             self.root.after(GRAPH_UPDATE_MS, self.update_graph)

#     # ========================================================
#     # SAVE POPUP
#     # ========================================================

#     def save_run_file(self):

#         path = self.recorder.finish()

#         # EXCEL

#         excel_path = None

#         if self.excel_rows:

#             try:

#                 excel_path = save_excel(
#                     self.excel_headers,
#                     self.excel_rows,
#                     csv_path=path
#                 )

#             except Exception as e:

#                 messagebox.showerror(
#                     "Excel Save Error",
#                     f"Could not save the Excel file:\n{e}\n\n"
#                     f"(If the file is open in Excel, close it. "
#                     f"If openpyxl is missing: pip install openpyxl)"
#                 )

#             self.excel_rows = []

#         if path or excel_path:

#             lines = []

#             if excel_path:
#                 lines.append(f"Excel: {excel_path.name}")

#             if path:
#                 lines.append(f"CSV: {path.name}")

#             location = (excel_path or path).parent

#             self.root.after(
#                 50,
#                 lambda: messagebox.showinfo(
#                     "Saved",
#                     "Data saved successfully:\n\n"
#                     + "\n".join(lines)
#                     + f"\n\nLocation: {location}",
#                     parent=self.root
#                 )
#             )

#     # ========================================================
#     # CLOSE
#     # ========================================================

#     def close(self):

#         csv_path = self.recorder.finish()

#         # DO NOT LOSE UNSAVED DATA

#         if self.excel_rows:

#             try:

#                 save_excel(
#                     self.excel_headers,
#                     self.excel_rows,
#                     csv_path=csv_path
#                 )

#             except Exception:
#                 pass

#             self.excel_rows = []

#         try:
#             self.worker.shutdown()
#         except Exception:
#             pass

#         try:
#             self.root.destroy()
#         except Exception:
#             pass


# # ============================================================
# # MAIN
# # ============================================================

# if __name__ == "__main__":

#     start_monitor()

#     root = tk.Tk()

#     app = HiokiApp(root)

#     root.mainloop()
#     close_all()


import tkinter as tk
from tkinter import ttk, messagebox

import queue
import time

import numpy as np

from collections import deque

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import ScalarFormatter, FuncFormatter, MaxNLocator

from auto_save import ReadingRecorder

from hioki_functionality import (
    HiokiWorker,
    save_excel,
    get_status,
    start_monitor,
    close_all,
    DEFAULT_FREQUENCY_KHZ,
    DEFAULT_INTERVAL_MS,
    PARAMETERS,
    DEFAULT_PARAMETERS,
    MAX_POINTS,
    HOVER_PIXELS,
    GRAPH_UPDATE_MS,
    START_TEXT,
    STOP_TEXT
)

# ============================================================
# THEME  -  soft, professional colours
# ============================================================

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

BADGE_GREEN = GREEN
BADGE_RED = RED

CS_COLOR = "#2563eb"   # blue -> LEFT  axis
CP_COLOR = "#ef4444"   # red  -> RIGHT axis

# ============================================================
# PARAMETER UNITS   name -> (unit shown, multiplier from instrument value)
# The Hioki sends base SI units. Capacitance is shown in pF,
# inductance in uH, everything else in its normal unit.
# ============================================================

PARAM_UNITS = {
    "Z":   ("Ω",    1.0),
    "Y":   ("S",    1.0),
    "θ":   ("deg",  1.0),
    "Cs":  ("nF",   1e9),
    "Cp":  ("nF",   1e9),
    "D":   ("",     1.0),
    "Ls":  ("µH",   1e6),
    "Lp":  ("µH",   1e6),
    "Q":   ("",     1.0),
    "Rs":  ("Ω",    1.0),
    "Rp":  ("Ω",    1.0),
    "G":   ("S",    1.0),
    "X":   ("Ω",    1.0),
    "B":   ("S",    1.0),
    "Rdc": ("Ω",    1.0),
    "σ":   ("S/m",  1.0),
    "ε":   ("",     1.0),
}

# How the Hioki sends the values when a parameter is set to OFF:
#   False -> OFF parameters are NOT sent (values come only for the active
#            parameters, in order)  <- normal for the IM3536
#   True  -> every slot is sent, even the OFF ones
OFF_SLOTS_IN_OUTPUT = False

GRAPH_CHOICES = ["Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4"]


import math

_BASE_UNIT = {
    "Z": "Ω", "Y": "S", "θ": "°", "Cs": "F", "Cp": "F", "D": "", "Ls": "H",
    "Lp": "H", "Q": "", "Rs": "Ω", "Rp": "Ω", "G": "S", "X": "Ω", "B": "S",
    "Rdc": "Ω", "σ": "S/m", "ε": "",
}
_PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


def format_engineering(raw, name, digits=6):
    """raw = value exactly as sent by the Hioki (base SI units)."""
    unit = _BASE_UNIT.get(name, "")
    if raw != raw:
        return "--"
    if abs(raw) >= 9e37:
        return "OVER"
    if raw == 0:
        return f"{0:.{digits - 1}f} {unit}".strip()

    exp = max(-15, min(9, int(math.floor(math.log10(abs(raw)) / 3)) * 3))

    for _ in range(2):
        scaled = raw / (10 ** exp)
        decimals = max(0, digits - len(str(int(abs(scaled)))))
        text = f"{scaled:.{decimals}f}"
        if abs(float(text)) >= 1000 and exp < 9:
            exp += 3
        else:
            break

    return f"{text} {_PREFIX[exp]}{unit}".strip()

def unit_of(name):
    return PARAM_UNITS.get(name, ("", 1.0))


def label_of(name):
    unit = unit_of(name)[0]
    return f"{name} ({unit})" if unit else name


def apply_theme(root, style):

    try:
        style.theme_use("clam")
    except Exception:
        pass

    root.configure(bg=PAGE)

    style.configure(".", background=PAGE, foreground=TEXT, font=FONT)
    style.configure("TFrame", background=PAGE)
    style.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)

    # cards
    style.configure(
        "TLabelframe", background=CARD, bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, relief="solid", borderwidth=1
    )
    style.configure(
        "TLabelframe.Label", background=CARD, foreground=HEADER,
        font=("Segoe UI", 10, "bold")
    )

    # buttons
    def button(name, bg, hover, fg="white"):
        style.configure(
            name, background=bg, foreground=fg, font=FONT_BOLD,
            padding=(14, 6), borderwidth=0, focuscolor=bg, relief="flat"
        )
        style.map(
            name,
            background=[("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)],
            foreground=[("disabled", DISABLED_FG)]
        )

    button("TButton", GREY, GREY_HV, fg=TEXT)
    button("Primary.TButton", BLUE, BLUE_HV)
    button("Green.TButton", GREEN, GREEN_HV)      # Start
    button("Red.TButton", RED, RED_HV)            # Stop

    # inputs
    style.configure(
        "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, padding=4
    )
    style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])

    style.configure(
        "TCombobox", fieldbackground="#ffffff", background=GREY,
        bordercolor=BORDER, arrowcolor=TEXT, padding=4
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#ffffff")],
        bordercolor=[("focus", BLUE)]
    )

    # radio buttons (graph style)
    style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
    style.map("TRadiobutton", background=[("active", CARD)])

    # live value read-outs
    style.configure(
        "Value.TLabel", background=CARD, foreground=BLUE,
        font=("Segoe UI", 13, "bold")
    )

    # table
    style.configure(
        "Treeview", background="#ffffff", fieldbackground="#ffffff",
        foreground=TEXT, rowheight=24, bordercolor=BORDER
    )
    style.map(
        "Treeview",
        background=[("selected", "#dbe8fb")],
        foreground=[("selected", TEXT)]
    )
    style.configure(
        "Treeview.Heading", background="#e9eef5", foreground=HEADER,
        font=FONT_BOLD, relief="flat", padding=6
    )
    style.map("Treeview.Heading", background=[("active", "#dde5f0")])


# ============================================================
# GUI
# ============================================================

class HiokiApp:

    def __init__(self, root):

        self.root = root

        self.root.title("Hioki IM3536 - Live Measurement")
        self.root.geometry("1100x850")

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        # QUEUE

        self.result_queue = queue.Queue()

        self.worker = HiokiWorker(self.result_queue)
        self.worker.start()

        # GRAPH DATA  (time, gap, and one list per parameter slot 1..4)

        self.no_data = deque(maxlen=MAX_POINTS)
        self.time_data = deque(maxlen=MAX_POINTS)
        self.gap_data = deque(maxlen=MAX_POINTS)
        self.slot_data = [deque(maxlen=MAX_POINTS) for _ in range(4)]

        # which parameters are on the graph: (left axis slot, right axis slot)
        self.graph_slots = (0, 1)

        # Dots = dots + line (default), Line = straight line only
        self.graph_style = tk.StringVar(value="Dots")

        # parameter names / mapping used by the CURRENT run
        self.run_names = list(DEFAULT_PARAMETERS)
        self.enabled_slots = []
        self.slot_to_index = {}
        self.compute_run_setup(self.run_names)

        # TIMING

        self.start_time = None
        self.last_perf = None

        self.total_readings = 0

        self.current_measurement_interval = (
            DEFAULT_INTERVAL_MS / 1000.0
        )

        self.actual_intervals = deque(maxlen=1000)

        # LIVE STATE

        self.live_running = False

        self.recorder = ReadingRecorder()

        self.excel_headers = []
        self.excel_rows = []

        # STYLES

        self.style = ttk.Style()

        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        # PROFESSIONAL THEME

        apply_theme(self.root, self.style)

        # BUILD GUI

        self.build_gui()

        self.update_connection_badge()

        # PROCESS QUEUE

        self.root.after(1, self.process_results)

        # GRAPH UPDATE

        self.root.after(GRAPH_UPDATE_MS, self.update_graph)

    # ========================================================
    # RUN SETUP  (which value in the instrument output = which parameter)
    # ========================================================

    def compute_run_setup(self, names):

        self.run_names = list(names)

        self.enabled_slots = [
            k for k, name in enumerate(self.run_names) if name != "OFF"
        ]

        self.slot_to_index = {}

        for position, slot in enumerate(self.enabled_slots):
            self.slot_to_index[slot] = slot if OFF_SLOTS_IN_OUTPUT else position

    def graph_problem(self, names, a, b):
        """Return a message if the chosen graph parameters can't be drawn."""
        if a == b:
            return "Choose two different parameters for the graph."
        if names[a] == "OFF" or names[b] == "OFF":
            return (
                "A parameter that is set to OFF cannot be drawn.\n"
                "Choose parameters that are not OFF."
            )
        return None

    # ========================================================
    # AXIS TICK TEXT  (same style as the instrument: -594.663 nF)
    # ========================================================

    def tick_text(self, side):
        """Tick label maker for the left or right Y axis.
        It reads the CURRENT parameter, so it follows what you choose."""

        def fmt(value, _pos=None):
            a, b = self.graph_slots
            name = self.run_names[a if side == "left" else b]
            # the axis holds shown units (nF ...) -> back to the raw SI value
            return format_engineering(value / unit_of(name)[1], name)

        return fmt

    # ========================================================
    # BUILD GUI
    # ========================================================

    def build_gui(self):

        # ---------------- HEADER BAR ----------------

        header = tk.Frame(self.root, bg=HEADER)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Hioki IM3536  |  Live Measurement",
            bg=HEADER, fg=HEADER_TXT,
            font=("Segoe UI", 14, "bold"),
            padx=16, pady=10
        ).pack(side="left")

        row1 = ttk.Frame(self.root)
        row1.pack(fill="x", padx=12, pady=(12, 6))

        row1.columnconfigure(0, weight=3, uniform="row1")
        row1.columnconfigure(1, weight=2, uniform="row1")

        # ---------------- CONTROLS ----------------

        control_frame = ttk.LabelFrame(
            row1,
            text="Hioki IM3536 Controls",
            padding=10
        )

        control_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        control_frame.columnconfigure(5, weight=1)

        # Frequency

        ttk.Label(
            control_frame, text="Frequency (kHz):"
        ).grid(row=0, column=0, padx=5, pady=5, sticky="w")

        self.frequency_entry = ttk.Entry(control_frame, width=12)
        self.frequency_entry.insert(0, f"{DEFAULT_FREQUENCY_KHZ:.2f}")
        self.frequency_entry.grid(row=0, column=1, padx=5, pady=5)

        self.set_frequency_button = ttk.Button(
            control_frame,
            text="Set Frequency",
            command=self.set_frequency,
            style="Primary.TButton"
        )
        self.set_frequency_button.grid(row=0, column=2, padx=5, pady=5)

        # Connection badge (right side)

        self.connection_badge = tk.Label(
            control_frame,
            text="● Disconnected",
            bg=BADGE_RED,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=4
        )
        self.connection_badge.grid(
            row=0, column=5, padx=5, pady=5, sticky="e"
        )

        # Interval + buttons

        ttk.Label(
            control_frame, text="Time Interval (ms):"
        ).grid(row=1, column=0, padx=5, pady=5, sticky="w")

        self.interval_entry = ttk.Entry(control_frame, width=12)
        self.interval_entry.insert(0, str(DEFAULT_INTERVAL_MS))
        self.interval_entry.grid(row=1, column=1, padx=5, pady=5)

        self.reset_button = ttk.Button(
            control_frame, text="↺  Reset", command=self.reset
        )
        self.reset_button.grid(row=1, column=2, padx=5, pady=5)

        self.start_button = ttk.Button(
            control_frame,
            text=START_TEXT,
            command=self.start_live,
            style="Green.TButton"
        )
        self.start_button.grid(row=1, column=3, padx=5, pady=5)

        self.stop_button = ttk.Button(
            control_frame,
            text=STOP_TEXT,
            command=self.stop_live,
            style="Red.TButton"
        )
        self.stop_button.grid(row=1, column=4, padx=5, pady=5)

        # Connection text + status

        self.connection_label = ttk.Label(
            control_frame, text="Connection: Checking..."
        )
        self.connection_label.grid(
            row=2, column=0, columnspan=3, padx=5, pady=5, sticky="w"
        )

        self.status_label = ttk.Label(
            control_frame, text="Status: Ready"
        )
        self.status_label.grid(
            row=2, column=3, columnspan=3, padx=5, pady=5, sticky="w"
        )

        # ---------------- PARAMETERS ----------------

        parameter_frame = ttk.LabelFrame(
            row1,
            text="Measurement Parameters",
            padding=10
        )

        parameter_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.parameter_boxes = []

        for i in range(4):

            ttk.Label(
                parameter_frame, text=f"Parameter {i + 1}:"
            ).grid(
                row=i // 2,
                column=(i % 2) * 2,
                padx=5, pady=8, sticky="w"
            )

            combo = ttk.Combobox(
                parameter_frame,
                values=PARAMETERS,
                state="readonly",
                width=12
            )

            combo.set(DEFAULT_PARAMETERS[i])

            combo.grid(
                row=i // 2,
                column=(i % 2) * 2 + 1,
                padx=5, pady=8
            )

            combo.bind(
                "<<ComboboxSelected>>",
                lambda event, number=i + 1:
                self.parameter_changed(number)
            )

            self.parameter_boxes.append(combo)

        # which two parameters are drawn on the graph
        self.graph_left_var = tk.StringVar(value=GRAPH_CHOICES[0])
        self.graph_right_var = tk.StringVar(value=GRAPH_CHOICES[1])

        ttk.Label(
            parameter_frame, text="Graph left axis:"
        ).grid(row=2, column=0, padx=5, pady=8, sticky="w")

        left_box = ttk.Combobox(
            parameter_frame, textvariable=self.graph_left_var,
            values=GRAPH_CHOICES, state="readonly", width=12
        )
        left_box.grid(row=2, column=1, padx=5, pady=8)
        left_box.bind("<<ComboboxSelected>>", self.graph_selection_changed)

        ttk.Label(
            parameter_frame, text="Graph right axis:"
        ).grid(row=2, column=2, padx=5, pady=8, sticky="w")

        right_box = ttk.Combobox(
            parameter_frame, textvariable=self.graph_right_var,
            values=GRAPH_CHOICES, state="readonly", width=12
        )
        right_box.grid(row=2, column=3, padx=5, pady=8)
        right_box.bind("<<ComboboxSelected>>", self.graph_selection_changed)

        row2 = ttk.Frame(self.root)
        row2.pack(fill="x", padx=12, pady=6)

        row2.columnconfigure(0, weight=1, uniform="row2")
        row2.columnconfigure(1, weight=1, uniform="row2")

        # ---------------- ACTUAL TIMING ----------------

        timing_frame = ttk.LabelFrame(
            row2,
            text="Actual Measurement Timing",
            padding=10
        )

        timing_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.actual_interval_label = ttk.Label(
            timing_frame, text="Actual Interval: -- ms"
        )
        self.actual_interval_label.grid(row=0, column=0, padx=15, pady=5)

        self.actual_rate_label = ttk.Label(
            timing_frame, text="Actual Rate: -- readings/sec"
        )
        self.actual_rate_label.grid(row=0, column=1, padx=15, pady=5)

        self.total_readings_label = ttk.Label(
            timing_frame, text="Total Readings: 0"
        )
        self.total_readings_label.grid(row=0, column=2, padx=15, pady=5)

        # ---------------- LIVE MEASUREMENT ----------------

        live_frame = ttk.LabelFrame(
            row2,
            text="Live Measurement (graph parameters)",
            padding=10
        )

        live_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.value1_label = ttk.Label(live_frame, text="--", style="Value.TLabel")
        self.value1_label.grid(row=0, column=0, padx=20, pady=5)

        self.value2_label = ttk.Label(live_frame, text="--", style="Value.TLabel")
        self.value2_label.grid(row=0, column=1, padx=20, pady=5)

        # ====================================================
        # RECENT READINGS  (all 4 parameter slots)
        # ====================================================

        readings_frame = ttk.LabelFrame(
            self.root,
            text="Recent Readings",
            padding=5
        )

        readings_frame.pack(fill="x", padx=12, pady=6)

        columns = ("no", "time", "gap", "p1", "p2", "p3", "p4")

        self.readings_tree = ttk.Treeview(
            readings_frame,
            columns=columns,
            show="headings",
            height=6
        )

        self.readings_tree.heading("no", text="No.")
        self.readings_tree.heading("time", text="Time (ms)")
        self.readings_tree.heading("gap", text="Actual Gap (ms)")

        self.readings_tree.column("no", width=60, anchor="center")
        self.readings_tree.column("time", width=120, anchor="center")
        self.readings_tree.column("gap", width=120, anchor="center")

        for k in range(4):
            self.readings_tree.column(f"p{k + 1}", width=160, anchor="center")

        self.update_table_headings()

        self.readings_tree.tag_configure("odd", background="#f5f8fc")
        self.readings_tree.tag_configure("even", background="#ffffff")

        self.readings_tree.pack(fill="x", padx=5, pady=5)

        # ====================================================
        # GRAPH  (ONE plot: left Y axis and right Y axis)
        # ====================================================

        graph_frame = ttk.LabelFrame(
            self.root,
            text="Live Graph",
            padding=5
        )

        graph_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

        # ---- graph style option: Dots / Line ----
        style_bar = tk.Frame(graph_frame, bg=CARD)
        style_bar.pack(fill="x", padx=5, pady=(0, 4))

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

        self.figure = Figure(
            figsize=(10, 4.5),
            dpi=100,
            constrained_layout=True
        )

        self.ax = self.figure.add_subplot(111)     # LEFT  Y axis
        self.ax2 = self.ax.twinx()                 # RIGHT Y axis

        self.ax.set_title(
            "Live readings", fontsize=12, fontweight="bold", color=HEADER
        )
        self.ax.set_xlabel("Time (ms)")

        self.ax.grid(True, color="#d5dde8", linestyle="--", linewidth=0.7)

        for spine in list(self.ax.spines.values()) + list(self.ax2.spines.values()):
            spine.set_color(BORDER)

        self.ax.tick_params(axis="y", colors=CS_COLOR)
        self.ax2.tick_params(axis="y", colors=CP_COLOR)

        self.line1, = self.ax.plot(
            [], [], color=CS_COLOR, marker="o",
            markersize=4, linewidth=1.3, label="Parameter 1"
        )

        self.line2, = self.ax2.plot(
            [], [], color=CP_COLOR, marker="o",
            markersize=4, linewidth=1.3, label="Parameter 2"
        )

        # many ticks, written like the instrument: 3 digits . 3 digits + unit
        for axis in (self.ax, self.ax2):
            axis.yaxis.set_major_locator(MaxNLocator(nbins=14))

        self.ax.yaxis.set_major_formatter(FuncFormatter(self.tick_text("left")))
        self.ax2.yaxis.set_major_formatter(FuncFormatter(self.tick_text("right")))

        # X axis (time): normal numbers as before, never a "+1.1e2" offset
        self.ax.xaxis.set_major_formatter(ScalarFormatter(useOffset=False))

        self.apply_graph_labels()

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)

        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # HOVER TOOLTIP (on the top axis so no line hides it)

        self.hover = self.ax2.annotate(
            "",
            xy=(0, 0),
            xytext=(18, 18),
            textcoords="offset points",
            bbox=dict(boxstyle="round", fc="yellow", alpha=0.95),
            arrowprops=dict(arrowstyle="->"),
            zorder=10
        )

        self.hover.set_visible(False)

        self.canvas.mpl_connect("motion_notify_event", self.on_hover)
        self.canvas.mpl_connect("button_press_event", self.on_hover)

    # ========================================================
    # TABLE HEADINGS
    # ========================================================

    def update_table_headings(self):

        for k in range(4):

            name = self.run_names[k]

            if name == "OFF":
                text = f"P{k + 1}: OFF"
            else:
                text = f"P{k + 1}: {label_of(name)}"

            self.readings_tree.heading(f"p{k + 1}", text=text)

    # ========================================================
    # GRAPH LABELS / STYLE / SELECTION
    # ========================================================

    def apply_graph_labels(self):
        """Axis names, legend and colours follow the two chosen parameters."""
        a, b = self.graph_slots

        name_a = self.run_names[a]
        name_b = self.run_names[b]

        self.ax.set_ylabel(label_of(name_a), color=CS_COLOR)
        self.ax2.set_ylabel(label_of(name_b), color=CP_COLOR)

        self.line1.set_label(name_a)
        self.line2.set_label(name_b)

        self.update_legend()

    def update_legend(self):
        """One legend showing both lines."""
        self.ax2.legend(handles=[self.line1, self.line2], loc="best")

    def apply_graph_style(self):
        """Dots = dots + line (current look). Line = straight line only."""
        if self.graph_style.get() == "Dots":
            for line in (self.line1, self.line2):
                line.set_marker("o")
                line.set_markersize(4)
                line.set_linewidth(1.3)
        else:
            for line in (self.line1, self.line2):
                line.set_marker("None")
                line.set_linewidth(1.8)

        self.canvas.draw_idle()

    def graph_selection_changed(self, event=None):
        """User picked other parameters for the left / right axis."""
        a = GRAPH_CHOICES.index(self.graph_left_var.get())
        b = GRAPH_CHOICES.index(self.graph_right_var.get())

        names = [box.get() for box in self.parameter_boxes]

        problem = self.graph_problem(names, a, b)

        if problem:
            messagebox.showwarning("Graph parameters", problem)

            # put the old choice back
            self.graph_left_var.set(GRAPH_CHOICES[self.graph_slots[0]])
            self.graph_right_var.set(GRAPH_CHOICES[self.graph_slots[1]])
            return

        self.graph_slots = (a, b)

        self.hover.set_visible(False)

        self.apply_graph_labels()
        self.update_graph(reschedule=False)

    # ========================================================
    # CONNECTION BADGE (green = connected, red = disconnected)
    # ========================================================

    def update_connection_badge(self):

        try:

            if get_status().get("Hioki"):

                self.connection_badge.config(
                    text="● Connected",
                    bg=BADGE_GREEN
                )

            else:

                self.connection_badge.config(
                    text="● Disconnected",
                    bg=BADGE_RED
                )

            self.root.after(500, self.update_connection_badge)

        except tk.TclError:
            pass

    # ========================================================
    # HOVER TOOLTIP
    # ========================================================

    def on_hover(self, event):

        if (
            event.inaxes not in (self.ax, self.ax2)
            or event.x is None
            or not self.time_data
        ):

            if self.hover.get_visible():
                self.hover.set_visible(False)
                self.canvas.draw_idle()

            return

        a, b = self.graph_slots

        name_a = self.run_names[a]
        name_b = self.run_names[b]

        scale_a = unit_of(name_a)[1]
        scale_b = unit_of(name_b)[1]

        x = np.array(self.time_data, dtype=float)

        y1 = np.array(self.slot_data[a], dtype=float) * scale_a
        y2 = np.array(self.slot_data[b], dtype=float) * scale_b

        # left value measured on the LEFT axis, right value on the RIGHT axis
        p1 = self.ax.transData.transform(np.column_stack((x, y1)))
        p2 = self.ax2.transData.transform(np.column_stack((x, y2)))

        d1 = np.hypot(p1[:, 0] - event.x, p1[:, 1] - event.y)
        d2 = np.hypot(p2[:, 0] - event.x, p2[:, 1] - event.y)

        # missing readings (NaN) can never be the nearest point
        d1 = np.where(np.isnan(d1), np.inf, d1)
        d2 = np.where(np.isnan(d2), np.inf, d2)

        i1 = int(np.argmin(d1))
        i2 = int(np.argmin(d2))

        if d1[i1] <= d2[i2]:
            i = i1
            dist = d1[i1]
            pixel = p1[i]
        else:
            i = i2
            dist = d2[i2]
            pixel = p2[i]

        if not np.isfinite(dist) or dist > HOVER_PIXELS:

            if self.hover.get_visible():
                self.hover.set_visible(False)
                self.canvas.draw_idle()

            return

        gap = self.gap_data[i]

        gap_text = (
            f"{gap:.3f} ms"
            if self.no_data[i] > 1
            else "-- (first reading)"
        )

        def fmt(value, name):
            if np.isnan(value):
                return "--"
            return format_engineering(value / unit_of(name)[1], name)

        # the tooltip lives on the right axis, so convert the point to its coordinates
        anchor = self.ax2.transData.inverted().transform(pixel)
        self.hover.xy = (anchor[0], anchor[1])

        self.hover.set_text(
            f"Reading #{self.no_data[i]}\n"
            f"Time = {x[i]:.3f} ms\n"
            f"Gap from previous = {gap_text}\n"
            f"{name_a} = {fmt(y1[i], name_a)}\n"
            f"{name_b} = {fmt(y2[i], name_b)}"
        )

        self.hover.set_visible(True)
        self.canvas.draw_idle()

    # ========================================================
    # SET FREQUENCY
    # ========================================================

    def set_frequency(self):

        try:

            frequency = float(self.frequency_entry.get())

            if frequency <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Frequency",
                "Please enter a valid frequency in kHz."
            )

            return

        self.worker.command_queue.put(("frequency", frequency))

        self.status_label.config(
            text=f"Status: Setting frequency to {frequency:.3f} kHz..."
        )

    # ========================================================
    # PARAMETER CHANGED
    # ========================================================

    def parameter_changed(self, parameter_no):

        parameter = self.parameter_boxes[parameter_no - 1].get()

        self.worker.command_queue.put(
            ("parameter", parameter_no, parameter)
        )

        self.status_label.config(
            text=f"Status: Setting Parameter {parameter_no} = {parameter}"
        )

    # ========================================================
    # RESET
    # ========================================================

    def reset(self):

        if self.live_running:
            self.stop_live()

        self.status_label.config(text="Status: Resetting Hioki...")

        self.worker.command_queue.put(("reset",))

    # ========================================================
    # START LIVE
    # ========================================================

    def start_live(self):

        if self.live_running:
            return

        # READ INTERVAL

        try:

            interval_ms = float(self.interval_entry.get())

            if interval_ms < 1:

                messagebox.showerror(
                    "Invalid Interval",
                    "Minimum interval is 1 ms."
                )

                return

        except ValueError:

            messagebox.showerror(
                "Invalid Interval",
                "Please enter a valid interval in ms."
            )

            return

        # CHECK THE TWO GRAPH PARAMETERS

        names = [box.get() for box in self.parameter_boxes]

        a = GRAPH_CHOICES.index(self.graph_left_var.get())
        b = GRAPH_CHOICES.index(self.graph_right_var.get())

        problem = self.graph_problem(names, a, b)

        if problem:
            messagebox.showerror("Graph parameters", problem)
            return

        self.graph_slots = (a, b)

        self.current_measurement_interval = interval_ms / 1000.0

        # CLEAR OLD DATA

        self.no_data.clear()
        self.time_data.clear()
        self.gap_data.clear()

        for data in self.slot_data:
            data.clear()

        self.actual_intervals.clear()

        # RESET TIMING

        self.start_time = None
        self.last_perf = None

        self.total_readings = 0

        self.actual_interval_label.config(text="Average Interval: -- ms")
        self.actual_rate_label.config(text="Average Rate: -- readings/sec")
        self.total_readings_label.config(text="Total Readings: 0")

        self.value1_label.config(text="--")
        self.value2_label.config(text="--")

        # CLEAR TABLE

        for item in self.readings_tree.get_children():
            self.readings_tree.delete(item)

        # PARAMETER NAMES FOR THIS RUN

        self.compute_run_setup(names)

        self.update_table_headings()
        self.apply_graph_labels()

        self.ax.set_title(
            f"Live readings — one reading every {interval_ms:g} ms",
            fontsize=12, fontweight="bold", color=HEADER
        )

        self.hover.set_visible(False)

        self.line1.set_data([], [])
        self.line2.set_data([], [])

        self.ax.relim()
        self.ax.autoscale_view()
        self.ax2.relim()
        self.ax2.autoscale_view()

        self.canvas.draw_idle()

        # SEND INTERVAL TO WORKER

        self.worker.command_queue.put(
            ("set_measurement_interval", self.current_measurement_interval)
        )

        self.status_label.config(
            text=(
                f"Status: Starting live measurement "
                f"(one reading every {interval_ms:g} ms)..."
            )
        )

        # START RECORDING  (every active parameter, not only the graph ones)

        self.excel_headers = (
            ["No.", "Time (ms)", "Gap (ms)", "Frequency (kHz)"]
            + [label_of(names[k]) for k in self.enabled_slots]
        )

        self.excel_rows = []

        self.recorder.start(
            ["No.", "Time (ms)", "Gap (ms)", "Frequency (kHz)"]
            + [f"Value {k + 1} ({names[k]})" for k in self.enabled_slots]
        )

        self.live_running = True

        self.worker.command_queue.put(("start",))

    # ========================================================
    # STOP LIVE
    # ========================================================

    def stop_live(self):

        self.worker.command_queue.put(("stop",))

        self.live_running = False

        self.status_label.config(
            text="Status: Stopping live measurement..."
        )

        self.start_button.config(style="Green.TButton")

    # ========================================================
    # PROCESS WORKER RESULTS
    # ========================================================

    def process_results(self):

        try:

            while True:

                result = self.result_queue.get_nowait()

                result_type = result[0]

                # CONNECTION

                if result_type == "connection":

                    connected = result[1]
                    message = result[2]

                    if connected:

                        self.connection_label.config(
                            text="Connection: Hioki Connected",
                            foreground="green"
                        )

                        self.status_label.config(
                            text="Status: Connected - " + message
                        )

                    else:

                        self.connection_label.config(
                            text="Connection: Not Connected",
                            foreground="red"
                        )

                        if not self.live_running:

                            self.status_label.config(
                                text="Status: " + str(message)
                            )

                # RESET COMPLETE

                elif result_type == "reset_done":

                    self.status_label.config(
                        text="Status: Reset complete. Ready."
                    )

                # FREQUENCY

                elif result_type == "frequency_set":

                    frequency = result[1]

                    self.status_label.config(
                        text=f"Status: Frequency set to {frequency:.3f} kHz"
                    )

                # PARAMETER

                elif result_type == "parameter_set":

                    parameter_no = result[1]
                    parameter = result[2]

                    self.status_label.config(
                        text=f"Status: Parameter {parameter_no} = {parameter}"
                    )

                # INTERVAL

                elif result_type == "interval_set":

                    pass

                # LIVE STARTED

                elif result_type == "live_started":

                    self.status_label.config(
                        text=(
                            "Status: Hioki automatic "
                            "measurement output started..."
                        )
                    )

                # LIVE START FAILED

                elif result_type == "live_start_failed":

                    error = result[1]

                    self.recorder.finish()

                    self.live_running = False

                    self.start_button.config(style="Green.TButton")

                    self.status_label.config(text="Status: Start failed")

                    messagebox.showerror("Live Start Failed", error)

                # LIVE STOPPED

                elif result_type == "live_stopped":

                    self.live_running = False

                    self.start_button.config(style="Green.TButton")

                    self.status_label.config(
                        text="Status: Live measurement stopped."
                    )

                    self.save_run_file()

                # REAL MEASUREMENT  (a list with up to 4 values)

                elif result_type == "measurement":

                    timestamp = result[1]
                    values = result[2]

                    self.handle_measurement(timestamp, values)

                # ERROR

                elif result_type == "error":

                    error_message = result[1]

                    self.live_running = False

                    self.start_button.config(style="Green.TButton")

                    self.status_label.config(text="Status: Error")

                    messagebox.showerror("Hioki Error", error_message)

                    self.save_run_file()

        except queue.Empty:
            pass

        self.root.after(10, self.process_results)

    # ========================================================
    # HANDLE REAL MEASUREMENT
    # ========================================================

    def handle_measurement(self, timestamp, values):

        # not enough numbers for the active parameters -> not a real reading
        if self.slot_to_index:
            needed = max(self.slot_to_index.values()) + 1
            if len(values) < needed:
                return

        # FIRST REAL READING

        if self.start_time is None:

            self.start_time = timestamp
            self.last_perf = timestamp

            self.live_running = True

            self.start_button.config(style="Green.TButton")

            self.status_label.config(
                text="Status: LIVE - receiving real Hioki measurements"
            )

        # ACTUAL GAP

        actual_gap_ms = (timestamp - self.last_perf) * 1000.0

        self.last_perf = timestamp

        self.actual_intervals.append(actual_gap_ms)

        # ACTUAL ELAPSED TIME

        elapsed_ms = (timestamp - self.start_time) * 1000.0

        # RAW VALUE OF EACH PARAMETER SLOT (NaN = not measured / OFF)

        raw = [float("nan")] * 4

        for slot, index in self.slot_to_index.items():
            if index < len(values):
                raw[slot] = values[index]

        scaled = [
            raw[k] * unit_of(self.run_names[k])[1] for k in range(4)
        ]

        # SAVE EVERY ACCEPTED READING

        self.total_readings += 1

        self.no_data.append(self.total_readings)
        self.time_data.append(elapsed_ms)
        self.gap_data.append(actual_gap_ms)

        for k in range(4):
            self.slot_data[k].append(raw[k])

        # AUTO SAVE CSV (raw instrument values)

        self.recorder.add(
            [
                self.total_readings,
                round(elapsed_ms, 3),
                round(actual_gap_ms, 3),
                self.worker.frequency_khz,
            ]
            + [raw[k] for k in self.enabled_slots]
        )

        # EXCEL ROW (shown units)

        self.excel_rows.append(
            [
                self.total_readings,
                round(elapsed_ms, 3),
                round(actual_gap_ms, 3),
                self.worker.frequency_khz,
            ]
            + [scaled[k] for k in self.enabled_slots]
        )

        # LIVE VALUE DISPLAY (the two parameters on the graph)

        a, b = self.graph_slots

        for label, slot in ((self.value1_label, a), (self.value2_label, b)):

            name = self.run_names[slot]

            label.config(
                text=f"{name}: {format_engineering(raw[slot], name)}"
            )

        # TIMING DISPLAY

        if self.total_readings > 1 and elapsed_ms > 0:

            avg_gap_ms = elapsed_ms / (self.total_readings - 1)
            avg_rate = 1000.0 / avg_gap_ms

            self.actual_interval_label.config(
                text=f"Average Interval: {avg_gap_ms:.3f} ms"
            )

            self.actual_rate_label.config(
                text=f"Average Rate: {avg_rate:.2f} readings/sec"
            )

        # TOTAL READINGS

        self.total_readings_label.config(
            text=f"Total Readings: {self.total_readings}"
        )

        # RECENT READINGS (all 4 slots)

        def cell(value):
            return "--" if value != value else f"{value:.6g}"

        self.readings_tree.insert(
            "",
            "end",
            values=(
                self.total_readings,
                f"{elapsed_ms:.3f}",
                f"{actual_gap_ms:.3f}",
                cell(scaled[0]),
                cell(scaled[1]),
                cell(scaled[2]),
                cell(scaled[3]),
            ),
            tags=("odd" if self.total_readings % 2 else "even",)
        )

        children = self.readings_tree.get_children()

        if len(children) > 100:
            self.readings_tree.delete(children[0])

        # SCROLL TO NEWEST READING

        children = self.readings_tree.get_children()

        if children:
            self.readings_tree.see(children[-1])

    # ========================================================
    # UPDATE GRAPH
    # ========================================================

    def update_graph(self, reschedule=True):
        if self.time_data:
            a, b = self.graph_slots

            scale_a = unit_of(self.run_names[a])[1]
            scale_b = unit_of(self.run_names[b])[1]

            # Keep all readings in memory, but draw at most 2500 points.
            x_all = np.asarray(self.time_data, dtype=float)
            y1_all = np.asarray(self.slot_data[a], dtype=float) * scale_a
            y2_all = np.asarray(self.slot_data[b], dtype=float) * scale_b

            step = max(1, len(x_all) // 2500)
            x = x_all[::step]
            y1 = y1_all[::step]
            y2 = y2_all[::step]

            # Always include the newest reading.
            if x[-1] != x_all[-1]:
                x = np.append(x, x_all[-1])
                y1 = np.append(y1, y1_all[-1])
                y2 = np.append(y2, y2_all[-1])

            self.line1.set_data(x, y1)
            self.line2.set_data(x, y2)

            self.ax.relim()
            self.ax.autoscale_view()
            self.ax2.relim()
            self.ax2.autoscale_view()

            self.canvas.draw_idle()

        if reschedule:
            self.root.after(GRAPH_UPDATE_MS, self.update_graph)

    # ========================================================
    # SAVE POPUP
    # ========================================================

    def save_run_file(self):

        path = self.recorder.finish()

        # EXCEL

        excel_path = None

        if self.excel_rows:

            try:

                excel_path = save_excel(
                    self.excel_headers,
                    self.excel_rows,
                    csv_path=path
                )

            except Exception as e:

                messagebox.showerror(
                    "Excel Save Error",
                    f"Could not save the Excel file:\n{e}\n\n"
                    f"(If the file is open in Excel, close it. "
                    f"If openpyxl is missing: pip install openpyxl)"
                )

            self.excel_rows = []

        if path or excel_path:

            lines = []

            if excel_path:
                lines.append(f"Excel: {excel_path.name}")

            if path:
                lines.append(f"CSV: {path.name}")

            location = (excel_path or path).parent

            self.root.after(
                50,
                lambda: messagebox.showinfo(
                    "Saved",
                    "Data saved successfully:\n\n"
                    + "\n".join(lines)
                    + f"\n\nLocation: {location}",
                    parent=self.root
                )
            )

    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):

        csv_path = self.recorder.finish()

        # DO NOT LOSE UNSAVED DATA

        if self.excel_rows:

            try:

                save_excel(
                    self.excel_headers,
                    self.excel_rows,
                    csv_path=csv_path
                )

            except Exception:
                pass

            self.excel_rows = []

        try:
            self.worker.shutdown()
        except Exception:
            pass

        try:
            self.root.destroy()
        except Exception:
            pass


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    start_monitor()

    root = tk.Tk()

    app = HiokiApp(root)

    root.mainloop()
    close_all()
