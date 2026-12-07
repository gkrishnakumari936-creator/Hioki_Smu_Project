# # import math
# # import queue
# # import time

# # import tkinter as tk
# # from tkinter import ttk, messagebox

# # from matplotlib.figure import Figure
# # from matplotlib.ticker import FormatStrFormatter, FuncFormatter, MaxNLocator
# # from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# # from auto_save import show_saved_popup
# # from hioki_functionality import start_monitor, close_all

# # from smu_hioki_functionality import (
# #     DEFAULT_FREQUENCY_KHZ,
# #     DEFAULT_START_VOLTAGE,
# #     DEFAULT_STOP_VOLTAGE,
# #     DEFAULT_POINTS,
# #     DEFAULT_INTERVAL_MS,
# #     DEFAULT_COMPLIANCE_UA,
# #     GRAPH_REDRAW_S,
# #     GUI_POLL_MS,
# #     SWEEP_TYPES,
# #     RUN_COLORS,
# #     INVALID_TEXT,
# #     is_valid_pf,
# #     Sheet2Logic,
# # )


# # PAGE       = "#eef2f7"   # window background (soft blue-grey)
# # CARD       = "#ffffff"   # panels / group boxes
# # BORDER     = "#d5dde8"
# # TEXT       = "#2b3a4a"
# # MUTED      = "#6b7c93"
# # HEADER     = "#2c4a6e"   # top title bar + section titles
# # HEADER_TXT = "#ffffff"

# # BLUE,  BLUE_HV  = "#3b7dd8", "#2f68b8"
# # GREEN, GREEN_HV = "#3d9b6e", "#318058"
# # RED,   RED_HV   = "#d9534f", "#bd4440"
# # GREY,  GREY_HV  = "#e6ebf2", "#d8dfe9"

# # DISABLED_BG = "#e9edf2"
# # DISABLED_FG = "#a3aebb"

# # FONT      = ("Segoe UI", 10)
# # FONT_BOLD = ("Segoe UI", 10, "bold")


# # # ------------------------------------------------------------
# # # ENGINEERING UNITS (same style as the Hioki screen)
# # # smu_hioki_functionality gives Cs / Cp in pF. They are converted
# # # only for DISPLAY here:  graph + table in nF, text with auto prefix.
# # # ------------------------------------------------------------
# # PF_TO_NF = 1e-3          # pF -> nF
# # CAP_UNIT = "nF"

# # _PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


# # def format_engineering(raw, unit="F", digits=6):
# #     """raw in base SI units (F). -3.56266e-07 -> '-356.266 nF'."""
# #     if raw != raw:
# #         return "--"
# #     if abs(raw) >= 9e37:
# #         return "OVER"
# #     if raw == 0:
# #         return f"{0:.{digits - 1}f} {unit}"

# #     exp = max(-15, min(9, int(math.floor(math.log10(abs(raw)) / 3)) * 3))

# #     for _ in range(2):
# #         scaled = raw / (10 ** exp)
# #         decimals = max(0, digits - len(str(int(abs(scaled)))))
# #         text = f"{scaled:.{decimals}f}"
# #         if abs(float(text)) >= 1000 and exp < 9:
# #             exp += 3
# #         else:
# #             break

# #     return f"{text} {_PREFIX[exp]}{unit}"


# # def cap_text(pf_value):
# #     """pF value (from the functionality file) -> engineering text."""
# #     return format_engineering(pf_value * 1e-12, "F")


# # def to_nf(values):
# #     """list of pF values (NaN / junk kept as they are) -> nF for plotting."""
# #     return [v * PF_TO_NF if is_valid_pf(v) else v for v in values]


# # def nf_tick(value, _pos=None):
# #     """Y-axis tick label in the instrument style: -594.663 nF."""
# #     return format_engineering(value * 1e-9, "F")


# # def apply_theme(root):

# #     try:
# #         root.configure(bg=PAGE)
# #     except tk.TclError:
# #         pass

# #     style = ttk.Style(root)
# #     try:
# #         style.theme_use("clam")
# #     except tk.TclError:
# #         pass

# #     style.configure(".", background=PAGE, foreground=TEXT, font=FONT)
# #     style.configure("TFrame", background=PAGE)
# #     style.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)

# #     # cards
# #     style.configure(
# #         "TLabelframe", background=CARD, bordercolor=BORDER,
# #         lightcolor=BORDER, darkcolor=BORDER, relief="solid", borderwidth=1,
# #     )
# #     style.configure(
# #         "TLabelframe.Label", background=CARD, foreground=HEADER,
# #         font=FONT_BOLD,
# #     )

# #     # buttons
# #     def button(name, bg, hover, fg="white"):
# #         style.configure(
# #             name, background=bg, foreground=fg, font=FONT_BOLD,
# #             padding=(14, 6), borderwidth=0, focuscolor=bg, relief="flat",
# #         )
# #         style.map(
# #             name,
# #             background=[("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)],
# #             foreground=[("disabled", DISABLED_FG)],
# #         )

# #     button("TButton", GREY, GREY_HV, fg=TEXT)
# #     button("Primary.TButton", BLUE, BLUE_HV)
# #     button("Success.TButton", GREEN, GREEN_HV)
# #     button("Danger.TButton", RED, RED_HV)

# #     # inputs
# #     style.configure(
# #         "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
# #         lightcolor=BORDER, darkcolor=BORDER, padding=4,
# #     )
# #     style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])

# #     style.configure(
# #         "TCombobox", fieldbackground="#ffffff", background=GREY,
# #         bordercolor=BORDER, arrowcolor=TEXT, padding=4,
# #     )
# #     style.map(
# #         "TCombobox",
# #         fieldbackground=[("readonly", "#ffffff")],
# #         bordercolor=[("focus", BLUE)],
# #     )

# #     style.configure("TCheckbutton", background=CARD, font=FONT)
# #     style.map("TCheckbutton", background=[("active", CARD)])

# #     # radio buttons (graph style)
# #     style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
# #     style.map("TRadiobutton", background=[("active", CARD)])

# #     # table
# #     style.configure(
# #         "Treeview", background="#ffffff", fieldbackground="#ffffff",
# #         foreground=TEXT, rowheight=24, bordercolor=BORDER,
# #     )
# #     style.map(
# #         "Treeview",
# #         background=[("selected", "#dbe8fb")],
# #         foreground=[("selected", TEXT)],
# #     )
# #     style.configure(
# #         "Treeview.Heading", background="#e9eef5", foreground=HEADER,
# #         font=FONT_BOLD, relief="flat", padding=6,
# #     )
# #     style.map("Treeview.Heading", background=[("active", "#dde5f0")])

# #     style.configure("TScrollbar", background=GREY, troughcolor=PAGE, bordercolor=PAGE)

# #     return style


# # # ============================================================
# # # SHEET 2 APPLICATION  (UI = window, graph, table, hover)
# # # ============================================================

# # class Sheet2App(Sheet2Logic, tk.Frame):

# #     def __init__(self, parent):
# #         super().__init__(parent)
# #         self.parent = parent

# #         # state, queues, instrument workers and CSV recorder
# #         # (all of this lives in smu_hioki_functionality.py)
# #         self.init_logic()

# #         # ---------------- UI ----------------
# #         self.build_ui()
# #         self.pack(fill="both", expand=True)

# #         self.after(GUI_POLL_MS, self.process_gui)

# #     # ========================================================
# #     # BUILD UI
# #     # ========================================================

# #     def add_field(self, parent, text, variable, row, column, width=12):
# #         ttk.Label(parent, text=text).grid(row=row, column=column, padx=5, pady=5)
# #         ttk.Entry(parent, textvariable=variable, width=width).grid(
# #             row=row, column=column + 1, padx=5
# #         )

# #     def build_ui(self):

# #         apply_theme(self.winfo_toplevel())
# #         self.configure(bg=PAGE)

# #         # ---------------- header bar ----------------
# #         header = tk.Frame(self, bg=HEADER)
# #         header.pack(fill="x")

# #         tk.Label(
# #             header,
# #             text="Keysight B2912B  +  Hioki IM3536",
# #             bg=HEADER, fg=HEADER_TXT,
# #             font=("Segoe UI", 14, "bold"),
# #             padx=16, pady=10,
# #         ).pack(side="left")

# #         # ---------------- TOP ROW: two columns ----------------
# #         #   left  column : Measurement Settings  +  Sweep Control (under it)
# #         #   right column : Constant Voltage
# #         top_row = ttk.Frame(self)
# #         top_row.pack(fill="x", padx=12, pady=(12, 6))
# #         top_row.columnconfigure(0, weight=3)
# #         top_row.columnconfigure(1, weight=2)

# #         left_col = ttk.Frame(top_row)
# #         left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

# #         right_col = ttk.Frame(top_row)
# #         right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

# #         # ---------------- measurement settings (left, top) ----------------
# #         settings = ttk.LabelFrame(left_col, text="Measurement Settings")
# #         settings.pack(fill="x", pady=(0, 6))

# #         self.frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
# #         self.add_field(settings, "Frequency (kHz)", self.frequency_var, 0, 0)
# #         ttk.Button(
# #             settings, text="Set Frequency", command=self.set_frequency,
# #             style="Primary.TButton"
# #         ).grid(row=0, column=2, padx=5)

# #         self.start_voltage_var = tk.StringVar(value=str(DEFAULT_START_VOLTAGE))
# #         self.add_field(settings, "Start Voltage (V)", self.start_voltage_var, 1, 0)

# #         self.stop_voltage_var = tk.StringVar(value=str(DEFAULT_STOP_VOLTAGE))
# #         self.add_field(settings, "Stop Voltage (V)", self.stop_voltage_var, 1, 2)

# #         self.points_var = tk.StringVar(value=str(DEFAULT_POINTS))
# #         self.add_field(settings, "Number of Points", self.points_var, 2, 0)

# #         self.interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
# #         self.add_field(settings, "Interval (ms)", self.interval_var, 2, 2)

# #         ttk.Label(settings, text="Sweep Type").grid(row=3, column=0, padx=5, pady=5)
# #         self.sweep_type_var = tk.StringVar(value="LINEAR")
# #         ttk.Combobox(
# #             settings,
# #             textvariable=self.sweep_type_var,
# #             values=SWEEP_TYPES,
# #             state="readonly",
# #             width=18,
# #         ).grid(row=3, column=1, padx=5)

# #         ttk.Label(settings, text="Graph Parameter").grid(row=3, column=2, padx=5, pady=5)
# #         self.parameter_var = tk.StringVar(value="BOTH")
# #         parameter_box = ttk.Combobox(
# #             settings,
# #             textvariable=self.parameter_var,
# #             values=["CS", "CP", "BOTH"],
# #             state="readonly",
# #             width=18,
# #         )
# #         parameter_box.grid(row=3, column=3, padx=5)
# #         parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

# #         # ---------------- sweep control (left, under settings) ----------------
# #         sweep_frame = ttk.LabelFrame(left_col, text="Sweep Control")
# #         sweep_frame.pack(fill="x")

# #         self.start_button = ttk.Button(
# #             sweep_frame, text="▶ Start Sweep", command=self.start_sweep,
# #             style="Success.TButton"
# #         )
# #         self.start_button.grid(row=0, column=0, padx=5, pady=5)

# #         self.stop_button = ttk.Button(
# #             sweep_frame, text="■ Stop Sweep", command=self.stop_sweep,
# #             style="Danger.TButton"
# #         )
# #         self.stop_button.grid(row=0, column=1, padx=5, pady=5)

# #         self.clear_button = ttk.Button(
# #             sweep_frame, text="✕  Clear Graph", command=self.clear_graph_clicked
# #         )
# #         self.clear_button.grid(row=0, column=2, padx=5, pady=5)

# #         self.overlay_var = tk.BooleanVar(value=True)
# #         ttk.Checkbutton(
# #             sweep_frame,
# #             text="Overlay new frequency on the same graph",
# #             variable=self.overlay_var,
# #         ).grid(row=1, column=0, columnspan=4, sticky="w", padx=8, pady=(0, 5))

# #         # ---------------- constant voltage (right column, top) ----------------
# #         constant_frame = ttk.LabelFrame(right_col, text="Constant Voltage")
# #         constant_frame.pack(fill="x", pady=(0, 6))

# #         # row 0 : Frequency + Set Frequency
# #         self.const_frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
# #         self.add_field(constant_frame, "Frequency (kHz)", self.const_frequency_var, 0, 0)
# #         ttk.Button(
# #             constant_frame, text="Set Frequency", command=self.set_const_frequency,
# #             style="Primary.TButton"
# #         ).grid(row=0, column=2, padx=5, pady=5, sticky="ew")

# #         # row 1 : Voltage + Set Voltage   |   Limit + Set Limit
# #         self.constant_voltage_var = tk.StringVar(value="0")
# #         self.add_field(constant_frame, "Voltage (V)", self.constant_voltage_var, 1, 0)
# #         ttk.Button(
# #             constant_frame, text="Set Voltage", command=self.set_voltage_clicked,
# #             style="Success.TButton"
# #         ).grid(row=1, column=2, padx=5, pady=5, sticky="ew")

# #         self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
# #         self.add_field(constant_frame, "Limit (Compliance)", self.compliance_var, 1, 3)
# #         ttk.Button(
# #             constant_frame, text="Set Limit", command=self.set_compliance,
# #             style="Primary.TButton"
# #         ).grid(row=1, column=5, padx=5, pady=5, sticky="ew")

# #         self.const_interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
# #         self.add_field(constant_frame, "Interval (ms)", self.const_interval_var, 2, 0)

# #         ttk.Label(constant_frame, text="Graph Parameter").grid(
# #             row=2, column=3, padx=5, pady=5
# #         )
# #         const_parameter_box = ttk.Combobox(
# #             constant_frame,
# #             textvariable=self.parameter_var,     
# #             values=["CS", "CP", "BOTH"],
# #             state="readonly",
# #             width=12,
# #         )
# #         const_parameter_box.grid(row=2, column=4, padx=5, pady=5)
# #         const_parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

# #         # ---------------- constant control (right column, under it) ----------------
# #         const_control = ttk.LabelFrame(right_col, text="Constant Control")
# #         const_control.pack(fill="x")

# #         self.const_start_button = ttk.Button(
# #             const_control, text="▶ Start Constant", command=self.start_constant,
# #             style="Success.TButton"
# #         )
# #         self.const_start_button.grid(row=0, column=0, padx=5, pady=5)

# #         self.const_stop_button = ttk.Button(
# #             const_control, text="■ Stop", command=self.stop_sweep,
# #             style="Danger.TButton"
# #         )
# #         self.const_stop_button.grid(row=0, column=1, padx=5, pady=5)

# #         self.const_clear_button = ttk.Button(
# #             const_control, text="✕  Clear Graph", command=self.clear_graph_clicked
# #         )
# #         self.const_clear_button.grid(row=0, column=2, padx=5, pady=5)

# #         self.const_overlay_var = tk.BooleanVar(value=True)
# #         ttk.Checkbutton(
# #             const_control,
# #             text="Overlay new voltage on the same graph",
# #             variable=self.const_overlay_var,
# #         ).grid(row=1, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 5))

# #         # ---------------- status + LIVE reading ----------------
# #         status_frame = ttk.LabelFrame(self, text="Status")
# #         status_frame.pack(fill="x", padx=12, pady=6)

# #         self.status_var = tk.StringVar(value="Connecting...")
# #         ttk.Label(status_frame, textvariable=self.status_var).pack(
# #             side="left", padx=10, pady=5
# #         )

# #         self.point_status_var = tk.StringVar(value="Points: 0 / 0")
# #         ttk.Label(status_frame, textvariable=self.point_status_var).pack(
# #             side="left", padx=20
# #         )

# #         self.live_var = tk.StringVar(value="V = ---     Cs = ---     Cp = ---")
# #         tk.Label(
# #             status_frame,
# #             textvariable=self.live_var,
# #             font=("Consolas", 11, "bold"),
# #             bg=CARD, fg=BLUE,
# #         ).pack(side="right", padx=10)

# #         # ---------------- graph ----------------
# #         graph_frame = ttk.LabelFrame(self, text="Cs / Cp vs Voltage")
# #         graph_frame.pack(fill="both", expand=True, padx=12, pady=6)

# #         # ---- graph style: Dots (dots + line) / Line (straight line only) ----
# #         self.graph_style = tk.StringVar(value="Dots")

# #         style_bar = tk.Frame(graph_frame, bg=CARD)
# #         style_bar.pack(fill="x", padx=8, pady=(4, 0))

# #         tk.Label(
# #             style_bar, text="Graph style:", bg=CARD, fg=TEXT, font=FONT_BOLD
# #         ).pack(side="left")

# #         ttk.Radiobutton(
# #             style_bar, text="Dots", value="Dots",
# #             variable=self.graph_style, command=self.apply_graph_style,
# #         ).pack(side="left", padx=(10, 4))

# #         ttk.Radiobutton(
# #             style_bar, text="Line", value="Line",
# #             variable=self.graph_style, command=self.apply_graph_style,
# #         ).pack(side="left", padx=4)

# #         self.figure = Figure(figsize=(8, 5), dpi=100, constrained_layout=True)
# #         self.ax = self.figure.add_subplot(111)     # LEFT  Y axis -> Cs
# #         self.ax2 = self.ax.twinx()                 # RIGHT Y axis -> Cp
# #         self._last_draw = 0.0

# #         self.ax.set_xlabel("Voltage (V)", fontsize=11)
# #         self.ax.set_ylabel(f"Cs ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][0])
# #         self.ax2.set_ylabel(f"Cp ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][1])
# #         self.ax.tick_params(axis="y", colors=RUN_COLORS[0][0])
# #         self.ax2.tick_params(axis="y", colors=RUN_COLORS[0][1])

# #         self.ax.set_title(
# #             "Capacitance vs Voltage", fontsize=14, fontweight="bold", color=HEADER
# #         )
# #         self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)

# #         for spine in list(self.ax.spines.values()) + list(self.ax2.spines.values()):
# #             spine.set_color(BORDER)

# #         # many ticks, written like the instrument: -594.663 nF
# #         for axis in (self.ax, self.ax2):
# #             axis.yaxis.set_major_locator(MaxNLocator(nbins=14))
# #             axis.yaxis.set_major_formatter(FuncFormatter(nf_tick))

# #         # The Cs / Cp lines are created per sweep in new_run(), so every
# #         # frequency gets its own pair of lines on this same graph.

# #         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
# #         self.canvas.get_tk_widget().pack(fill="both", expand=True)

# #         # Hover tooltip (on the top axis so no line hides it)
# #         self.hover = self.ax2.annotate(
# #             "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
# #             bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
# #             arrowprops=dict(arrowstyle="->"), zorder=10,
# #         )
# #         self.hover.set_visible(False)
# #         self.canvas.mpl_connect("motion_notify_event", self.on_hover)

# #         # ---------------- results table ----------------
# #         table_frame = ttk.LabelFrame(self, text="Results")
# #         # table_frame.pack(fill="both", padx=12, pady=(6, 12))

# #         columns = ("Point", "Voltage", "Frequency", f"Cs ({CAP_UNIT})", f"Cp ({CAP_UNIT})")
# #         self.tree = ttk.Treeview(
# #             table_frame, columns=columns, show="headings", height=8
# #         )
# #         for col in columns:
# #             self.tree.heading(col, text=col)
# #             self.tree.column(col, width=120, anchor="center")

# #         self.tree.tag_configure("odd", background="#f5f8fc")
# #         self.tree.tag_configure("even", background="#ffffff")

# #         scrollbar = ttk.Scrollbar(
# #             table_frame, orient="vertical", command=self.tree.yview
# #         )
# #         self.tree.configure(yscrollcommand=scrollbar.set)
# #         self.tree.pack(side="left", fill="both", expand=True)
# #         scrollbar.pack(side="right", fill="y")
        

# #     def set_const_frequency(self):
# #         """Set Frequency button of the Constant Voltage box."""
# #         self.frequency_var.set(self.const_frequency_var.get())
# #         self.set_frequency()
# #     # ========================================================
# #     # RUNS  (one run = one sweep at one frequency)
# #     # ========================================================

# #     def new_run(self, frequency_khz, settings, tag=None):
# #         """Create the Cs / Cp lines for a new run and make it the current one."""
# #         tag = tag or f"{frequency_khz:g} kHz"
# #         index = len(self.runs)
# #         cs_color, cp_color = RUN_COLORS[index % len(RUN_COLORS)]

# #         # Cs = clear line on top, Cp = wide faint line underneath,
# #         # so both stay visible even when they overlap.
# #         cs_line, = self.ax.plot(           # Cs -> LEFT axis
# #             [], [], color=cs_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
# #             label=f"Cs  {tag}",
# #         )
# #         cp_line, = self.ax2.plot(          # Cp -> RIGHT axis
# #             [], [], color=cp_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
# #             label=f"Cp  {tag}",
# #         )

# #         run = {
# #             "freq": float(frequency_khz),
# #             "settings": settings,
# #             "voltages": [],
# #             "cs": [],
# #             "cp": [],
# #             "cs_line": cs_line,
# #             "cp_line": cp_line,
# #         }
# #         self.runs.append(run)
# #         self.attach_current_run(run)
# #         return run
    
# #     def current_marker(self):
# #         """Dots mode = round dots on the line. Line mode = no dots."""
# #         return "o" if self.graph_style.get() == "Dots" else "None"

# #     def apply_graph_style(self):
# #         """Switch every Cs / Cp curve on the graph between Dots and Line."""
# #         marker = self.current_marker()

# #         for run in self.runs:
# #             run["cs_line"].set_marker(marker)
# #             run["cp_line"].set_marker(marker)

# #         self.canvas.draw_idle()

# #     def set_axes_mode(self, mode):
# #         """X axis = time for constant runs, voltage for sweeps."""
# #         if mode == "CONSTANT":
# #             self.ax.set_xlabel("Time (s)", fontsize=11)
# #             self.ax.set_title("Capacitance vs Time", fontsize=14,
# #                               fontweight="bold", color=HEADER)
# #         else:
# #             self.ax.set_xlabel("Voltage (V)", fontsize=11)
# #             self.ax.set_title("Capacitance vs Voltage", fontsize=14,
# #                               fontweight="bold", color=HEADER)

# #     def remove_all_runs(self):
# #         """Remove every curve from the graph and forget all sweeps."""
# #         for run in self.runs:
# #             for key in ("cs_line", "cp_line"):
# #                 try:
# #                     run[key].remove()
# #                 except Exception:
# #                     pass
# #         self.runs.clear()
# #         self.voltages = []
# #         self.cs_values = []
# #         self.cp_values = []
# #         self.results.clear()
# #         self.sweep_range = None
# #         self.graph_mode = None
# #         self.const_lock = None
# #         self.set_axes_mode("SWEEP")
# #         self.hover.set_visible(False)

# #         for item in self.tree.get_children():
# #             self.tree.delete(item)

# #     def clear_graph_clicked(self):
# #         if self.running_sweep:
# #             messagebox.showwarning("Sweep Running", "Stop the sweep first.")
# #             return
# #         self.remove_all_runs()
# #         self.live_var.set("V = ---     Cs = ---     Cp = ---")
# #         self.point_status_var.set("Points: 0 / 0")
# #         self.status_var.set("Graph cleared")
# #         self.update_graph()

# #     # ========================================================
# #     # HOVER TOOLTIP
# #     # ========================================================

# #     def on_hover(self, event):
# #         if event.inaxes not in (self.ax, self.ax2) or event.x is None or not self.runs:
# #             if self.hover.get_visible():
# #                 self.hover.set_visible(False)
# #                 self.canvas.draw_idle()
# #             return

# #         best, best_dist = None, None
# #         for r_index, run in enumerate(self.runs):
# #             for key, axis, visible in (
# #                 ("cs", self.ax,  run["cs_line"].get_visible()),
# #                 ("cp", self.ax2, run["cp_line"].get_visible()),
# #             ):
# #                 if not visible:
# #                     continue
# #                 for i, c in enumerate(run[key]):
# #                     if not is_valid_pf(c):
# #                         continue
# #                     px, py = axis.transData.transform((run["voltages"][i], c * PF_TO_NF))
# #                     dist = (px - event.x) ** 2 + (py - event.y) ** 2
# #                     if best_dist is None or dist < best_dist:
# #                         best_dist = dist
# #                         best = (r_index, i, px, py)

# #         if best is None:
# #             return

# #         r_index, i, px, py = best
# #         run = self.runs[r_index]
# #         volt = run["voltages"][i]
# #         cs = run["cs"][i]
# #         cp = run["cp"][i]
# #         cs_text = cap_text(cs) if is_valid_pf(cs) else INVALID_TEXT
# #         cp_text = cap_text(cp) if is_valid_pf(cp) else INVALID_TEXT

# #         # tooltip lives on ax2, so convert the pixel point to ax2 coordinates
# #         ax_x, ax_y = self.ax2.transData.inverted().transform((px, py))
# #         self.hover.xy = (ax_x, ax_y)

# #         if self.graph_mode == "CONSTANT":
# #             head = (f"{run['settings']['voltage']:g} V   Reading #{i + 1}\n"
# #                     f"At t = {volt:.2f} s:\n")
# #         else:
# #             head = (f"{run['freq']:g} kHz   Reading #{i + 1}\n"
# #                     f"At {volt:+.4f} V:\n")
# #         self.hover.set_text(head + f"Cs = {cs_text}   (left)\nCp = {cp_text}   (right)")
# #         self.hover.set_visible(True)
# #         self.canvas.draw_idle()

# #     # ========================================================
# #     # GUI PROCESS  (the ONLY place where worker threads reach the GUI)
# #     # ========================================================

# #     def process_gui(self):
# #         try:
# #             while True:
# #                 try:
# #                     item = self.gui_results.get_nowait()
# #                 except queue.Empty:
# #                     break

# #                 kind = item[0]

# #                 if kind == "measurement":
# #                     self.add_measurement(*item[1:])
# #                 elif kind == "status":
# #                     self.status_var.set(item[1])
# #                 elif kind == "points":
# #                     self.point_status_var.set(item[1])
# #                 elif kind == "error":
# #                     messagebox.showerror("Sweep Error", item[1])
# #                 elif kind == "saved":
# #                     show_saved_popup(self, item[1])
# #                 elif kind == "finished":
# #                     self.start_button.config(state="normal")
# #                     self.const_start_button.config(state="normal")
# #                     self.stop_button.config(state="normal")
# #                     self.update_graph()      # final, complete redraw

# #         except Exception as e:
# #             print("GUI polling error:", e)

# #         try:
# #             self.after(GUI_POLL_MS, self.process_gui)
# #         except tk.TclError:
# #             pass

# #     # ========================================================
# #     # ADD MEASUREMENT  (called from process_gui, main thread)
# #     # ========================================================

# #     def add_measurement(self, point, voltage, frequency, cs_pf, cp_pf):

# #         cs_ok = is_valid_pf(cs_pf)
# #         cp_ok = is_valid_pf(cp_pf)

# #         # NaN = gap in the graph (never a 1e34 spike)
# #         # X = time since Start Constant (constant run) or the voltage (sweep)
# #         x = (time.perf_counter() - self.run_t0) if self.graph_mode == "CONSTANT" \
# #             else float(voltage)
# #         self.voltages.append(x)
# #         self.cs_values.append(cs_pf if cs_ok else float("nan"))
# #         self.cp_values.append(cp_pf if cp_ok else float("nan"))

# #         item = self.tree.insert(
# #             "",
# #             "end",
# #             values=(
# #                 point,
# #                 f"{voltage:.9g}",
# #                 f"{frequency:.6g}",
# #                 f"{cs_pf * PF_TO_NF:.6g}" if cs_ok else INVALID_TEXT,
# #                 f"{cp_pf * PF_TO_NF:.6g}" if cp_ok else INVALID_TEXT,
# #             ),
# #             tags=("odd" if len(self.tree.get_children()) % 2 else "even",),
# #         )
# #         self.tree.see(item)

# #         cs_text = cap_text(cs_pf) if cs_ok else INVALID_TEXT
# #         cp_text = cap_text(cp_pf) if cp_ok else INVALID_TEXT
# #         self.live_var.set(
# #             f"{frequency:g} kHz   V = {voltage:+.3f} V     "
# #             f"Cs = {cs_text}     Cp = {cp_text}"
# #         )

# #         # Redraw the graph only every GRAPH_REDRAW_S (the final redraw
# #         # happens when the sweep finishes), so drawing never slows reading.
# #         now = time.perf_counter()
# #         if now - self._last_draw >= GRAPH_REDRAW_S:
# #             self._last_draw = now
# #             self.update_graph()

# #     # ========================================================
# #     # UPDATE GRAPH
# #     # ========================================================

# #     def fit_axis(self, ax, values):
# #         """Scale one Y axis to its own readings only."""
# #         if not values:
# #             ax.set_ylim(0.0, 1.0)
# #             return
# #         ymin, ymax = min(values), max(values)
# #         if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
# #             margin = max(abs(ymin) * 0.01, 0.01)
# #         else:
# #             margin = (ymax - ymin) * 0.05
# #         ax.set_ylim(ymin - margin, ymax + margin)

# #     def update_graph(self):

# #         parameter = self.parameter_var.get()
# #         show_cs = parameter in ("CS", "BOTH")
# #         show_cp = parameter in ("CP", "BOTH")

# #         # ---- every sweep (frequency) gets drawn on the same graph ----
# #         cs_shown, cp_shown = [], []
# #         for run in self.runs:
# #             run["cs_line"].set_data(run["voltages"], to_nf(run["cs"]))
# #             run["cp_line"].set_data(run["voltages"], to_nf(run["cp"]))
# #             run["cs_line"].set_visible(show_cs)
# #             run["cp_line"].set_visible(show_cp)

# #             # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
# #             if show_cs:
# #                 cs_shown.extend(v * PF_TO_NF for v in run["cs"] if is_valid_pf(v))
# #             if show_cp:
# #                 cp_shown.extend(v * PF_TO_NF for v in run["cp"] if is_valid_pf(v))

# #         self.fit_axis(self.ax, cs_shown)       # left  = Cs
# #         self.fit_axis(self.ax2, cp_shown)      # right = Cp
# #         self.ax.get_yaxis().set_visible(show_cs)
# #         self.ax2.get_yaxis().set_visible(show_cp)

# #         # ---- X axis: the whole sweep range, or the data if no sweep yet ----
# #         any_points = any(run["voltages"] for run in self.runs)

# #         if self.sweep_range:
# #             self.ax.set_xlim(*self.sweep_range)
# #         elif any_points:
# #             all_x = [x for run in self.runs for x in run["voltages"]]
# #             xmin, xmax = min(all_x), max(all_x)
# #             if math.isclose(xmin, xmax):
# #                 xmin, xmax = xmin - 1.0, xmax + 1.0
# #             self.ax.set_xlim(xmin, xmax)

# #         # ---- one legend for both axes ----
# #         handles = []
# #         for run in self.runs:
# #             if show_cs:
# #                 handles.append(run["cs_line"])
# #             if show_cp:
# #                 handles.append(run["cp_line"])

# #         old_legend = self.ax2.get_legend()
# #         if handles:
# #             self.ax2.legend(handles=handles, loc="best")
# #         elif old_legend is not None:
# #             old_legend.remove()

# #         self.canvas.draw_idle()

# #     # ========================================================
# #     # CLEANUP
# #     # ========================================================

# #     def destroy(self):

# #         self.shutdown_logic()

# #         super().destroy()


# # # ============================================================
# # # OPEN SHEET 2
# # # ============================================================

# # def open_sheet2(parent):

# #     window = tk.Toplevel(parent)
# #     window.title("Sheet 2 - Keysight SMU + Hioki")
# #     window.geometry("1200x850")
# #     window.minsize(1000, 700)

# #     sheet2 = Sheet2App(window)

# #     def close_window():
# #         try:
# #             sheet2.destroy()
# #         except Exception:
# #             pass
# #         try:
# #             window.destroy() 
# #         except Exception:
# #             pass

# #     window.protocol("WM_DELETE_WINDOW", close_window)

# #     return window


# # if __name__ == "__main__":

# #     start_monitor()

# #     root = tk.Tk()
# #     root.title("Instrument Measurement Application")
# #     root.geometry("1300x900")

# #     open_sheet2(root)

# #     root.mainloop()
# #     close_all()

# import math
# import queue
# import time

# import tkinter as tk
# from tkinter import ttk, messagebox

# from matplotlib.figure import Figure
# from matplotlib.ticker import FormatStrFormatter, FuncFormatter, MaxNLocator
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# from auto_save import show_saved_popup
# from hioki_functionality import start_monitor, close_all

# from smu_hioki_functionality import (
#     DEFAULT_FREQUENCY_KHZ,
#     DEFAULT_START_VOLTAGE,
#     DEFAULT_STOP_VOLTAGE,
#     DEFAULT_POINTS,
#     DEFAULT_INTERVAL_MS,
#     DEFAULT_COMPLIANCE_UA,
#     GRAPH_REDRAW_S,
#     GUI_POLL_MS,
#     SWEEP_TYPES,
#     RUN_COLORS,
#     INVALID_TEXT,
#     is_valid_pf,
#     Sheet2Logic,
# )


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


# # ------------------------------------------------------------
# # ENGINEERING UNITS (same style as the Hioki screen)
# # smu_hioki_functionality gives Cs / Cp in pF. They are converted
# # only for DISPLAY here:  graph + table in nF, text with auto prefix.
# # ------------------------------------------------------------
# PF_TO_NF = 1e-3          # pF -> nF
# CAP_UNIT = "nF"

# _PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


# def format_engineering(raw, unit="F", digits=6):
#     """raw in base SI units (F). -3.56266e-07 -> '-356.266 nF'."""
#     if raw != raw:
#         return "--"
#     if abs(raw) >= 9e37:
#         return "OVER"
#     if raw == 0:
#         return f"{0:.{digits - 1}f} {unit}"

#     exp = max(-15, min(9, int(math.floor(math.log10(abs(raw)) / 3)) * 3))

#     for _ in range(2):
#         scaled = raw / (10 ** exp)
#         decimals = max(0, digits - len(str(int(abs(scaled)))))
#         text = f"{scaled:.{decimals}f}"
#         if abs(float(text)) >= 1000 and exp < 9:
#             exp += 3
#         else:
#             break

#     return f"{text} {_PREFIX[exp]}{unit}"


# def cap_text(pf_value):
#     """pF value (from the functionality file) -> engineering text."""
#     return format_engineering(pf_value * 1e-12, "F")


# def to_nf(values):
#     """list of pF values (NaN / junk kept as they are) -> nF for plotting."""
#     return [v * PF_TO_NF if is_valid_pf(v) else v for v in values]


# def nf_tick(value, _pos=None):
#     """Y-axis tick label in the instrument style: -594.663 nF."""
#     return format_engineering(value * 1e-9, "F")


# def apply_theme(root):

#     try:
#         root.configure(bg=PAGE)
#     except tk.TclError:
#         pass

#     style = ttk.Style(root)
#     try:
#         style.theme_use("clam")
#     except tk.TclError:
#         pass

#     style.configure(".", background=PAGE, foreground=TEXT, font=FONT)
#     style.configure("TFrame", background=PAGE)
#     style.configure("TLabel", background=CARD, foreground=TEXT, font=FONT)

#     # cards
#     style.configure(
#         "TLabelframe", background=CARD, bordercolor=BORDER,
#         lightcolor=BORDER, darkcolor=BORDER, relief="solid", borderwidth=1,
#     )
#     style.configure(
#         "TLabelframe.Label", background=CARD, foreground=HEADER,
#         font=FONT_BOLD,
#     )

#     # buttons
#     def button(name, bg, hover, fg="white"):
#         style.configure(
#             name, background=bg, foreground=fg, font=FONT_BOLD,
#             padding=(14, 6), borderwidth=0, focuscolor=bg, relief="flat",
#         )
#         style.map(
#             name,
#             background=[("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)],
#             foreground=[("disabled", DISABLED_FG)],
#         )

#     button("TButton", GREY, GREY_HV, fg=TEXT)
#     button("Primary.TButton", BLUE, BLUE_HV)
#     button("Success.TButton", GREEN, GREEN_HV)
#     button("Danger.TButton", RED, RED_HV)

#     # inputs
#     style.configure(
#         "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
#         lightcolor=BORDER, darkcolor=BORDER, padding=4,
#     )
#     style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])

#     style.configure(
#         "TCombobox", fieldbackground="#ffffff", background=GREY,
#         bordercolor=BORDER, arrowcolor=TEXT, padding=4,
#     )
#     style.map(
#         "TCombobox",
#         fieldbackground=[("readonly", "#ffffff")],
#         bordercolor=[("focus", BLUE)],
#     )

#     style.configure("TCheckbutton", background=CARD, font=FONT)
#     style.map("TCheckbutton", background=[("active", CARD)])

#     # greyed-out ("blurred") look for a locked section
#     style.map("TLabel", foreground=[("disabled", DISABLED_FG)])
#     style.map("TCheckbutton", foreground=[("disabled", DISABLED_FG)])
#     style.map(
#         "TEntry",
#         fieldbackground=[("disabled", DISABLED_BG)],
#         foreground=[("disabled", DISABLED_FG)],
#     )
#     style.map(
#         "TCombobox",
#         fieldbackground=[("disabled", DISABLED_BG), ("readonly", "#ffffff")],
#         foreground=[("disabled", DISABLED_FG)],
#     )

#     # radio buttons (graph style)
#     style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
#     style.map("TRadiobutton", background=[("active", CARD)])

#     # table
#     style.configure(
#         "Treeview", background="#ffffff", fieldbackground="#ffffff",
#         foreground=TEXT, rowheight=24, bordercolor=BORDER,
#     )
#     style.map(
#         "Treeview",
#         background=[("selected", "#dbe8fb")],
#         foreground=[("selected", TEXT)],
#     )
#     style.configure(
#         "Treeview.Heading", background="#e9eef5", foreground=HEADER,
#         font=FONT_BOLD, relief="flat", padding=6,
#     )
#     style.map("Treeview.Heading", background=[("active", "#dde5f0")])

#     style.configure("TScrollbar", background=GREY, troughcolor=PAGE, bordercolor=PAGE)

#     return style


# # ============================================================
# # SHEET 2 APPLICATION  (UI = window, graph, table, hover)
# # ============================================================

# class Sheet2App(Sheet2Logic, tk.Frame):

#     def __init__(self, parent):
#         super().__init__(parent)
#         self.parent = parent

#         # state, queues, instrument workers and CSV recorder
#         # (all of this lives in smu_hioki_functionality.py)
#         self.init_logic()

#         # ---------------- UI ----------------
#         self.build_ui()
#         self.pack(fill="both", expand=True)

#         self.after(GUI_POLL_MS, self.process_gui)

#     # ========================================================
#     # BUILD UI
#     # ========================================================

#     def add_field(self, parent, text, variable, row, column, width=12):
#         ttk.Label(parent, text=text).grid(row=row, column=column, padx=5, pady=5)
#         ttk.Entry(parent, textvariable=variable, width=width).grid(
#             row=row, column=column + 1, padx=5
#         )

#     def build_ui(self):

#         apply_theme(self.winfo_toplevel())
#         self.configure(bg=PAGE)

#         # ---------------- header bar ----------------
#         header = tk.Frame(self, bg=HEADER)
#         header.pack(fill="x")

#         tk.Label(
#             header,
#             text="Keysight B2912B  +  Hioki IM3536",
#             bg=HEADER, fg=HEADER_TXT,
#             font=("Segoe UI", 14, "bold"),
#             padx=16, pady=10,
#         ).pack(side="left")

#         # ---------------- TOP ROW: two columns ----------------
#         #   left  column : Measurement Settings  +  Sweep Control (under it)
#         #   right column : Constant Voltage
#         top_row = ttk.Frame(self)
#         top_row.pack(fill="x", padx=12, pady=(12, 6))
#         top_row.columnconfigure(0, weight=3)
#         top_row.columnconfigure(1, weight=2)

#         left_col = ttk.Frame(top_row)
#         left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

#         right_col = ttk.Frame(top_row)
#         right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

#         # ---------------- measurement settings (left, top) ----------------
#         settings = ttk.LabelFrame(left_col, text="Measurement Settings")
#         settings.pack(fill="x", pady=(0, 6))

#         self.frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
#         self.add_field(settings, "Frequency (kHz)", self.frequency_var, 0, 0)
#         ttk.Button(
#             settings, text="Set Frequency", command=self.set_frequency,
#             style="Primary.TButton"
#         ).grid(row=0, column=2, padx=5)

#         self.start_voltage_var = tk.StringVar(value=str(DEFAULT_START_VOLTAGE))
#         self.add_field(settings, "Start Voltage (V)", self.start_voltage_var, 1, 0)

#         self.stop_voltage_var = tk.StringVar(value=str(DEFAULT_STOP_VOLTAGE))
#         self.add_field(settings, "Stop Voltage (V)", self.stop_voltage_var, 1, 2)

#         self.points_var = tk.StringVar(value=str(DEFAULT_POINTS))
#         self.add_field(settings, "Number of Points", self.points_var, 2, 0)

#         self.interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
#         self.add_field(settings, "Interval (ms)", self.interval_var, 2, 2)

#         ttk.Label(settings, text="Sweep Type").grid(row=3, column=0, padx=5, pady=5)
#         self.sweep_type_var = tk.StringVar(value="LINEAR")
#         ttk.Combobox(
#             settings,
#             textvariable=self.sweep_type_var,
#             values=SWEEP_TYPES,
#             state="readonly",
#             width=18,
#         ).grid(row=3, column=1, padx=5)

#         ttk.Label(settings, text="Graph Parameter").grid(row=3, column=2, padx=5, pady=5)
#         self.parameter_var = tk.StringVar(value="BOTH")
#         parameter_box = ttk.Combobox(
#             settings,
#             textvariable=self.parameter_var,
#             values=["CS", "CP", "BOTH"],
#             state="readonly",
#             width=18,
#         )
#         parameter_box.grid(row=3, column=3, padx=5)
#         parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

#         # ---------------- sweep control (left, under settings) ----------------
#         sweep_frame = ttk.LabelFrame(left_col, text="Sweep Control")
#         sweep_frame.pack(fill="x")

#         self.start_button = ttk.Button(
#             sweep_frame, text="▶ Start Sweep", command=self.start_sweep,
#             style="Success.TButton"
#         )
#         self.start_button.grid(row=0, column=0, padx=5, pady=5)

#         self.stop_button = ttk.Button(
#             sweep_frame, text="■ Stop Sweep", command=self.stop_sweep,
#             style="Danger.TButton"
#         )
#         self.stop_button.grid(row=0, column=1, padx=5, pady=5)

#         self.clear_button = ttk.Button(
#             sweep_frame, text="✕  Clear Graph", command=self.clear_graph_clicked
#         )
#         self.clear_button.grid(row=0, column=2, padx=5, pady=5)

#         self.overlay_var = tk.BooleanVar(value=True)
#         ttk.Checkbutton(
#             sweep_frame,
#             text="Overlay new frequency on the same graph",
#             variable=self.overlay_var,
#         ).grid(row=1, column=0, columnspan=4, sticky="w", padx=8, pady=(0, 5))

#         # ---------------- constant voltage (right column, top) ----------------
#         constant_frame = ttk.LabelFrame(right_col, text="Constant Voltage")
#         constant_frame.pack(fill="x", pady=(0, 6))

#         # row 0 : Frequency + Set Frequency
#         self.const_frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
#         self.add_field(constant_frame, "Frequency (kHz)", self.const_frequency_var, 0, 0)
#         ttk.Button(
#             constant_frame, text="Set Frequency", command=self.set_const_frequency,
#             style="Primary.TButton"
#         ).grid(row=0, column=2, padx=5, pady=5, sticky="ew")

#         # row 1 : Voltage + Set Voltage   |   Limit + Set Limit
#         self.constant_voltage_var = tk.StringVar(value="0")
#         self.add_field(constant_frame, "Voltage (V)", self.constant_voltage_var, 1, 0)
#         ttk.Button(
#             constant_frame, text="Set Voltage", command=self.set_voltage_clicked,
#             style="Success.TButton"
#         ).grid(row=1, column=2, padx=5, pady=5, sticky="ew")

#         self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
#         self.add_field(constant_frame, "Limit (Compliance)", self.compliance_var, 1, 3)
#         ttk.Button(
#             constant_frame, text="Set Limit", command=self.set_compliance,
#             style="Primary.TButton"
#         ).grid(row=1, column=5, padx=5, pady=5, sticky="ew")

#         self.const_interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
#         self.add_field(constant_frame, "Interval (ms)", self.const_interval_var, 2, 0)

#         ttk.Label(constant_frame, text="Graph Parameter").grid(
#             row=2, column=3, padx=5, pady=5
#         )
#         const_parameter_box = ttk.Combobox(
#             constant_frame,
#             textvariable=self.parameter_var,     
#             values=["CS", "CP", "BOTH"],
#             state="readonly",
#             width=12,
#         )
#         const_parameter_box.grid(row=2, column=4, padx=5, pady=5)
#         const_parameter_box.bind("<<ComboboxSelected>>", lambda event: self.update_graph())

#         # ---------------- constant control (right column, under it) ----------------
#         const_control = ttk.LabelFrame(right_col, text="Constant Control")
#         const_control.pack(fill="x")

#         self.const_start_button = ttk.Button(
#             const_control, text="▶ Start Constant", command=self.start_constant,
#             style="Success.TButton"
#         )
#         self.const_start_button.grid(row=0, column=0, padx=5, pady=5)

#         self.const_stop_button = ttk.Button(
#             const_control, text="■ Stop", command=self.stop_sweep,
#             style="Danger.TButton"
#         )
#         self.const_stop_button.grid(row=0, column=1, padx=5, pady=5)

#         self.const_clear_button = ttk.Button(
#             const_control, text="✕  Clear Graph", command=self.clear_graph_clicked
#         )
#         self.const_clear_button.grid(row=0, column=2, padx=5, pady=5)

#         self.const_overlay_var = tk.BooleanVar(value=True)
#         ttk.Checkbutton(
#             const_control,
#             text="Overlay new voltage on the same graph",
#             variable=self.const_overlay_var,
#         ).grid(row=1, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 5))

#         # the four boxes that get locked / unlocked (see lock_for)
#         self.settings_frame = settings
#         self.sweep_frame = sweep_frame
#         self.constant_frame = constant_frame
#         self.const_control = const_control

#         # ---------------- status + LIVE reading ----------------
#         status_frame = ttk.LabelFrame(self, text="Status")
#         status_frame.pack(fill="x", padx=12, pady=6)

#         self.status_var = tk.StringVar(value="Connecting...")
#         ttk.Label(status_frame, textvariable=self.status_var).pack(
#             side="left", padx=10, pady=5
#         )

#         self.point_status_var = tk.StringVar(value="Points: 0 / 0")
#         ttk.Label(status_frame, textvariable=self.point_status_var).pack(
#             side="left", padx=20
#         )

#         self.live_var = tk.StringVar(value="V = ---     Cs = ---     Cp = ---")
#         tk.Label(
#             status_frame,
#             textvariable=self.live_var,
#             font=("Consolas", 11, "bold"),
#             bg=CARD, fg=BLUE,
#         ).pack(side="right", padx=10)

#         # ---------------- graph ----------------
#         graph_frame = ttk.LabelFrame(self, text="Cs / Cp vs Voltage")
#         graph_frame.pack(fill="both", expand=True, padx=12, pady=6)

#         # ---- graph style: Dots (dots + line) / Line (straight line only) ----
#         self.graph_style = tk.StringVar(value="Dots")

#         style_bar = tk.Frame(graph_frame, bg=CARD)
#         style_bar.pack(fill="x", padx=8, pady=(4, 0))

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

#         self.figure = Figure(figsize=(8, 5), dpi=100, constrained_layout=True)
#         self.ax = self.figure.add_subplot(111)     # LEFT  Y axis -> Cs
#         self.ax2 = self.ax.twinx()                 # RIGHT Y axis -> Cp
#         self._last_draw = 0.0

#         self.ax.set_xlabel("Voltage (V)", fontsize=11)
#         self.ax.set_ylabel(f"Cs ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][0])
#         self.ax2.set_ylabel(f"Cp ({CAP_UNIT})", fontsize=11, color=RUN_COLORS[0][1])
#         self.ax.tick_params(axis="y", colors=RUN_COLORS[0][0])
#         self.ax2.tick_params(axis="y", colors=RUN_COLORS[0][1])

#         self.ax.set_title(
#             "Capacitance vs Voltage", fontsize=14, fontweight="bold", color=HEADER
#         )
#         self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)

#         for spine in list(self.ax.spines.values()) + list(self.ax2.spines.values()):
#             spine.set_color(BORDER)

#         # many ticks, written like the instrument: -594.663 nF
#         for axis in (self.ax, self.ax2):
#             axis.yaxis.set_major_locator(MaxNLocator(nbins=14))
#             axis.yaxis.set_major_formatter(FuncFormatter(nf_tick))

#         # The Cs / Cp lines are created per sweep in new_run(), so every
#         # frequency gets its own pair of lines on this same graph.

#         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # Hover tooltip (on the top axis so no line hides it)
#         self.hover = self.ax2.annotate(
#             "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
#             bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
#             arrowprops=dict(arrowstyle="->"), zorder=10,
#         )
#         self.hover.set_visible(False)
#         self.canvas.mpl_connect("motion_notify_event", self.on_hover)

#         # ---------------- results table ----------------
#         table_frame = ttk.LabelFrame(self, text="Results")
#         # table_frame.pack(fill="both", padx=12, pady=(6, 12))

#         columns = ("Point", "Voltage", "Frequency", f"Cs ({CAP_UNIT})", f"Cp ({CAP_UNIT})")
#         self.tree = ttk.Treeview(
#             table_frame, columns=columns, show="headings", height=8
#         )
#         for col in columns:
#             self.tree.heading(col, text=col)
#             self.tree.column(col, width=120, anchor="center")

#         self.tree.tag_configure("odd", background="#f5f8fc")
#         self.tree.tag_configure("even", background="#ffffff")

#         scrollbar = ttk.Scrollbar(
#             table_frame, orient="vertical", command=self.tree.yview
#         )
#         self.tree.configure(yscrollcommand=scrollbar.set)
#         self.tree.pack(side="left", fill="both", expand=True)
#         scrollbar.pack(side="right", fill="y")
        

#     # ========================================================
#     # LOCK / UNLOCK SECTIONS  (grey out the part that is not in use)
#     # ========================================================

#     def set_enabled(self, widget, enabled):
#         """Enable / disable every entry, list, button and label inside widget."""
#         for child in widget.winfo_children():
#             self.set_enabled(child, enabled)
#             try:
#                 if isinstance(child, ttk.Combobox):
#                     child.configure(state="readonly" if enabled else "disabled")
#                 elif isinstance(child, (ttk.Entry, ttk.Button,
#                                         ttk.Checkbutton, ttk.Label)):
#                     child.state(["!disabled"] if enabled else ["disabled"])
#             except tk.TclError:
#                 pass

#     def lock_for(self, mode):
#         """mode "SWEEP"    -> Constant boxes are greyed out
#            mode "CONSTANT" -> Measurement Settings + Sweep Control are greyed out
#            mode None       -> everything is usable again"""
#         if mode == "SWEEP":
#             self.set_enabled(self.constant_frame, False)
#             self.set_enabled(self.const_control, False)
#         elif mode == "CONSTANT":
#             self.set_enabled(self.settings_frame, False)
#             self.set_enabled(self.sweep_frame, False)
#         else:
#             for frame in (self.settings_frame, self.sweep_frame,
#                           self.constant_frame, self.const_control):
#                 self.set_enabled(frame, True)

#     def set_const_frequency(self):
#         """Set Frequency button of the Constant Voltage box."""
#         self.frequency_var.set(self.const_frequency_var.get())
#         self.set_frequency()
#     # ========================================================
#     # RUNS  (one run = one sweep at one frequency)
#     # ========================================================

#     def new_run(self, frequency_khz, settings, tag=None):
#         """Create the Cs / Cp lines for a new run and make it the current one."""
#         tag = tag or f"{frequency_khz:g} kHz"
#         index = len(self.runs)
#         cs_color, cp_color = RUN_COLORS[index % len(RUN_COLORS)]

#         # Cs = clear line on top, Cp = wide faint line underneath,
#         # so both stay visible even when they overlap.
#         cs_line, = self.ax.plot(           # Cs -> LEFT axis
#             [], [], color=cs_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
#             label=f"Cs  {tag}",
#         )
#         cp_line, = self.ax2.plot(          # Cp -> RIGHT axis
#             [], [], color=cp_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
#             label=f"Cp  {tag}",
#         )

#         run = {
#             "freq": float(frequency_khz),
#             "settings": settings,
#             "voltages": [],
#             "cs": [],
#             "cp": [],
#             "cs_line": cs_line,
#             "cp_line": cp_line,
#         }
#         self.runs.append(run)
#         self.attach_current_run(run)
#         return run
    
#     def current_marker(self):
#         """Dots mode = round dots on the line. Line mode = no dots."""
#         return "o" if self.graph_style.get() == "Dots" else "None"

#     def apply_graph_style(self):
#         """Switch every Cs / Cp curve on the graph between Dots and Line."""
#         marker = self.current_marker()

#         for run in self.runs:
#             run["cs_line"].set_marker(marker)
#             run["cp_line"].set_marker(marker)

#         self.canvas.draw_idle()

#     def set_axes_mode(self, mode):
#         """X axis = time for constant runs, voltage for sweeps."""
#         if mode == "CONSTANT":
#             self.ax.set_xlabel("Time (s)", fontsize=11)
#             self.ax.set_title("Capacitance vs Time", fontsize=14,
#                               fontweight="bold", color=HEADER)
#         else:
#             self.ax.set_xlabel("Voltage (V)", fontsize=11)
#             self.ax.set_title("Capacitance vs Voltage", fontsize=14,
#                               fontweight="bold", color=HEADER)

#     def remove_all_runs(self):
#         """Remove every curve from the graph and forget all sweeps."""
#         for run in self.runs:
#             for key in ("cs_line", "cp_line"):
#                 try:
#                     run[key].remove()
#                 except Exception:
#                     pass
#         self.runs.clear()
#         self.voltages = []
#         self.cs_values = []
#         self.cp_values = []
#         self.results.clear()
#         self.sweep_range = None
#         self.graph_mode = None
#         self.const_lock = None
#         self.set_axes_mode("SWEEP")
#         self.hover.set_visible(False)

#         for item in self.tree.get_children():
#             self.tree.delete(item)

#     def clear_graph_clicked(self):
#         if self.running_sweep:
#             messagebox.showwarning("Sweep Running", "Stop the sweep first.")
#             return
#         self.remove_all_runs()
#         self.live_var.set("V = ---     Cs = ---     Cp = ---")
#         self.point_status_var.set("Points: 0 / 0")
#         self.status_var.set("Graph cleared")
#         self.update_graph()

#     # ========================================================
#     # HOVER TOOLTIP
#     # ========================================================

#     def on_hover(self, event):
#         if event.inaxes not in (self.ax, self.ax2) or event.x is None or not self.runs:
#             if self.hover.get_visible():
#                 self.hover.set_visible(False)
#                 self.canvas.draw_idle()
#             return

#         best, best_dist = None, None
#         for r_index, run in enumerate(self.runs):
#             for key, axis, visible in (
#                 ("cs", self.ax,  run["cs_line"].get_visible()),
#                 ("cp", self.ax2, run["cp_line"].get_visible()),
#             ):
#                 if not visible:
#                     continue
#                 for i, c in enumerate(run[key]):
#                     if not is_valid_pf(c):
#                         continue
#                     px, py = axis.transData.transform((run["voltages"][i], c * PF_TO_NF))
#                     dist = (px - event.x) ** 2 + (py - event.y) ** 2
#                     if best_dist is None or dist < best_dist:
#                         best_dist = dist
#                         best = (r_index, i, px, py)

#         if best is None:
#             return

#         r_index, i, px, py = best
#         run = self.runs[r_index]
#         volt = run["voltages"][i]
#         cs = run["cs"][i]
#         cp = run["cp"][i]
#         cs_text = cap_text(cs) if is_valid_pf(cs) else INVALID_TEXT
#         cp_text = cap_text(cp) if is_valid_pf(cp) else INVALID_TEXT

#         # tooltip lives on ax2, so convert the pixel point to ax2 coordinates
#         ax_x, ax_y = self.ax2.transData.inverted().transform((px, py))
#         self.hover.xy = (ax_x, ax_y)

#         if self.graph_mode == "CONSTANT":
#             head = (f"{run['settings']['voltage']:g} V   Reading #{i + 1}\n"
#                     f"At t = {volt:.2f} s:\n")
#         else:
#             head = (f"{run['freq']:g} kHz   Reading #{i + 1}\n"
#                     f"At {volt:+.4f} V:\n")
#         self.hover.set_text(head + f"Cs = {cs_text}   (left)\nCp = {cp_text}   (right)")
#         self.hover.set_visible(True)
#         self.canvas.draw_idle()

#     # ========================================================
#     # GUI PROCESS  (the ONLY place where worker threads reach the GUI)
#     # ========================================================

#     def process_gui(self):
#         try:
#             while True:
#                 try:
#                     item = self.gui_results.get_nowait()
#                 except queue.Empty:
#                     break

#                 kind = item[0]

#                 if kind == "measurement":
#                     self.add_measurement(*item[1:])
#                 elif kind == "status":
#                     self.status_var.set(item[1])
#                 elif kind == "points":
#                     self.point_status_var.set(item[1])
#                 elif kind == "error":
#                     messagebox.showerror("Sweep Error", item[1])
#                 elif kind == "saved":
#                     show_saved_popup(self, item[1])
#                 elif kind == "finished":
#                     self.start_button.config(state="normal")
#                     self.const_start_button.config(state="normal")
#                     self.stop_button.config(state="normal")
#                     self.lock_for(None)      # unlock every section
#                     self.update_graph()      # final, complete redraw

#         except Exception as e:
#             print("GUI polling error:", e)

#         try:
#             self.after(GUI_POLL_MS, self.process_gui)
#         except tk.TclError:
#             pass

#     # ========================================================
#     # ADD MEASUREMENT  (called from process_gui, main thread)
#     # ========================================================

#     def add_measurement(self, point, voltage, frequency, cs_pf, cp_pf):

#         cs_ok = is_valid_pf(cs_pf)
#         cp_ok = is_valid_pf(cp_pf)

#         # NaN = gap in the graph (never a 1e34 spike)
#         # X = time since Start Constant (constant run) or the voltage (sweep)
#         x = (time.perf_counter() - self.run_t0) if self.graph_mode == "CONSTANT" \
#             else float(voltage)
#         self.voltages.append(x)
#         self.cs_values.append(cs_pf if cs_ok else float("nan"))
#         self.cp_values.append(cp_pf if cp_ok else float("nan"))

#         item = self.tree.insert(
#             "",
#             "end",
#             values=(
#                 point,
#                 f"{voltage:.9g}",
#                 f"{frequency:.6g}",
#                 f"{cs_pf * PF_TO_NF:.6g}" if cs_ok else INVALID_TEXT,
#                 f"{cp_pf * PF_TO_NF:.6g}" if cp_ok else INVALID_TEXT,
#             ),
#             tags=("odd" if len(self.tree.get_children()) % 2 else "even",),
#         )
#         self.tree.see(item)

#         cs_text = cap_text(cs_pf) if cs_ok else INVALID_TEXT
#         cp_text = cap_text(cp_pf) if cp_ok else INVALID_TEXT
#         self.live_var.set(
#             f"{frequency:g} kHz   V = {voltage:+.3f} V     "
#             f"Cs = {cs_text}     Cp = {cp_text}"
#         )

#         # Redraw the graph only every GRAPH_REDRAW_S (the final redraw
#         # happens when the sweep finishes), so drawing never slows reading.
#         now = time.perf_counter()
#         if now - self._last_draw >= GRAPH_REDRAW_S:
#             self._last_draw = now
#             self.update_graph()

#     # ========================================================
#     # UPDATE GRAPH
#     # ========================================================

#     def fit_axis(self, ax, values):
#         """Scale one Y axis to its own readings only."""
#         if not values:
#             ax.set_ylim(0.0, 1.0)
#             return
#         ymin, ymax = min(values), max(values)
#         if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
#             margin = max(abs(ymin) * 0.01, 0.01)
#         else:
#             margin = (ymax - ymin) * 0.05
#         ax.set_ylim(ymin - margin, ymax + margin)

#     def update_graph(self):

#         parameter = self.parameter_var.get()
#         show_cs = parameter in ("CS", "BOTH")
#         show_cp = parameter in ("CP", "BOTH")

#         # ---- every sweep (frequency) gets drawn on the same graph ----
#         cs_shown, cp_shown = [], []
#         for run in self.runs:
#             run["cs_line"].set_data(run["voltages"], to_nf(run["cs"]))
#             run["cp_line"].set_data(run["voltages"], to_nf(run["cp"]))
#             run["cs_line"].set_visible(show_cs)
#             run["cp_line"].set_visible(show_cp)

#             # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
#             if show_cs:
#                 cs_shown.extend(v * PF_TO_NF for v in run["cs"] if is_valid_pf(v))
#             if show_cp:
#                 cp_shown.extend(v * PF_TO_NF for v in run["cp"] if is_valid_pf(v))

#         self.fit_axis(self.ax, cs_shown)       # left  = Cs
#         self.fit_axis(self.ax2, cp_shown)      # right = Cp
#         self.ax.get_yaxis().set_visible(show_cs)
#         self.ax2.get_yaxis().set_visible(show_cp)

#         # ---- X axis: the whole sweep range, or the data if no sweep yet ----
#         any_points = any(run["voltages"] for run in self.runs)

#         if self.sweep_range:
#             self.ax.set_xlim(*self.sweep_range)
#         elif any_points:
#             all_x = [x for run in self.runs for x in run["voltages"]]
#             xmin, xmax = min(all_x), max(all_x)
#             if math.isclose(xmin, xmax):
#                 xmin, xmax = xmin - 1.0, xmax + 1.0
#             self.ax.set_xlim(xmin, xmax)

#         # ---- one legend for both axes ----
#         handles = []
#         for run in self.runs:
#             if show_cs:
#                 handles.append(run["cs_line"])
#             if show_cp:
#                 handles.append(run["cp_line"])

#         old_legend = self.ax2.get_legend()
#         if handles:
#             self.ax2.legend(handles=handles, loc="best")
#         elif old_legend is not None:
#             old_legend.remove()

#         self.canvas.draw_idle()

#     # ========================================================
#     # CLEANUP
#     # ========================================================

#     def destroy(self):

#         self.shutdown_logic()

#         super().destroy()


# # ============================================================
# # OPEN SHEET 2
# # ============================================================

# def open_sheet2(parent):

#     window = tk.Toplevel(parent)
#     window.title("Sheet 2 - Keysight SMU + Hioki")
#     window.geometry("1200x850")
#     window.minsize(1000, 700)

#     sheet2 = Sheet2App(window)

#     def close_window():
#         try:
#             sheet2.destroy()
#         except Exception:
#             pass
#         try:
#             window.destroy() 
#         except Exception:
#             pass

#     window.protocol("WM_DELETE_WINDOW", close_window)

#     return window


# if __name__ == "__main__":

#     start_monitor()

#     root = tk.Tk()
#     root.title("Instrument Measurement Application")
#     root.geometry("1300x900")

#     open_sheet2(root)

#     root.mainloop()
#     close_all()


import math
import queue
import time

import tkinter as tk
from tkinter import ttk, messagebox

from matplotlib.figure import Figure
from matplotlib.ticker import FormatStrFormatter, FuncFormatter, MaxNLocator
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from auto_save import show_saved_popup
from hioki_functionality import start_monitor, close_all

from smu_hioki_functionality import (
    DEFAULT_FREQUENCY_KHZ,
    DEFAULT_START_VOLTAGE,
    DEFAULT_STOP_VOLTAGE,
    DEFAULT_POINTS,
    DEFAULT_INTERVAL_MS,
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
# ENGINEERING UNITS (same style as the Hioki screen)
# smu_hioki_functionality gives Cs / Cp in pF. They are converted
# only for DISPLAY here:  graph + table in nF, text with auto prefix.
# ------------------------------------------------------------
PF_TO_NF = 1e-3          # pF -> nF
CAP_UNIT = "nF"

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
    """pF value (from the functionality file) -> engineering text."""
    return format_engineering(pf_value * 1e-12, "F")


def to_nf(values):
    """list of pF values (NaN / junk kept as they are) -> nF for plotting."""
    return [v * PF_TO_NF if is_valid_pf(v) else v for v in values]


def nf_tick(value, _pos=None):
    """Y-axis tick label in the instrument style: -594.663 nF."""
    return format_engineering(value * 1e-9, "F")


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
    style.map("TRadiobutton", background=[("active", CARD)])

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
        header.pack(fill="x")

        tk.Label(
            header,
            text="Keysight B2912B  +  Hioki IM3536",
            bg=HEADER, fg=HEADER_TXT,
            font=("Segoe UI", 14, "bold"),
            padx=16, pady=10,
        ).pack(side="left")

        # ---------------- TOP ROW: two columns ----------------
        #   left  column : Measurement Settings  +  Sweep Control (under it)
        #   right column : Constant Voltage
        top_row = ttk.Frame(self)
        top_row.pack(fill="x", padx=12, pady=(12, 6))
        top_row.columnconfigure(0, weight=3)
        top_row.columnconfigure(1, weight=2)

        left_col = ttk.Frame(top_row)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        right_col = ttk.Frame(top_row)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        # ---------------- measurement settings (left, top) ----------------
        settings = ttk.LabelFrame(left_col, text="Measurement Settings")
        settings.pack(fill="x", pady=(0, 6))

        self.frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
        self.add_field(settings, "Frequency (kHz)", self.frequency_var, 0, 0)
        ttk.Button(
            settings, text="Set Frequency", command=self.set_frequency,
            style="Primary.TButton"
        ).grid(row=0, column=2, padx=5)

        self.start_voltage_var = tk.StringVar(value=str(DEFAULT_START_VOLTAGE))
        self.add_field(settings, "Start Voltage (V)", self.start_voltage_var, 1, 0)

        self.stop_voltage_var = tk.StringVar(value=str(DEFAULT_STOP_VOLTAGE))
        self.add_field(settings, "Stop Voltage (V)", self.stop_voltage_var, 1, 2)

        self.points_var = tk.StringVar(value=str(DEFAULT_POINTS))
        self.add_field(settings, "Number of Points", self.points_var, 2, 0)

        self.interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
        self.add_field(settings, "Interval (ms)", self.interval_var, 2, 2)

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

        # ---------------- sweep control (left, under settings) ----------------
        sweep_frame = ttk.LabelFrame(left_col, text="Sweep Control")
        sweep_frame.pack(fill="x")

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
        ttk.Checkbutton(
            sweep_frame,
            text="Overlay new frequency on the same graph",
            variable=self.overlay_var,
        ).grid(row=1, column=0, columnspan=4, sticky="w", padx=8, pady=(0, 5))

        # ---------------- constant voltage (right column, top) ----------------
        constant_frame = ttk.LabelFrame(right_col, text="Constant Voltage")
        constant_frame.pack(fill="x", pady=(0, 6))

        # row 0 : Frequency + Set Frequency
        self.const_frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
        self.add_field(constant_frame, "Frequency (kHz)", self.const_frequency_var, 0, 0)
        ttk.Button(
            constant_frame, text="Set Frequency", command=self.set_const_frequency,
            style="Primary.TButton"
        ).grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        # row 1 : Voltage + Set Voltage   |   Limit + Set Limit
        self.constant_voltage_var = tk.StringVar(value="0")
        self.add_field(constant_frame, "Voltage (V)", self.constant_voltage_var, 1, 0)
        ttk.Button(
            constant_frame, text="Set Voltage", command=self.set_voltage_clicked,
            style="Success.TButton"
        ).grid(row=1, column=2, padx=5, pady=5, sticky="ew")

        self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
        self.add_field(constant_frame, "Limit (Compliance)", self.compliance_var, 1, 3)
        ttk.Button(
            constant_frame, text="Set Limit", command=self.set_compliance,
            style="Primary.TButton"
        ).grid(row=1, column=5, padx=5, pady=5, sticky="ew")

        self.const_interval_var = tk.StringVar(value=str(DEFAULT_INTERVAL_MS))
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

        # ---------------- constant control (right column, under it) ----------------
        const_control = ttk.LabelFrame(right_col, text="Constant Control")
        const_control.pack(fill="x")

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
        ttk.Checkbutton(
            const_control,
            text="Overlay new voltage on the same graph",
            variable=self.const_overlay_var,
        ).grid(row=1, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 5))

        # the four boxes that get locked / unlocked (see lock_for)
        self.settings_frame = settings
        self.sweep_frame = sweep_frame
        self.constant_frame = constant_frame
        self.const_control = const_control

        # ---------------- status + LIVE reading ----------------
        status_frame = ttk.LabelFrame(self, text="Status")
        status_frame.pack(fill="x", padx=12, pady=6)

        self.status_var = tk.StringVar(value="Connecting...")
        ttk.Label(status_frame, textvariable=self.status_var).pack(
            side="left", padx=10, pady=5
        )

        self.point_status_var = tk.StringVar(value="Points: 0 / 0")
        ttk.Label(status_frame, textvariable=self.point_status_var).pack(
            side="left", padx=20
        )

        self.live_var = tk.StringVar(value="V = ---     Cs = ---     Cp = ---")
        tk.Label(
            status_frame,
            textvariable=self.live_var,
            font=("Consolas", 11, "bold"),
            bg=CARD, fg=BLUE,
        ).pack(side="right", padx=10)

        # ---------------- graph ----------------
        graph_frame = ttk.LabelFrame(self, text="Cs / Cp vs Voltage")
        graph_frame.pack(fill="both", expand=True, padx=12, pady=6)

        # ---- graph style: Dots (dots + line) / Line (straight line only) ----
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

        self.figure = Figure(figsize=(8, 5), dpi=100, constrained_layout=True)
        self.ax = self.figure.add_subplot(111)     # LEFT  Y axis -> Cs
        self.ax2 = self.ax.twinx()                 # RIGHT Y axis -> Cp
        self._last_draw = 0.0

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

        # many ticks, written like the instrument: -594.663 nF
        for axis in (self.ax, self.ax2):
            axis.yaxis.set_major_locator(MaxNLocator(nbins=14))
            axis.yaxis.set_major_formatter(FuncFormatter(nf_tick))

        # The Cs / Cp lines are created per sweep in new_run(), so every
        # frequency gets its own pair of lines on this same graph.

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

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
                                        ttk.Checkbutton, ttk.Label)):
                    child.state(["!disabled"] if enabled else ["disabled"])
            except tk.TclError:
                pass

    def lock_for(self, mode):
        """mode "SWEEP"    -> Constant boxes are greyed out
           mode "CONSTANT" -> Measurement Settings + Sweep Control are greyed out
           mode None       -> everything is usable again"""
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

        # Cs = clear line on top, Cp = wide faint line underneath,
        # so both stay visible even when they overlap.
        cs_line, = self.ax.plot(           # Cs -> LEFT axis
            [], [], color=cs_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
            label=f"Cs  {tag}",
        )
        cp_line, = self.ax2.plot(          # Cp -> RIGHT axis
            [], [], color=cp_color, marker=self.current_marker(), markersize=2.5, linewidth=1.5,
            label=f"Cp  {tag}",
        )

        run = {
            "freq": float(frequency_khz),
            "settings": settings,
            "voltages": [],
            "cs": [],
            "cp": [],
            "cs_line": cs_line,
            "cp_line": cp_line,
        }
        self.runs.append(run)
        self.attach_current_run(run)
        return run
    
    def current_marker(self):
        """Dots mode = round dots on the line. Line mode = no dots."""
        return "o" if self.graph_style.get() == "Dots" else "None"

    def apply_graph_style(self):
        """Switch every Cs / Cp curve on the graph between Dots and Line."""
        marker = self.current_marker()

        for run in self.runs:
            run["cs_line"].set_marker(marker)
            run["cp_line"].set_marker(marker)

        self.canvas.draw_idle()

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
            for key in ("cs_line", "cp_line"):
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
                ("cs", self.ax,  run["cs_line"].get_visible()),
                ("cp", self.ax2, run["cp_line"].get_visible()),
            ):
                if not visible:
                    continue
                for i, c in enumerate(run[key]):
                    if not is_valid_pf(c):
                        continue
                    px, py = axis.transData.transform((run["voltages"][i], c * PF_TO_NF))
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
        try:
            while True:
                try:
                    item = self.gui_results.get_nowait()
                except queue.Empty:
                    break

                kind = item[0]

                if kind == "measurement":
                    self.add_measurement(*item[1:])
                elif kind == "status":
                    self.status_var.set(item[1])
                elif kind == "points":
                    self.point_status_var.set(item[1])
                elif kind == "error":
                    messagebox.showerror("Sweep Error", item[1])
                elif kind == "saved":
                    show_saved_popup(self, item[1])
                elif kind == "finished":
                    self.start_button.config(state="normal")
                    self.const_start_button.config(state="normal")
                    self.stop_button.config(state="normal")
                    self.lock_for(None)      # unlock every section
                    self.update_graph()      # final, complete redraw

        except Exception as e:
            print("GUI polling error:", e)

        try:
            self.after(GUI_POLL_MS, self.process_gui)
        except tk.TclError:
            pass

    # ========================================================
    # ADD MEASUREMENT  (called from process_gui, main thread)
    # ========================================================

    def add_measurement(self, point, voltage, frequency, cs_pf, cp_pf):

        cs_ok = is_valid_pf(cs_pf)
        cp_ok = is_valid_pf(cp_pf)

        # NaN = gap in the graph (never a 1e34 spike)
        # X = time since Start Constant (constant run) or the voltage (sweep)
        x = (time.perf_counter() - self.run_t0) if self.graph_mode == "CONSTANT" \
            else float(voltage)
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
                f"{cs_pf * PF_TO_NF:.6g}" if cs_ok else INVALID_TEXT,
                f"{cp_pf * PF_TO_NF:.6g}" if cp_ok else INVALID_TEXT,
            ),
            tags=("odd" if len(self.tree.get_children()) % 2 else "even",),
        )
        self.tree.see(item)

        cs_text = cap_text(cs_pf) if cs_ok else INVALID_TEXT
        cp_text = cap_text(cp_pf) if cp_ok else INVALID_TEXT
        self.live_var.set(
            f"{frequency:g} kHz   V = {voltage:+.3f} V     "
            f"Cs = {cs_text}     Cp = {cp_text}"
        )

        # Redraw the graph only every GRAPH_REDRAW_S (the final redraw
        # happens when the sweep finishes), so drawing never slows reading.
        now = time.perf_counter()
        if now - self._last_draw >= GRAPH_REDRAW_S:
            self._last_draw = now
            self.update_graph()

    # ========================================================
    # UPDATE GRAPH
    # ========================================================

    def fit_axis(self, ax, values):
        """Scale one Y axis to its own readings only."""
        if not values:
            ax.set_ylim(0.0, 1.0)
            return
        ymin, ymax = min(values), max(values)
        if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
            margin = max(abs(ymin) * 0.01, 0.01)
        else:
            margin = (ymax - ymin) * 0.05
        ax.set_ylim(ymin - margin, ymax + margin)

    def update_graph(self):

        parameter = self.parameter_var.get()
        show_cs = parameter in ("CS", "BOTH")
        show_cp = parameter in ("CP", "BOTH")

        # ---- every sweep (frequency) gets drawn on the same graph ----
        cs_shown, cp_shown = [], []
        for run in self.runs:
            run["cs_line"].set_data(run["voltages"], to_nf(run["cs"]))
            run["cp_line"].set_data(run["voltages"], to_nf(run["cp"]))
            run["cs_line"].set_visible(show_cs)
            run["cp_line"].set_visible(show_cp)

            # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
            if show_cs:
                cs_shown.extend(v * PF_TO_NF for v in run["cs"] if is_valid_pf(v))
            if show_cp:
                cp_shown.extend(v * PF_TO_NF for v in run["cp"] if is_valid_pf(v))

        self.fit_axis(self.ax, cs_shown)       # left  = Cs
        self.fit_axis(self.ax2, cp_shown)      # right = Cp
        self.ax.get_yaxis().set_visible(show_cs)
        self.ax2.get_yaxis().set_visible(show_cp)

        # ---- X axis: the whole sweep range, or the data if no sweep yet ----
        any_points = any(run["voltages"] for run in self.runs)

        if self.sweep_range:
            self.ax.set_xlim(*self.sweep_range)
        elif any_points:
            all_x = [x for run in self.runs for x in run["voltages"]]
            xmin, xmax = min(all_x), max(all_x)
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

        old_legend = self.ax2.get_legend()
        if handles:
            self.ax2.legend(handles=handles, loc="best")
        elif old_legend is not None:
            old_legend.remove()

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
    window.title("Sheet 2 - Keysight SMU + Hioki")
    window.geometry("1200x850")
    window.minsize(1000, 700)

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

    start_monitor()

    root = tk.Tk()
    root.title("Instrument Measurement Application")
    root.geometry("1300x900")

    open_sheet2(root)

    root.mainloop()
    close_all()


