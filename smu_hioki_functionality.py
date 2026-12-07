# import socket
# import threading
# import queue
# import time
# import math
# import re

# from tkinter import messagebox
# from auto_save import ReadingRecorder

# from hioki_functionality import (
#     get_socket, drop_socket, acquire, release, busy_other,
# )


# # ============================================================
# # CONNECTION SETTINGS
# # ============================================================

# SMU_IP = "192.168.2.166"
# SMU_PORT = 5025

# HIOKI_IP = "192.168.1.2"
# HIOKI_PORT = 3500

# # name used for the "who is using the instrument" rule
# PAGE_OWNER = "SMU + Hioki page"


# # ============================================================
# # SETTINGS
# # ============================================================

# DEFAULT_FREQUENCY_KHZ = 100.00

# DEFAULT_START_VOLTAGE = 0.0
# DEFAULT_STOP_VOLTAGE = 5.0
# DEFAULT_POINTS = 400
# DEFAULT_INTERVAL_MS = 20       # wait after each voltage step (settling)
# DEFAULT_COMPLIANCE_UA = 100.0  

# HIOKI_SPEED = "FAST"

# HIOKI_AVERAGING = 1

# GRAPH_REDRAW_S = 0.15

# SMU_TIMEOUT = 10.0
# HIOKI_TIMEOUT = 10.0

# GUI_POLL_MS = 50

# SWEEP_TYPES = ["LINEAR", "LOG", "DOUBLE LINEAR", "DOUBLE LOG"]

# RUN_COLORS = [
#     ("#0000ff", "#ff0000"),
#     ("#12a150", "#ff8c00"),
#     ("#8e44ad", "#8b4513"),
#     ("#00a8b5", "#e91e8c"),
#     ("#555555", "#c0a000"),
#     ("#1f3a93", "#d35400"),
# ]

# # ------------------------------------------------------------
# # INVALID READING FILTER
# # ------------------------------------------------------------
# # Any capacitance with |value| >= MAX_VALID_PF (in pF) is treated as an
# # overflow / error value from the meter (like the 1e34 spikes), NOT a real
# # capacitance. Such readings are simply left out of the graph (a gap).
# MAX_VALID_PF = 1.0e9

# # How many times to re-read a point if the meter gave an invalid value.
# INVALID_RETRIES = 3
# INVALID_RETRY_DELAY_S = 0.03

# # Extra wait before the very first point so the bias can settle.
# FIRST_POINT_SETTLE_S = 0.5

# # Text shown in the table / live label / CSV for a reading that is not valid
# INVALID_TEXT = "---"


# # ============================================================
# # HELPERS
# # ============================================================

# def extract_numbers(text):  #It separates numbers from text so we can use those numbers in calculations or further processing.
#     pattern = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
#     return [float(x) for x in re.findall(pattern, text)]


# def is_valid_pf(value):  #protects from processing invalid Power Factor values.
#     return (
#         value is not None
#         and math.isfinite(value)
#         and abs(value) < MAX_VALID_PF
#     )


# # ============================================================
# # BASE CLASS FOR A SOCKET INSTRUMENT RUNNING IN ITS OWN THREAD
# # ============================================================

# class SocketInstrument(threading.Thread):

#     label = "Instrument"
#     ip = ""
#     port = 0
#     timeout = 10.0

#     def __init__(self):
#         super().__init__(daemon=True)
#         self.commands = queue.Queue()
#         self.connected = False
#         self.running = True
#         self.sock = None
#         self.lock = threading.Lock()

#     # ---------------- socket ----------------

#     def open_socket(self):
#         self.close_socket()
#         print(f"Connecting to {self.label} ({self.ip}:{self.port})...")
#         self.sock = get_socket(self.label, self.ip, self.port, self.timeout)
#         self.connected = True
#         print(f"{self.label} connected")

#     def close_socket(self, broken=False):
#         if broken:
#             drop_socket(self.label, f"{self.label} communication error")
#         self.sock = None

#     def write(self, command):
#         if not self.sock:
#             raise RuntimeError(f"{self.label} not connected")
#         with self.lock:
#             self.sock.sendall((command + "\n").encode("ascii"))

#     def read_response(self, timeout=None):
#         if not self.sock:
#             raise RuntimeError(f"{self.label} not connected")

#         if timeout is None:
#             timeout = self.timeout

#         buffer = b""
#         start = time.perf_counter()

#         while time.perf_counter() - start < timeout:
#             try:
#                 chunk = self.sock.recv(4096)
#                 if not chunk:
#                     raise ConnectionError(f"{self.label} connection closed")
#                 buffer += chunk
#                 if b"\n" in buffer or b"\r" in buffer:
#                     break
#             except socket.timeout:
#                 continue

#         if not buffer:
#             raise TimeoutError(f"{self.label} response timeout")

#         return buffer.decode("ascii", errors="ignore").strip()

#     # ---------------- thread ----------------

#     @staticmethod
#     def reply(result_queue, func):
#         """Run func() and put ("OK", result) or ("ERROR", message) in the queue."""
#         try:
#             result_queue.put(("OK", func()))
#         except Exception as e:
#             result_queue.put(("ERROR", str(e)))

#     def connect(self):
#         raise NotImplementedError

#     def handle(self, command):
#         raise NotImplementedError

#     def run(self):
#         self.connect()

#         while self.running:
#             try:
#                 command = self.commands.get(timeout=0.1)
#             except queue.Empty:
#                 continue

#             if command is None:
#                 break

#             try:
#                 self.handle(command)
#             except Exception as e:
#                 print(f"{self.label} worker error:", e)


# # ============================================================
# # SMU WORKER
# # ============================================================

# class SMUWorker(SocketInstrument):

#     label = "SMU"
#     ip = SMU_IP
#     port = SMU_PORT
#     timeout = SMU_TIMEOUT

#     def __init__(self):
#         super().__init__()
#         self.current_voltage = 0.0
#         self.current_current = 0.0
#         self.current_compliance_ua = DEFAULT_COMPLIANCE_UA

#     def connect(self):
#         try:
#             self.open_socket()

#             # Another page is using the SMU right now: only attach, send
#             # NOTHING (a reset would switch its output off).
#             other = busy_other("SMU", PAGE_OWNER)

#             if other:
#                 print(f"SMU is in use by the {other}: attached only, not reset")
#                 return True

#             return self.prepare()

#         except Exception as e:
#             print("SMU connection error:", e)
#             self.connected = False
#             return False

#     def prepare(self):
#         """Put the SMU in a known state: voltage source, 0 V, output OFF."""
#         try:
#             self.write("*IDN?")
#             print("SMU ID:", self.read_response())
#         except Exception as e:
#             print("SMU IDN warning:", e)

#         try:
#             self.write("*CLS")
#         except Exception:
#             pass

#         for command in (
#             ":SOURce1:FUNCtion VOLTage",
#             ":SOURce1:VOLTage 0",
#             ":OUTPut1 OFF",
#         ):
#             self.write(command)

#         print("SMU configured")
#         return True

#     def set_voltage(self, voltage):
#         voltage = float(voltage)
#         last_error = None

#         for attempt in range(3):
#             try:
#                 if not self.connected:
#                     if not self.connect():
#                         raise RuntimeError("Unable to reconnect SMU")

#                 self.write(f":SOURce1:VOLTage {voltage:.12g}")
#                 self.current_voltage = voltage
#                 return True

#             except Exception as e:
#                 last_error = e
#                 print(f"SMU voltage command failed (attempt {attempt + 1}/3):", e)
#                 self.connected = False
#                 # the connection really failed -> drop shared socket
#                 self.close_socket(broken=True)

#                 if attempt < 2:
#                     time.sleep(0.05)
#                     self.connect()

#         raise RuntimeError(f"SMU voltage failed after 3 attempts: {last_error}")

#     def set_compliance(self, compliance_ua):
#         """Set B2912B channel-1 current compliance in microamps.

#         The GUI uses uA, while the Keysight SCPI command uses amperes.
#         The B2900 programming examples use :SENS1:CURR:PROT directly.
#         """
#         compliance_ua = float(compliance_ua)

#         if compliance_ua <= 0:
#             raise ValueError("Compliance must be greater than 0 uA")

#         compliance_a = compliance_ua * 1.0e-6
#         last_error = None

#         for attempt in range(3):
#             try:
#                 if not self.connected:
#                     if not self.connect():
#                         raise RuntimeError("Unable to reconnect SMU")

#                 print(
#                     f"Setting SMU current compliance: "
#                     f"{compliance_ua:.6g} uA ({compliance_a:.12g} A)"
#                 )

#                 # Clear the previous SCPI error queue.
#                 try:
#                     self.write("*CLS")
#                 except Exception:
#                     pass

#                 # IMPORTANT:
#                 # For the B2912B/B2900 family, use CURR:PROT directly.
#                 # The value is specified in amperes.
#                 command = f":SENS1:CURR:PROT {compliance_a:.12g}"
#                 print("SCPI ->", command)
#                 self.write(command)

#                 # Confirm whether the instrument accepted the command.
#                 self.write(":SYST:ERR?")
#                 error_response = self.read_response().strip()
#                 print("SMU error response:", error_response)

#                 try:
#                     error_code = float(error_response.split(",", 1)[0])
#                 except (ValueError, IndexError):
#                     raise RuntimeError(
#                         f"Invalid SCPI error response from B2912B: "
#                         f"{error_response}"
#                     )

#                 # Keysight returns +0,"No error" when the command succeeds.
#                 if error_code != 0:
#                     raise RuntimeError(
#                         f"B2912B rejected compliance setting: "
#                         f"{error_response}"
#                     )

#                 # Read the actual value back from the instrument.
#                 self.write(":SENS1:CURR:PROT?")
#                 readback = self.read_response().strip()
#                 print("SMU compliance readback:", readback)

#                 actual_compliance_a = float(readback)
#                 actual_compliance_ua = actual_compliance_a * 1.0e6

#                 if actual_compliance_a <= 0:
#                     raise RuntimeError(
#                         "B2912B returned an invalid compliance value: "
#                         f"{actual_compliance_a} A"
#                     )

#                 self.current_compliance_ua = actual_compliance_ua

#                 print(
#                     f"SMU current compliance successfully set: "
#                     f"{actual_compliance_ua:.6g} uA"
#                 )

#                 return actual_compliance_ua

#             except Exception as e:
#                 last_error = e

#                 print(
#                     f"SMU compliance command failed "
#                     f"(attempt {attempt + 1}/3): {e}"
#                 )

#                 self.connected = False

#                 try:
#                     # the connection really failed -> drop shared socket
#                     self.close_socket(broken=True)
#                 except Exception:
#                     pass

#                 if attempt < 2:
#                     time.sleep(0.2)
#                     print("Reconnecting to SMU...")
#                     try:
#                         self.connect()
#                     except Exception as reconnect_error:
#                         print("SMU reconnect error:", reconnect_error)

#         raise RuntimeError(
#             f"Unable to set SMU current compliance after 3 attempts: {last_error}"
#         )

#     def output_on(self):
#         if not self.connected:
#             if not self.connect():
#                 raise RuntimeError("SMU is not connected")
#         self.write(":OUTPut1 ON")
#         return True

#     def output_off(self):
#         if not self.connected:
#             return
#         try:
#             self.write(":OUTPut1 OFF")
#         except Exception as e:
#             print("SMU output OFF error:", e)

#     def measure_current(self):
#         if not self.connected:
#             return 0.0
#         try:
#             self.write(":MEASure:CURRent? (@1)")
#             values = extract_numbers(self.read_response())
#             if values:
#                 self.current_current = values[0]
#         except Exception as e:
#             print("SMU current read error:", e)
#         return self.current_current

#     def handle(self, command):
#         name = command[0]

#         if name == "set_voltage":
#             _, voltage, result_queue = command
#             self.reply(result_queue, lambda: (self.set_voltage(voltage), voltage)[1])

#         elif name == "set_compliance":
#             _, compliance_ua, result_queue = command
#             self.reply(
#                 result_queue,
#                 lambda: self.set_compliance(compliance_ua)
#             )

#         elif name == "prepare":
#             _, result_queue = command
#             self.reply(result_queue, self.prepare)

#         elif name == "output_on":
#             _, result_queue = command
#             self.reply(result_queue, self.output_on)

#         elif name == "output_off":
#             self.output_off()
#             # optional answer, so the sweep can wait until it is really OFF
#             if len(command) > 1:
#                 command[1].put(("OK", None))

#         elif name == "measure_current":
#             _, result_queue = command
#             self.reply(result_queue, self.measure_current)

#     def stop(self):
#         self.running = False
#         try:
#             # never touch the SMU while ANOTHER page is using it
#             if not busy_other("SMU", PAGE_OWNER):
#                 self.output_off()
#         except Exception:
#             pass
#         self.commands.put(None)
#         self.close_socket()


# # ============================================================
# # HIOKI WORKER
# # ============================================================

# class HiokiWorker(SocketInstrument):

#     label = "Hioki"
#     ip = HIOKI_IP
#     port = HIOKI_PORT
#     timeout = HIOKI_TIMEOUT

#     def __init__(self, measurement_queue):
#         super().__init__()
#         self.measurement_queue = measurement_queue
#         self.frequency_khz = DEFAULT_FREQUENCY_KHZ

#     def connect(self):
#         try:
#             self.open_socket()

#             # Another page is measuring with the Hioki right now: only
#             # attach, send NOTHING. This page configures the Hioki when
#             # its own sweep starts.
#             other = busy_other("Hioki", PAGE_OWNER)

#             if other:
#                 print(f"Hioki is in use by the {other}: attached only")
#                 return True

#             self.configure()
#             return True
#         except Exception as e:
#             print("Hioki connection error:", e)
#             self.connected = False
#             return False

#     def clear_input(self):
#         if not self.sock:
#             return

#         old_timeout = None
#         try:
#             old_timeout = self.sock.gettimeout()
#             self.sock.setblocking(False)
#             while True:
#                 try:
#                     if not self.sock.recv(4096):
#                         break
#                 except BlockingIOError:
#                     break
#         except Exception:
#             pass
#         finally:
#             try:
#                 if old_timeout is not None:
#                     self.sock.settimeout(old_timeout)
#             except Exception:
#                 pass

#     def configure(self):
#         print("Configuring Hioki...")

#         for command in (":ABORt", "*CLS"):
#             try:
#                 self.write(command)
#             except Exception:
#                 pass

#         time.sleep(0.05)
#         self.clear_input()

#         commands = [
#             ":FORMat:DATA ASCii",
#             ":HEADer OFF",
#             ":MODE LCR",
#             ":PARameter1 CS",          # Parameter 1 = Cs
#             ":PARameter2 CP",          # Parameter 2 = Cp
#             ":PARameter3 OFF",
#             ":PARameter4 OFF",
#             ":MEASure:ITEM 0,0,0",
#             ":MEASure:VALid 2",
#             f":SPEed {HIOKI_SPEED}",
#             f":AVERaging {HIOKI_AVERAGING}",   # less noise; check manual
#             ":TRIGger INTernal",
#             ":TRIGger:DELay 0",
#             ":SSOurce OFF",
#             ":WAVE OFF",
#             f":FREQuency {self.frequency_khz * 1000:.12g}",
#         ]

#         for command in commands:
#             try:
#                 self.write(command)
#             except Exception as e:
#                 print("Hioki command error:", command, e)

#         try:
#             self.write("*OPC?")
#             print("Hioki configuration complete:", self.read_response())
#         except Exception as e:
#             print("Hioki OPC warning:", e)

#         self.clear_input()
#         time.sleep(0.10)
#         print("Hioki ready")

#     def set_frequency(self, frequency_khz):
#         frequency_khz = float(frequency_khz)

#         self.write(f":FREQuency {frequency_khz * 1000.0:.12g}")
#         self.write("*OPC?")
#         print("Frequency OPC:", self.read_response())

#         self.frequency_khz = frequency_khz
#         self.clear_input()
#         print(f"Hioki frequency set to {frequency_khz:.3f} kHz")
#         return frequency_khz

#     def measure_once(self, voltage, point_number):
#         """
#         Returns (point, voltage, cs_pF, cp_pF, frequency_kHz).

#         Values are converted to pF here, so everything after this
#         (table, graph, CSV) uses pF. If the meter keeps returning an
#         invalid / overflow value, the pF value is NaN (a gap in the graph).
#         """
#         if not self.connected:
#             raise RuntimeError("Hioki is not connected")

#         cs_pf = cp_pf = float("nan")

#         for attempt in range(1 + INVALID_RETRIES):

#             self.clear_input()

#             response = ""
#             values = []

#             for _ in range(5):
#                 self.write(":MEASure?")
#                 response = self.read_response()
#                 values = extract_numbers(response)
#                 if len(values) == 2:
#                     break
#                 time.sleep(0.01)

#             print("----------------------------------------")
#             print(f"Hioki point {point_number} (try {attempt + 1})")
#             print("Raw response:", repr(response))
#             print("Parsed values:", values)

#             if len(values) != 2:
#                 raise ValueError(
#                     "Hioki did not return exactly Cs and Cp.\n\n"
#                     f"Raw response:\n{response}\n\n"
#                     f"Parsed values:\n{values}"
#                 )

#             # Instrument returns farads -> convert to pF
#             cs_pf = values[0] * 1.0e12
#             cp_pf = values[1] * 1.0e12

#             if is_valid_pf(cs_pf) and is_valid_pf(cp_pf):
#                 break

#             print(f"!! INVALID reading at point {point_number}: "
#                   f"Cs={cs_pf:g} pF, Cp={cp_pf:g} pF")
#             time.sleep(INVALID_RETRY_DELAY_S)

#         # Anything still invalid becomes NaN (a gap in the graph)
#         if not is_valid_pf(cs_pf):
#             cs_pf = float("nan")
#         if not is_valid_pf(cp_pf):
#             cp_pf = float("nan")

#         return (
#             int(point_number),
#             float(voltage),
#             cs_pf,
#             cp_pf,
#             float(self.frequency_khz),
#         )

#     def handle(self, command):
#         name = command[0]

#         if name == "set_frequency":
#             _, frequency, result_queue = command
#             self.reply(result_queue, lambda: self.set_frequency(frequency))

#         elif name == "configure":
#             _, result_queue = command
#             self.reply(result_queue, self.configure)

#         elif name == "measure_once":
#             _, voltage, point_number = command
#             try:
#                 self.measurement_queue.put(self.measure_once(voltage, point_number))
#             except Exception as e:
#                 print("HIOKI MEASUREMENT ERROR:", e)
#                 self.measurement_queue.put(("ERROR", str(e), point_number))

#     def stop(self):
#         self.running = False
#         self.commands.put(None)
#         try:
#             # never touch the Hioki while ANOTHER page is using it
#             if not busy_other("Hioki", PAGE_OWNER):
#                 self.write(":ABORt")
#         except Exception:
#             pass
#         self.close_socket()


# # ============================================================
# # SHEET 2 FUNCTIONALITY  (mixed into the UI class)
# # ============================================================

# class Sheet2Logic:
#     """
#     All the measurement / sweep / instrument functionality.

#     This class has no window of its own. The UI class (Sheet2App in
#     sheet2_ui.py) inherits from it, so every method below runs exactly
#     as it did in the single-file version.
#     """

#     # ========================================================
#     # LOGIC STATE + WORKERS
#     # ========================================================

#     def init_logic(self):

#         # ---------------- state ----------------
#         self.running_sweep = False
#         self.stop_requested = False
#         self.sweep_thread = None

#         self.frequency_khz = DEFAULT_FREQUENCY_KHZ
#         self.selected_parameter = "BOTH"

#         # Every sweep drawn on the graph is one "run" (one frequency).
#         # self.runs keeps ALL of them so a new frequency is drawn OVER the
#         # old curves instead of replacing them.
#         self.runs = []

#         # These three always point at the lists of the CURRENT (latest) run.
#         # All capacitance lists are in pF. Invalid readings are NaN.
#         self.voltages = []
#         self.cs_values = []
#         self.cp_values = []

#         self.results = []
#         self.sweep_range = None

#         self.graph_mode = None     # None / "SWEEP" / "CONSTANT"
#         self.const_lock = None     # (frequency, compliance) of the runs on the graph
#         self.run_t0 = 0.0          # time zero of the current constant run        
#         self.restart_pending = False

#         # ---------------- queues ----------------
#         self.gui_results = queue.Queue()          # worker thread -> GUI
#         self.hioki_measurements = queue.Queue()   # Hioki worker -> sweep thread

#         # ---------------- workers ----------------
#         self.smu_worker = SMUWorker()
#         self.hioki_worker = HiokiWorker(self.hioki_measurements)
#         self.smu_worker.start()
#         self.hioki_worker.start()

#         # ---------------- CSV ----------------
#         self.recorder = ReadingRecorder()

#     def shutdown_logic(self):

#         self.stop_requested = True

#         for action in (
#             self.recorder.close,
#             self.smu_worker.stop,
#             self.hioki_worker.stop,
#         ):
#             try:
#                 action()
#             except Exception:
#                 pass

#         # both instruments are free again for the other pages
#         release(["SMU", "Hioki"], PAGE_OWNER)

#     # ========================================================
#     # RUNS  (one run = one sweep at one frequency)
#     # ========================================================

#     def attach_current_run(self, run):
#         self.voltages = run["voltages"]
#         self.cs_values = run["cs"]
#         self.cp_values = run["cp"]

#     # ========================================================
#     # WAIT FOR A RESULT WITHOUT BLOCKING THE GUI
#     # ========================================================

#     def poll_result(self, result_queue, callback):
#         """Wait (without blocking the GUI) for a result, then call callback."""
#         try:
#             result = result_queue.get_nowait()
#         except queue.Empty:
#             self.after(50, lambda: self.poll_result(result_queue, callback))
#             return
#         callback(result)

#     # ========================================================
#     # FREQUENCY
#     # ========================================================

#     def set_frequency(self):
#         try:
#             frequency = float(self.frequency_var.get())
#             if frequency <= 0:
#                 raise ValueError
#         except ValueError:
#             messagebox.showerror("Invalid Frequency", "Enter a valid frequency in kHz.")
#             return
#         if self.running_sweep:
#             messagebox.showwarning(
#                 "Run in progress",
#                 "Stop the current run first, then set the new frequency.\n"
#                 "The old graph is cleared automatically when the frequency changes.")
#             return

#         other = busy_other("Hioki", PAGE_OWNER)
#         if other:
#             messagebox.showwarning(
#                 "Hioki in use",
#                 f"The Hioki is being used by the {other}.\n"
#                 "Stop it there first.",
#             )
#             return

#         result_queue = queue.Queue()
#         self.hioki_worker.commands.put(("set_frequency", frequency, result_queue))
#         self.status_var.set(f"Setting Hioki frequency to {frequency:.2f} kHz...")

#         def done(result):
#             if result[0] == "OK":
#                 self.frequency_khz = frequency
#                 self.status_var.set(f"Hioki frequency = {frequency:.2f} kHz")
#             else:
#                 messagebox.showerror("Hioki Frequency Error", result[1])

#         self.poll_result(result_queue, done)

#     # ========================================================
#     # CONSTANT VOLTAGE
#     # ========================================================

#     def clear_constant_graph_if_frequency_changed(self, frequency):
#         if (self.runs and self.graph_mode == "CONSTANT" and self.const_lock
#                 and abs(self.const_lock[0] - frequency) > 1e-9):
#             self.remove_all_runs()
#             self.live_var.set("V = ---     Cs = ---     Cp = ---")
#             self.point_status_var.set("Readings: 0")
#             self.update_graph()
#             self.status_var.set(
#                 f"Hioki frequency = {frequency:.2f} kHz  -  old graph cleared")

#     def change_voltage_live(self):
#         """Voltage ON pressed during a constant run: stop this line,
#         KEEP the graph, start a new line at the new voltage."""
#         if self.restart_pending:
#             return

#         try:
#             voltage = float(self.constant_voltage_var.get())
#         except ValueError:
#             messagebox.showerror("Invalid Voltage", "Enter a valid voltage in V.")
#             return

#         if self.runs:
#             old = self.runs[-1]["settings"].get("voltage")
#             if old is not None and math.isclose(old, voltage, abs_tol=1e-12):
#                 self.status_var.set(f"Already running at {voltage:g} V")
#                 return

#         self.restart_pending = True
#         self.status_var.set(f"Changing to {voltage:g} V: stopping the current line...")
#         self.stop_sweep()
#         self.after(100, lambda: self.restart_constant_when_stopped(0))

#     def restart_constant_when_stopped(self, tries):
#         if self.running_sweep or not self.gui_results.empty():
#             if tries < 300:
#                 self.after(100, lambda: self.restart_constant_when_stopped(tries + 1))
#             else:
#                 self.restart_pending = False
#             return

#         self.restart_pending = False
#         self.start_constant()


#     def set_voltage_clicked(self):
#         try:
#             float(self.constant_voltage_var.get())
#         except ValueError:
#             messagebox.showerror("Invalid Voltage", "Enter a valid voltage in V.")
#             return

#         if self.running_sweep:
#             if self.graph_mode == "CONSTANT":
#                 self.change_voltage_live()      # new line at the new voltage
#             else:
#                 messagebox.showwarning("Sweep Running", "Stop the sweep first.")
#             return

#         # Not running: put the voltage on the SMU right now (limit -> voltage -> output ON)
#         self.set_constant_voltage()


#     def change_limit_live(self):
#         try:
#             compliance_ua = float(self.compliance_var.get())
#             if compliance_ua <= 0:
#                 raise ValueError
#         except ValueError:
#             messagebox.showerror(
#                 "Invalid Compliance",
#                 "Enter a positive current compliance value in uA.")
#             return

#         if self.restart_pending:
#             return
#         if self.const_lock and math.isclose(self.const_lock[1], compliance_ua, rel_tol=1e-9):
#             self.status_var.set(f"Limit is already {compliance_ua:g} uA")
#             return

#         self.restart_pending = True
#         self.status_var.set(
#             f"Changing limit to {compliance_ua:g} uA: stopping the current line...")
#         self.stop_sweep()
#         self.after(100, lambda: self.restart_constant_when_stopped(0))

#     def set_compliance(self):
#         if self.running_sweep:
#             if self.graph_mode == "CONSTANT":
#                 self.change_limit_live()
#             else:
#                 messagebox.showwarning("Sweep Running", "Stop the sweep first.")
#             return

#         try:
#             compliance_ua = float(self.compliance_var.get())
#             if compliance_ua <= 0:
#                 raise ValueError
#         except ValueError:
#             messagebox.showerror(
#                 "Invalid Compliance",
#                 "Enter a positive current compliance value in uA."
#             )
#             return

#         other = busy_other("SMU", PAGE_OWNER)
#         if other:
#             messagebox.showwarning(
#                 "SMU in use",
#                 f"The SMU is being used by the {other}.\n"
#                 "Stop it there first.",
#             )
#             return

#         result_queue = queue.Queue()
#         self.smu_worker.commands.put(
#             ("set_compliance", compliance_ua, result_queue)
#         )
#         self.status_var.set(
#             f"Setting current compliance to {compliance_ua:.6g} uA..."
#         )

#         def done(result):
#             if result[0] == "OK":
#                 actual_compliance_ua = float(result[1])

#                 # Show the value that was actually read back from the SMU.
#                 self.compliance_var.set(
#                     f"{actual_compliance_ua:.6g}"
#                 )

#                 self.status_var.set(
#                     f"Current compliance = "
#                     f"{actual_compliance_ua:.6g} uA"
#                 )
#             else:
#                 messagebox.showerror(
#                     "SMU Compliance Error",
#                     result[1]
#                 )
#                 self.status_var.set(
#                     "Failed to set current compliance"
#                 )

#         self.poll_result(result_queue, done)

#     def set_constant_voltage(self):
#         if self.running_sweep:
#             if self.graph_mode == "CONSTANT":
#                 self.change_voltage_live()
#             else:
#                 messagebox.showwarning("Sweep Running", "Stop the sweep first.")
#             return

#         try:
#             voltage = float(self.constant_voltage_var.get())
#             compliance_ua = float(self.compliance_var.get())
#             if compliance_ua <= 0:
#                 raise ValueError
#         except ValueError:
#             messagebox.showerror(
#                 "Invalid Setting",
#                 "Enter valid Voltage and positive Compliance (uA)."
#             )
#             return

#         # Only ONE page can use the SMU at a time
#         ok, other = acquire("SMU", PAGE_OWNER)
#         if not ok:
#             messagebox.showwarning(
#                 "SMU in use",
#                 f"The SMU is being used by the {other}.\n"
#                 "Stop it there first.",
#             )
#             return

#         compliance_queue = queue.Queue()
#         self.smu_worker.commands.put(
#             ("set_compliance", compliance_ua, compliance_queue)
#         )
#         self.status_var.set(
#             f"Setting compliance {compliance_ua:.6g} uA..."
#         )

#         def compliance_done(result):
#             if result[0] != "OK":
#                 release("SMU", PAGE_OWNER)
#                 messagebox.showerror("SMU Compliance Error", result[1])
#                 return

#             voltage_queue = queue.Queue()
#             self.smu_worker.commands.put(("set_voltage", voltage, voltage_queue))
#             self.status_var.set(
#                 f"Setting constant voltage {voltage:.6g} V..."
#             )

#             def voltage_done(result):
#                 if result[0] != "OK":
#                     release("SMU", PAGE_OWNER)
#                     messagebox.showerror("SMU Error", result[1])
#                     return

#                 output_queue = queue.Queue()
#                 self.smu_worker.commands.put(("output_on", output_queue))

#                 def output_done(out):
#                     if out[0] == "OK":
#                         self.status_var.set(
#                             f"Constant voltage ON: {voltage:.6g} V "
#                             f"(compliance {compliance_ua:.6g} uA)"
#                         )
#                     else:
#                         release("SMU", PAGE_OWNER)
#                         messagebox.showerror("SMU Output Error", out[1])

#                 self.poll_result(output_queue, output_done)

#             self.poll_result(voltage_queue, voltage_done)

#         self.poll_result(compliance_queue, compliance_done)

#     def output_off(self):
#         other = busy_other("SMU", PAGE_OWNER)
#         if other:
#             messagebox.showwarning(
#                 "SMU in use",
#                 f"The SMU is being used by the {other}.\n"
#                 "Its output was not changed.",
#             )
#             return

#         self.smu_worker.commands.put(("output_off",))

#         # the constant voltage is OFF -> the SMU is free for the other pages
#         if not self.running_sweep:
#             release("SMU", PAGE_OWNER)

#         self.status_var.set("SMU output OFF")

#     # ========================================================
#     # CREATE VOLTAGE POINTS
#     # ========================================================

#     def create_voltage_points(self, start, stop, points, sweep_type):

#         if points < 1:
#             raise ValueError("Number of points must be at least 1.")

#         if points == 1:
#             return [start]

#         if sweep_type == "LINEAR":
#             step = (stop - start) / (points - 1)
#             return [start + i * step for i in range(points)]

#         if sweep_type == "LOG":
#             if start == 0 or stop == 0:
#                 raise ValueError("LOG sweep cannot contain zero.")
#             if start * stop < 0:
#                 raise ValueError("LOG sweep cannot cross zero.")

#             sign = -1.0 if start < 0 else 1.0
#             log_start = math.log10(abs(start))
#             log_stop = math.log10(abs(stop))
#             step = (log_stop - log_start) / (points - 1)

#             return [sign * (10 ** (log_start + i * step)) for i in range(points)]

#         if sweep_type == "DOUBLE LINEAR":
#             half = points // 2
#             if half < 1:
#                 return [start, stop][:points]

#             first = self.create_voltage_points(start, 0.0, half + 1, "LINEAR")
#             second = self.create_voltage_points(0.0, stop, points - half, "LINEAR")
#             return first[:-1] + second

#         if sweep_type == "DOUBLE LOG":
#             if start == 0 or stop == 0:
#                 raise ValueError("DOUBLE LOG cannot contain zero.")
#             if start * stop < 0:
#                 raise ValueError("DOUBLE LOG cannot cross zero.")

#             half = points // 2
#             middle = math.sqrt(abs(start) * abs(stop)) * (1 if start > 0 else -1)

#             first = self.create_voltage_points(start, middle, half + 1, "LOG")
#             second = self.create_voltage_points(middle, stop, points - half, "LOG")
#             return first[:-1] + second

#         raise ValueError(f"Unknown sweep type: {sweep_type}")

#     # ========================================================
#     # START SWEEP
#     # ========================================================

#     def start_sweep(self):

#         if self.running_sweep:
#             return

#         if self.runs and self.graph_mode == "CONSTANT":
#             messagebox.showwarning(
#                 "Graph holds constant runs",
#                 "Click 'Clear Graph' first, then start the sweep.")
#             return

#         try:
#             start = float(self.start_voltage_var.get())
#             stop = float(self.stop_voltage_var.get())
#             points = int(self.points_var.get())
#             interval_ms = float(self.interval_var.get())
#             compliance_ua = float(self.compliance_var.get())
#             frequency = float(self.frequency_var.get())

#             if points < 1:
#                 raise ValueError("Points must be at least 1.")
#             if interval_ms < 0:
#                 raise ValueError("Interval cannot be negative.")
#             if compliance_ua <= 0:
#                 raise ValueError("Compliance must be greater than 0 uA.")
#             if frequency <= 0:
#                 raise ValueError("Frequency must be greater than 0 kHz.")

#         except ValueError as e:
#             messagebox.showerror("Invalid Sweep Settings", str(e))
#             return

#         sweep_type = self.sweep_type_var.get()
#         self.selected_parameter = self.parameter_var.get()

#         try:
#             voltage_points = self.create_voltage_points(start, stop, points, sweep_type)
#         except Exception as e:
#             messagebox.showerror("Sweep Error", str(e))
#             return

#         if len(voltage_points) != points:
#             messagebox.showerror(
#                 "Sweep Error",
#                 f"Expected {points} points but generated {len(voltage_points)} points.",
#             )
#             return

#         # ---------------- reserve BOTH instruments ----------------
#         # Only ONE page can use an instrument at a time.
#         ok, other = acquire(["SMU", "Hioki"], PAGE_OWNER)

#         if not ok:
#             messagebox.showwarning(
#                 "Instrument in use",
#                 f"An instrument is being used by the {other}.\n"
#                 "Stop it there first, then start the sweep here.",
#             )
#             return

#         # ---------------- overlay or new graph? ----------------
#         # Overlay = the graph already has a sweep, the voltage settings are
#         # the same, and only the frequency is different.
#         settings = (start, stop, points, sweep_type)
#         overlay = (
#             self.overlay_var.get()
#             and bool(self.runs)
#             and self.runs[-1]["settings"] == settings
#             and abs(self.runs[-1]["freq"] - frequency) > 1e-9
#         )

#         print("========================================")
#         print("STARTING SWEEP")
#         print(f"Start voltage : {start}")
#         print(f"Stop voltage  : {stop}")
#         print(f"Points        : {points}")
#         print(f"Interval      : {interval_ms} ms")
#         print(f"Compliance    : {compliance_ua} uA")
#         print(f"Frequency     : {frequency} kHz")
#         print(f"Sweep type    : {sweep_type}")
#         print(f"First / last  : {voltage_points[0]} / {voltage_points[-1]}")
#         print(f"Graph mode    : {'OVERLAY on old graph' if overlay else 'NEW graph'}")
#         print("========================================")

#         # ---------------- CSV ----------------
#         try:
#             self.recorder.start(
#                 ["Point", "Voltage (V)", "Frequency (kHz)", "Cs (pF)", "Cp (pF)"]
#             )
#         except Exception as e:
#             release(["SMU", "Hioki"], PAGE_OWNER)
#             messagebox.showerror("Recorder Error", str(e))
#             return

#         # ---------------- graph data ----------------
#         if not overlay:
#             self.remove_all_runs()      # old curves + table removed

#         low, high = min(voltage_points), max(voltage_points)
#         if math.isclose(low, high):
#             low, high = low - 1.0, high + 1.0
#         self.sweep_range = (low, high)

#         self.new_run(frequency, settings)
#         self.graph_mode = "SWEEP"
#         self.set_axes_mode("SWEEP")

#         self.live_var.set("V = ---     Cs = ---     Cp = ---")

#         # drop stale items from earlier sweeps
#         for q in (self.hioki_measurements, self.gui_results):
#             while True:
#                 try:
#                     q.get_nowait()
#                 except queue.Empty:
#                     break

#         # ---------------- state ----------------
#         self.running_sweep = True
#         self.stop_requested = False
#         self.start_button.config(state="disabled")
#         self.stop_button.config(state="normal")
#         self.point_status_var.set(f"Points: 0 / {points}")
#         self.status_var.set(
#             f"Starting sweep at {frequency:g} kHz...  "
#             f"Compliance = {compliance_ua:.6g} uA"
#             + ("   (drawn over the previous graph)" if overlay else "")
#         )
#         self.update_graph()

#         self.sweep_thread = threading.Thread(
#             target=self.run_sweep,
#             args=(voltage_points, interval_ms / 1000.0, compliance_ua, frequency),
#             daemon=True,
#         )
#         self.sweep_thread.start()

#     # ========================================================
#     # SWEEP THREAD HELPERS
#     # ========================================================

#     def wait_queue(self, result_queue, timeout):
#         """Wait for an item. Returns None if the user pressed Stop."""
#         end = time.perf_counter() + timeout
#         while time.perf_counter() < end:
#             if self.stop_requested:
#                 return None
#             try:
#                 return result_queue.get(timeout=0.05)
#             except queue.Empty:
#                 continue
#         raise TimeoutError("Instrument did not answer in time.")

#     def sleep_interruptible(self, seconds):
#         end = time.perf_counter() + seconds
#         while not self.stop_requested:
#             remaining = end - time.perf_counter()
#             if remaining <= 0:
#                 break
#             time.sleep(min(remaining, 0.005))

#     # ========================================================
#     # RUN SWEEP  (runs in its own thread)
#     # ========================================================

#     def run_sweep(self, voltage_points, interval_seconds, compliance_ua,
#                   frequency_khz):

#         total_points = len(voltage_points)
#         completed = 0
#         put = self.gui_results.put

#         try:
#             # ---------------- prepare both instruments ----------------
#             # (another page may have changed their settings meanwhile)
#             prepare_queue = queue.Queue()
#             self.smu_worker.commands.put(("prepare", prepare_queue))
#             result = self.wait_queue(prepare_queue, SMU_TIMEOUT + 2.0)

#             if self.stop_requested:
#                 return
#             if result[0] != "OK":
#                 raise RuntimeError(f"SMU setup error: {result[1]}")

#             configure_queue = queue.Queue()
#             self.hioki_worker.commands.put(("configure", configure_queue))
#             result = self.wait_queue(configure_queue, HIOKI_TIMEOUT + 5.0)

#             if self.stop_requested:
#                 return
#             if result[0] != "OK":
#                 raise RuntimeError(f"Hioki setup error: {result[1]}")

#             # ---------------- set Hioki frequency (live instrument) ----------------
#             # Done automatically, so changing the frequency box and pressing
#             # Start is enough - "Set Frequency" does not have to be pressed.
#             frequency_queue = queue.Queue()
#             self.hioki_worker.commands.put(
#                 ("set_frequency", frequency_khz, frequency_queue)
#             )
#             result = self.wait_queue(frequency_queue, HIOKI_TIMEOUT + 2.0)

#             if self.stop_requested:
#                 return
#             if result[0] != "OK":
#                 raise RuntimeError(f"Hioki frequency error: {result[1]}")

#             self.frequency_khz = frequency_khz
#             put(("status", f"Hioki frequency = {frequency_khz:g} kHz"))

#             # ---------------- set current compliance ----------------
#             compliance_queue = queue.Queue()
#             self.smu_worker.commands.put(
#                 ("set_compliance", compliance_ua, compliance_queue)
#             )
#             result = self.wait_queue(compliance_queue, SMU_TIMEOUT + 2.0)

#             if self.stop_requested:
#                 return
#             if result[0] != "OK":
#                 raise RuntimeError(
#                     f"SMU compliance error: {result[1]}"
#                 )

#             # ---------------- output ON ----------------
#             output_queue = queue.Queue()
#             self.smu_worker.commands.put(("output_on", output_queue))
#             result = self.wait_queue(output_queue, SMU_TIMEOUT)

#             if self.stop_requested:
#                 return
#             if result[0] != "OK":
#                 raise RuntimeError(f"SMU output ON failed: {result[1]}")

#             # ---------------- point loop ----------------
#             sweep_start = time.perf_counter()
#             for index, voltage in enumerate(voltage_points):

#                 if self.stop_requested:
#                     break

#                 point_number = index + 1

#                 put(("status",
#                      f"Measuring point {point_number} / {total_points} at "
#                      f"{voltage:.9g} V  ({frequency_khz:g} kHz)"))

#                 # --- set the bias voltage ---
#                 smu_queue = queue.Queue()
#                 self.smu_worker.commands.put(("set_voltage", voltage, smu_queue))
#                 result = self.wait_queue(smu_queue, SMU_TIMEOUT + 2.0)

#                 if self.stop_requested:
#                     break
#                 if result[0] != "OK":
#                     raise RuntimeError(
#                         f"SMU voltage error at point {point_number}: {result[1]}"
#                     )

#                 # --- let the bias settle BEFORE reading ---
#                 settle = interval_seconds
#                 if index == 0:
#                     settle += FIRST_POINT_SETTLE_S
#                 self.sleep_interruptible(settle)

#                 if self.stop_requested:
#                     break

#                 # --- read Cs / Cp ---
#                 self.hioki_worker.commands.put(("measure_once", voltage, point_number))
#                 measurement = self.wait_queue(
#                     self.hioki_measurements,
#                     HIOKI_TIMEOUT * (INVALID_RETRIES + 2) + 3.0,
#                 )

#                 if self.stop_requested:
#                     break

#                 if measurement[0] == "ERROR":
#                     raise RuntimeError(
#                         f"Hioki point {measurement[2]} error: {measurement[1]}"
#                     )

#                 (returned_point, returned_voltage, cs_pf, cp_pf,
#                  frequency) = measurement

#                 if returned_point != point_number:
#                     raise RuntimeError(
#                         f"Point mismatch. Expected {point_number}, "
#                         f"received {returned_point}."
#                     )

#                 self.results.append(
#                     (returned_point, returned_voltage, frequency, cs_pf, cp_pf)
#                 )
#                 completed += 1

#                 # --- CSV (values are in pF; bad readings are marked) ---
#                 try:
#                     self.recorder.add([
#                         returned_point,
#                         returned_voltage,
#                         frequency,
#                         cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
#                         cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
#                     ])
#                 except Exception as e:
#                     print("CSV add error:", e)

#                 # --- LIVE update of graph / table / live label ---
#                 put(("measurement", returned_point, returned_voltage,
#                      frequency, cs_pf, cp_pf))
#                 elapsed = time.perf_counter() - sweep_start
#                 rate = completed / elapsed if elapsed > 0 else 0.0
#                 put(("points",
#                      f"Points: {completed} / {total_points}   "
#                      f"({rate:.1f} pts/s, {1000.0 / rate if rate else 0:.0f} ms/pt)"))

#             # ---------------- finished ----------------
#             if self.stop_requested:
#                 put(("status", f"Sweep stopped: {completed} / {total_points} points"))
#             else:
#                 put(("status", f"Sweep completed: {completed} / {total_points} points"))

#         except Exception as e:
#             print("========================================")
#             print("SWEEP ERROR")
#             print(repr(e))
#             print("Completed:", completed, "/", total_points)
#             print("========================================")
            

#             put(("status", f"Sweep error after {completed} / {total_points}: {e}"))
#             put(("error", str(e)))

#         finally:
#             # switch the SMU OFF and wait until it is really OFF
#             # (before the instruments are given back to the other pages)
#             try:
#                 off_queue = queue.Queue()
#                 self.smu_worker.commands.put(("output_off", off_queue))
#                 off_queue.get(timeout=3.0)
#             except Exception:
#                 pass

#             try:
#                 saved_path = self.recorder.finish()
#                 if saved_path:
#                     put(("saved", saved_path))
#             except Exception as e:
#                 print("CSV finish error:", e)

#             # both instruments are free again for the other pages
#             release(["SMU", "Hioki"], PAGE_OWNER)

#             self.running_sweep = False
#             put(("finished",))

#     # ========================================================
#     # CONSTANT VOLTAGE RUN  (Cs / Cp vs time)
#     # ========================================================

#     def start_constant(self):
#         if self.running_sweep:
#             return

#         try:
#             voltage = float(self.constant_voltage_var.get())
#             frequency = float(self.frequency_var.get())
#             compliance_ua = float(self.compliance_var.get())
#             interval_ms = float(self.interval_var.get())
#             if compliance_ua <= 0:
#                 raise ValueError("Compliance must be greater than 0 uA.")
#             if frequency <= 0:
#                 raise ValueError("Frequency must be greater than 0 kHz.")
#             if interval_ms < 0:
#                 raise ValueError("Interval cannot be negative.")
#         except ValueError as e:
#             messagebox.showerror("Invalid Constant Settings",
#                                  str(e) or "Enter valid numbers.")
#             return

#         lock = (frequency, compliance_ua)
#         overlay = self.const_overlay_var.get()
#         if (self.runs and self.graph_mode == "CONSTANT"
#                 and (self.const_lock != lock or not overlay)):
#             self.remove_all_runs()
#             self.live_var.set("V = ---     Cs = ---     Cp = ---")
#         elif self.runs and self.graph_mode != "CONSTANT":
#             messagebox.showwarning(
#                 "Graph holds a sweep",
#                 "The graph holds a sweep.\n"
#                 "Click 'Clear Graph' first, then start the constant run.")
#             return

#         ok, other = acquire(["SMU", "Hioki"], PAGE_OWNER)
#         if not ok:
#             messagebox.showwarning(
#                 "Instrument in use",
#                 f"An instrument is being used by the {other}.\n"
#                 "Stop it there first.")
#             return

#         try:
#             self.recorder.start(["Point", "Time (s)", "Voltage (V)",
#                                  "Frequency (kHz)", "Cs (pF)", "Cp (pF)"])
#         except Exception as e:
#             release(["SMU", "Hioki"], PAGE_OWNER)
#             messagebox.showerror("Recorder Error", str(e))
#             return

#         self.graph_mode = "CONSTANT"
#         self.const_lock = lock
#         self.sweep_range = None
#         self.set_axes_mode("CONSTANT")
#         self.selected_parameter = self.parameter_var.get()

#         self.new_run(frequency, {"voltage": voltage}, tag=f"{voltage:g} V")

#         for q in (self.hioki_measurements, self.gui_results):
#             while True:
#                 try:
#                     q.get_nowait()
#                 except queue.Empty:
#                     break

#         self.running_sweep = True          # blocks Clear Graph etc. while running
#         self.stop_requested = False
#         self.start_button.config(state="disabled")
#         self.const_start_button.config(state="disabled")
#         self.point_status_var.set("Readings: 0")
#         self.status_var.set(f"Starting constant {voltage:g} V at {frequency:g} kHz...")
#         self.update_graph()

#         self.sweep_thread = threading.Thread(
#             target=self.run_constant,
#             args=(voltage, interval_ms / 1000.0, compliance_ua, frequency),
#             daemon=True,
#         )
#         self.sweep_thread.start()

#     def _send(self, worker, command, timeout, what):
#         """Send a command to a worker and wait. None = user pressed Stop."""
#         result_queue = queue.Queue()
#         worker.commands.put(command + (result_queue,))
#         result = self.wait_queue(result_queue, timeout)
#         if result is None:
#             return None
#         if result[0] != "OK":
#             raise RuntimeError(f"{what}: {result[1]}")
#         return result

#     def run_constant(self, voltage, interval_s, compliance_ua, frequency_khz):
#         put = self.gui_results.put
#         completed = 0

#         try:
#             steps = (
#                 (self.smu_worker,   ("prepare",),                      SMU_TIMEOUT + 2.0,   "SMU setup error"),
#                 (self.hioki_worker, ("configure",),                    HIOKI_TIMEOUT + 5.0, "Hioki setup error"),
#                 (self.hioki_worker, ("set_frequency", frequency_khz),  HIOKI_TIMEOUT + 2.0, "Hioki frequency error"),
#                 (self.smu_worker,   ("set_compliance", compliance_ua), SMU_TIMEOUT + 2.0,   "SMU compliance error"),
#                 (self.smu_worker,   ("set_voltage", voltage),          SMU_TIMEOUT + 2.0,   "SMU voltage error"),
#                 (self.smu_worker,   ("output_on",),                    SMU_TIMEOUT,         "SMU output ON failed"),
#             )
#             for worker, command, timeout, what in steps:
#                 if self._send(worker, command, timeout, what) is None:
#                     return

#             self.frequency_khz = frequency_khz
#             put(("status", f"Constant {voltage:g} V at {frequency_khz:g} kHz "
#                         f"- type a new voltage + press Voltage ON for a new line"))

#             self.sleep_interruptible(FIRST_POINT_SETTLE_S)
#             self.run_t0 = time.perf_counter()      # time zero of this line

#             point = 0
#             while not self.stop_requested:
#                 point += 1
#                 self.hioki_worker.commands.put(("measure_once", voltage, point))
#                 m = self.wait_queue(
#                     self.hioki_measurements,
#                     HIOKI_TIMEOUT * (INVALID_RETRIES + 2) + 3.0)

#                 if m is None:                       # Stop pressed
#                     break
#                 if m[0] == "ERROR":
#                     raise RuntimeError(f"Hioki point {m[2]} error: {m[1]}")

#                 _, v, cs_pf, cp_pf, freq = m
#                 t = time.perf_counter() - self.run_t0
#                 completed += 1

#                 try:
#                     self.recorder.add([
#                         point, f"{t:.3f}", v, freq,
#                         cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
#                         cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
#                     ])
#                 except Exception as e:
#                     print("CSV add error:", e)

#                 put(("measurement", point, v, freq, cs_pf, cp_pf))
#                 put(("points", f"Readings: {completed}   t = {t:.1f} s"))

#                 self.sleep_interruptible(interval_s)

#             put(("status", f"Constant {voltage:g} V stopped: {completed} readings"))

#         except Exception as e:
#             print("CONSTANT RUN ERROR:", repr(e))
#             put(("status", f"Constant run error: {e}"))
#             put(("error", str(e)))

#         finally:
#             try:
#                 off_queue = queue.Queue()
#                 self.smu_worker.commands.put(("output_off", off_queue))
#                 off_queue.get(timeout=3.0)
#             except Exception:
#                 pass
#             try:
#                 saved_path = self.recorder.finish()
#                 if saved_path:
#                     put(("saved", saved_path))
#             except Exception as e:
#                 print("CSV finish error:", e)

#             release(["SMU", "Hioki"], PAGE_OWNER)
#             self.running_sweep = False
#             put(("finished",))

#     # ========================================================
#     # STOP SWEEP
#     # ========================================================

#     def stop_sweep(self):
#         if not self.running_sweep:
#             return
#         self.stop_requested = True
#         self.status_var.set("Stopping sweep...")

import socket
import threading
import queue
import time
import math
import re

from tkinter import messagebox
from auto_save import ReadingRecorder

from hioki_functionality import (
    get_socket, drop_socket, acquire, release, busy_other,
)


# ============================================================
# CONNECTION SETTINGS
# ============================================================

SMU_IP = "192.168.2.166"
SMU_PORT = 5025

HIOKI_IP = "192.168.1.2"
HIOKI_PORT = 3500

# name used for the "who is using the instrument" rule
PAGE_OWNER = "SMU + Hioki page"


# ============================================================
# SETTINGS
# ============================================================

DEFAULT_FREQUENCY_KHZ = 100.00

DEFAULT_START_VOLTAGE = 0.0
DEFAULT_STOP_VOLTAGE = 5.0
DEFAULT_POINTS = 400
DEFAULT_INTERVAL_MS = 20       # wait after each voltage step (settling)
DEFAULT_COMPLIANCE_UA = 100.0  

HIOKI_SPEED = "FAST"

HIOKI_AVERAGING = 1

GRAPH_REDRAW_S = 0.15

SMU_TIMEOUT = 10.0
HIOKI_TIMEOUT = 10.0

GUI_POLL_MS = 50

SWEEP_TYPES = ["LINEAR", "LOG", "DOUBLE LINEAR", "DOUBLE LOG"]

RUN_COLORS = [
    ("#0000ff", "#ff0000"),
    ("#12a150", "#ff8c00"),
    ("#8e44ad", "#8b4513"),
    ("#00a8b5", "#e91e8c"),
    ("#555555", "#c0a000"),
    ("#1f3a93", "#d35400"),
]

# ------------------------------------------------------------
# INVALID READING FILTER
# ------------------------------------------------------------
# Any capacitance with |value| >= MAX_VALID_PF (in pF) is treated as an
# overflow / error value from the meter (like the 1e34 spikes), NOT a real
# capacitance. Such readings are simply left out of the graph (a gap).
MAX_VALID_PF = 1.0e9

# How many times to re-read a point if the meter gave an invalid value.
INVALID_RETRIES = 3
INVALID_RETRY_DELAY_S = 0.03

# Extra wait before the very first point so the bias can settle.
FIRST_POINT_SETTLE_S = 0.5

# Text shown in the table / live label / CSV for a reading that is not valid
INVALID_TEXT = "---"


# ============================================================
# HELPERS
# ============================================================

def extract_numbers(text):  #It separates numbers from text so we can use those numbers in calculations or further processing.
    pattern = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
    return [float(x) for x in re.findall(pattern, text)]


def is_valid_pf(value):  #protects from processing invalid Power Factor values.
    return (
        value is not None
        and math.isfinite(value)
        and abs(value) < MAX_VALID_PF
    )


# ============================================================
# BASE CLASS FOR A SOCKET INSTRUMENT RUNNING IN ITS OWN THREAD
# ============================================================

class SocketInstrument(threading.Thread):

    label = "Instrument"
    ip = ""
    port = 0
    timeout = 10.0

    def __init__(self):
        super().__init__(daemon=True)
        self.commands = queue.Queue()
        self.connected = False
        self.running = True
        self.sock = None
        self.lock = threading.Lock()

    # ---------------- socket ----------------

    def open_socket(self):
        self.close_socket()
        print(f"Connecting to {self.label} ({self.ip}:{self.port})...")
        self.sock = get_socket(self.label, self.ip, self.port, self.timeout)
        self.connected = True
        print(f"{self.label} connected")

    def close_socket(self, broken=False):
        if broken:
            drop_socket(self.label, f"{self.label} communication error")
        self.sock = None

    def write(self, command):
        if not self.sock:
            raise RuntimeError(f"{self.label} not connected")
        with self.lock:
            self.sock.sendall((command + "\n").encode("ascii"))

    def read_response(self, timeout=None):
        if not self.sock:
            raise RuntimeError(f"{self.label} not connected")

        if timeout is None:
            timeout = self.timeout

        buffer = b""
        start = time.perf_counter()

        while time.perf_counter() - start < timeout:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    raise ConnectionError(f"{self.label} connection closed")
                buffer += chunk
                if b"\n" in buffer or b"\r" in buffer:
                    break
            except socket.timeout:
                continue

        if not buffer:
            raise TimeoutError(f"{self.label} response timeout")

        return buffer.decode("ascii", errors="ignore").strip()

    # ---------------- thread ----------------

    @staticmethod
    def reply(result_queue, func):
        """Run func() and put ("OK", result) or ("ERROR", message) in the queue."""
        try:
            result_queue.put(("OK", func()))
        except Exception as e:
            result_queue.put(("ERROR", str(e)))

    def connect(self):
        raise NotImplementedError

    def handle(self, command):
        raise NotImplementedError

    def run(self):
        self.connect()

        while self.running:
            try:
                command = self.commands.get(timeout=0.1)
            except queue.Empty:
                continue

            if command is None:
                break

            try:
                self.handle(command)
            except Exception as e:
                print(f"{self.label} worker error:", e)


# ============================================================
# SMU WORKER
# ============================================================

class SMUWorker(SocketInstrument):

    label = "SMU"
    ip = SMU_IP
    port = SMU_PORT
    timeout = SMU_TIMEOUT

    def __init__(self):
        super().__init__()
        self.current_voltage = 0.0
        self.current_current = 0.0
        self.current_compliance_ua = DEFAULT_COMPLIANCE_UA

    def connect(self):
        try:
            self.open_socket()

            # Another page is using the SMU right now: only attach, send
            # NOTHING (a reset would switch its output off).
            other = busy_other("SMU", PAGE_OWNER)

            if other:
                print(f"SMU is in use by the {other}: attached only, not reset")
                return True

            return self.prepare()

        except Exception as e:
            print("SMU connection error:", e)
            self.connected = False
            return False

    def prepare(self):
        """Put the SMU in a known state: voltage source, 0 V, output OFF."""
        try:
            self.write("*IDN?")
            print("SMU ID:", self.read_response())
        except Exception as e:
            print("SMU IDN warning:", e)

        try:
            self.write("*CLS")
        except Exception:
            pass

        for command in (
            ":SOURce1:FUNCtion VOLTage",
            ":SOURce1:VOLTage 0",
            ":OUTPut1 OFF",
        ):
            self.write(command)

        print("SMU configured")
        return True

    def set_voltage(self, voltage):
        voltage = float(voltage)
        last_error = None

        for attempt in range(3):
            try:
                if not self.connected:
                    if not self.connect():
                        raise RuntimeError("Unable to reconnect SMU")

                self.write(f":SOURce1:VOLTage {voltage:.12g}")
                self.current_voltage = voltage
                return True

            except Exception as e:
                last_error = e
                print(f"SMU voltage command failed (attempt {attempt + 1}/3):", e)
                self.connected = False
                # the connection really failed -> drop shared socket
                self.close_socket(broken=True)

                if attempt < 2:
                    time.sleep(0.05)
                    self.connect()

        raise RuntimeError(f"SMU voltage failed after 3 attempts: {last_error}")

    def set_compliance(self, compliance_ua):
        """Set B2912B channel-1 current compliance in microamps.

        The GUI uses uA, while the Keysight SCPI command uses amperes.
        The B2900 programming examples use :SENS1:CURR:PROT directly.
        """
        compliance_ua = float(compliance_ua)

        if compliance_ua <= 0:
            raise ValueError("Compliance must be greater than 0 uA")

        compliance_a = compliance_ua * 1.0e-6
        last_error = None

        for attempt in range(3):
            try:
                if not self.connected:
                    if not self.connect():
                        raise RuntimeError("Unable to reconnect SMU")

                print(
                    f"Setting SMU current compliance: "
                    f"{compliance_ua:.6g} uA ({compliance_a:.12g} A)"
                )

                # Clear the previous SCPI error queue.
                try:
                    self.write("*CLS")
                except Exception:
                    pass

                # IMPORTANT:
                # For the B2912B/B2900 family, use CURR:PROT directly.
                # The value is specified in amperes.
                command = f":SENS1:CURR:PROT {compliance_a:.12g}"
                print("SCPI ->", command)
                self.write(command)

                # Confirm whether the instrument accepted the command.
                self.write(":SYST:ERR?")
                error_response = self.read_response().strip()
                print("SMU error response:", error_response)

                try:
                    error_code = float(error_response.split(",", 1)[0])
                except (ValueError, IndexError):
                    raise RuntimeError(
                        f"Invalid SCPI error response from B2912B: "
                        f"{error_response}"
                    )

                # Keysight returns +0,"No error" when the command succeeds.
                if error_code != 0:
                    raise RuntimeError(
                        f"B2912B rejected compliance setting: "
                        f"{error_response}"
                    )

                # Read the actual value back from the instrument.
                self.write(":SENS1:CURR:PROT?")
                readback = self.read_response().strip()
                print("SMU compliance readback:", readback)

                actual_compliance_a = float(readback)
                actual_compliance_ua = actual_compliance_a * 1.0e6

                if actual_compliance_a <= 0:
                    raise RuntimeError(
                        "B2912B returned an invalid compliance value: "
                        f"{actual_compliance_a} A"
                    )

                self.current_compliance_ua = actual_compliance_ua

                print(
                    f"SMU current compliance successfully set: "
                    f"{actual_compliance_ua:.6g} uA"
                )

                return actual_compliance_ua

            except Exception as e:
                last_error = e

                print(
                    f"SMU compliance command failed "
                    f"(attempt {attempt + 1}/3): {e}"
                )

                self.connected = False

                try:
                    # the connection really failed -> drop shared socket
                    self.close_socket(broken=True)
                except Exception:
                    pass

                if attempt < 2:
                    time.sleep(0.2)
                    print("Reconnecting to SMU...")
                    try:
                        self.connect()
                    except Exception as reconnect_error:
                        print("SMU reconnect error:", reconnect_error)

        raise RuntimeError(
            f"Unable to set SMU current compliance after 3 attempts: {last_error}"
        )

    def output_on(self):
        if not self.connected:
            if not self.connect():
                raise RuntimeError("SMU is not connected")
        self.write(":OUTPut1 ON")
        return True

    def output_off(self):
        if not self.connected:
            return
        try:
            self.write(":OUTPut1 OFF")
        except Exception as e:
            print("SMU output OFF error:", e)

    def measure_current(self):
        if not self.connected:
            return 0.0
        try:
            self.write(":MEASure:CURRent? (@1)")
            values = extract_numbers(self.read_response())
            if values:
                self.current_current = values[0]
        except Exception as e:
            print("SMU current read error:", e)
        return self.current_current

    def handle(self, command):
        name = command[0]

        if name == "set_voltage":
            _, voltage, result_queue = command
            self.reply(result_queue, lambda: (self.set_voltage(voltage), voltage)[1])

        elif name == "set_compliance":
            _, compliance_ua, result_queue = command
            self.reply(
                result_queue,
                lambda: self.set_compliance(compliance_ua)
            )

        elif name == "prepare":
            _, result_queue = command
            self.reply(result_queue, self.prepare)

        elif name == "output_on":
            _, result_queue = command
            self.reply(result_queue, self.output_on)

        elif name == "output_off":
            self.output_off()
            # optional answer, so the sweep can wait until it is really OFF
            if len(command) > 1:
                command[1].put(("OK", None))

        elif name == "measure_current":
            _, result_queue = command
            self.reply(result_queue, self.measure_current)

    def stop(self):
        self.running = False
        try:
            # never touch the SMU while ANOTHER page is using it
            if not busy_other("SMU", PAGE_OWNER):
                self.output_off()
        except Exception:
            pass
        self.commands.put(None)
        self.close_socket()


# ============================================================
# HIOKI WORKER
# ============================================================

class HiokiWorker(SocketInstrument):

    label = "Hioki"
    ip = HIOKI_IP
    port = HIOKI_PORT
    timeout = HIOKI_TIMEOUT

    def __init__(self, measurement_queue):
        super().__init__()
        self.measurement_queue = measurement_queue
        self.frequency_khz = DEFAULT_FREQUENCY_KHZ

    def connect(self):
        try:
            self.open_socket()

            # Another page is measuring with the Hioki right now: only
            # attach, send NOTHING. This page configures the Hioki when
            # its own sweep starts.
            other = busy_other("Hioki", PAGE_OWNER)

            if other:
                print(f"Hioki is in use by the {other}: attached only")
                return True

            self.configure()
            return True
        except Exception as e:
            print("Hioki connection error:", e)
            self.connected = False
            return False

    def clear_input(self):
        if not self.sock:
            return

        old_timeout = None
        try:
            old_timeout = self.sock.gettimeout()
            self.sock.setblocking(False)
            while True:
                try:
                    if not self.sock.recv(4096):
                        break
                except BlockingIOError:
                    break
        except Exception:
            pass
        finally:
            try:
                if old_timeout is not None:
                    self.sock.settimeout(old_timeout)
            except Exception:
                pass

    def configure(self):
        print("Configuring Hioki...")

        for command in (":ABORt", "*CLS"):
            try:
                self.write(command)
            except Exception:
                pass

        time.sleep(0.05)
        self.clear_input()

        commands = [
            ":FORMat:DATA ASCii",
            ":HEADer OFF",
            ":MODE LCR",
            ":PARameter1 CS",          # Parameter 1 = Cs
            ":PARameter2 CP",          # Parameter 2 = Cp
            ":PARameter3 OFF",
            ":PARameter4 OFF",
            ":MEASure:ITEM 0,0,0",
            ":MEASure:VALid 2",
            f":SPEed {HIOKI_SPEED}",
            f":AVERaging {HIOKI_AVERAGING}",   # less noise; check manual
            ":TRIGger INTernal",
            ":TRIGger:DELay 0",
            ":SSOurce OFF",
            ":WAVE OFF",
            f":FREQuency {self.frequency_khz * 1000:.12g}",
        ]

        for command in commands:
            try:
                self.write(command)
            except Exception as e:
                print("Hioki command error:", command, e)

        try:
            self.write("*OPC?")
            print("Hioki configuration complete:", self.read_response())
        except Exception as e:
            print("Hioki OPC warning:", e)

        self.clear_input()
        time.sleep(0.10)
        print("Hioki ready")

    def set_frequency(self, frequency_khz):
        frequency_khz = float(frequency_khz)

        self.write(f":FREQuency {frequency_khz * 1000.0:.12g}")
        self.write("*OPC?")
        print("Frequency OPC:", self.read_response())

        self.frequency_khz = frequency_khz
        self.clear_input()
        print(f"Hioki frequency set to {frequency_khz:.3f} kHz")
        return frequency_khz

    def measure_once(self, voltage, point_number):
        """
        Returns (point, voltage, cs_pF, cp_pF, frequency_kHz).

        Values are converted to pF here, so everything after this
        (table, graph, CSV) uses pF. If the meter keeps returning an
        invalid / overflow value, the pF value is NaN (a gap in the graph).
        """
        if not self.connected:
            raise RuntimeError("Hioki is not connected")

        cs_pf = cp_pf = float("nan")

        for attempt in range(1 + INVALID_RETRIES):

            self.clear_input()

            response = ""
            values = []

            for _ in range(5):
                self.write(":MEASure?")
                response = self.read_response()
                values = extract_numbers(response)
                if len(values) == 2:
                    break
                time.sleep(0.01)

            print("----------------------------------------")
            print(f"Hioki point {point_number} (try {attempt + 1})")
            print("Raw response:", repr(response))
            print("Parsed values:", values)

            if len(values) != 2:
                raise ValueError(
                    "Hioki did not return exactly Cs and Cp.\n\n"
                    f"Raw response:\n{response}\n\n"
                    f"Parsed values:\n{values}"
                )

            # Instrument returns farads -> convert to pF
            cs_pf = values[0] * 1.0e12
            cp_pf = values[1] * 1.0e12

            if is_valid_pf(cs_pf) and is_valid_pf(cp_pf):
                break

            print(f"!! INVALID reading at point {point_number}: "
                  f"Cs={cs_pf:g} pF, Cp={cp_pf:g} pF")
            time.sleep(INVALID_RETRY_DELAY_S)

        # Anything still invalid becomes NaN (a gap in the graph)
        if not is_valid_pf(cs_pf):
            cs_pf = float("nan")
        if not is_valid_pf(cp_pf):
            cp_pf = float("nan")

        return (
            int(point_number),
            float(voltage),
            cs_pf,
            cp_pf,
            float(self.frequency_khz),
        )

    def handle(self, command):
        name = command[0]

        if name == "set_frequency":
            _, frequency, result_queue = command
            self.reply(result_queue, lambda: self.set_frequency(frequency))

        elif name == "configure":
            _, result_queue = command
            self.reply(result_queue, self.configure)

        elif name == "measure_once":
            _, voltage, point_number = command
            try:
                self.measurement_queue.put(self.measure_once(voltage, point_number))
            except Exception as e:
                print("HIOKI MEASUREMENT ERROR:", e)
                self.measurement_queue.put(("ERROR", str(e), point_number))

    def stop(self):
        self.running = False
        self.commands.put(None)
        try:
            # never touch the Hioki while ANOTHER page is using it
            if not busy_other("Hioki", PAGE_OWNER):
                self.write(":ABORt")
        except Exception:
            pass
        self.close_socket()


# ============================================================
# SHEET 2 FUNCTIONALITY  (mixed into the UI class)
# ============================================================

class Sheet2Logic:
    """
    All the measurement / sweep / instrument functionality.

    This class has no window of its own. The UI class (Sheet2App in
    sheet2_ui.py) inherits from it, so every method below runs exactly
    as it did in the single-file version.
    """

    # ========================================================
    # LOGIC STATE + WORKERS
    # ========================================================

    def init_logic(self):

        # ---------------- state ----------------
        self.running_sweep = False
        self.stop_requested = False
        self.sweep_thread = None

        self.frequency_khz = DEFAULT_FREQUENCY_KHZ
        self.selected_parameter = "BOTH"

        # Every sweep drawn on the graph is one "run" (one frequency).
        # self.runs keeps ALL of them so a new frequency is drawn OVER the
        # old curves instead of replacing them.
        self.runs = []

        # These three always point at the lists of the CURRENT (latest) run.
        # All capacitance lists are in pF. Invalid readings are NaN.
        self.voltages = []
        self.cs_values = []
        self.cp_values = []

        self.results = []
        self.sweep_range = None

        self.graph_mode = None     # None / "SWEEP" / "CONSTANT"
        self.const_lock = None     # (frequency, compliance) of the runs on the graph
        self.run_t0 = 0.0          # time zero of the current constant run        
        self.restart_pending = False

        # ---------------- queues ----------------
        self.gui_results = queue.Queue()          # worker thread -> GUI
        self.hioki_measurements = queue.Queue()   # Hioki worker -> sweep thread

        # ---------------- workers ----------------
        self.smu_worker = SMUWorker()
        self.hioki_worker = HiokiWorker(self.hioki_measurements)
        self.smu_worker.start()
        self.hioki_worker.start()

        # ---------------- CSV ----------------
        self.recorder = ReadingRecorder()

    def shutdown_logic(self):

        self.stop_requested = True

        for action in (
            self.recorder.close,
            self.smu_worker.stop,
            self.hioki_worker.stop,
        ):
            try:
                action()
            except Exception:
                pass

        # both instruments are free again for the other pages
        release(["SMU", "Hioki"], PAGE_OWNER)

    # ========================================================
    # RUNS  (one run = one sweep at one frequency)
    # ========================================================

    def attach_current_run(self, run):
        self.voltages = run["voltages"]
        self.cs_values = run["cs"]
        self.cp_values = run["cp"]

    # ========================================================
    # WAIT FOR A RESULT WITHOUT BLOCKING THE GUI
    # ========================================================

    def poll_result(self, result_queue, callback):
        """Wait (without blocking the GUI) for a result, then call callback."""
        try:
            result = result_queue.get_nowait()
        except queue.Empty:
            self.after(50, lambda: self.poll_result(result_queue, callback))
            return
        callback(result)

    # ========================================================
    # FREQUENCY
    # ========================================================

    def set_frequency(self):
        try:
            frequency = float(self.frequency_var.get())
            if frequency <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Frequency", "Enter a valid frequency in kHz.")
            return
        if self.running_sweep:
            messagebox.showwarning(
                "Run in progress",
                "Stop the current run first, then set the new frequency.\n"
                "The old graph is cleared automatically when the frequency changes.")
            return

        other = busy_other("Hioki", PAGE_OWNER)
        if other:
            messagebox.showwarning(
                "Hioki in use",
                f"The Hioki is being used by the {other}.\n"
                "Stop it there first.",
            )
            return

        result_queue = queue.Queue()
        self.hioki_worker.commands.put(("set_frequency", frequency, result_queue))
        self.status_var.set(f"Setting Hioki frequency to {frequency:.2f} kHz...")

        def done(result):
            if result[0] == "OK":
                self.frequency_khz = frequency
                self.status_var.set(f"Hioki frequency = {frequency:.2f} kHz")
            else:
                messagebox.showerror("Hioki Frequency Error", result[1])

        self.poll_result(result_queue, done)

    # ========================================================
    # CONSTANT VOLTAGE
    # ========================================================

    def clear_constant_graph_if_frequency_changed(self, frequency):
        if (self.runs and self.graph_mode == "CONSTANT" and self.const_lock
                and abs(self.const_lock[0] - frequency) > 1e-9):
            self.remove_all_runs()
            self.live_var.set("V = ---     Cs = ---     Cp = ---")
            self.point_status_var.set("Readings: 0")
            self.update_graph()
            self.status_var.set(
                f"Hioki frequency = {frequency:.2f} kHz  -  old graph cleared")

    def change_voltage_live(self):
        """Voltage ON pressed during a constant run: stop this line,
        KEEP the graph, start a new line at the new voltage."""
        if self.restart_pending:
            return

        try:
            voltage = float(self.constant_voltage_var.get())
        except ValueError:
            messagebox.showerror("Invalid Voltage", "Enter a valid voltage in V.")
            return

        if self.runs:
            old = self.runs[-1]["settings"].get("voltage")
            if old is not None and math.isclose(old, voltage, abs_tol=1e-12):
                self.status_var.set(f"Already running at {voltage:g} V")
                return

        self.restart_pending = True
        self.status_var.set(f"Changing to {voltage:g} V: stopping the current line...")
        self.stop_sweep()
        self.after(100, lambda: self.restart_constant_when_stopped(0))

    def restart_constant_when_stopped(self, tries):
        if self.running_sweep or not self.gui_results.empty():
            if tries < 300:
                self.after(100, lambda: self.restart_constant_when_stopped(tries + 1))
            else:
                self.restart_pending = False
            return

        self.restart_pending = False
        self.start_constant()


    def set_voltage_clicked(self):
        try:
            float(self.constant_voltage_var.get())
        except ValueError:
            messagebox.showerror("Invalid Voltage", "Enter a valid voltage in V.")
            return

        if self.running_sweep:
            if self.graph_mode == "CONSTANT":
                self.change_voltage_live()      # new line at the new voltage
            else:
                messagebox.showwarning("Sweep Running", "Stop the sweep first.")
            return

        # Not running: put the voltage on the SMU right now (limit -> voltage -> output ON)
        self.set_constant_voltage()


    def change_limit_live(self):
        try:
            compliance_ua = float(self.compliance_var.get())
            if compliance_ua <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Compliance",
                "Enter a positive current compliance value in uA.")
            return

        if self.restart_pending:
            return
        if self.const_lock and math.isclose(self.const_lock[1], compliance_ua, rel_tol=1e-9):
            self.status_var.set(f"Limit is already {compliance_ua:g} uA")
            return

        self.restart_pending = True
        self.status_var.set(
            f"Changing limit to {compliance_ua:g} uA: stopping the current line...")
        self.stop_sweep()
        self.after(100, lambda: self.restart_constant_when_stopped(0))

    def set_compliance(self):
        if self.running_sweep:
            if self.graph_mode == "CONSTANT":
                self.change_limit_live()
            else:
                messagebox.showwarning("Sweep Running", "Stop the sweep first.")
            return

        try:
            compliance_ua = float(self.compliance_var.get())
            if compliance_ua <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Compliance",
                "Enter a positive current compliance value in uA."
            )
            return

        other = busy_other("SMU", PAGE_OWNER)
        if other:
            messagebox.showwarning(
                "SMU in use",
                f"The SMU is being used by the {other}.\n"
                "Stop it there first.",
            )
            return

        result_queue = queue.Queue()
        self.smu_worker.commands.put(
            ("set_compliance", compliance_ua, result_queue)
        )
        self.status_var.set(
            f"Setting current compliance to {compliance_ua:.6g} uA..."
        )

        def done(result):
            if result[0] == "OK":
                actual_compliance_ua = float(result[1])

                # Show the value that was actually read back from the SMU.
                self.compliance_var.set(
                    f"{actual_compliance_ua:.6g}"
                )

                self.status_var.set(
                    f"Current compliance = "
                    f"{actual_compliance_ua:.6g} uA"
                )
            else:
                messagebox.showerror(
                    "SMU Compliance Error",
                    result[1]
                )
                self.status_var.set(
                    "Failed to set current compliance"
                )

        self.poll_result(result_queue, done)

    def set_constant_voltage(self):
        if self.running_sweep:
            if self.graph_mode == "CONSTANT":
                self.change_voltage_live()
            else:
                messagebox.showwarning("Sweep Running", "Stop the sweep first.")
            return

        try:
            voltage = float(self.constant_voltage_var.get())
            compliance_ua = float(self.compliance_var.get())
            if compliance_ua <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Setting",
                "Enter valid Voltage and positive Compliance (uA)."
            )
            return

        # Only ONE page can use the SMU at a time
        ok, other = acquire("SMU", PAGE_OWNER)
        if not ok:
            messagebox.showwarning(
                "SMU in use",
                f"The SMU is being used by the {other}.\n"
                "Stop it there first.",
            )
            return

        compliance_queue = queue.Queue()
        self.smu_worker.commands.put(
            ("set_compliance", compliance_ua, compliance_queue)
        )
        self.status_var.set(
            f"Setting compliance {compliance_ua:.6g} uA..."
        )

        def compliance_done(result):
            if result[0] != "OK":
                release("SMU", PAGE_OWNER)
                messagebox.showerror("SMU Compliance Error", result[1])
                return

            voltage_queue = queue.Queue()
            self.smu_worker.commands.put(("set_voltage", voltage, voltage_queue))
            self.status_var.set(
                f"Setting constant voltage {voltage:.6g} V..."
            )

            def voltage_done(result):
                if result[0] != "OK":
                    release("SMU", PAGE_OWNER)
                    messagebox.showerror("SMU Error", result[1])
                    return

                output_queue = queue.Queue()
                self.smu_worker.commands.put(("output_on", output_queue))

                def output_done(out):
                    if out[0] == "OK":
                        self.status_var.set(
                            f"Constant voltage ON: {voltage:.6g} V "
                            f"(compliance {compliance_ua:.6g} uA)"
                        )
                    else:
                        release("SMU", PAGE_OWNER)
                        messagebox.showerror("SMU Output Error", out[1])

                self.poll_result(output_queue, output_done)

            self.poll_result(voltage_queue, voltage_done)

        self.poll_result(compliance_queue, compliance_done)

    def output_off(self):
        other = busy_other("SMU", PAGE_OWNER)
        if other:
            messagebox.showwarning(
                "SMU in use",
                f"The SMU is being used by the {other}.\n"
                "Its output was not changed.",
            )
            return

        self.smu_worker.commands.put(("output_off",))

        # the constant voltage is OFF -> the SMU is free for the other pages
        if not self.running_sweep:
            release("SMU", PAGE_OWNER)

        self.status_var.set("SMU output OFF")

    # ========================================================
    # CREATE VOLTAGE POINTS
    # ========================================================

    def create_voltage_points(self, start, stop, points, sweep_type):

        if points < 1:
            raise ValueError("Number of points must be at least 1.")

        if points == 1:
            return [start]

        if sweep_type == "LINEAR":
            step = (stop - start) / (points - 1)
            return [start + i * step for i in range(points)]

        if sweep_type == "LOG":
            if start == 0 or stop == 0:
                raise ValueError("LOG sweep cannot contain zero.")
            if start * stop < 0:
                raise ValueError("LOG sweep cannot cross zero.")

            sign = -1.0 if start < 0 else 1.0
            log_start = math.log10(abs(start))
            log_stop = math.log10(abs(stop))
            step = (log_stop - log_start) / (points - 1)

            return [sign * (10 ** (log_start + i * step)) for i in range(points)]

        if sweep_type == "DOUBLE LINEAR":
            half = points // 2
            if half < 1:
                return [start, stop][:points]

            first = self.create_voltage_points(start, 0.0, half + 1, "LINEAR")
            second = self.create_voltage_points(0.0, stop, points - half, "LINEAR")
            return first[:-1] + second

        if sweep_type == "DOUBLE LOG":
            if start == 0 or stop == 0:
                raise ValueError("DOUBLE LOG cannot contain zero.")
            if start * stop < 0:
                raise ValueError("DOUBLE LOG cannot cross zero.")

            half = points // 2
            middle = math.sqrt(abs(start) * abs(stop)) * (1 if start > 0 else -1)

            first = self.create_voltage_points(start, middle, half + 1, "LOG")
            second = self.create_voltage_points(middle, stop, points - half, "LOG")
            return first[:-1] + second

        raise ValueError(f"Unknown sweep type: {sweep_type}")

    # ========================================================
    # START SWEEP
    # ========================================================

    def start_sweep(self):

        if self.running_sweep:
            return

        if self.runs and self.graph_mode == "CONSTANT":
            messagebox.showwarning(
                "Graph holds constant runs",
                "Click 'Clear Graph' first, then start the sweep.")
            return

        try:
            start = float(self.start_voltage_var.get())
            stop = float(self.stop_voltage_var.get())
            points = int(self.points_var.get())
            interval_ms = float(self.interval_var.get())
            compliance_ua = float(self.compliance_var.get())
            frequency = float(self.frequency_var.get())

            if points < 1:
                raise ValueError("Points must be at least 1.")
            if interval_ms < 0:
                raise ValueError("Interval cannot be negative.")
            if compliance_ua <= 0:
                raise ValueError("Compliance must be greater than 0 uA.")
            if frequency <= 0:
                raise ValueError("Frequency must be greater than 0 kHz.")

        except ValueError as e:
            messagebox.showerror("Invalid Sweep Settings", str(e))
            return

        sweep_type = self.sweep_type_var.get()
        self.selected_parameter = self.parameter_var.get()

        try:
            voltage_points = self.create_voltage_points(start, stop, points, sweep_type)
        except Exception as e:
            messagebox.showerror("Sweep Error", str(e))
            return

        if len(voltage_points) != points:
            messagebox.showerror(
                "Sweep Error",
                f"Expected {points} points but generated {len(voltage_points)} points.",
            )
            return

        # ---------------- reserve BOTH instruments ----------------
        # Only ONE page can use an instrument at a time.
        ok, other = acquire(["SMU", "Hioki"], PAGE_OWNER)

        if not ok:
            messagebox.showwarning(
                "Instrument in use",
                f"An instrument is being used by the {other}.\n"
                "Stop it there first, then start the sweep here.",
            )
            return

        # ---------------- overlay or new graph? ----------------
        # Overlay = the graph already has a sweep, the voltage settings are
        # the same, and only the frequency is different.
        settings = (start, stop, points, sweep_type)
        overlay = (
            self.overlay_var.get()
            and bool(self.runs)
            and self.runs[-1]["settings"] == settings
            and abs(self.runs[-1]["freq"] - frequency) > 1e-9
        )

        print("========================================")
        print("STARTING SWEEP")
        print(f"Start voltage : {start}")
        print(f"Stop voltage  : {stop}")
        print(f"Points        : {points}")
        print(f"Interval      : {interval_ms} ms")
        print(f"Compliance    : {compliance_ua} uA")
        print(f"Frequency     : {frequency} kHz")
        print(f"Sweep type    : {sweep_type}")
        print(f"First / last  : {voltage_points[0]} / {voltage_points[-1]}")
        print(f"Graph mode    : {'OVERLAY on old graph' if overlay else 'NEW graph'}")
        print("========================================")

        # ---------------- CSV ----------------
        try:
            self.recorder.start(
                ["Point", "Voltage (V)", "Frequency (kHz)", "Cs (pF)", "Cp (pF)"]
            )
        except Exception as e:
            release(["SMU", "Hioki"], PAGE_OWNER)
            messagebox.showerror("Recorder Error", str(e))
            return

        # ---------------- graph data ----------------
        if not overlay:
            self.remove_all_runs()      # old curves + table removed

        low, high = min(voltage_points), max(voltage_points)
        if math.isclose(low, high):
            low, high = low - 1.0, high + 1.0
        self.sweep_range = (low, high)

        self.new_run(frequency, settings)
        self.graph_mode = "SWEEP"
        self.set_axes_mode("SWEEP")

        self.live_var.set("V = ---     Cs = ---     Cp = ---")

        # drop stale items from earlier sweeps
        for q in (self.hioki_measurements, self.gui_results):
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break

        # ---------------- state ----------------
        self.running_sweep = True
        self.stop_requested = False
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.lock_for("SWEEP")             # grey out the Constant boxes
        self.point_status_var.set(f"Points: 0 / {points}")
        self.status_var.set(
            f"Starting sweep at {frequency:g} kHz...  "
            f"Compliance = {compliance_ua:.6g} uA"
            + ("   (drawn over the previous graph)" if overlay else "")
        )
        self.update_graph()

        self.sweep_thread = threading.Thread(
            target=self.run_sweep,
            args=(voltage_points, interval_ms / 1000.0, compliance_ua, frequency),
            daemon=True,
        )
        self.sweep_thread.start()

    # ========================================================
    # SWEEP THREAD HELPERS
    # ========================================================

    def wait_queue(self, result_queue, timeout):
        """Wait for an item. Returns None if the user pressed Stop."""
        end = time.perf_counter() + timeout
        while time.perf_counter() < end:
            if self.stop_requested:
                return None
            try:
                return result_queue.get(timeout=0.05)
            except queue.Empty:
                continue
        raise TimeoutError("Instrument did not answer in time.")

    def sleep_interruptible(self, seconds):
        end = time.perf_counter() + seconds
        while not self.stop_requested:
            remaining = end - time.perf_counter()
            if remaining <= 0:
                break
            time.sleep(min(remaining, 0.005))

    # ========================================================
    # RUN SWEEP  (runs in its own thread)
    # ========================================================

    def run_sweep(self, voltage_points, interval_seconds, compliance_ua,
                  frequency_khz):

        total_points = len(voltage_points)
        completed = 0
        put = self.gui_results.put

        try:
            # ---------------- prepare both instruments ----------------
            # (another page may have changed their settings meanwhile)
            prepare_queue = queue.Queue()
            self.smu_worker.commands.put(("prepare", prepare_queue))
            result = self.wait_queue(prepare_queue, SMU_TIMEOUT + 2.0)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(f"SMU setup error: {result[1]}")

            configure_queue = queue.Queue()
            self.hioki_worker.commands.put(("configure", configure_queue))
            result = self.wait_queue(configure_queue, HIOKI_TIMEOUT + 5.0)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(f"Hioki setup error: {result[1]}")

            # ---------------- set Hioki frequency (live instrument) ----------------
            # Done automatically, so changing the frequency box and pressing
            # Start is enough - "Set Frequency" does not have to be pressed.
            frequency_queue = queue.Queue()
            self.hioki_worker.commands.put(
                ("set_frequency", frequency_khz, frequency_queue)
            )
            result = self.wait_queue(frequency_queue, HIOKI_TIMEOUT + 2.0)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(f"Hioki frequency error: {result[1]}")

            self.frequency_khz = frequency_khz
            put(("status", f"Hioki frequency = {frequency_khz:g} kHz"))

            # ---------------- set current compliance ----------------
            compliance_queue = queue.Queue()
            self.smu_worker.commands.put(
                ("set_compliance", compliance_ua, compliance_queue)
            )
            result = self.wait_queue(compliance_queue, SMU_TIMEOUT + 2.0)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(
                    f"SMU compliance error: {result[1]}"
                )

            # ---------------- output ON ----------------
            output_queue = queue.Queue()
            self.smu_worker.commands.put(("output_on", output_queue))
            result = self.wait_queue(output_queue, SMU_TIMEOUT)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(f"SMU output ON failed: {result[1]}")

            # ---------------- point loop ----------------
            sweep_start = time.perf_counter()
            for index, voltage in enumerate(voltage_points):

                if self.stop_requested:
                    break

                point_number = index + 1

                put(("status",
                     f"Measuring point {point_number} / {total_points} at "
                     f"{voltage:.9g} V  ({frequency_khz:g} kHz)"))

                # --- set the bias voltage ---
                smu_queue = queue.Queue()
                self.smu_worker.commands.put(("set_voltage", voltage, smu_queue))
                result = self.wait_queue(smu_queue, SMU_TIMEOUT + 2.0)

                if self.stop_requested:
                    break
                if result[0] != "OK":
                    raise RuntimeError(
                        f"SMU voltage error at point {point_number}: {result[1]}"
                    )

                # --- let the bias settle BEFORE reading ---
                settle = interval_seconds
                if index == 0:
                    settle += FIRST_POINT_SETTLE_S
                self.sleep_interruptible(settle)

                if self.stop_requested:
                    break

                # --- read Cs / Cp ---
                self.hioki_worker.commands.put(("measure_once", voltage, point_number))
                measurement = self.wait_queue(
                    self.hioki_measurements,
                    HIOKI_TIMEOUT * (INVALID_RETRIES + 2) + 3.0,
                )

                if self.stop_requested:
                    break

                if measurement[0] == "ERROR":
                    raise RuntimeError(
                        f"Hioki point {measurement[2]} error: {measurement[1]}"
                    )

                (returned_point, returned_voltage, cs_pf, cp_pf,
                 frequency) = measurement

                if returned_point != point_number:
                    raise RuntimeError(
                        f"Point mismatch. Expected {point_number}, "
                        f"received {returned_point}."
                    )

                self.results.append(
                    (returned_point, returned_voltage, frequency, cs_pf, cp_pf)
                )
                completed += 1

                # --- CSV (values are in pF; bad readings are marked) ---
                try:
                    self.recorder.add([
                        returned_point,
                        returned_voltage,
                        frequency,
                        cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
                        cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
                    ])
                except Exception as e:
                    print("CSV add error:", e)

                # --- LIVE update of graph / table / live label ---
                put(("measurement", returned_point, returned_voltage,
                     frequency, cs_pf, cp_pf))
                elapsed = time.perf_counter() - sweep_start
                rate = completed / elapsed if elapsed > 0 else 0.0
                put(("points",
                     f"Points: {completed} / {total_points}   "
                     f"({rate:.1f} pts/s, {1000.0 / rate if rate else 0:.0f} ms/pt)"))

            # ---------------- finished ----------------
            if self.stop_requested:
                put(("status", f"Sweep stopped: {completed} / {total_points} points"))
            else:
                put(("status", f"Sweep completed: {completed} / {total_points} points"))

        except Exception as e:
            print("========================================")
            print("SWEEP ERROR")
            print(repr(e))
            print("Completed:", completed, "/", total_points)
            print("========================================")
            

            put(("status", f"Sweep error after {completed} / {total_points}: {e}"))
            put(("error", str(e)))

        finally:
            # switch the SMU OFF and wait until it is really OFF
            # (before the instruments are given back to the other pages)
            try:
                off_queue = queue.Queue()
                self.smu_worker.commands.put(("output_off", off_queue))
                off_queue.get(timeout=3.0)
            except Exception:
                pass

            try:
                saved_path = self.recorder.finish()
                if saved_path:
                    put(("saved", saved_path))
            except Exception as e:
                print("CSV finish error:", e)

            # both instruments are free again for the other pages
            release(["SMU", "Hioki"], PAGE_OWNER)

            self.running_sweep = False
            put(("finished",))

    # ========================================================
    # CONSTANT VOLTAGE RUN  (Cs / Cp vs time)
    # ========================================================

    def start_constant(self):
        if self.running_sweep:
            return

        try:
            voltage = float(self.constant_voltage_var.get())
            frequency = float(self.frequency_var.get())
            compliance_ua = float(self.compliance_var.get())
            interval_ms = float(self.interval_var.get())
            if compliance_ua <= 0:
                raise ValueError("Compliance must be greater than 0 uA.")
            if frequency <= 0:
                raise ValueError("Frequency must be greater than 0 kHz.")
            if interval_ms < 0:
                raise ValueError("Interval cannot be negative.")
        except ValueError as e:
            messagebox.showerror("Invalid Constant Settings",
                                 str(e) or "Enter valid numbers.")
            return

        lock = (frequency, compliance_ua)
        overlay = self.const_overlay_var.get()
        if (self.runs and self.graph_mode == "CONSTANT"
                and (self.const_lock != lock or not overlay)):
            self.remove_all_runs()
            self.live_var.set("V = ---     Cs = ---     Cp = ---")
        elif self.runs and self.graph_mode != "CONSTANT":
            messagebox.showwarning(
                "Graph holds a sweep",
                "The graph holds a sweep.\n"
                "Click 'Clear Graph' first, then start the constant run.")
            return

        ok, other = acquire(["SMU", "Hioki"], PAGE_OWNER)
        if not ok:
            messagebox.showwarning(
                "Instrument in use",
                f"An instrument is being used by the {other}.\n"
                "Stop it there first.")
            return

        try:
            self.recorder.start(["Point", "Time (s)", "Voltage (V)",
                                 "Frequency (kHz)", "Cs (pF)", "Cp (pF)"])
        except Exception as e:
            release(["SMU", "Hioki"], PAGE_OWNER)
            messagebox.showerror("Recorder Error", str(e))
            return
 
        self.graph_mode = "CONSTANT"
        self.const_lock = lock
        self.sweep_range = None
        self.set_axes_mode("CONSTANT")
        self.selected_parameter = self.parameter_var.get()

        self.new_run(frequency, {"voltage": voltage}, tag=f"{voltage:g} V")

        for q in (self.hioki_measurements, self.gui_results):
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break

        self.running_sweep = True          # blocks Clear Graph etc. while running
        self.stop_requested = False
        self.start_button.config(state="disabled")
        self.const_start_button.config(state="disabled")
        self.lock_for("CONSTANT")          # grey out Measurement Settings + Sweep Control
        self.point_status_var.set("Readings: 0")
        self.status_var.set(f"Starting constant {voltage:g} V at {frequency:g} kHz...")
        self.update_graph()

        self.sweep_thread = threading.Thread(
            target=self.run_constant,
            args=(voltage, interval_ms / 1000.0, compliance_ua, frequency),
            daemon=True,
        )
        self.sweep_thread.start()

    def _send(self, worker, command, timeout, what):
        """Send a command to a worker and wait. None = user pressed Stop."""
        result_queue = queue.Queue()
        worker.commands.put(command + (result_queue,))
        result = self.wait_queue(result_queue, timeout)
        if result is None:
            return None
        if result[0] != "OK":
            raise RuntimeError(f"{what}: {result[1]}")
        return result

    def run_constant(self, voltage, interval_s, compliance_ua, frequency_khz):
        put = self.gui_results.put
        completed = 0

        try:
            steps = (
                (self.smu_worker,   ("prepare",),                      SMU_TIMEOUT + 2.0,   "SMU setup error"),
                (self.hioki_worker, ("configure",),                    HIOKI_TIMEOUT + 5.0, "Hioki setup error"),
                (self.hioki_worker, ("set_frequency", frequency_khz),  HIOKI_TIMEOUT + 2.0, "Hioki frequency error"),
                (self.smu_worker,   ("set_compliance", compliance_ua), SMU_TIMEOUT + 2.0,   "SMU compliance error"),
                (self.smu_worker,   ("set_voltage", voltage),          SMU_TIMEOUT + 2.0,   "SMU voltage error"),
                (self.smu_worker,   ("output_on",),                    SMU_TIMEOUT,         "SMU output ON failed"),
            )
            for worker, command, timeout, what in steps:
                if self._send(worker, command, timeout, what) is None:
                    return

            self.frequency_khz = frequency_khz
            put(("status", f"Constant {voltage:g} V at {frequency_khz:g} kHz "
                        f"- type a new voltage + press Voltage ON for a new line"))

            self.sleep_interruptible(FIRST_POINT_SETTLE_S)
            self.run_t0 = time.perf_counter()      # time zero of this line

            point = 0
            while not self.stop_requested:
                point += 1
                self.hioki_worker.commands.put(("measure_once", voltage, point))
                m = self.wait_queue(
                    self.hioki_measurements,
                    HIOKI_TIMEOUT * (INVALID_RETRIES + 2) + 3.0)

                if m is None:                       # Stop pressed
                    break
                if m[0] == "ERROR":
                    raise RuntimeError(f"Hioki point {m[2]} error: {m[1]}")

                _, v, cs_pf, cp_pf, freq = m
                t = time.perf_counter() - self.run_t0
                completed += 1

                try:
                    self.recorder.add([
                        point, f"{t:.3f}", v, freq,
                        cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
                        cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
                    ])
                except Exception as e:
                    print("CSV add error:", e)

                put(("measurement", point, v, freq, cs_pf, cp_pf))
                put(("points", f"Readings: {completed}   t = {t:.1f} s"))

                self.sleep_interruptible(interval_s)

            put(("status", f"Constant {voltage:g} V stopped: {completed} readings"))

        except Exception as e:
            print("CONSTANT RUN ERROR:", repr(e))
            put(("status", f"Constant run error: {e}"))
            put(("error", str(e)))

        finally:
            try:
                off_queue = queue.Queue()
                self.smu_worker.commands.put(("output_off", off_queue))
                off_queue.get(timeout=3.0)
            except Exception:
                pass
            try:
                saved_path = self.recorder.finish()
                if saved_path:
                    put(("saved", saved_path))
            except Exception as e:
                print("CSV finish error:", e)

            release(["SMU", "Hioki"], PAGE_OWNER)
            self.running_sweep = False
            put(("finished",))

    # ========================================================
    # STOP SWEEP
    # ========================================================

    def stop_sweep(self):
        if not self.running_sweep:
            return
        self.stop_requested = True
        self.status_var.set("Stopping sweep...")
