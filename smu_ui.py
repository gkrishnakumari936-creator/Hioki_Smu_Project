# import tkinter as tk
# from tkinter import ttk, messagebox

# import numpy as np
# from matplotlib.figure import Figure
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# from matplotlib.ticker import ScalarFormatter
# from hioki_functionality import get_status, start_monitor, close_all

# from smu_functionality import (
#     POLL_MS, LIVE_DISPLAY_POINTS, HOVER_PIXELS,
#     LIVE_START_TEXT, LIVE_STOP_TEXT, SWEEP_START_TEXT, SWEEP_STOP_TEXT,
#     GREEN, RED, GREY,
#     MeasurementController,
# )


# # ============================================================
# # THEME  -  soft, professional colours (all in this one file)
# # ============================================================

# PAGE       = "#eef2f7"   # window background (soft blue-grey)
# CARD       = "#ffffff"   # panels / group boxes
# BORDER     = "#d5dde8"
# TEXT       = "#2b3a4a"
# MUTED      = "#6b7c93"
# HEADER     = "#2c4a6e"   # top title bar + section titles
# HEADER_TXT = "#ffffff"

# ACCENT,   ACCENT_HV   = "#3b7dd8", "#2f68b8"
# OK_GREEN, OK_GREEN_HV = "#3d9b6e", "#318058"
# STOP_RED, STOP_RED_HV = "#d9534f", "#bd4440"
# BTN_GREY, BTN_GREY_HV = "#e6ebf2", "#d8dfe9"

# DISABLED_BG = "#e9edf2"
# DISABLED_FG = "#a3aebb"

# FONT      = ("Segoe UI", 10)
# FONT_BOLD = ("Segoe UI", 10, "bold")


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

#     button("TButton", BTN_GREY, BTN_GREY_HV, fg=TEXT)
#     button("Primary.TButton", ACCENT, ACCENT_HV)
#     button("Start.TButton", OK_GREEN, OK_GREEN_HV)
#     button("Stop.TButton", STOP_RED, STOP_RED_HV)

#     # inputs
#     style.configure(
#         "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
#         lightcolor=BORDER, darkcolor=BORDER, padding=4,
#     )
#     style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])

#     style.configure(
#         "TCombobox", fieldbackground="#ffffff", background=BTN_GREY,
#         bordercolor=BORDER, arrowcolor=TEXT, padding=4,
#     )
#     style.map(
#         "TCombobox",
#         fieldbackground=[("readonly", "#ffffff")],
#         bordercolor=[("focus", ACCENT)],
#     )
#     # radio buttons (graph style)
#     style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
#     style.map("TRadiobutton", background=[("active", CARD)])
#     # big live read-outs
#     style.configure(
#         "Value.TLabel", background=CARD, foreground=ACCENT,
#         font=("Segoe UI", 14, "bold"),
#     )

#     style.configure("TNotebook", background=PAGE, borderwidth=0)
#     style.configure(
#         "TNotebook.Tab", background=BTN_GREY, foreground=MUTED,
#         padding=(18, 8), font=FONT, borderwidth=0,
#     )
#     style.map(
#         "TNotebook.Tab",
#         # selected tab = solid blue with white bold text, others = grey
#         background=[("selected", ACCENT), ("active", BTN_GREY_HV)],
#         foreground=[("selected", "#ffffff"), ("active", TEXT)],
#         font=[("selected", FONT_BOLD)],
#         # keep every tab the same size (clam makes the selected tab bigger)
#         padding=[("selected", (18, 8))],
#         expand=[("selected", [0, 0, 0, 0])],
#     )

#     return style



# class LiveVIApp(tk.Frame):

#     def __init__(self, parent):
#         super().__init__(parent)
#         self.pack(fill="both", expand=True)

#         self.ctrl = MeasurementController()

#         # "Dots" = dots + line (current look), "Line" = straight line only
#         self.graph_style = tk.StringVar(value="Dots")
#         # Index (in the full lists) of the first point that is drawn
#         self._plot_start = 0
#         self._closing = False

#         self._build_ui()
#         self.after(POLL_MS, self._poll)

#     # ========================================================
#     # BUILD UI
#     # ========================================================

#     def _build_ui(self):
#         apply_theme(self.winfo_toplevel())
#         self.configure(bg=PAGE)

#         # ---------------- header bar ----------------
#         header = tk.Frame(self, bg=HEADER)
#         header.pack(fill="x")

#         tk.Label(
#             header,
#             text="Keysight B2912B  —  Voltage / Current",
#             bg=HEADER, fg=HEADER_TXT,
#             font=("Segoe UI", 14, "bold"),
#             padx=16, pady=10,
#         ).pack(side="left")

#         self._build_status_bar()

#         # ---------------- tabs ----------------
#         self.tabs = ttk.Notebook(self)
#         self.tabs.pack(fill="x", padx=12, pady=6)

#         live_tab = ttk.Frame(self.tabs, padding=10)
#         sweep_tab = ttk.Frame(self.tabs, padding=10)

#         self.tabs.add(live_tab, text="Constant Voltage — Live")
#         self.tabs.add(sweep_tab, text="Voltage Sweep — V-I")

#         self._build_live_tab(live_tab)
#         self._build_sweep_tab(sweep_tab)
#         self._build_timing()
#         self._build_readings()
#         self._build_graph()

#         self._update_run_ui()

#     def _build_status_bar(self):
#         status = ttk.LabelFrame(self, text="SMU Status", padding=5)
#         status.pack(fill="x", padx=12, pady=(12, 6))

#         # kept but not shown, because other code still updates them
#         self.status_var = tk.StringVar(value="")
#         self.output_var = tk.StringVar(value="")
#         self.run_indicator = tk.Label(status, text="● STOPPED", fg=RED, bg="#ffffff")

#         # Connection badge: green = connected, red = not connected
#         self.smu_badge = tk.Label(
#             status, text="● Disconnected", bg=STOP_RED, fg="white",
#             font=("Segoe UI", 10, "bold"), padx=14, pady=4,
#         )
#         self.smu_badge.pack(side="right", padx=10, pady=4)

#         self._update_smu_badge()

#     def _update_smu_badge(self):
#         if self._closing:
#             return
#         try:
#             if get_status().get("SMU"):
#                 self.smu_badge.config(text="● Connected", bg=OK_GREEN)
#             else:
#                 self.smu_badge.config(text="● Disconnected", bg=STOP_RED)
#             self.after(500, self._update_smu_badge)
#         except tk.TclError:
#             pass

#     def _build_live_tab(self, tab):
#         live = ttk.LabelFrame(tab, text="Constant-voltage settings", padding=8)
#         live.pack(fill="x")

#         self.live_voltage = tk.StringVar(value="1")
#         self.live_limit = tk.StringVar(value="100")

#         self._field(live, "Set voltage (V)", self.live_voltage, 0, 0)
#         self._field(live, "Current limit (µA)", self.live_limit, 0, 2)

#         # X axis is always TIME. Choose what is drawn on the Y axis.
#         self.live_y = tk.StringVar(value="Current (µA)")

#         ttk.Label(live, text="Graph: Time (X) vs").grid(
#             row=1, column=0, sticky="w", padx=4, pady=6
#         )

#         y_box = ttk.Combobox(
#             live, textvariable=self.live_y, state="readonly", width=16,
#             values=["Current (µA)", "Voltage (V)"],
#         )
#         y_box.grid(row=1, column=1, sticky="w", padx=4, pady=6)
#         y_box.bind("<<ComboboxSelected>>", lambda _event: self._draw())

#         self.live_start_btn = ttk.Button(
#             live, text=LIVE_START_TEXT, style="Start.TButton",
#             command=self.on_start_live,
#         )
#         self.live_start_btn.grid(row=1, column=3, padx=5)

#         self.live_stop_btn = ttk.Button(
#             live, text=LIVE_STOP_TEXT, style="Stop.TButton",
#             command=self.ctrl.stop,
#         )
#         self.live_stop_btn.grid(row=1, column=4, padx=5)

#         ttk.Button(live, text="✕  Clear Graph", command=self.ctrl.clear_graph).grid(
#             row=1, column=5, padx=5
#         )

#     def _build_sweep_tab(self, tab):
#         sweep = ttk.LabelFrame(tab, text="Voltage-sweep settings", padding=8)
#         sweep.pack(fill="x")

#         self.start_v = tk.StringVar(value="-3")
#         self.stop_v = tk.StringVar(value="3")
#         self.sweep_type = tk.StringVar(value="LINEAR")
#         self.sweep_limit = tk.StringVar(value="1000")

#         self._field(sweep, "Start voltage (V)", self.start_v, 0, 0)
#         self._field(sweep, "Stop voltage (V)", self.stop_v, 0, 2)

#         ttk.Label(sweep, text="Sweep type").grid(
#             row=1, column=0, padx=4, pady=6, sticky="w"
#         )
#         ttk.Combobox(
#             sweep, textvariable=self.sweep_type, state="readonly", width=14,
#             values=["LINEAR", "DOUBLE LINEAR"],
#         ).grid(row=1, column=1, padx=4, pady=6, sticky="w")

#         self._field(sweep, "Current limit (µA)", self.sweep_limit, 1, 2)

#         self.sweep_start_btn = ttk.Button(
#             sweep, text=SWEEP_START_TEXT, style="Start.TButton",
#             command=self.on_start_sweep,
#         )
#         self.sweep_start_btn.grid(row=2, column=0, padx=4, pady=6, sticky="w")

#         self.sweep_stop_btn = ttk.Button(
#             sweep, text=SWEEP_STOP_TEXT, style="Stop.TButton",
#             command=self.ctrl.stop,
#         )
#         self.sweep_stop_btn.grid(row=2, column=1, padx=4, pady=6, sticky="w")

#         ttk.Button(sweep, text="✕  Clear Graph", command=self.ctrl.clear_graph).grid(
#             row=2, column=2, padx=4, pady=6, sticky="w"
#         )

#     def _build_timing(self):

#         timing_frame = ttk.LabelFrame(
#             self,
#             text="Actual Measurement Timing",
#             padding=8,
#         )
#         timing_frame.pack(fill="x", padx=12, pady=6)

#         self.actual_interval_var = tk.StringVar(
#             value="Actual Interval: -- ms"
#         )

#         self.actual_rate_var = tk.StringVar(
#             value="Actual Rate: -- readings/sec"
#         )

#         self.total_readings_var = tk.StringVar(
#             value="Total Readings: 0"
#         )

#         ttk.Label(
#             timing_frame,
#             textvariable=self.actual_interval_var,
#         ).pack(side="left", padx=16, pady=8)

#         ttk.Label(
#             timing_frame,
#             textvariable=self.actual_rate_var,
#         ).pack(side="left", padx=16, pady=8)

#         ttk.Label(
#             timing_frame,
#             textvariable=self.total_readings_var,
#         ).pack(side="left", padx=16, pady=8)



     
#     def _build_readings(self):
#         reading_frame = ttk.LabelFrame(self, text="Readings", padding=8)
#         reading_frame.pack(fill="x", padx=12, pady=6)

#         self.measured_voltage_var = tk.StringVar(value="Voltage: -- V")
#         self.measured_current_var = tk.StringVar(value="Current: -- µA")
#         self.points_var = tk.StringVar(value="Points: 0")

#         ttk.Label(
#             reading_frame, textvariable=self.measured_voltage_var,
#             style="Value.TLabel",
#         ).pack(side="left", padx=12, pady=4)

#         ttk.Label(
#             reading_frame, textvariable=self.measured_current_var,
#             style="Value.TLabel",
#         ).pack(side="left", padx=24, pady=4)

#         ttk.Label(
#             reading_frame, textvariable=self.points_var,
#             font=("Segoe UI", 10), foreground=MUTED,
#         ).pack(side="right", padx=12, pady=4)

#     def _build_graph(self):
#         graph_frame = ttk.LabelFrame(self, text="Graph")
#         graph_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

#         # ---- graph style option: Dots / Line ----
#         style_bar = tk.Frame(graph_frame, bg=CARD)
#         style_bar.pack(fill="x", padx=10, pady=(6, 0))

#         tk.Label(
#             style_bar, text="Graph style:", bg=CARD, fg=TEXT, font=FONT_BOLD
#         ).pack(side="left")

#         ttk.Radiobutton(
#             style_bar, text="Dots", value="Dots",
#             variable=self.graph_style, command=self._apply_graph_style,
#         ).pack(side="left", padx=(10, 4))

#         ttk.Radiobutton(
#             style_bar, text="Line", value="Line",
#             variable=self.graph_style, command=self._apply_graph_style,
#         ).pack(side="left", padx=4)
#         self.fig = Figure(figsize=(10, 5.2), dpi=100, constrained_layout=True)
#         self.ax = self.fig.add_subplot(111)

#         self.ax.set_title(
#             "Waiting for measurement data",
#             fontsize=12, fontweight="bold", color=HEADER,
#         )
#         self.ax.set_xlabel("Time (s)")
#         self.ax.set_ylabel("Measured current (µA)")

#         self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)
#         self.ax.minorticks_on()
#         self.ax.grid(True, which="minor", color=BORDER, alpha=0.4, linewidth=0.4)

#         for spine in self.ax.spines.values():
#             spine.set_color(BORDER)

#         (self.line,) = self.ax.plot(
#             [], [], marker="o", markersize=4, linewidth=1.4,
#             linestyle="-", alpha=0.90, color="#2563eb",
#             label="Measured readings",
#         )

#         (self.latest_point,) = self.ax.plot(
#             [], [], marker="o", markersize=8, linestyle="None",
#             color="#ef4444", label="Latest reading",
#         )

#         self.ax.legend(loc="best")

#         self.ax.xaxis.set_major_formatter(ScalarFormatter(useOffset=False))
#         self.ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))

#         self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # Touch / hover a point to see its exact readings
#         self.hover = self.ax.annotate(
#             "", xy=(0, 0), xytext=(18, 18), textcoords="offset points",
#             bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
#             arrowprops=dict(arrowstyle="->"), zorder=10,
#         )
#         self.hover.set_visible(False)
#         self.canvas.mpl_connect("motion_notify_event", self._on_hover)
#         self.canvas.mpl_connect("button_press_event", self._on_hover)

#     @staticmethod
#     def _field(parent, label, variable, row, column):
#         ttk.Label(parent, text=label).grid(
#             row=row, column=column, padx=4, pady=5, sticky="w"
#         )
#         ttk.Entry(parent, textvariable=variable, width=12).grid(
#             row=row, column=column + 1, padx=4, pady=5, sticky="w"
#         )

#     # ========================================================
#     # BUTTON ACTIONS (UI -> controller)
#     # ========================================================

#     def on_start_live(self):
#         try:
#             self.ctrl.start_live(self.live_voltage.get(), self.live_limit.get())
#         except RuntimeError as exc:
#             messagebox.showinfo(
#                 "Measurement running", str(exc), parent=self.winfo_toplevel()
#             )
#         except ValueError as exc:
#             messagebox.showerror(
#                 "Invalid settings", str(exc), parent=self.winfo_toplevel()
#             )

#     def on_start_sweep(self):
#         try:
#             self.ctrl.start_sweep(
#                 self.start_v.get(), self.stop_v.get(),
#                 self.sweep_limit.get(), self.sweep_type.get(),
#             )
#         except RuntimeError as exc:
#             messagebox.showinfo(
#                 "Measurement running", str(exc), parent=self.winfo_toplevel()
#             )
#         except ValueError as exc:
#             messagebox.showerror(
#                 "Invalid sweep settings", str(exc), parent=self.winfo_toplevel()
#             )

#     # ========================================================
#     # EVENTS (controller -> UI)
#     # ========================================================

#     def _poll(self):
#         if self._closing:
#             return

#         redraw = False

#         for event in self.ctrl.poll():
#             name = event[0]

#             if name == "status":
#                 self.status_var.set(event[1])
#             elif name == "output":
#                 self.output_var.set(event[1])
#             elif name == "points":
#                 self.points_var.set(event[1])

#             elif name == "timing":

#                 self.actual_interval_var.set(
#                     f"Actual Interval: {event[1]} ms"
#                 )

#                 self.actual_rate_var.set(
#                     f"Actual Rate: {event[2]} readings/sec"
#                 )

#                 self.total_readings_var.set(
#                     f"Total Readings: {event[3]}"
#                 )
#             elif name == "point":
#                 self.measured_voltage_var.set(f"Voltage: {event[1]:.6g} V")
#                 self.measured_current_var.set(f"Current: {event[2]:.6g} µA")
#             elif name == "reset":
#                 self.hover.set_visible(False)
#                 self.measured_voltage_var.set("Voltage: -- V")
#                 self.measured_current_var.set("Current: -- µA")
#                 self.actual_interval_var.set("Actual Interval: -- ms")
#                 self.actual_rate_var.set("Actual Rate: -- readings/sec")
#                 self.total_readings_var.set("Total Readings: 0")
#             elif name == "redraw":
#                 redraw = True
#             elif name == "run_state":
#                 self._update_run_ui()
#             elif name == "saved":
#                 self._show_saved(event[1], event[2])
#             elif name == "save_error":
#                 messagebox.showerror(
#                     "Excel Save Error",
#                     f"Could not save the Excel file:\n{event[1]}\n\n"
#                     "(If the file is open in Excel, close it. "
#                     "If openpyxl is missing: pip install openpyxl)",
#                     parent=self.winfo_toplevel(),
#                 )

#         if redraw:
#             self._draw()

#         self.after(POLL_MS, self._poll)

#     def _show_saved(self, path, count):
#         self.after(
#             50,
#             lambda: messagebox.showinfo(
#                 "Saved",
#                 f"Data saved successfully as {path.name}\n\n"
#                 f"Readings: {count}\n"
#                 f"Location: {path.parent.resolve()}",
#                 parent=self.winfo_toplevel(),
#             ),
#         )

#     def _update_run_ui(self):
#         """Colour / button indication: green RUNNING, red STOPPED."""
#         running = self.ctrl.mode_running

#         self.live_start_btn.config(state="disabled" if running else "normal")
#         self.sweep_start_btn.config(state="disabled" if running else "normal")
#         self.live_stop_btn.config(state="normal" if running else "disabled")
#         self.sweep_stop_btn.config(state="normal" if running else "disabled")

#         if running:
#             kind = "Live" if self.ctrl.measurement_mode == "live" else "Sweep"
#             self.run_indicator.config(text=f"● RUNNING — {kind}", fg=GREEN)
#         else:
#             self.run_indicator.config(text="● STOPPED", fg=RED)
            
#     def _apply_graph_style(self):
#         """Dots = dots + line (current look). Line = straight line only."""
#         if self.graph_style.get() == "Dots":
#             self.line.set_marker("o")
#             self.line.set_markersize(4)
#             self.line.set_linewidth(1.4)
#             self.latest_point.set_visible(True)
#             handles = [self.line, self.latest_point]
#         else:
#             self.line.set_marker("None")
#             self.line.set_linewidth(1.8)
#             self.latest_point.set_visible(False)      # no dots at all
#             handles = [self.line]

#         self.ax.legend(handles=handles, loc="best")
#         self._draw()
#     # ========================================================
#     # GRAPH
#     # ========================================================

#     def _draw(self):
#         c = self.ctrl
#         live = c.measurement_mode != "sweep"

#         if live:
#             # Constant voltage: X = time, Y = current OR voltage
#             x = list(c.time_values)

#             if self.live_y.get().startswith("Voltage"):
#                 y = list(c.v_values)
#                 ylabel = "Measured voltage (V)"
#                 title = "Time vs Voltage"
#                 min_ypad = 0.05
#             else:
#                 y = list(c.i_values)
#                 ylabel = "Measured current (µA)"
#                 title = "Time vs Current"
#                 min_ypad = 0.15

#             xlabel = "Time (s)"

#             # draw only the latest readings
#             display_count = max(1, min(len(x), LIVE_DISPLAY_POINTS))
#             self._plot_start = max(0, len(x) - display_count)
#             x, y = x[-display_count:], y[-display_count:]

#         else:
#             # Sweep: X = the voltage that was SET, Y = measured current
#             y = list(c.i_values)
#             x = list(c.set_values)
#             xlabel = "Set voltage (V)"
#             ylabel = "Measured current (µA)"
#             title = "I–V curve"
#             min_ypad = 0.15
#             self._plot_start = 0

#         self.ax.set_xlabel(xlabel)
#         self.ax.set_ylabel(ylabel)
#         self.ax.set_title(title, fontsize=12, fontweight="bold", color=HEADER)

#         self.line.set_data(x, y)

#         if x:
#             self.latest_point.set_data([x[-1]], [y[-1]])
#         else:
#             self.latest_point.set_data([], [])

#         if x and y:
#             xmin, xmax = min(x), max(x)
#             ymin, ymax = min(y), max(y)

#             xspan = xmax - xmin
#             yspan = ymax - ymin

#             xpad = max(xspan * 0.10, abs((xmax + xmin) / 2) * 0.002, 0.001)
#             ypad = max(yspan * 0.10, abs((ymax + ymin) / 2) * 0.002, min_ypad)

#             self.ax.set_xlim(xmin - xpad, xmax + xpad)
#             self.ax.set_ylim(ymin - ypad, ymax + ypad)

#         # self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)
#         # self.ax.minorticks_on()
#         # self.ax.grid(True, which="minor", color=BORDER, alpha=0.4, linewidth=0.4)

#         self.canvas.draw_idle()

#     # ========================================================
#     # HOVER / TOUCH A POINT
#     # ========================================================

#     def _hide_hover(self):
#         if self.hover.get_visible():
#             self.hover.set_visible(False)
#             self.canvas.draw_idle()

#     def _on_hover(self, event):
#         c = self.ctrl

#         if (
#             c.measurement_mode not in ("live", "sweep")
#             or event.inaxes != self.ax
#             or event.x is None
#             or not c.time_values
#         ):
#             self._hide_hover()
#             return

#         xs, ys = self.line.get_data()

#         if len(xs) == 0:
#             self._hide_hover()
#             return

#         # screen (pixel) position of every drawn point, nearest one wins
#         points = self.ax.transData.transform(
#             np.column_stack((np.asarray(xs, dtype=float),
#                              np.asarray(ys, dtype=float)))
#         )
#         distances = np.hypot(points[:, 0] - event.x, points[:, 1] - event.y)

#         best = int(np.argmin(distances))

#         if distances[best] > HOVER_PIXELS:
#             self._hide_hover()
#             return

#         # index of this point in the full data lists
#         i = self._plot_start + best

#         if i >= len(c.v_values):
#             self._hide_hover()
#             return

#         number = c.trimmed + i + 1   # same number as in the Excel file

#         if c.measurement_mode == "live":
#             text = (
#                 f"Reading #{number}\n"
#                 f"Time = {c.time_values[i]:.4f} s\n"
#                 f"Voltage = {c.v_values[i]:.8g} V\n"
#                 f"Current = {c.i_values[i]:.8g} µA"
#             )
#         else:
#             text = (
#                 f"Point {number}\n"
#                 f"Set voltage = {c.set_values[i]:.8g} V\n"
#                 f"Measured voltage = {c.v_values[i]:.8g} V\n"
#                 f"Measured current = {c.i_values[i]:.8g} µA"
#             )

#         self.hover.xy = (xs[best], ys[best])
#         self.hover.set_text(text)
#         self.hover.set_visible(True)
#         self.canvas.draw_idle()

#     # ========================================================
#     # CLOSE
#     # ========================================================

#     def close(self):
#         if self._closing:
#             return

#         self._closing = True
#         self.ctrl.shutdown()

#         try:
#             self.winfo_toplevel().destroy()
#         except tk.TclError:
#             pass


# if __name__ == "__main__":
#     start_monitor()

#     root = tk.Tk()
#     root.title("Keysight B2912B — Voltage / Current")
#     root.geometry("1400x850")

#     app = LiveVIApp(root)
#     root.protocol("WM_DELETE_WINDOW", app.close)

#     root.mainloop()
#     close_all()


import math
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import ScalarFormatter
from hioki_functionality import get_status, start_monitor, close_all

from smu_functionality import (
    POLL_MS, LIVE_DISPLAY_POINTS, HOVER_PIXELS,
    LIVE_START_TEXT, LIVE_STOP_TEXT, SWEEP_START_TEXT, SWEEP_STOP_TEXT,
    GREEN, RED, GREY,
    MeasurementController,
)


# ============================================================
# THEME  -  soft, professional colours (all in this one file)
# ============================================================

PAGE       = "#eef2f7"   # window background (soft blue-grey)
CARD       = "#ffffff"   # panels / group boxes
BORDER     = "#d5dde8"
TEXT       = "#2b3a4a"
MUTED      = "#6b7c93"
HEADER     = "#2c4a6e"   # top title bar + section titles
HEADER_TXT = "#ffffff"

ACCENT,   ACCENT_HV   = "#3b7dd8", "#2f68b8"
OK_GREEN, OK_GREEN_HV = "#3d9b6e", "#318058"
STOP_RED, STOP_RED_HV = "#d9534f", "#bd4440"
BTN_GREY, BTN_GREY_HV = "#e6ebf2", "#d8dfe9"

DISABLED_BG = "#e9edf2"
DISABLED_FG = "#a3aebb"

FONT      = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")


# ------------------------------------------------------------
# ENGINEERING UNITS (auto prefix, 6 significant digits)
# smu_functionality gives voltage in V and current in µA.
#   0.0123456 V  -> 12.3456 mV      12.3456 µA -> 12.3456 µA
#   0.00045 µA   -> 450.000 pA      1500 µA    -> 1.50000 mA
# ------------------------------------------------------------
_PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


def format_engineering(raw, unit, digits=6):
    """raw in BASE units (V or A)."""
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


def volt_text(volts):
    return format_engineering(volts, "V")


def amp_text(microamps):
    """smu_functionality current is in µA -> convert to A, then auto prefix."""
    return format_engineering(microamps * 1e-6, "A")


def unit_for_limit(limit_ua):
    """Current unit follows the Current limit you type (= the SMU range).
    limit 1000 uA or more -> mA | 1 to 999 uA -> uA | below 1 uA -> nA
    Returns (divisor, prefix):  shown = value_in_uA / divisor"""
    try:
        limit = abs(float(limit_ua))
    except (TypeError, ValueError):
        limit = 100.0

    if limit >= 1000:
        return 1000.0, "m"
    if limit >= 1:
        return 1.0, "µ"
    return 0.001, "n"


def fixed_amp_text(microamps, divisor, prefix, digits=6):
    """Show the current in the unit chosen by the limit (no automatic nA/uA switch)."""
    if microamps != microamps:
        return "--"
    if abs(microamps) * 1e-6 >= 9e37:
        return "OVER"

    scaled = microamps / divisor
    decimals = 6 if abs(scaled) < 1 else max(0, digits - len(str(int(abs(scaled)))))
    return f"{scaled:.{decimals}f} {prefix}A"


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

    button("TButton", BTN_GREY, BTN_GREY_HV, fg=TEXT)
    button("Primary.TButton", ACCENT, ACCENT_HV)
    button("Start.TButton", OK_GREEN, OK_GREEN_HV)
    button("Stop.TButton", STOP_RED, STOP_RED_HV)

    # inputs
    style.configure(
        "TEntry", fieldbackground="#ffffff", bordercolor=BORDER,
        lightcolor=BORDER, darkcolor=BORDER, padding=4,
    )
    style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])

    style.configure(
        "TCombobox", fieldbackground="#ffffff", background=BTN_GREY,
        bordercolor=BORDER, arrowcolor=TEXT, padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#ffffff")],
        bordercolor=[("focus", ACCENT)],
    )
    # radio buttons (graph style)
    style.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
    style.map("TRadiobutton", background=[("active", CARD)])
    # big live read-outs
    style.configure(
        "Value.TLabel", background=CARD, foreground=ACCENT,
        font=("Segoe UI", 14, "bold"),
    )

    style.configure("TNotebook", background=PAGE, borderwidth=0)
    style.configure(
        "TNotebook.Tab", background=BTN_GREY, foreground=MUTED,
        padding=(18, 8), font=FONT, borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        # selected tab = solid blue with white bold text, others = grey
        background=[("selected", ACCENT), ("active", BTN_GREY_HV)],
        foreground=[("selected", "#ffffff"), ("active", TEXT)],
        font=[("selected", FONT_BOLD)],
        # keep every tab the same size (clam makes the selected tab bigger)
        padding=[("selected", (18, 8))],
        expand=[("selected", [0, 0, 0, 0])],
    )

    return style



class LiveVIApp(tk.Frame):

    def __init__(self, parent):
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        self.ctrl = MeasurementController()

        # "Dots" = dots + line (current look), "Line" = straight line only
        self.graph_style = tk.StringVar(value="Dots")
        # Index (in the full lists) of the first point that is drawn
        self._plot_start = 0
        self._closing = False
        # current unit (changes with the Current limit when you press Start)
        self.cur_div, self.cur_prefix = unit_for_limit(100)

        self._build_ui()
        self.after(POLL_MS, self._poll)

    # ========================================================
    # BUILD UI
    # ========================================================

    def _build_ui(self):
        apply_theme(self.winfo_toplevel())
        self.configure(bg=PAGE)

        # ---------------- header bar ----------------
        header = tk.Frame(self, bg=HEADER)
        header.pack(fill="x")

        tk.Label(
            header,
            text="Keysight B2912B  —  Voltage / Current",
            bg=HEADER, fg=HEADER_TXT,
            font=("Segoe UI", 14, "bold"),
            padx=16, pady=10,
        ).pack(side="left")

        self._build_status_bar()

        # ---------------- tabs ----------------
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="x", padx=12, pady=6)

        live_tab = ttk.Frame(self.tabs, padding=10)
        sweep_tab = ttk.Frame(self.tabs, padding=10)

        self.tabs.add(live_tab, text="Constant Voltage — Live")
        self.tabs.add(sweep_tab, text="Voltage Sweep — V-I")

        self._build_live_tab(live_tab)
        self._build_sweep_tab(sweep_tab)
        self._build_timing()
        self._build_readings()
        self._build_graph()

        self._update_run_ui()

    def _build_status_bar(self):
        status = ttk.LabelFrame(self, text="SMU Status", padding=5)
        status.pack(fill="x", padx=12, pady=(12, 6))

        # kept but not shown, because other code still updates them
        self.status_var = tk.StringVar(value="")
        self.output_var = tk.StringVar(value="")
        self.run_indicator = tk.Label(status, text="● STOPPED", fg=RED, bg="#ffffff")

        # Connection badge: green = connected, red = not connected
        self.smu_badge = tk.Label(
            status, text="● Disconnected", bg=STOP_RED, fg="white",
            font=("Segoe UI", 10, "bold"), padx=14, pady=4,
        )
        self.smu_badge.pack(side="right", padx=10, pady=4)

        self._update_smu_badge()

    def _update_smu_badge(self):
        if self._closing:
            return
        try:
            if get_status().get("SMU"):
                self.smu_badge.config(text="● Connected", bg=OK_GREEN)
            else:
                self.smu_badge.config(text="● Disconnected", bg=STOP_RED)
            self.after(500, self._update_smu_badge)
        except tk.TclError:
            pass

    def _build_live_tab(self, tab):
        live = ttk.LabelFrame(tab, text="Constant-voltage settings", padding=8)
        live.pack(fill="x")

        self.live_voltage = tk.StringVar(value="1")
        self.live_limit = tk.StringVar(value="100")

        self._field(live, "Set voltage (V)", self.live_voltage, 0, 0)
        self._field(live, "Current limit (µA)", self.live_limit, 0, 2)

        # X axis is always TIME. Choose what is drawn on the Y axis.
        self.live_y = tk.StringVar(value="Current (µA)")

        ttk.Label(live, text="Graph: Time (X) vs").grid(
            row=1, column=0, sticky="w", padx=4, pady=6
        )

        y_box = ttk.Combobox(
            live, textvariable=self.live_y, state="readonly", width=16,
            values=["Current (µA)", "Voltage (V)"],
        )
        y_box.grid(row=1, column=1, sticky="w", padx=4, pady=6)
        y_box.bind("<<ComboboxSelected>>", lambda _event: self._draw())

        self.live_start_btn = ttk.Button(
            live, text=LIVE_START_TEXT, style="Start.TButton",
            command=self.on_start_live,
        )
        self.live_start_btn.grid(row=1, column=3, padx=5)

        self.live_stop_btn = ttk.Button(
            live, text=LIVE_STOP_TEXT, style="Stop.TButton",
            command=self.ctrl.stop,
        )
        self.live_stop_btn.grid(row=1, column=4, padx=5)

        ttk.Button(live, text="✕  Clear Graph", command=self.ctrl.clear_graph).grid(
            row=1, column=5, padx=5
        )

    def _build_sweep_tab(self, tab):
        sweep = ttk.LabelFrame(tab, text="Voltage-sweep settings", padding=8)
        sweep.pack(fill="x")

        self.start_v = tk.StringVar(value="-3")
        self.stop_v = tk.StringVar(value="3")
        self.sweep_type = tk.StringVar(value="LINEAR")
        self.sweep_limit = tk.StringVar(value="1000")

        self._field(sweep, "Start voltage (V)", self.start_v, 0, 0)
        self._field(sweep, "Stop voltage (V)", self.stop_v, 0, 2)

        ttk.Label(sweep, text="Sweep type").grid(
            row=1, column=0, padx=4, pady=6, sticky="w"
        )
        ttk.Combobox(
            sweep, textvariable=self.sweep_type, state="readonly", width=14,
            values=["LINEAR", "DOUBLE LINEAR"],
        ).grid(row=1, column=1, padx=4, pady=6, sticky="w")

        self._field(sweep, "Current limit (µA)", self.sweep_limit, 1, 2)

        self.sweep_start_btn = ttk.Button(
            sweep, text=SWEEP_START_TEXT, style="Start.TButton",
            command=self.on_start_sweep,
        )
        self.sweep_start_btn.grid(row=2, column=0, padx=4, pady=6, sticky="w")

        self.sweep_stop_btn = ttk.Button(
            sweep, text=SWEEP_STOP_TEXT, style="Stop.TButton",
            command=self.ctrl.stop,
        )
        self.sweep_stop_btn.grid(row=2, column=1, padx=4, pady=6, sticky="w")

        ttk.Button(sweep, text="✕  Clear Graph", command=self.ctrl.clear_graph).grid(
            row=2, column=2, padx=4, pady=6, sticky="w"
        )

    def _build_timing(self):

        timing_frame = ttk.LabelFrame(
            self,
            text="Actual Measurement Timing",
            padding=8,
        )
        timing_frame.pack(fill="x", padx=12, pady=6)

        self.actual_interval_var = tk.StringVar(
            value="Actual Interval: -- ms"
        )

        self.actual_rate_var = tk.StringVar(
            value="Actual Rate: -- readings/sec"
        )

        self.total_readings_var = tk.StringVar(
            value="Total Readings: 0"
        )

        ttk.Label(
            timing_frame,
            textvariable=self.actual_interval_var,
        ).pack(side="left", padx=16, pady=8)

        ttk.Label(
            timing_frame,
            textvariable=self.actual_rate_var,
        ).pack(side="left", padx=16, pady=8)

        ttk.Label(
            timing_frame,
            textvariable=self.total_readings_var,
        ).pack(side="left", padx=16, pady=8)



     
    def _build_readings(self):
        reading_frame = ttk.LabelFrame(self, text="Readings", padding=8)
        reading_frame.pack(fill="x", padx=12, pady=6)

        self.measured_voltage_var = tk.StringVar(value="Voltage: -- V")
        self.measured_current_var = tk.StringVar(value="Current: -- µA")
        self.points_var = tk.StringVar(value="Points: 0")

        ttk.Label(
            reading_frame, textvariable=self.measured_voltage_var,
            style="Value.TLabel",
        ).pack(side="left", padx=12, pady=4)

        ttk.Label(
            reading_frame, textvariable=self.measured_current_var,
            style="Value.TLabel",
        ).pack(side="left", padx=24, pady=4)

        ttk.Label(
            reading_frame, textvariable=self.points_var,
            font=("Segoe UI", 10), foreground=MUTED,
        ).pack(side="right", padx=12, pady=4)

    def _build_graph(self):
        graph_frame = ttk.LabelFrame(self, text="Graph")
        graph_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

        # ---- graph style option: Dots / Line ----
        style_bar = tk.Frame(graph_frame, bg=CARD)
        style_bar.pack(fill="x", padx=10, pady=(6, 0))

        tk.Label(
            style_bar, text="Graph style:", bg=CARD, fg=TEXT, font=FONT_BOLD
        ).pack(side="left")

        ttk.Radiobutton(
            style_bar, text="Dots", value="Dots",
            variable=self.graph_style, command=self._apply_graph_style,
        ).pack(side="left", padx=(10, 4))

        ttk.Radiobutton(
            style_bar, text="Line", value="Line",
            variable=self.graph_style, command=self._apply_graph_style,
        ).pack(side="left", padx=4)
        self.fig = Figure(figsize=(10, 5.2), dpi=100, constrained_layout=True)
        self.ax = self.fig.add_subplot(111)

        self.ax.set_title(
            "Waiting for measurement data",
            fontsize=12, fontweight="bold", color=HEADER,
        )
        self.ax.set_xlabel("Time (s)")
        self.ax.set_ylabel("Measured current (µA)")

        self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)
        self.ax.minorticks_on()
        self.ax.grid(True, which="minor", color=BORDER, alpha=0.4, linewidth=0.4)

        for spine in self.ax.spines.values():
            spine.set_color(BORDER)

        (self.line,) = self.ax.plot(
            [], [], marker="o", markersize=4, linewidth=1.4,
            linestyle="-", alpha=0.90, color="#2563eb",
            label="Measured readings",
        )

        (self.latest_point,) = self.ax.plot(
            [], [], marker="o", markersize=8, linestyle="None",
            color="#ef4444", label="Latest reading",
        )

        self.ax.legend(loc="best")

        self.ax.xaxis.set_major_formatter(ScalarFormatter(useOffset=False))
        self.ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))

        self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # Touch / hover a point to see its exact readings
        self.hover = self.ax.annotate(
            "", xy=(0, 0), xytext=(18, 18), textcoords="offset points",
            bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
            arrowprops=dict(arrowstyle="->"), zorder=10,
        )
        self.hover.set_visible(False)
        self.canvas.mpl_connect("motion_notify_event", self._on_hover)
        self.canvas.mpl_connect("button_press_event", self._on_hover)

    @staticmethod
    def _field(parent, label, variable, row, column):
        ttk.Label(parent, text=label).grid(
            row=row, column=column, padx=4, pady=5, sticky="w"
        )
        ttk.Entry(parent, textvariable=variable, width=12).grid(
            row=row, column=column + 1, padx=4, pady=5, sticky="w"
        )

    # ========================================================
    # BUTTON ACTIONS (UI -> controller)
    # ========================================================

    def _set_current_unit(self, limit_text):
        self.cur_div, self.cur_prefix = unit_for_limit(limit_text)

    def on_start_live(self):
        try:
            self.ctrl.start_live(self.live_voltage.get(), self.live_limit.get())
            self._set_current_unit(self.live_limit.get())
        except RuntimeError as exc:
            messagebox.showinfo(
                "Measurement running", str(exc), parent=self.winfo_toplevel()
            )
        except ValueError as exc:
            messagebox.showerror(
                "Invalid settings", str(exc), parent=self.winfo_toplevel()
            )

    def on_start_sweep(self):
        try:
            self.ctrl.start_sweep(
                self.start_v.get(), self.stop_v.get(),
                self.sweep_limit.get(), self.sweep_type.get(),
            )
            self._set_current_unit(self.sweep_limit.get())
        except RuntimeError as exc:
            messagebox.showinfo(
                "Measurement running", str(exc), parent=self.winfo_toplevel()
            )
        except ValueError as exc:
            messagebox.showerror(
                "Invalid sweep settings", str(exc), parent=self.winfo_toplevel()
            )

    # ========================================================
    # EVENTS (controller -> UI)
    # ========================================================

    def _poll(self):
        if self._closing:
            return

        redraw = False

        for event in self.ctrl.poll():
            name = event[0]

            if name == "status":
                self.status_var.set(event[1])
            elif name == "output":
                self.output_var.set(event[1])
            elif name == "points":
                self.points_var.set(event[1])

            elif name == "timing":

                self.actual_interval_var.set(
                    f"Actual Interval: {event[1]} ms"
                )

                self.actual_rate_var.set(
                    f"Actual Rate: {event[2]} readings/sec"
                )

                self.total_readings_var.set(
                    f"Total Readings: {event[3]}"
                )
            elif name == "point":
                self.measured_voltage_var.set(f"Voltage: {volt_text(event[1])}")
                self.measured_current_var.set(
                    f"Current: {fixed_amp_text(event[2], self.cur_div, self.cur_prefix)}"
                )
            elif name == "reset":
                self.hover.set_visible(False)
                self.measured_voltage_var.set("Voltage: -- V")
                self.measured_current_var.set(f"Current: -- {self.cur_prefix}A")
                self.actual_interval_var.set("Actual Interval: -- ms")
                self.actual_rate_var.set("Actual Rate: -- readings/sec")
                self.total_readings_var.set("Total Readings: 0")
            elif name == "redraw":
                redraw = True
            elif name == "run_state":
                self._update_run_ui()
            elif name == "saved":
                self._show_saved(event[1], event[2])
            elif name == "save_error":
                messagebox.showerror(
                    "Excel Save Error",
                    f"Could not save the Excel file:\n{event[1]}\n\n"
                    "(If the file is open in Excel, close it. "
                    "If openpyxl is missing: pip install openpyxl)",
                    parent=self.winfo_toplevel(),
                )

        if redraw:
            self._draw()

        self.after(POLL_MS, self._poll)

    def _show_saved(self, path, count):
        self.after(
            50,
            lambda: messagebox.showinfo(
                "Saved",
                f"Data saved successfully as {path.name}\n\n"
                f"Readings: {count}\n"
                f"Location: {path.parent.resolve()}",
                parent=self.winfo_toplevel(),
            ),
        )

    def _update_run_ui(self):
        """Colour / button indication: green RUNNING, red STOPPED."""
        running = self.ctrl.mode_running

        self.live_start_btn.config(state="disabled" if running else "normal")
        self.sweep_start_btn.config(state="disabled" if running else "normal")
        self.live_stop_btn.config(state="normal" if running else "disabled")
        self.sweep_stop_btn.config(state="normal" if running else "disabled")

        if running:
            kind = "Live" if self.ctrl.measurement_mode == "live" else "Sweep"
            self.run_indicator.config(text=f"● RUNNING — {kind}", fg=GREEN)
        else:
            self.run_indicator.config(text="● STOPPED", fg=RED)
            
    def _apply_graph_style(self):
        """Dots = dots + line (current look). Line = straight line only."""
        if self.graph_style.get() == "Dots":
            self.line.set_marker("o")
            self.line.set_markersize(4)
            self.line.set_linewidth(1.4)
            self.latest_point.set_visible(True)
            handles = [self.line, self.latest_point]
        else:
            self.line.set_marker("None")
            self.line.set_linewidth(1.8)
            self.latest_point.set_visible(False)      # no dots at all
            handles = [self.line]

        self.ax.legend(handles=handles, loc="best")
        self._draw()
    # ========================================================
    # GRAPH
    # ========================================================

    def _draw(self):
        c = self.ctrl
        live = c.measurement_mode != "sweep"

        if live:
            # Constant voltage: X = time, Y = current OR voltage
            x = list(c.time_values)

            if self.live_y.get().startswith("Voltage"):
                y = list(c.v_values)
                ylabel = "Measured voltage (V)"
                title = "Time vs Voltage"
                min_ypad = 0.05
            else:
                y = [v / self.cur_div for v in c.i_values]
                ylabel = f"Measured current ({self.cur_prefix}A)"
                title = "Time vs Current"
                min_ypad = 0.15

            xlabel = "Time (s)"

            # draw only the latest readings
            display_count = max(1, min(len(x), LIVE_DISPLAY_POINTS))
            self._plot_start = max(0, len(x) - display_count)
            x, y = x[-display_count:], y[-display_count:]

        else:
            # Sweep: X = the voltage that was SET, Y = measured current
            y = [v / self.cur_div for v in c.i_values]
            x = list(c.set_values)
            xlabel = "Set voltage (V)"
            ylabel = f"Measured current ({self.cur_prefix}A)"
            title = "I–V curve"
            min_ypad = 0.15
            self._plot_start = 0

        self.ax.set_xlabel(xlabel)
        self.ax.set_ylabel(ylabel)
        self.ax.set_title(title, fontsize=12, fontweight="bold", color=HEADER)

        self.line.set_data(x, y)

        if x:
            self.latest_point.set_data([x[-1]], [y[-1]])
        else:
            self.latest_point.set_data([], [])

        if x and y:
            xmin, xmax = min(x), max(x)
            ymin, ymax = min(y), max(y)

            xspan = xmax - xmin
            yspan = ymax - ymin

            xpad = max(xspan * 0.10, abs((xmax + xmin) / 2) * 0.002, 0.001)
            ypad = max(yspan * 0.10, abs((ymax + ymin) / 2) * 0.002, min_ypad)

            self.ax.set_xlim(xmin - xpad, xmax + xpad)
            self.ax.set_ylim(ymin - ypad, ymax + ypad)

        # self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)
        # self.ax.minorticks_on()
        # self.ax.grid(True, which="minor", color=BORDER, alpha=0.4, linewidth=0.4)

        self.canvas.draw_idle()

    # ========================================================
    # HOVER / TOUCH A POINT
    # ========================================================

    def _hide_hover(self):
        if self.hover.get_visible():
            self.hover.set_visible(False)
            self.canvas.draw_idle()

    def _on_hover(self, event):
        c = self.ctrl

        if (
            c.measurement_mode not in ("live", "sweep")
            or event.inaxes != self.ax
            or event.x is None
            or not c.time_values
        ):
            self._hide_hover()
            return

        xs, ys = self.line.get_data()

        if len(xs) == 0:
            self._hide_hover()
            return

        # screen (pixel) position of every drawn point, nearest one wins
        points = self.ax.transData.transform(
            np.column_stack((np.asarray(xs, dtype=float),
                             np.asarray(ys, dtype=float)))
        )
        distances = np.hypot(points[:, 0] - event.x, points[:, 1] - event.y)

        best = int(np.argmin(distances))

        if distances[best] > HOVER_PIXELS:
            self._hide_hover()
            return

        # index of this point in the full data lists
        i = self._plot_start + best

        if i >= len(c.v_values):
            self._hide_hover()
            return

        number = c.trimmed + i + 1   # same number as in the Excel file

        if c.measurement_mode == "live":
            text = (
                f"Reading #{number}\n"
                f"Time = {c.time_values[i]:.4f} s\n"
                f"Voltage = {volt_text(c.v_values[i])}\n"
                f"Current = {fixed_amp_text(c.i_values[i], self.cur_div, self.cur_prefix)}"
            )
        else:
            text = (
                f"Point {number}\n"
                f"Set voltage = {volt_text(c.set_values[i])}\n"
                f"Measured voltage = {volt_text(c.v_values[i])}\n"
                f"Measured current = {fixed_amp_text(c.i_values[i], self.cur_div, self.cur_prefix)}"
            )

        self.hover.xy = (xs[best], ys[best])
        self.hover.set_text(text)
        self.hover.set_visible(True)
        self.canvas.draw_idle()

    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):
        if self._closing:
            return

        self._closing = True
        self.ctrl.shutdown()

        try:
            self.winfo_toplevel().destroy()
        except tk.TclError:
            pass


if __name__ == "__main__":
    start_monitor()

    root = tk.Tk()
    root.title("Keysight B2912B — Voltage / Current")
    root.geometry("1400x850")

    app = LiveVIApp(root)
    root.protocol("WM_DELETE_WINDOW", app.close)

    root.mainloop()
    close_all()
