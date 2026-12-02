import math
import queue
import re
import socket
import threading
import time
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter

from hioki_functionality import (
    get_socket, drop_socket, acquire, release, busy_other, _add_event,
)


# ============================================================
# SETTINGS
# ============================================================

SMU_IP = "192.168.2.166"
 # "SMU_IP":"169.254.5.2"
SMU_PORT = 5025
SMU_TIMEOUT = 10.0
HEARTBEAT_S = 5.0     # when idle, ask the SMU "*OPC?" every 5 s to keep the link alive
RECONNECT_S = 3.0     # when disconnected, try to reconnect every 3 s

SMU_OWNER = "SMU page"

POLL_MS = 25
MAX_POINTS = 5000

LIVE_INTERVAL_MS = 0          
SWEEP_INTERVAL_MS = 0        
SWEEP_POINT_COUNT = 100       

NPLC = 1                #Give the SMU time to measure the electrical signal accurately.
SETTLE_S = 0.5          #Give the DUT time to become stable.


LIVE_DISPLAY_POINTS = 1000


EXCEL_FOLDER = "readings"

LIVE_EXCEL_NAME = "SMU voltage"
LIVE_EXCEL_HEADERS = ["No.", "Time (s)", "Voltage (V)", "Current (µA)"]

SWEEP_EXCEL_NAME = "SMU sweep"
SWEEP_EXCEL_HEADERS = [
    "No.", "Time (s)", "Set Voltage (V)", "Measured Voltage (V)", "Current (µA)"
]


HOVER_PIXELS = 18

# Button texts
LIVE_START_TEXT = "▶ Start Live Reading"
LIVE_STOP_TEXT = "■ Stop"
SWEEP_START_TEXT = "▶ Start Sweep"
SWEEP_STOP_TEXT = "■ Stop Sweep"

# Colours
GREEN = "#1b7f3b"
RED = "#c0392b"
GREY = "#555555"


# ============================================================
# SMU DRIVER
# ============================================================

def numbers(reply):  # The numbers() function uses Regular Expressions to extract numerical values from the SCPI response received from the SMU
 
    return [
        float(value)
        for value in re.findall(
            r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?",
            reply,
        )
    ]


class SMUWorker(threading.Thread):

    def __init__(self):    # entire __init__() as preparing a control room before starting the instrument.
        super().__init__(daemon=True)
        self.commands = queue.Queue()
        self.sock = None
        self.connected = False
        self.output_on = False
        self.running = True
        self.rx_buffer = b""
        self._last_try = 0.0            
        self._lost_announced = False    

    def _connect_socket(self):
        self.sock = get_socket("SMU", SMU_IP, SMU_PORT, SMU_TIMEOUT)
        self.rx_buffer = b""
        self.connected = True

    def _current_socket(self):
        """Always use the shared socket. If it was replaced, notice it."""
        sock = get_socket("SMU", SMU_IP, SMU_PORT, SMU_TIMEOUT, drain=False)

        if sock is not self.sock:
            self.sock = sock
            self.rx_buffer = b""

            if self.output_on:
                # new connection in the middle of a run: stop for safety
                self.output_on = False
                raise ConnectionError(
                    "SMU connection was re-established; the run was stopped for safety."
                )

        return sock

    def _write(self, command):
        if not self.connected:
            raise RuntimeError("SMU is not connected")
        sock = self._current_socket()
        sock.sendall((command.strip() + "\n").encode("ascii"))

    def _readline(self):
        if not self.connected:
            raise RuntimeError("SMU is not connected")
        sock = self._current_socket()

        while b"\n" not in self.rx_buffer:
            try:
                chunk = sock.recv(4096)
            except socket.timeout:
                self.rx_buffer = b""
                raise TimeoutError("SMU did not reply in time")

            if not chunk:
                drop_socket("SMU", "The SMU closed the TCP connection.")
                self.connected = False
                raise ConnectionError("SMU closed the TCP connection")
            self.rx_buffer += chunk

        line, _, self.rx_buffer = self.rx_buffer.partition(b"\n")
        return line.decode("ascii", errors="replace").strip()
       

    def _request(self, command):  #send a command to the SMU and immediately receive its response in one function.
        self._write(command)
        return self._readline()

    def _check_error(self, operation):  #used to verify whether the SMU reports an error after an operation.
        response = self._request(":SYST:ERR?")
        match = re.match(r"\s*([+-]?\d+)", response)

        if not match:
            raise RuntimeError(
                f"Could not understand the SMU error response after {operation}: {response!r}"
            )

        error_code = int(match.group(1))

        if error_code != 0:
            raise RuntimeError(f"{operation} failed; instrument says: {response}")

        return response

    def _connect(self):   #function is to establish communication between your Python application and the Keysight B2912B SMU and prepare the instrument for use.
        self._connect_socket()
        other = busy_other("SMU", SMU_OWNER)

        if other:
            print(f"SMU is in use by the {other}: attached only, not reset")
            self.output_on = False
            return f"Connected to Keysight SMU (in use by the {other})"

        identity = self._request("*IDN?")
        print("SMU ID:", identity)

        self._write("*CLS")
        self._write(":OUTP1 OFF")
        self._check_error("Turning CH1 OFF during connection")
        self.output_on = False

        self._write(":SOUR1:VOLT 0")
        self._check_error("Initial voltage setting")

        # Short, readable name for the status bar (e.g. "B2912B")
        parts = [p.strip() for p in identity.split(",")]
        model = parts[1] if len(parts) > 1 and parts[1] else identity

        return f"Connected to Keysight {model}"

    def execute(self, action, *args):
        if action == "connect":
            if not self.connected:
                return self._connect()
            return "Already connected"

        if not self.connected:
            self._connect()

        if action == "set_limit":
            limit_ua = float(args[0])

            if not math.isfinite(limit_ua) or limit_ua <= 0:
                raise ValueError("Current limit must be a positive number in µA")

            amps = limit_ua * 1e-6

            self._write(f":SENS1:CURR:PROT {amps:.12g}")
            self._check_error(f"Setting current limit to {limit_ua:g} µA")

            self._write(":SENS1:CURR:RANG:AUTO OFF")
            self._write(f":SENS1:CURR:RANG {amps:.12g}")
            self._write(f":SENS1:CURR:NPLC {NPLC:g}")
            self._check_error("Setting current range / NPLC")

            return f"Current limit set to {limit_ua:g} µA"

        if action == "set_voltage":
            voltage = float(args[0])

            if not math.isfinite(voltage):
                raise ValueError("Voltage must be a finite number")

            self._write(f":SOUR1:VOLT {voltage:.12g}")
            self._check_error(f"Setting voltage to {voltage:g} V")

            return voltage

        if action == "on":
            self._write(":OUTP1 ON")
            self._check_error("Turning CH1 ON")
            self.output_on = True
            return "CH1 ON"

        if action == "off":
            # Another page is using the SMU: do not touch its output
            other = busy_other("SMU", SMU_OWNER)

            if other:
                self.output_on = False
                return f"SMU is in use by the {other}; its output was not changed"

            errors = []

            try:
                if self.connected:
                    self._write(":SOUR1:VOLT 0")

                    try:
                        self._check_error("Setting voltage to zero")
                    except Exception as exc:
                        errors.append(str(exc))

                    self._write(":OUTP1 OFF")

                    try:
                        self._check_error("Turning CH1 OFF")
                    except Exception as exc:
                        errors.append(str(exc))
            finally:
                self.output_on = False

            if errors:
                raise RuntimeError("; ".join(errors))

            return "CH1 OFF"

        if action == "measure":
            if not self.output_on:
                raise RuntimeError("CH1 is OFF; no reading taken")

            voltage_reply = self._request(":MEAS:VOLT? (@1)")
            voltage_values = numbers(voltage_reply)

            if not voltage_values:
                raise RuntimeError(f"No voltage value in response: {voltage_reply!r}")

            current_reply = self._request(":MEAS:CURR? (@1)")
            current_values = numbers(current_reply)

            if not current_values:
                raise RuntimeError(f"No current value in response: {current_reply!r}")

            # Return current in microamps for display.
            return voltage_values[0], current_values[0] * 1e6

        raise ValueError(f"Unknown SMU command: {action}")

    def _try_reconnect(self):
        try:
            self._connect()
            self._lost_announced = False
            print("[SMU] reconnected")
            return True
        except Exception:
            self.connected = False
            drop_socket("SMU", notify=False)
            if not self._lost_announced:      # show the popup only once
                self._lost_announced = True
                _add_event(
                    "SMU",
                    "The instrument stopped responding "
                    "(switched off, cable unplugged or network lost).",
                )
            return False

    def _heartbeat(self):
        """Light query while idle. If it fails, reconnect."""
        try:
            self._request("*OPC?")
            return
        except Exception as exc:
            print(f"[SMU] heartbeat failed ({type(exc).__name__}: {exc}); reconnecting")

        self.connected = False
        drop_socket("SMU", notify=False)
        self._try_reconnect()
    def run(self):
        last_activity = time.monotonic()

        while self.running:
            try:
                item = self.commands.get(timeout=0.1)
            except queue.Empty:
                now = time.monotonic()

                if self.output_on or busy_other("SMU", SMU_OWNER):
                    continue

                if self.connected:
                    if now - last_activity > HEARTBEAT_S:
                        self._heartbeat()
                        last_activity = time.monotonic()
                elif now - self._last_try > RECONNECT_S:   # keep retrying
                    self._last_try = now
                    self._try_reconnect()
                continue

            last_activity = time.monotonic()

            if item is None:
                break

            action, args, result_queue = item

            try:
                result_queue.put((True, self.execute(action, *args)))
            except Exception as exc:
                result_queue.put((False, str(exc)))

    def stop(self):  #safely shut down the SMU worker thread, turn OFF the instrument output if possible, and release the SMU for other pages to use.
        try:
            if (
                self.connected
                and self.sock
                and not busy_other("SMU", SMU_OWNER)
            ):
                self._write(":SOUR1:VOLT 0")
                self._write(":OUTP1 OFF")
        except Exception as exc:
            print("SMU shutdown warning:", exc)

        self.output_on = False
        self.running = False
        self.commands.put(None)
        self.sock = None

        self.connected = False

        release("SMU", SMU_OWNER)


# ============================================================
# EXCEL / TIMING / SWEEP HELPERS
# ============================================================

def print_timing_report(title, durations_ms, first_start, last_end): #Print how many readings were taken and how fast (terminal only).
    
    count = len(durations_ms)

    print()
    print("=" * 56)
    print(f"{title} - TIMING SUMMARY")
    print("=" * 56)

    if count == 0 or first_start is None or last_end is None:
        print("No readings were taken.")
        print("=" * 56)
        return

    total_s = max(last_end - first_start, 1e-9)
    ms_per_reading = total_s * 1000.0 / count
    per_second = count / total_s
    per_ms = per_second / 1000.0

    print(f"Readings taken       : {count}")
    print(f"Total time           : {total_s:.3f} s  ({total_s * 1000.0:.1f} ms)")
    print(f"Time per reading     : {ms_per_reading:.3f} ms")
    print(f"Readings per second  : {per_second:.2f} readings/s")
    print(f"Readings per ms      : {per_ms:.5f} readings/ms")
    print(
        f"Instrument time/read : min {min(durations_ms):.3f} ms | "
        f"avg {sum(durations_ms) / count:.3f} ms | "
        f"max {max(durations_ms):.3f} ms"
    )
    print("=" * 56)
    print()


def save_excel(base_name, headers, rows): #Save readings as '<base_name> N.xlsx' in the readings folder.
    folder = Path(EXCEL_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)

    number = 1
    while (folder / f"{base_name} {number}.xlsx").exists():
        number += 1

    path = folder / f"{base_name} {number}.xlsx"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = base_name

    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for row in rows:
        sheet.append(row)

    for index, header in enumerate(headers, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = max(
            14, len(str(header)) + 4
        )

    sheet.freeze_panes = "A2"

    workbook.save(path)
    return path


def build_sweep_values(start, stop, points, sweep_type): # To generate a list of voltage values for the selected sweep type (Linear or Double Linear) before sending them to the SMU.

    if sweep_type == "DOUBLE LINEAR":
        forward_count = (points + 1) // 2
        backward_count = points - forward_count

        forward = [
            start + (stop - start) * i / (forward_count - 1)
            for i in range(forward_count)
        ]

        backward = [
            stop + (start - stop) * i / backward_count
            for i in range(1, backward_count + 1)
        ]
        return forward + backward

    return [start + (stop - start) * i / (points - 1) for i in range(points)]


# ============================================================
# MEASUREMENT CONTROLLER
# ============================================================

class MeasurementController:

    def __init__(self):  #prepares everything before measurement starts.
        self.worker = SMUWorker()
        self.worker.start()

        self.pending = queue.Queue()
        self.measurement_results = queue.Queue()
        self.events = []

        self.mode_running = False
        self.stop_event = threading.Event()
        self.run_thread = None

       
        self.v_values = []
        self.i_values = []
        self.time_values = []

        self.set_values = []

        self.live_rows = []
        self.sweep_rows = []

        self.measurement_mode = "idle"
        self.sweep_total = 0

        self.trimmed = 0

        self.run_start_time = None
        self.graph_time_offset = 0.0
        # Actual measurement timing for GUI
        self.timing_count = 0
        self.timing_first_time = None
        self.timing_last_time = None
        self.actual_interval_ms = None
        self.actual_rate = None

        self._closing = False

        self._command("connect", callback=self._connected)

    # ========================================================
    # EVENTS
    # ========================================================

    def _emit(self, *event):  #stores an event that needs to be sent to the GUI.Whenever another function needs to generate a GUI event.
        self.events.append(event)

    def poll(self): #collects those stored events and gives them to the GUI.Repeatedly by the Tkinter timer.
        self._poll_commands()
        self._poll_measurement()
        events, self.events = self.events, []
        return events


    def _command(self, action, *args, callback=None):  #Request the SMU worker to do something.
        result_queue = queue.Queue()
        self.worker.commands.put((action, args, result_queue))
        self.pending.put((result_queue, callback, action))

    def _poll_commands(self):  #Check whether the worker has finished and what happened.
        while True:
            try:
                result_queue, callback, action = self.pending.get_nowait()
            except queue.Empty:
                break

            try:
                ok, value = result_queue.get_nowait()
            except queue.Empty:
                self.pending.put((result_queue, callback, action))
                break

            if ok:
                if callback:
                    callback(value)
                elif action == "off":
                    self._off_done(value)
                else:
                    self._emit("status", str(value))
            else:
                self._emit("status", f"Error: {value}")

                if action in ("connect", "set_limit", "set_voltage", "on", "measure"):
                    self._emit("output", "CH1: CHECK")

    def _connected(self, result):  #Updates the GUI after the SMU connection is completed.
        self._emit("status", str(result))
        self._emit("output", "CH1: OFF")

    def _wait_command(self, action, *args, allow_when_stopped=False):  #Sends a command to the SMU worker and waits until the worker returns the result
        if self.stop_event.is_set() and not allow_when_stopped:
            return None

        result_queue = queue.Queue()
        self.worker.commands.put((action, args, result_queue))

        while True:
            if self.stop_event.is_set() and not allow_when_stopped:
                return None

            try:
                ok, value = result_queue.get(timeout=0.1)
            except queue.Empty:
                if not self.worker.is_alive():
                    raise RuntimeError("SMU worker stopped unexpectedly")
                continue

            if not ok:
                raise RuntimeError(value)

            return value

    # ========================================================
    # RESULTS COMING FROM THE RUN THREADS
    # ========================================================

    
    def _poll_measurement(self): #takes the readings produced by the measurement thread and makes them available to the GUI, graph, and Excel file.
        # Collect measurement results and update the GUI.
        got_point = False

        while True:
            try:
                kind, data = self.measurement_results.get_nowait()
            except queue.Empty:
                break

            # ====================================================
            # NEW MEASUREMENT POINT
            # ====================================================
            if kind == "point":

                voltage, current, t = data[:3]

                # Get the set voltage (used during voltage sweep)
                set_voltage = data[3] if len(data) > 3 else voltage

                # ====================================================
                # ACTUAL MEASUREMENT TIMING
                # ====================================================

                self.timing_count += 1

                if self.timing_first_time is None:
                    self.timing_first_time = t

                self.timing_last_time = t

                if self.timing_count >= 2:

                    elapsed = (
                        self.timing_last_time - self.timing_first_time
                    )

                    if elapsed > 0:

                        intervals = self.timing_count - 1

                        # Average interval in milliseconds
                        self.actual_interval_ms = (
                            elapsed * 1000.0 / intervals
                        )

                        # Actual readings per second
                        self.actual_rate = intervals / elapsed

                        self._emit(
                            "timing",
                            f"{self.actual_interval_ms:.3f}",
                            f"{self.actual_rate:.2f}",
                            self.timing_count,
                        )

                else:
                    self._emit(
                        "timing",
                        "--",
                        "--",
                        self.timing_count,
                    )

                # ====================================================
                # STORE MEASUREMENT VALUES
                # ====================================================

                self.v_values.append(voltage)
                self.i_values.append(current)
                self.set_values.append(set_voltage)
                self.time_values.append(t - self.graph_time_offset)

                # ====================================================
                # SAVE LIVE OR SWEEP READINGS
                # ====================================================

                if self.measurement_mode == "live":

                    self.live_rows.append(
                        [
                            len(self.live_rows) + 1,
                            round(t, 6),
                            voltage,
                            current,
                        ]
                    )

                    self._emit(
                        "points",
                        f"Points: {len(self.live_rows)}",
                    )

                elif self.measurement_mode == "sweep":

                    self.sweep_rows.append(
                        [
                            len(self.sweep_rows) + 1,
                            round(t, 6),
                            set_voltage,
                            voltage,
                            current,
                        ]
                    )

                    self._emit(
                        "points",
                        f"Points: {len(self.sweep_rows)} / {self.sweep_total}",
                    )

                # Update latest reading
                self._emit("point", voltage, current)

                # ====================================================
                # LIMIT GRAPH POINTS
                # ====================================================

                if len(self.v_values) > MAX_POINTS:

                    del self.v_values[0]
                    del self.i_values[0]
                    del self.set_values[0]
                    del self.time_values[0]

                    self.trimmed += 1

                got_point = True

            # ====================================================
            # STATUS EVENT
            # ====================================================

            elif kind == "status":

                self._emit("status", str(data))

                if "CH1 ON" in str(data):
                    self._emit("output", "CH1: ON")

            # ====================================================
            # MEASUREMENT COMPLETED
            # ====================================================

            elif kind == "done":

                message, had_problem = data

                self.mode_running = False

                self._emit("run_state")
                self._emit("status", message)

                self._emit(
                    "output",
                    "CH1: CHECK" if had_problem else "CH1: OFF",
                )

                # Save completed readings to Excel
                self.save_run(self.measurement_mode)

        # ========================================================
        # REDRAW GRAPH
        # ========================================================

        if got_point:
            self._emit("redraw")

    # ========================================================
    # EXCEL
    # ========================================================

    def save_run(self, kind):  #Take the measurement readings collected during an SMU run and save them into an Excel file.
        if kind == "live":
            rows = self.live_rows
            self.live_rows = []          
            base_name, headers = LIVE_EXCEL_NAME, LIVE_EXCEL_HEADERS
        elif kind == "sweep":
            rows = self.sweep_rows
            self.sweep_rows = []
            base_name, headers = SWEEP_EXCEL_NAME, SWEEP_EXCEL_HEADERS
        else:
            return

        if not rows:
            return

        try:
            path = save_excel(base_name, headers, rows)
        except Exception as exc:
            self._emit("save_error", str(exc))
            return

        self._emit("status", f"Saved {len(rows)} readings to {path.name}")
        self._emit("saved", path, len(rows))

    # ========================================================
    # BEGIN / FINISH A RUN
    # ========================================================

    def _begin(self, mode, total=0): #To prepare the SMU application before starting a new measurement (Live or Sweep).
        self.save_run("live")
        self.save_run("sweep")

        self.measurement_results = queue.Queue()
        self.stop_event.clear()

        self.mode_running = True
        self.measurement_mode = mode
        self.sweep_total = total
        self.trimmed = 0

        self.run_start_time = time.monotonic()
        self.graph_time_offset = 0.0
        # Reset timing statistics for the new run
        self.timing_count = 0
        self.timing_first_time = None
        self.timing_last_time = None
        self.actual_interval_ms = None
        self.actual_rate = None

        self._emit("timing", "--", "--", 0)

        self.v_values.clear()
        self.i_values.clear()
        self.time_values.clear()
        self.set_values.clear()
        self.live_rows = []
        self.sweep_rows = []

        self._emit("reset")
        self._emit("points", "Points: 0" if not total else f"Points: 0 / {total}")
        self._emit("redraw")
        self._emit("run_state")
        self._emit("output", "CH1: STARTING")
        self._emit("status", "Configuring instrument…")

    def _finish_run(self, label, error_message): #To safely stop the SMU measurement, switch OFF Channel 1 (CH1), release the SMU so other pages can use it
        """Always switch CH1 OFF, then tell the UI how the run ended."""
        off_error = None

        try:
            self._wait_command("off", allow_when_stopped=True)
        except Exception as exc:
            off_error = str(exc)

        # The SMU is free again for the other pages
        release("SMU", SMU_OWNER)

        if error_message:
            message = error_message
            if off_error:
                message += f" | Could not confirm CH1 OFF: {off_error}"
        elif off_error:
            message = f"Could not confirm CH1 OFF: {off_error}"
        else:
            message = f"{label} — CH1 OFF"

        self.measurement_results.put(
            ("done", (message, bool(error_message) or bool(off_error)))
        )

    # ========================================================
    # CONSTANT VOLTAGE (LIVE)
    # ========================================================

    def start_live(self, voltage_text, limit_text):   #It takes the user's measurement settings, checks everything is ready, and starts live SMU measurement in the background.
        if self.mode_running:
            raise RuntimeError("Stop the current measurement first.")

        voltage = float(voltage_text)
        limit = float(limit_text)
        interval = LIVE_INTERVAL_MS / 1000.0

        if not math.isfinite(voltage):
            raise ValueError("Voltage must be a finite number")

        if not math.isfinite(limit) or limit <= 0:
            raise ValueError("Current limit must be greater than zero")

        # Only ONE page can use the SMU at a time
        ok, other = acquire("SMU", SMU_OWNER)

        if not ok:
            raise RuntimeError(
                f"The SMU is being used by the {other}.\n"
                "Stop it there first."
            )

        self._begin("live")

        self.run_thread = threading.Thread(
            target=self._live_loop,
            args=(voltage, limit, interval),
            daemon=True,
        )
        self.run_thread.start()

    def _live_loop(self, voltage, limit, interval):  #performs the actual live measurement by continuously collecting voltage and current readings from the SMU and updating the GUI until the measurement is stopped.
        error_message = None

        durations_ms = []
        first_start = None
        last_end = None

        try:
            self._wait_command("set_limit", limit)
            self._wait_command("set_voltage", voltage)
            self._wait_command("on")

            self.measurement_results.put(
                ("status", "Live reading running — CH1 ON")
            )

            while not self.stop_event.is_set():
                cycle_start = time.perf_counter()
                reading = self._wait_command("measure")
                cycle_end = time.perf_counter()

                if reading is None:
                    break

                if first_start is None:
                    first_start = cycle_start
                last_end = cycle_end
                durations_ms.append((cycle_end - cycle_start) * 1000.0)

                t = time.monotonic() - self.run_start_time

                self.measurement_results.put(
                    ("point", (reading[0], reading[1], t))
                )

                if interval and self.stop_event.wait(interval):
                    break

        except Exception as exc:
            error_message = f"Live reading error: {exc}"

        finally:
            print_timing_report("LIVE READING", durations_ms, first_start, last_end)
            self._finish_run("Live reading stopped", error_message)

    # ========================================================
    # VOLTAGE SWEEP
    # ========================================================

    def start_sweep(self, start_text, stop_text, limit_text, sweep_type):  #starts and prepares the sweep.
        """Raises RuntimeError if already running, ValueError for bad settings."""
        if self.mode_running:
            raise RuntimeError("Stop the current measurement first.")

        start = float(start_text)
        stop = float(stop_text)
        points = SWEEP_POINT_COUNT
        limit = float(limit_text)
        interval = SWEEP_INTERVAL_MS / 1000.0

        if not math.isfinite(start) or not math.isfinite(stop):
            raise ValueError("Start and stop voltages must be finite numbers")

        if points < 2 or points > 100000:
            raise ValueError("Number of points must be between 2 and 100000")

        if limit <= 0 or not math.isfinite(limit):
            raise ValueError("Current limit must be greater than zero")

        if interval < 0 or not math.isfinite(interval):
            raise ValueError("Interval cannot be negative")

        try:
            values = build_sweep_values(start, stop, points, sweep_type)
        except ZeroDivisionError as exc:
            raise ValueError(str(exc))

        # Only ONE page can use the SMU at a time
        ok, other = acquire("SMU", SMU_OWNER)

        if not ok:
            raise RuntimeError(
                f"The SMU is being used by the {other}.\n"
                "Stop it there first."
            )

        self._begin("sweep", total=len(values))

        self.run_thread = threading.Thread(
            target=self._sweep_loop,
            args=(values, limit, interval),
            daemon=True,
        )
        self.run_thread.start()

    def _sweep_loop(self, values, limit, interval): #actually performs the voltage sweep
        error_message = None

        durations_ms = []
        first_start = None
        last_end = None

        try:
            self._wait_command("set_limit", limit)
            self._wait_command("set_voltage", values[0])
            self._wait_command("on")

            # Let the output settle at the start voltage before the first reading.
            if not self.stop_event.wait(SETTLE_S):

                self.measurement_results.put(("status", "Sweep running — CH1 ON"))

                for voltage in values:
                    if self.stop_event.is_set():
                        break

                    cycle_start = time.perf_counter()

                    self._wait_command("set_voltage", voltage)
                    reading = self._wait_command("measure")

                    cycle_end = time.perf_counter()

                    if reading is None:
                        break

                    if first_start is None:
                        first_start = cycle_start
                    last_end = cycle_end
                    durations_ms.append((cycle_end - cycle_start) * 1000.0)

                    t = time.monotonic() - self.run_start_time

                    # 4th value = the voltage that was SET for this step
                    self.measurement_results.put(
                        ("point", (reading[0], reading[1], t, voltage))
                    )

                    if interval and self.stop_event.wait(interval):
                        break

        except Exception as exc:
            error_message = f"Sweep error: {exc}"

        finally:
            print_timing_report("SWEEP", durations_ms, first_start, last_end)
            label = "Sweep stopped" if self.stop_event.is_set() else "Sweep complete"
            self._finish_run(label, error_message)

    # ========================================================
    # STOP / CLEAR / SHUTDOWN
    # ========================================================

    def stop(self): #called when you click the Stop button.
        self.stop_event.set()

        self._emit("status", "Stopping — sending CH1 OFF…")
        self._emit("output", "CH1: STOPPING")

        self._command("off", callback=self._off_done)

    def _off_done(self, result): #function runs after the SMU OFF command is completed.
        self._emit("output", "CH1: OFF")
        self._emit("status", str(result))


        if not (self.run_thread and self.run_thread.is_alive()):
            self.mode_running = False
            self._emit("run_state")

    def clear_graph(self):
        self.trimmed += len(self.v_values)

        self.v_values.clear()
        self.i_values.clear()
        self.time_values.clear()
        self.set_values.clear()

        if self.mode_running and self.run_start_time is not None:
            self.graph_time_offset = time.monotonic() - self.run_start_time
        else:
            self.graph_time_offset = 0.0

        self._emit("reset")
        self._emit("points", "Points: 0")
        self._emit("redraw")
        self._emit("status", "Graph cleared")

    def shutdown(self): #called when you close the SMU application window by clicking the X (Close) button
        if self._closing:
            return

        self._closing = True
        self.stop_event.set()

        # Do not lose an unsaved run
        for base_name, headers, rows in (
            (LIVE_EXCEL_NAME, LIVE_EXCEL_HEADERS, self.live_rows),
            (SWEEP_EXCEL_NAME, SWEEP_EXCEL_HEADERS, self.sweep_rows),
        ):
            if rows:
                try:
                    save_excel(base_name, headers, rows)
                except Exception as exc:
                    print("Excel save warning:", exc)

        self.live_rows = []
        self.sweep_rows = []

        try:
            self.worker.stop()
        except Exception as exc:
            print("SMU shutdown warning:", exc)

        release("SMU", SMU_OWNER)
