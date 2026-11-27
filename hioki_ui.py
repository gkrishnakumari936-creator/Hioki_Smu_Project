# import tkinter as tk
# from tkinter import ttk, messagebox

# import queue
# import time

# import numpy as np

# from collections import deque

# from matplotlib.figure import Figure
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# from matplotlib.ticker import ScalarFormatter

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

# BADGE_GREEN = "#1a9a3a"
# BADGE_RED = "#d62828"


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

#         # GRAPH DATA

#         self.no_data = deque(maxlen=MAX_POINTS)
#         self.time_data = deque(maxlen=MAX_POINTS)
#         self.gap_data = deque(maxlen=MAX_POINTS)
#         self.value1_data = deque(maxlen=MAX_POINTS)
#         self.value2_data = deque(maxlen=MAX_POINTS)

#         self.names = [
#             DEFAULT_PARAMETERS[0],
#             DEFAULT_PARAMETERS[1]
#         ]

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

#         self.style.configure("Green.TButton", foreground="green")
#         self.style.configure("Red.TButton", foreground="red")

#         # BUILD GUI

#         self.build_gui()

#         self.update_connection_badge()

#         # PROCESS QUEUE

#         self.root.after(1, self.process_results)

#         # GRAPH UPDATE

#         self.root.after(GRAPH_UPDATE_MS, self.update_graph)

#     # ========================================================
#     # BUILD GUI
#     # ========================================================

#     def build_gui(self):


#         row1 = ttk.Frame(self.root)
#         row1.pack(fill="x", padx=10, pady=5)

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
#             command=self.set_frequency
#         )
#         self.set_frequency_button.grid(row=0, column=2, padx=5, pady=5)

#         # Connection badge (right side)

#         self.connection_badge = tk.Label(
#             control_frame,
#             text="● Disconnected",
#             bg=BADGE_RED,
#             fg="white",
#             font=("Arial", 10, "bold"),
#             padx=12,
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
#             control_frame, text="Reset", command=self.reset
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


#         row2 = ttk.Frame(self.root)
#         row2.pack(fill="x", padx=10, pady=5)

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
#             text="Live Measurement",
#             padding=10
#         )

#         live_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

#         self.value1_label = ttk.Label(live_frame, text="Value 1: --")
#         self.value1_label.grid(row=0, column=0, padx=30, pady=5)

#         self.value2_label = ttk.Label(live_frame, text="Value 2: --")
#         self.value2_label.grid(row=0, column=1, padx=30, pady=5)

#         # ====================================================
#         # RECENT READINGS
#         # ====================================================

#         readings_frame = ttk.LabelFrame(
#             self.root,
#             text="Recent Readings",
#             padding=5
#         )

#         readings_frame.pack(fill="x", padx=10, pady=5)

#         columns = ("no", "time", "gap", "value1", "value2")

#         self.readings_tree = ttk.Treeview(
#             readings_frame,
#             columns=columns,
#             show="headings",
#             height=6
#         )

#         self.readings_tree.heading("no", text="No.")
#         self.readings_tree.heading("time", text="Time (ms)")
#         self.readings_tree.heading("gap", text="Actual Gap (ms)")
#         self.readings_tree.heading("value1", text="Value 1")
#         self.readings_tree.heading("value2", text="Value 2")

#         self.readings_tree.column("no", width=70, anchor="center")
#         self.readings_tree.column("time", width=160, anchor="center")
#         self.readings_tree.column("gap", width=160, anchor="center")
#         self.readings_tree.column("value1", width=200, anchor="center")
#         self.readings_tree.column("value2", width=200, anchor="center")

#         self.readings_tree.pack(fill="x", padx=5, pady=5)

#         # ====================================================
#         # GRAPH
#         # ====================================================

#         graph_frame = ttk.LabelFrame(
#             self.root,
#             text="Live Graph",
#             padding=5
#         )

#         graph_frame.pack(fill="both", expand=True, padx=10, pady=5)

#         self.figure = Figure(
#             figsize=(10, 4.5),
#             dpi=100,
#             constrained_layout=True
#         )

#         self.ax = self.figure.add_subplot(111)

#         self.ax.set_title("Live readings")
#         self.ax.set_xlabel("Time (ms)")
#         self.ax.set_ylabel("Capacitance (pF)")
#         self.ax.grid(True, alpha=0.3)

#         self.line1, = self.ax.plot(
#             [], [],
#             color="#0000ff",
#             marker="o",
#             markersize=4,
#             linewidth=1.3,
#             label="Cs"
#         )

#         self.line2, = self.ax.plot(
#             [], [],
#             color="#ff0000",
#             marker="o",
#             markersize=3,
#             linewidth=4,
#             alpha=0.35,
#             label="Cp"
#         )

#         self.ax.legend(loc="best")

#         self.ax.xaxis.set_major_formatter(ScalarFormatter(useOffset=False))
#         self.ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))

#         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)

#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # HOVER TOOLTIP

#         self.hover = self.ax.annotate(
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
#             event.inaxes != self.ax
#             or event.x is None
#             or not self.time_data
#         ):

#             if self.hover.get_visible():
#                 self.hover.set_visible(False)
#                 self.canvas.draw_idle()

#             return

#         x = np.array(self.time_data, dtype=float)

#         y1 = np.array(self.value1_data, dtype=float) * 1e12
#         y2 = np.array(self.value2_data, dtype=float) * 1e12

#         p1 = self.ax.transData.transform(np.column_stack((x, y1)))
#         p2 = self.ax.transData.transform(np.column_stack((x, y2)))

#         d1 = np.hypot(p1[:, 0] - event.x, p1[:, 1] - event.y)
#         d2 = np.hypot(p2[:, 0] - event.x, p2[:, 1] - event.y)

#         i1 = int(np.argmin(d1))
#         i2 = int(np.argmin(d2))

#         if d1[i1] <= d2[i2]:
#             i = i1
#             dist = d1[i1]
#             y_anchor = y1[i]
#         else:
#             i = i2
#             dist = d2[i2]
#             y_anchor = y2[i]

#         if dist > HOVER_PIXELS:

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

#         self.hover.xy = (x[i], y_anchor)

#         self.hover.set_text(
#             f"Reading #{self.no_data[i]}\n"
#             f"Time = {x[i]:.3f} ms\n"
#             f"Gap from previous = {gap_text}\n"
#             f"{self.names[0]} = {y1[i]:.6f} pF\n"
#             f"{self.names[1]} = {y2[i]:.6f} pF"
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

#         self.current_measurement_interval = interval_ms / 1000.0

#         # CLEAR OLD DATA

#         self.no_data.clear()
#         self.time_data.clear()
#         self.gap_data.clear()
#         self.value1_data.clear()
#         self.value2_data.clear()

#         self.actual_intervals.clear()

#         # RESET TIMING

#         self.start_time = None
#         self.last_perf = None

#         self.total_readings = 0

#         self.actual_interval_label.config(text="Actual Interval: -- ms")
#         self.actual_rate_label.config(text="Actual Rate: -- readings/sec")
#         self.total_readings_label.config(text="Total Readings: 0")

#         # CLEAR TABLE

#         for item in self.readings_tree.get_children():
#             self.readings_tree.delete(item)

#         # GRAPH NAMES AND TITLE

#         names = [box.get() for box in self.parameter_boxes]

#         self.names = [names[0], names[1]]

#         self.line1.set_label(self.names[0])
#         self.line2.set_label(self.names[1])

#         self.ax.legend(loc="best")

#         self.ax.set_title(
#             f"Live readings — one reading every {interval_ms:g} ms"
#         )

#         self.hover.set_visible(False)

#         self.line1.set_data([], [])
#         self.line2.set_data([], [])

#         self.ax.relim()
#         self.ax.autoscale_view()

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

#         # START RECORDING

#         self.excel_headers = [
#             "No.",
#             "Time (ms)",
#             "Gap (ms)",
#             "Frequency (kHz)",
#             f"{names[0]} (pF)",
#             f"{names[1]} (pF)",
#         ]

#         self.excel_rows = []

#         self.recorder.start([
#             "No.",
#             "Time (ms)",
#             "Gap (ms)",
#             "Frequency (kHz)",
#             f"Value 1 ({names[0]})",
#             f"Value 2 ({names[1]})",
#         ])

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

#                 # REAL MEASUREMENT

#                 elif result_type == "measurement":

#                     timestamp = result[1]
#                     value1 = result[2]
#                     value2 = result[3]

#                     self.handle_measurement(timestamp, value1, value2)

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

#     def handle_measurement(self, timestamp, value1, value2):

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

#         # SAVE EVERY ACCEPTED READING

#         self.total_readings += 1

#         self.no_data.append(self.total_readings)
#         self.time_data.append(elapsed_ms)
#         self.gap_data.append(actual_gap_ms)
#         self.value1_data.append(value1)
#         self.value2_data.append(value2)

#         # AUTO SAVE CSV

#         self.recorder.add([
#             self.total_readings,
#             round(elapsed_ms, 3),
#             round(actual_gap_ms, 3),
#             self.worker.frequency_khz,
#             value1,
#             value2,
#         ])

#         # VALUES IN FARADS TO pF

#         value1_pf = value1 * 1e12
#         value2_pf = value2 * 1e12

#         # EXCEL ROW

#         self.excel_rows.append([
#             self.total_readings,
#             round(elapsed_ms, 3),
#             round(actual_gap_ms, 3),
#             self.worker.frequency_khz,
#             value1_pf,
#             value2_pf,
#         ])

#         # LIVE VALUE DISPLAY

#         self.value1_label.config(text=f"Value 1: {value1_pf:.9f} pF")
#         self.value2_label.config(text=f"Value 2: {value2_pf:.9f} pF")

#         # TIMING DISPLAY

#         self.actual_interval_label.config(
#             text=f"Actual Interval: {actual_gap_ms:.3f} ms"
#         )

#         # ACTUAL RATE

#         if actual_gap_ms > 0:

#             rate = 1000.0 / actual_gap_ms

#             self.actual_rate_label.config(
#                 text=f"Actual Rate: {rate:.2f} readings/sec"
#             )

#         # TOTAL READINGS

#         self.total_readings_label.config(
#             text=f"Total Readings: {self.total_readings}"
#         )

#         # RECENT READINGS

#         self.readings_tree.insert(
#             "",
#             "end",
#             values=(
#                 self.total_readings,
#                 f"{elapsed_ms:.3f}",
#                 f"{actual_gap_ms:.3f}",
#                 f"{value1_pf:.9f}",
#                 f"{value2_pf:.9f}"
#             )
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

#     def update_graph(self):

#         if len(self.time_data) > 0:

#             x = list(self.time_data)

#             y1 = [value * 1e12 for value in self.value1_data]
#             y2 = [value * 1e12 for value in self.value2_data]

#             self.line1.set_data(x, y1)
#             self.line2.set_data(x, y2)

#             self.ax.relim()
#             self.ax.autoscale_view()

#             self.canvas.draw_idle()

#         self.root.after(GRAPH_UPDATE_MS, self.update_graph)

#     # ========================================================
#     # SAVE POPUP
#     # ========================================================

#     def save_run_file(self):

#         # CSV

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
from matplotlib.ticker import ScalarFormatter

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

        # GRAPH DATA

        self.no_data = deque(maxlen=MAX_POINTS)
        self.time_data = deque(maxlen=MAX_POINTS)
        self.gap_data = deque(maxlen=MAX_POINTS)
        self.value1_data = deque(maxlen=MAX_POINTS)
        self.value2_data = deque(maxlen=MAX_POINTS)

        self.names = [
            DEFAULT_PARAMETERS[0],
            DEFAULT_PARAMETERS[1]
        ]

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
            text="Live Measurement",
            padding=10
        )

        live_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.value1_label = ttk.Label(live_frame, text="Value 1: --", style="Value.TLabel")
        self.value1_label.grid(row=0, column=0, padx=30, pady=5)

        self.value2_label = ttk.Label(live_frame, text="Value 2: --", style="Value.TLabel")
        self.value2_label.grid(row=0, column=1, padx=30, pady=5)

        # ====================================================
        # RECENT READINGS
        # ====================================================

        readings_frame = ttk.LabelFrame(
            self.root,
            text="Recent Readings",
            padding=5
        )

        readings_frame.pack(fill="x", padx=12, pady=6)

        columns = ("no", "time", "gap", "value1", "value2")

        self.readings_tree = ttk.Treeview(
            readings_frame,
            columns=columns,
            show="headings",
            height=6
        )

        self.readings_tree.heading("no", text="No.")
        self.readings_tree.heading("time", text="Time (ms)")
        self.readings_tree.heading("gap", text="Actual Gap (ms)")
        self.readings_tree.heading("value1", text="Value 1")
        self.readings_tree.heading("value2", text="Value 2")

        self.readings_tree.column("no", width=70, anchor="center")
        self.readings_tree.column("time", width=160, anchor="center")
        self.readings_tree.column("gap", width=160, anchor="center")
        self.readings_tree.column("value1", width=200, anchor="center")
        self.readings_tree.column("value2", width=200, anchor="center")

        self.readings_tree.tag_configure("odd", background="#f5f8fc")
        self.readings_tree.tag_configure("even", background="#ffffff")

        self.readings_tree.pack(fill="x", padx=5, pady=5)

        # ====================================================
        # GRAPH
        # ====================================================

        graph_frame = ttk.LabelFrame(
            self.root,
            text="Live Graph",
            padding=5
        )

        graph_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

        self.figure = Figure(
            figsize=(10, 4.5),
            dpi=100,
            constrained_layout=True
        )

        self.ax = self.figure.add_subplot(111)

        self.ax.set_title("Live readings")
        self.ax.set_xlabel("Time (ms)")
        self.ax.set_ylabel("Capacitance (pF)")
        self.ax.grid(True, color="#d5dde8", linestyle="--", linewidth=0.7)
        self.ax.set_title("Live readings", fontsize=12, fontweight="bold", color=HEADER)

        for spine in self.ax.spines.values():
            spine.set_color(BORDER)

        self.line1, = self.ax.plot(
            [], [],
            color="#2563eb",
            marker="o",
            markersize=4,
            linewidth=1.3,
            label="Cs"
        )

        self.line2, = self.ax.plot(
            [], [],
            color="#ef4444",
            marker="o",
            markersize=3,
            linewidth=4,
            alpha=0.35,
            label="Cp"
        )

        self.ax.legend(loc="best")

        self.ax.xaxis.set_major_formatter(ScalarFormatter(useOffset=False))
        self.ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)

        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # HOVER TOOLTIP

        self.hover = self.ax.annotate(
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
            event.inaxes != self.ax
            or event.x is None
            or not self.time_data
        ):

            if self.hover.get_visible():
                self.hover.set_visible(False)
                self.canvas.draw_idle()

            return

        x = np.array(self.time_data, dtype=float)

        y1 = np.array(self.value1_data, dtype=float) * 1e12
        y2 = np.array(self.value2_data, dtype=float) * 1e12

        p1 = self.ax.transData.transform(np.column_stack((x, y1)))
        p2 = self.ax.transData.transform(np.column_stack((x, y2)))

        d1 = np.hypot(p1[:, 0] - event.x, p1[:, 1] - event.y)
        d2 = np.hypot(p2[:, 0] - event.x, p2[:, 1] - event.y)

        i1 = int(np.argmin(d1))
        i2 = int(np.argmin(d2))

        if d1[i1] <= d2[i2]:
            i = i1
            dist = d1[i1]
            y_anchor = y1[i]
        else:
            i = i2
            dist = d2[i2]
            y_anchor = y2[i]

        if dist > HOVER_PIXELS:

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

        self.hover.xy = (x[i], y_anchor)

        self.hover.set_text(
            f"Reading #{self.no_data[i]}\n"
            f"Time = {x[i]:.3f} ms\n"
            f"Gap from previous = {gap_text}\n"
            f"{self.names[0]} = {y1[i]:.6f} pF\n"
            f"{self.names[1]} = {y2[i]:.6f} pF"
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

        self.current_measurement_interval = interval_ms / 1000.0

        # CLEAR OLD DATA

        self.no_data.clear()
        self.time_data.clear()
        self.gap_data.clear()
        self.value1_data.clear()
        self.value2_data.clear()

        self.actual_intervals.clear()

        # RESET TIMING

        self.start_time = None
        self.last_perf = None

        self.total_readings = 0

        self.actual_interval_label.config(text="Actual Interval: -- ms")
        self.actual_rate_label.config(text="Actual Rate: -- readings/sec")
        self.total_readings_label.config(text="Total Readings: 0")

        # CLEAR TABLE

        for item in self.readings_tree.get_children():
            self.readings_tree.delete(item)

        # GRAPH NAMES AND TITLE

        names = [box.get() for box in self.parameter_boxes]

        self.names = [names[0], names[1]]

        self.line1.set_label(self.names[0])
        self.line2.set_label(self.names[1])

        self.ax.legend(loc="best")

        self.ax.set_title(
            f"Live readings — one reading every {interval_ms:g} ms"
        )

        self.hover.set_visible(False)

        self.line1.set_data([], [])
        self.line2.set_data([], [])

        self.ax.relim()
        self.ax.autoscale_view()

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

        # START RECORDING

        self.excel_headers = [
            "No.",
            "Time (ms)",
            "Gap (ms)",
            "Frequency (kHz)",
            f"{names[0]} (pF)",
            f"{names[1]} (pF)",
        ]

        self.excel_rows = []

        self.recorder.start([
            "No.",
            "Time (ms)",
            "Gap (ms)",
            "Frequency (kHz)",
            f"Value 1 ({names[0]})",
            f"Value 2 ({names[1]})",
        ])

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

                # REAL MEASUREMENT

                elif result_type == "measurement":

                    timestamp = result[1]
                    value1 = result[2]
                    value2 = result[3]

                    self.handle_measurement(timestamp, value1, value2)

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

    def handle_measurement(self, timestamp, value1, value2):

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

        # SAVE EVERY ACCEPTED READING

        self.total_readings += 1

        self.no_data.append(self.total_readings)
        self.time_data.append(elapsed_ms)
        self.gap_data.append(actual_gap_ms)
        self.value1_data.append(value1)
        self.value2_data.append(value2)

        # AUTO SAVE CSV

        self.recorder.add([
            self.total_readings,
            round(elapsed_ms, 3),
            round(actual_gap_ms, 3),
            self.worker.frequency_khz,
            value1,
            value2,
        ])

        # VALUES IN FARADS TO pF

        value1_pf = value1 * 1e12
        value2_pf = value2 * 1e12

        # EXCEL ROW

        self.excel_rows.append([
            self.total_readings,
            round(elapsed_ms, 3),
            round(actual_gap_ms, 3),
            self.worker.frequency_khz,
            value1_pf,
            value2_pf,
        ])

        # LIVE VALUE DISPLAY

        self.value1_label.config(text=f"Value 1: {value1_pf:.9f} pF")
        self.value2_label.config(text=f"Value 2: {value2_pf:.9f} pF")

        # TIMING DISPLAY

        self.actual_interval_label.config(
            text=f"Actual Interval: {actual_gap_ms:.3f} ms"
        )

        # ACTUAL RATE

        if actual_gap_ms > 0:

            rate = 1000.0 / actual_gap_ms

            self.actual_rate_label.config(
                text=f"Actual Rate: {rate:.2f} readings/sec"
            )

        # TOTAL READINGS

        self.total_readings_label.config(
            text=f"Total Readings: {self.total_readings}"
        )

        # RECENT READINGS

        self.readings_tree.insert(
            "",
            "end",
            values=(
                self.total_readings,
                f"{elapsed_ms:.3f}",
                f"{actual_gap_ms:.3f}",
                f"{value1_pf:.9f}",
                f"{value2_pf:.9f}"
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

    def update_graph(self):

        if len(self.time_data) > 0:

            x = list(self.time_data)

            y1 = [value * 1e12 for value in self.value1_data]
            y2 = [value * 1e12 for value in self.value2_data]

            self.line1.set_data(x, y1)
            self.line2.set_data(x, y2)

            self.ax.relim()
            self.ax.autoscale_view()

            self.canvas.draw_idle()

        self.root.after(GRAPH_UPDATE_MS, self.update_graph)

    # ========================================================
    # SAVE POPUP
    # ========================================================

    def save_run_file(self):

        # CSV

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