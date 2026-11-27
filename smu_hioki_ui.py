# import math
# import queue
# import time

# import tkinter as tk
# from tkinter import ttk, messagebox

# from matplotlib.figure import Figure
# from matplotlib.ticker import FormatStrFormatter
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# from auto_save import show_saved_popup
# from hioki_functionality import StatusBadge, start_monitor, close_all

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


# # ============================================================
# # SHEET 2 APPLICATION  (UI = window, graph, table, hover)
# # ============================================================

# class Sheet2App(Sheet2Logic, tk.Frame):

#     def __init__(self, parent):
#         super().__init__(parent)
#         self.parent = parent

#         # state, queues, instrument workers and CSV recorder
#         # (all of this lives in sheet2_logic.py)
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

#         top_bar = ttk.Frame(self)
#         top_bar.pack(fill="x", padx=10, pady=(10, 0))

#         ttk.Label(
#             top_bar,
#             text="Keysight B2912B + Hioki IM3536",
#             font=("Arial", 16, "bold"),
#         ).pack(side="left", expand=True)

#         StatusBadge(top_bar, names=("Hioki", "SMU")).pack(side="right")

#         # ---------------- measurement settings ----------------
#         settings = ttk.LabelFrame(self, text="Measurement Settings")
#         settings.pack(fill="x", padx=10, pady=5)

#         self.frequency_var = tk.StringVar(value=f"{DEFAULT_FREQUENCY_KHZ:.2f}")
#         self.add_field(settings, "Frequency (kHz)", self.frequency_var, 0, 0)
#         ttk.Button(
#             settings, text="Set Frequency", command=self.set_frequency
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

#         # ---------------- constant voltage ----------------
#         constant_frame = ttk.LabelFrame(self, text="Constant Voltage")
#         constant_frame.pack(fill="x", padx=10, pady=5)

#         ttk.Label(constant_frame, text="Voltage (V)").pack(side="left", padx=5)
#         self.constant_voltage_var = tk.StringVar(value="0")
#         ttk.Entry(
#             constant_frame, textvariable=self.constant_voltage_var, width=12
#         ).pack(side="left", padx=5)

#         ttk.Button(
#             constant_frame, text="Voltage ON",
#             command=self.set_constant_voltage
#         ).pack(side="left", padx=5)

#         ttk.Button(
#             constant_frame, text="Voltage OFF",
#             command=self.output_off
#         ).pack(side="left", padx=5)

#         ttk.Label(constant_frame, text="Limit (Compliance)").pack(
#             side="left", padx=(15, 5)
#         )
#         self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
#         ttk.Entry(
#             constant_frame, textvariable=self.compliance_var, width=12
#         ).pack(side="left", padx=5)

#         ttk.Button(
#             constant_frame, text="Set Limit", command=self.set_compliance
#         ).pack(side="left", padx=5)

#         # ---------------- sweep control ----------------
#         sweep_frame = ttk.LabelFrame(self, text="Sweep Control")
#         sweep_frame.pack(fill="x", padx=10, pady=5)

#         self.start_button = ttk.Button(
#             sweep_frame, text="▶ Start Sweep", command=self.start_sweep
#         )
#         self.start_button.pack(side="left", padx=5, pady=5)

#         self.stop_button = ttk.Button(
#             sweep_frame, text="■ Stop Sweep", command=self.stop_sweep
#         )
#         self.stop_button.pack(side="left", padx=5)

#         self.clear_button = ttk.Button(
#             sweep_frame, text="Clear Graph", command=self.clear_graph_clicked
#         )
#         self.clear_button.pack(side="left", padx=5)

#         # When ON: if only the frequency changed since the last sweep, the new
#         # curve is drawn over the old one. Turn OFF to always start a new graph.
#         self.overlay_var = tk.BooleanVar(value=True)
#         ttk.Checkbutton(
#             sweep_frame,
#             text="Overlay new frequency on the same graph",
#             variable=self.overlay_var,
#         ).pack(side="left", padx=15)

#         # ---------------- status + LIVE reading ----------------
#         status_frame = ttk.LabelFrame(self, text="Status")
#         status_frame.pack(fill="x", padx=10, pady=5)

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
#             fg="#0050c8",
#         ).pack(side="right", padx=10)

#         # ---------------- graph ----------------
#         graph_frame = ttk.LabelFrame(self, text="Cs / Cp vs Voltage")
#         graph_frame.pack(fill="both", expand=True, padx=10, pady=5)

#         self.figure = Figure(figsize=(8, 5), dpi=100, constrained_layout=True)
#         self.ax = self.figure.add_subplot(111)
#         self._last_draw = 0.0
#         self.ax.set_xlabel("Voltage (V)", fontsize=11)
#         self.ax.set_ylabel("Capacitance (pF)", fontsize=11)
#         self.ax.set_title("Capacitance vs Voltage", fontsize=14, fontweight="bold")
#         self.ax.grid(True, which="major", linestyle="--", linewidth=0.5)

#         # Real values on the Y axis (e.g. 110.020), never a "+1.1e2" offset
#         self.ax.yaxis.set_major_formatter(FormatStrFormatter("%.3f"))

#         # The Cs / Cp lines are created per sweep in new_run(), so every
#         # frequency gets its own pair of lines on this same graph.

#         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # Hover tooltip: move the mouse over the graph to read a point
#         self.hover = self.ax.annotate(
#             "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
#             bbox=dict(boxstyle="round", fc="yellow", alpha=0.9),
#             arrowprops=dict(arrowstyle="->"),
#         )
#         self.hover.set_visible(False)
#         self.canvas.mpl_connect("motion_notify_event", self.on_hover)

#         # ---------------- results table ----------------
#         table_frame = ttk.LabelFrame(self, text="Results")
#         table_frame.pack(fill="both", padx=10, pady=5)

#         columns = ("Point", "Voltage", "Frequency", "Cs (pF)", "Cp (pF)")
#         self.tree = ttk.Treeview(
#             table_frame, columns=columns, show="headings", height=8
#         )
#         for col in columns:
#             self.tree.heading(col, text=col)
#             self.tree.column(col, width=120)

#         scrollbar = ttk.Scrollbar(
#             table_frame, orient="vertical", command=self.tree.yview
#         )
#         self.tree.configure(yscrollcommand=scrollbar.set)
#         self.tree.pack(side="left", fill="both", expand=True)
#         scrollbar.pack(side="right", fill="y")

#     # ========================================================
#     # RUNS  (one run = one sweep at one frequency)
#     # ========================================================

#     def new_run(self, frequency_khz, settings):
#         """Create the Cs / Cp lines for a new sweep and make it the current one."""
#         index = len(self.runs)
#         cs_color, cp_color = RUN_COLORS[index % len(RUN_COLORS)]

#         # Cs = clear line on top, Cp = wide faint line underneath,
#         # so both stay visible even when they overlap.
#         cs_line, = self.ax.plot(
#             [], [], color=cs_color, marker="o", markersize=2.5, linewidth=1.5,
#             label=f"Cs  {frequency_khz:g} kHz", zorder=3 + index * 0.01,
#         )
#         cp_line, = self.ax.plot(
#             [], [], color=cp_color, marker="o", markersize=2, linewidth=5,
#             alpha=0.35, label=f"Cp  {frequency_khz:g} kHz",
#             zorder=2 + index * 0.01,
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
#         if event.inaxes != self.ax or event.x is None or not self.runs:
#             if self.hover.get_visible():
#                 self.hover.set_visible(False)
#                 self.canvas.draw_idle()
#             return

#         # find the closest valid Cs point (on screen) over ALL sweeps
#         best = None
#         best_dist = None
#         for r_index, run in enumerate(self.runs):
#             if not run["cs_line"].get_visible():
#                 continue
#             for i, c in enumerate(run["cs"]):
#                 if not is_valid_pf(c):
#                     continue
#                 px, py = self.ax.transData.transform((run["voltages"][i], c))
#                 dist = (px - event.x) ** 2 + (py - event.y) ** 2
#                 if best_dist is None or dist < best_dist:
#                     best_dist = dist
#                     best = (r_index, i)

#         if best is None:
#             return

#         r_index, i = best
#         run = self.runs[r_index]
#         volt = run["voltages"][i]
#         cs = run["cs"][i]
#         cp = run["cp"][i]
#         cp_text = f"{cp:.4f} pF" if is_valid_pf(cp) else INVALID_TEXT

#         self.hover.xy = (volt, cs)
#         self.hover.set_text(
#             f"{run['freq']:g} kHz   Reading #{i + 1}\n"
#             f"At {volt:+.4f} V:\n"
#             f"Cs = {cs:.4f} pF\n"
#             f"Cp = {cp_text}"
#         )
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
#                     self.stop_button.config(state="normal")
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
#         self.voltages.append(float(voltage))
#         self.cs_values.append(cs_pf if cs_ok else float("nan"))
#         self.cp_values.append(cp_pf if cp_ok else float("nan"))

#         item = self.tree.insert(
#             "",
#             "end",
#             values=(
#                 point,
#                 f"{voltage:.9g}",
#                 f"{frequency:.6g}",
#                 f"{cs_pf:.4f}" if cs_ok else INVALID_TEXT,
#                 f"{cp_pf:.4f}" if cp_ok else INVALID_TEXT,
#             ),
#         )
#         self.tree.see(item)

#         cs_text = f"{cs_pf:9.3f} pF" if cs_ok else INVALID_TEXT
#         cp_text = f"{cp_pf:9.3f} pF" if cp_ok else INVALID_TEXT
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

#     def update_graph(self):

#         parameter = self.parameter_var.get()
#         show_cs = parameter in ("CS", "BOTH")
#         show_cp = parameter in ("CP", "BOTH")

#         # ---- every sweep (frequency) gets drawn on the same graph ----
#         shown = []
#         for run in self.runs:
#             run["cs_line"].set_data(run["voltages"], run["cs"])
#             run["cp_line"].set_data(run["voltages"], run["cp"])
#             run["cs_line"].set_visible(show_cs)
#             run["cp_line"].set_visible(show_cp)

#             # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
#             if show_cs:
#                 shown.extend(v for v in run["cs"] if is_valid_pf(v))
#             if show_cp:
#                 shown.extend(v for v in run["cp"] if is_valid_pf(v))

#         if shown:
#             # The Y axis follows the readings of ALL sweeps on the graph: it
#             # spans exactly from the lowest to the highest value (plus a small
#             # margin), and the numbers on the axis are the real values.
#             ymin, ymax = min(shown), max(shown)
#             if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
#                 margin = max(abs(ymin) * 0.01, 0.01)
#             else:
#                 margin = (ymax - ymin) * 0.05
#             self.ax.set_ylim(ymin - margin, ymax + margin)

#             # enough decimals that neighbouring tick labels are never identical
#             y_span = (ymax + margin) - (ymin - margin)
#             decimals = 3 if y_span >= 0.05 else min(6, 2 - int(math.floor(math.log10(y_span))))
#             self.ax.yaxis.set_major_formatter(FormatStrFormatter(f"%.{decimals}f"))
#         else:
#             self.ax.set_ylim(0.0, 1.0)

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

#         # ---- legend: one entry per frequency ----
#         handles = []
#         for run in self.runs:
#             if show_cs:
#                 handles.append(run["cs_line"])
#             if show_cp:
#                 handles.append(run["cp_line"])

#         old_legend = self.ax.get_legend()
#         if handles:
#             # let matplotlib pick the emptiest corner so the legend never
#             # covers the curve
#             self.ax.legend(handles=handles, loc="best")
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
from matplotlib.ticker import FormatStrFormatter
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


# ============================================================
# THEME  -  soft, professional colours (all in this one file)
#   Primary.TButton = blue, Success.TButton = green,
#   Danger.TButton = red, no style = light grey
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
        # (all of this lives in sheet2_logic.py)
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

        # ---------------- measurement settings ----------------
        settings = ttk.LabelFrame(self, text="Measurement Settings")
        settings.pack(fill="x", padx=12, pady=(12, 6))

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

        # ---------------- constant voltage ----------------
        # Constant Voltage + Sweep Control share ONE row (two columns)
        control_row = ttk.Frame(self)
        control_row.pack(fill="x", padx=12, pady=6)
        control_row.columnconfigure(0, weight=1)
        control_row.columnconfigure(1, weight=1)

        constant_frame = ttk.LabelFrame(control_row, text="Constant Voltage")
        constant_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        ttk.Label(constant_frame, text="Voltage (V)").pack(side="left", padx=5)
        self.constant_voltage_var = tk.StringVar(value="0")
        ttk.Entry(
            constant_frame, textvariable=self.constant_voltage_var, width=8
        ).pack(side="left", padx=5)

        ttk.Button(
            constant_frame, text="⏻  Voltage ON",
            command=self.set_constant_voltage,
            style="Success.TButton"
        ).pack(side="left", padx=5)

        ttk.Button(
            constant_frame, text="Voltage OFF",
            command=self.output_off,
            style="Danger.TButton"
        ).pack(side="left", padx=5)

        ttk.Label(constant_frame, text="Limit (Compliance)").pack(
            side="left", padx=(10, 5)
        )
        self.compliance_var = tk.StringVar(value=str(DEFAULT_COMPLIANCE_UA))
        ttk.Entry(
            constant_frame, textvariable=self.compliance_var, width=8
        ).pack(side="left", padx=5)

        ttk.Button(
            constant_frame, text="Set Limit", command=self.set_compliance,
            style="Primary.TButton"
        ).pack(side="left", padx=5)

        # ---------------- sweep control ----------------
        sweep_frame = ttk.LabelFrame(control_row, text="Sweep Control")
        sweep_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.start_button = ttk.Button(
            sweep_frame, text="▶ Start Sweep", command=self.start_sweep,
            style="Success.TButton"
        )
        self.start_button.pack(side="left", padx=5, pady=5)

        self.stop_button = ttk.Button(
            sweep_frame, text="■ Stop Sweep", command=self.stop_sweep,
            style="Danger.TButton"
        )
        self.stop_button.pack(side="left", padx=5)

        self.clear_button = ttk.Button(
            sweep_frame, text="✕  Clear Graph", command=self.clear_graph_clicked
        )
        self.clear_button.pack(side="left", padx=5)

        # When ON: if only the frequency changed since the last sweep, the new
        # curve is drawn over the old one. Turn OFF to always start a new graph.
        self.overlay_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            sweep_frame,
            text="Overlay new frequency on the same graph",
            variable=self.overlay_var,
        ).pack(side="left", padx=15)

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

        self.figure = Figure(figsize=(8, 5), dpi=100, constrained_layout=True)
        self.ax = self.figure.add_subplot(111)
        self._last_draw = 0.0
        self.ax.set_xlabel("Voltage (V)", fontsize=11)
        self.ax.set_ylabel("Capacitance (pF)", fontsize=11)
        self.ax.set_title(
            "Capacitance vs Voltage", fontsize=14, fontweight="bold", color=HEADER
        )
        self.ax.grid(True, which="major", color=BORDER, linestyle="--", linewidth=0.7)

        for spine in self.ax.spines.values():
            spine.set_color(BORDER)

        # Real values on the Y axis (e.g. 110.020), never a "+1.1e2" offset
        self.ax.yaxis.set_major_formatter(FormatStrFormatter("%.3f"))

        # The Cs / Cp lines are created per sweep in new_run(), so every
        # frequency gets its own pair of lines on this same graph.

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # Hover tooltip: move the mouse over the graph to read a point
        self.hover = self.ax.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round", fc="#fff8dc", ec=BORDER, alpha=0.95),
            arrowprops=dict(arrowstyle="->"),
        )
        self.hover.set_visible(False)
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

        # ---------------- results table ----------------
        table_frame = ttk.LabelFrame(self, text="Results")
        table_frame.pack(fill="both", padx=12, pady=(6, 12))

        columns = ("Point", "Voltage", "Frequency", "Cs (pF)", "Cp (pF)")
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
    # RUNS  (one run = one sweep at one frequency)
    # ========================================================

    def new_run(self, frequency_khz, settings):
        """Create the Cs / Cp lines for a new sweep and make it the current one."""
        index = len(self.runs)
        cs_color, cp_color = RUN_COLORS[index % len(RUN_COLORS)]

        # Cs = clear line on top, Cp = wide faint line underneath,
        # so both stay visible even when they overlap.
        cs_line, = self.ax.plot(
            [], [], color=cs_color, marker="o", markersize=2.5, linewidth=1.5,
            label=f"Cs  {frequency_khz:g} kHz", zorder=3 + index * 0.01,
        )
        cp_line, = self.ax.plot(
            [], [], color=cp_color, marker="o", markersize=2, linewidth=5,
            alpha=0.35, label=f"Cp  {frequency_khz:g} kHz",
            zorder=2 + index * 0.01,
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
        if event.inaxes != self.ax or event.x is None or not self.runs:
            if self.hover.get_visible():
                self.hover.set_visible(False)
                self.canvas.draw_idle()
            return

        # find the closest valid Cs point (on screen) over ALL sweeps
        best = None
        best_dist = None
        for r_index, run in enumerate(self.runs):
            if not run["cs_line"].get_visible():
                continue
            for i, c in enumerate(run["cs"]):
                if not is_valid_pf(c):
                    continue
                px, py = self.ax.transData.transform((run["voltages"][i], c))
                dist = (px - event.x) ** 2 + (py - event.y) ** 2
                if best_dist is None or dist < best_dist:
                    best_dist = dist
                    best = (r_index, i)

        if best is None:
            return

        r_index, i = best
        run = self.runs[r_index]
        volt = run["voltages"][i]
        cs = run["cs"][i]
        cp = run["cp"][i]
        cp_text = f"{cp:.4f} pF" if is_valid_pf(cp) else INVALID_TEXT

        self.hover.xy = (volt, cs)
        self.hover.set_text(
            f"{run['freq']:g} kHz   Reading #{i + 1}\n"
            f"At {volt:+.4f} V:\n"
            f"Cs = {cs:.4f} pF\n"
            f"Cp = {cp_text}"
        )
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
                    self.stop_button.config(state="normal")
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
        self.voltages.append(float(voltage))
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
            tags=("odd" if len(self.tree.get_children()) % 2 else "even",),
        )
        self.tree.see(item)

        cs_text = f"{cs_pf:9.3f} pF" if cs_ok else INVALID_TEXT
        cp_text = f"{cp_pf:9.3f} pF" if cp_ok else INVALID_TEXT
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

    def update_graph(self):

        parameter = self.parameter_var.get()
        show_cs = parameter in ("CS", "BOTH")
        show_cp = parameter in ("CP", "BOTH")

        # ---- every sweep (frequency) gets drawn on the same graph ----
        shown = []
        for run in self.runs:
            run["cs_line"].set_data(run["voltages"], run["cs"])
            run["cp_line"].set_data(run["voltages"], run["cp"])
            run["cs_line"].set_visible(show_cs)
            run["cp_line"].set_visible(show_cp)

            # Y axis: use ONLY valid readings (so 1e34 junk can never rescale it)
            if show_cs:
                shown.extend(v for v in run["cs"] if is_valid_pf(v))
            if show_cp:
                shown.extend(v for v in run["cp"] if is_valid_pf(v))

        if shown:
            # The Y axis follows the readings of ALL sweeps on the graph: it
            # spans exactly from the lowest to the highest value (plus a small
            # margin), and the numbers on the axis are the real values.
            ymin, ymax = min(shown), max(shown)
            if math.isclose(ymin, ymax, rel_tol=1e-12, abs_tol=1e-12):
                margin = max(abs(ymin) * 0.01, 0.01)
            else:
                margin = (ymax - ymin) * 0.05
            self.ax.set_ylim(ymin - margin, ymax + margin)

            # enough decimals that neighbouring tick labels are never identical
            y_span = (ymax + margin) - (ymin - margin)
            decimals = 3 if y_span >= 0.05 else min(6, 2 - int(math.floor(math.log10(y_span))))
            self.ax.yaxis.set_major_formatter(FormatStrFormatter(f"%.{decimals}f"))
        else:
            self.ax.set_ylim(0.0, 1.0)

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

        # ---- legend: one entry per frequency ----
        handles = []
        for run in self.runs:
            if show_cs:
                handles.append(run["cs_line"])
            if show_cp:
                handles.append(run["cp_line"])

        old_legend = self.ax.get_legend()
        if handles:
            # let matplotlib pick the emptiest corner so the legend never
            # covers the curve
            self.ax.legend(handles=handles, loc="best")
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