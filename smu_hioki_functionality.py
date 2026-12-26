import socket
import threading
import queue
import time
import math
from decimal import Decimal
import re

from tkinter import messagebox
from auto_save import ReadingRecorder

from hioki_functionality import (
    get_socket, drop_socket, acquire, release, busy_other,
)


# ============================================================
# CONNECTION SETTINGS
# ============================================================

SMU_IP = ""
SMU_PORT = 5025

HIOKI_IP = ""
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
MIN_CONSTANT_INTERVAL_MS = 500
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
    ("#00843D", "#C74600"),
    ("#7B2CBF", "#8A3B12"),
    ("#007C91", "#B0005A"),
    ("#444444", "#8A6D00"),
    ("#1F3A93", "#B33C00"),
]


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

def format_decimal(value):
    """Display instrument values without scientific notation or fixed rounding."""
    text = format(Decimal(str(value)), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def format_compliance(amps):
    """Format an SMU readback in A using a readable current prefix."""
    value = Decimal(str(amps))
    magnitude = abs(value)
    if magnitude >= Decimal("1e-3"):
        factor, unit = Decimal("1e3"), "mA"
    elif magnitude >= Decimal("1e-7"):
        factor, unit = Decimal("1e6"), "µA"
    elif magnitude >= Decimal("1e-10"):
        factor, unit = Decimal("1e9"), "nA"
    else:
        factor, unit = Decimal("1e12"), "pA"
    number = format_decimal(value * factor)
    places = {"µA": 6, "nA": 4}.get(unit, 0)
    if places:
        whole, _, fraction = number.partition(".")
        number = whole + "." + fraction.ljust(places, "0")
    return f"{number} {unit}"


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
        self.lock = threading.Lock() #	Prevents simultaneous socket writes from different threads.

    # ---------------- socket ----------------

    def open_socket(self): #Establishes a TCP connection with the instrument.
        self.close_socket()
        print(f"Connecting to {self.label} ({self.ip}:{self.port})...")
        self.sock = get_socket(self.label, self.ip, self.port, self.timeout)
        self.connected = True
        print(f"{self.label} connected")

    def close_socket(self, broken=False): #: Clears the socket reference 
        if broken:
            drop_socket(self.label, f"{self.label} communication error")
        self.sock = None

    def write(self, command): #Sends a command to the instrument.
        if not self.sock:
            raise RuntimeError(f"{self.label} not connected")
        with self.lock:
            self.sock.sendall((command + "\n").encode("ascii"))

    def read_response(self, timeout=None):  #Reads the response sent back by the instrument.
        if not self.sock:
            raise RuntimeError(f"{self.label} not connected")

        if timeout is None:
            timeout = self.timeout

        buffer = b""
        start = time.perf_counter() #how long the function has been waiting.

        while time.perf_counter() - start < timeout:
            try:
                chunk = self.sock.recv(4096) #Receive data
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
    def reply(result_queue, func): #Executes a function and sends its result or error into another queue.
        try:
            result_queue.put(("OK", func()))
        except Exception as e:
            result_queue.put(("ERROR", str(e)))

    def connect(self):
        raise NotImplementedError

    def handle(self, command):
        raise NotImplementedError

    def run(self): #This is the main thread execution function.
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
        super().__init__() #connects the child class to the initialization logic of the parent class.
        self.ip = SMU_IP
        self.current_voltage = 0.0
        self.current_current = 0.0
        self.current_compliance_ua = DEFAULT_COMPLIANCE_UA

    def connect(self): #This function is responsible for connecting to the SMU
        try:
            acquired, other = acquire("SMU", PAGE_OWNER)
            if not acquired:
                raise RuntimeError(f"SMU is in use by {other}.")
            self.open_socket()

            other = busy_other("SMU", PAGE_OWNER)

            if other:
                print(f"SMU is in use by the {other}: attached only, not reset")
                return True

            return self.prepare()

        except Exception as e:
            print("SMU connection error:", e)
            self.connected = False
            self.last_connect_error = f"{self.ip}:{self.port} — {e}"
            if self.sock is not None:
                drop_socket("SMU", notify=False)
                self.sock = None
            release("SMU", PAGE_OWNER)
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
        if not self.connected:
            raise RuntimeError("SMU is disconnected. Connect both instruments first.")
        last_error = None

        for attempt in range(3):
            try:
                if not self.connected:
                    raise RuntimeError("SMU disconnected during the operation.")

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

        raise RuntimeError(f"SMU voltage failed after 3 attempts: {last_error}")

    def set_compliance(self, compliance_ua):
        compliance_ua = float(compliance_ua)
        if not self.connected:
            raise RuntimeError("SMU is disconnected. Connect both instruments first.")

        if compliance_ua <= 0:
            raise ValueError("Compliance must be greater than 0 uA")

        compliance_a = compliance_ua * 1.0e-6
        last_error = None

        for attempt in range(3):
            try:
                if not self.connected:
                    raise RuntimeError("SMU disconnected during the operation.")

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

                if not math.isfinite(actual_compliance_a) or actual_compliance_a <= 0:
                    raise RuntimeError(
                        "B2912B returned an invalid compliance value: "
                        f"{actual_compliance_a} A"
                    )

                self.current_compliance_ua = actual_compliance_ua
                self.last_compliance_readback_a = readback

                print(
                    f"SMU current compliance successfully set: "
                    f"{format_decimal(actual_compliance_ua / 1000)} mA"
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

        raise RuntimeError(
            f"Unable to set SMU current compliance after 3 attempts: {last_error}"
        )

    def output_on(self):
        if not self.connected:
            raise RuntimeError("SMU is disconnected. Connect both instruments first.")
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

        if name == "connect":
            _, result_queue = command
            if self.connect():
                result_queue.put(("OK", True))
            else:
                result_queue.put(("ERROR", getattr(self, "last_connect_error", "SMU connection failed")))

        elif name == "disconnect":
            _, result_queue = command
            other = busy_other("SMU", PAGE_OWNER)
            error = None
            if other is None:
                try:
                    self.output_off()
                except Exception as e:
                    error = str(e)
                # Clear the shared socket even if this worker's local
                # reference was lost during a communication error.
                drop_socket("SMU", notify=False)
            self.sock = None
            self.connected = False
            release("SMU", PAGE_OWNER)
            result_queue.put(("ERROR", error) if error else ("OK", None))

        elif name == "set_voltage":
            _, voltage, result_queue = command
            self.reply(result_queue, lambda: (self.set_voltage(voltage), voltage)[1])

        elif name == "read_compliance":
            _, result_queue = command

            def read_compliance():
                if not self.connected:
                    raise RuntimeError("SMU disconnected.")
                self.write(":SENS1:CURR:PROT?")
                return float(self.read_response().strip()) * 1.0e6

            self.reply(result_queue, read_compliance)

        elif name == "set_compliance_readback":
            _, compliance_ua, result_queue = command

            def set_and_read_compliance():
                actual_ua = self.set_compliance(compliance_ua)
                return actual_ua, self.last_compliance_readback_a

            self.reply(result_queue, set_and_read_compliance)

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
        if not busy_other("SMU", PAGE_OWNER):
            drop_socket("SMU", notify=False)
        self.sock = None
        self.connected = False
        release("SMU", PAGE_OWNER)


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
        self.ip = HIOKI_IP
        self.measurement_queue = measurement_queue
        self.frequency_khz = DEFAULT_FREQUENCY_KHZ

    def connect(self):
        try:
            acquired, other = acquire("Hioki", PAGE_OWNER)
            if not acquired:
                raise RuntimeError(f"Hioki is in use by {other}.")
            self.open_socket()

            other = busy_other("Hioki", PAGE_OWNER)

            if other:
                print(f"Hioki is in use by the {other}: attached only")
                return True

            self.write(":REM")
            self.configure()
            self.set_connection_settings()
            return True
        except Exception as e:
            print("Hioki connection error:", e)
            self.connected = False
            self.last_connect_error = f"{self.ip}:{self.port} — {e}"
            if self.sock is not None:
                drop_socket("Hioki", notify=False)
                self.sock = None
            release("Hioki", PAGE_OWNER)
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
            # Never use unsolicited result streaming. This combined page
            # requests each measurement explicitly with :MEASure? below.
            ":MEASure:OUTPut:AUTO OFF",
            ":BEEPer:KEY OFF",
            ":BEEPer:JUDGment OFF",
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
            f":AVERaging {HIOKI_AVERAGING}",  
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

    def set_connection_settings(self):
        # Settings shown on the Hioki BASIC and Rdc screens.
        commands = [
            ":FREQuency 1000",
            ":LEVel V",
            ":LEVel:VOLTage 1.000",
            ":LIMiter OFF",
            ":DCBias OFF",
            ":TRIGger INTernal",
            ":RANGe 9",
            ":RANGe:AUTO ON",
            ":SPEEd FAST",
            ":AVERaging OFF",
            ":TRIGger:DELay 0",
            ":SSOurce OFF",
            ":DCResistance:ADJust ON",
            ":DCResistance:DCDelay 0.0000",
            ":DCResistance:ADJDelay 0.0030",
            ":DCResistance:LFRequency 60",
            ":DCResistance:RANGe 4",
            ":DCResistance:RANGe:AUTO ON",
            ":DCResistance:SPEEd FAST",
            ":DCResistance:AVERaging OFF",
        ]
        for command in commands:
            self.write(command)
        self.write("*OPC?")
        self.read_response()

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

        if name == "connect":
            _, result_queue = command
            if self.connect():
                result_queue.put(("OK", True))
            else:
                result_queue.put(("ERROR", getattr(self, "last_connect_error", "Hioki connection failed")))

        elif name == "disconnect":
            _, result_queue = command
            other = busy_other("Hioki", PAGE_OWNER)
            try:
                if self.sock and other is None:
                    self.write(":ABORt")
                    self.write(":LOC")
            except Exception:
                pass
            self.connected = False
            if other is None:
                # Drop the registered socket even when this worker no
                # longer has a local reference to it.
                drop_socket("Hioki", notify=False)
            self.sock = None
            release("Hioki", PAGE_OWNER)
            result_queue.put(("OK", None))

        elif name == "set_frequency":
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
                self.write(":LOC")
        except Exception:
            pass
        if not busy_other("Hioki", PAGE_OWNER):
            drop_socket("Hioki", notify=False)
        self.sock = None
        self.connected = False
        release("Hioki", PAGE_OWNER)


# ============================================================
# SHEET 2 FUNCTIONALITY  (mixed into the UI class)
# ============================================================

class Sheet2Logic:

    def read_constant_value(self, field):
        fields = {
            "frequency": (self.const_frequency_var, 0.004, 8000.0,
                          "Frequency must be between 4 Hz and 8 MHz (0.004 to 8000 kHz)."),
            "voltage": (self.constant_voltage_var, 0.001, 40.0,
                        "Voltage must be between 1 mV and 40 V (0.001 to 40 V)."),
            "compliance": (self.compliance_var, 0.001, 100000.0,
                           "Limit compliance must be between 0.000001 mA (1 nA) and 100 mA."),
            "sweep_frequency": (self.frequency_var, 0.004, 8000.0,
                                "Frequency must be between 4 Hz and 8 MHz (0.004 to 8000 kHz)."),
            "start_voltage": (self.start_voltage_var, 0.001, 40.0,
                              "Start voltage must be between 1 mV and 40 V (0.001 to 40 V)."),
            "stop_voltage": (self.stop_voltage_var, 0.001, 40.0,
                             "Stop voltage must be between 1 mV and 40 V (0.001 to 40 V)."),
        }
        variable, minimum, maximum, message = fields[field]
        try:
            value = float(variable.get())
        except ValueError:
            raise ValueError(message) from None
        if not math.isfinite(value) or not minimum <= value <= maximum:
            raise ValueError(message)
        return value

    def validate_constant_field(self, field):
        try:
            return self.read_constant_value(field)
        except ValueError as error:
            messagebox.showerror("Invalid Measurement Setting", str(error),
                                 parent=self.winfo_toplevel())
            return None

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
        self.runs = []

        self.voltages = []
        self.cs_values = []
        self.cp_values = []

        self.results = []
        self.sweep_range = None

        self.graph_mode = None     
        self.const_lock = None     
        self.run_t0 = 0.0          
        self.restart_pending = False
        self.applied_compliance_ua = None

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
    # RUNS 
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
        frequency = self.validate_constant_field("sweep_frequency")
        if frequency is None:
            return
        if self.running_sweep:
            messagebox.showwarning(
                "Run in progress",
                "Stop the current run first, then set the new frequency.\n"
                "The old graph is cleared automatically when the frequency changes.",
                parent=self.winfo_toplevel())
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
        self.status_var.set(f"Setting Hioki frequency to {format_decimal(frequency)} kHz...")

        def done(result):
            if result[0] == "OK":
                self.frequency_khz = frequency
                self.status_var.set(f"Hioki frequency = {format_decimal(frequency)} kHz")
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
                f"Hioki frequency = {format_decimal(frequency)} kHz  -  old graph cleared")

    def change_voltage_live(self):
        if self.restart_pending:
            return

        voltage = self.validate_constant_field("voltage")
        if voltage is None:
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
        voltage = self.validate_constant_field("voltage")
        if voltage is None:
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
        compliance_ua = self.validate_constant_field("compliance")
        if compliance_ua is None:
            return

        if self.restart_pending:
            return
        if self.const_lock and math.isclose(self.const_lock[1], compliance_ua, rel_tol=1e-9):
            self.status_var.set(f"Limit is already {format_decimal(compliance_ua / 1000)} mA")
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

        compliance_ua = self.validate_constant_field("compliance")
        if compliance_ua is None:
            return

        other = busy_other("SMU", PAGE_OWNER)
        if other:
            messagebox.showwarning(
                "SMU in use",
                f"The SMU is being used by the {other}.\n"
                "Stop it there first.",
            )
            return

        self.applied_compliance_ua = None
        result_queue = queue.Queue()
        self.smu_worker.commands.put(
            ("set_compliance_readback", compliance_ua, result_queue)
        )
        self.status_var.set(
            f"Setting current compliance to {format_decimal(compliance_ua / 1000)} mA..."
        )

        def done(result):
            if result[0] == "OK":
                actual_compliance_ua, readback_a = result[1]
                self.applied_compliance_ua = float(actual_compliance_ua)
                self.requested_compliance_ua = compliance_ua
                self.status_var.set(
                    f"Current compliance = {format_compliance(readback_a)}")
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

        voltage = self.validate_constant_field("voltage")
        if voltage is None:
            return
        compliance_ua = self.validate_constant_field("compliance")
        if compliance_ua is None:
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
            f"Setting compliance {format_decimal(compliance_ua / 1000)} mA..."
        )

        def compliance_done(result):
            if result[0] != "OK":
                release("SMU", PAGE_OWNER)
                messagebox.showerror("SMU Compliance Error", result[1])
                return

            applied_limit_ua = float(result[1])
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
                            f"(compliance {format_compliance(Decimal(str(applied_limit_ua)) * Decimal('1e-6'))})"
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
            # One complete triangular sweep: start -> stop -> start.
            # Keep the requested total point count, counting the turn-around
            # voltage only once.
            if points < 3:
                return self.create_voltage_points(start, stop, points, "LINEAR")

            forward_count = (points + 1) // 2
            backward_count = points - forward_count
            forward = self.create_voltage_points(
                start, stop, forward_count, "LINEAR")
            backward = [
                stop + (start - stop) * i / backward_count
                for i in range(1, backward_count + 1)
            ]
            return forward + backward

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
        if not (self.smu_worker.connected and self.hioki_worker.connected):
            messagebox.showwarning("Instrument disconnected", "Connect both instruments before starting a measurement.", parent=self.winfo_toplevel())
            return

        if self.runs and self.graph_mode == "CONSTANT":
            messagebox.showwarning(
                "Graph holds constant runs",
                "Click 'Clear Graph' first, then start the sweep.",
                parent=self.winfo_toplevel())
            return

        try:
            start = self.read_constant_value("start_voltage")
            stop = self.read_constant_value("stop_voltage")
            points = int(self.points_var.get())
            interval_ms = DEFAULT_INTERVAL_MS
            compliance_ua = self.read_constant_value("compliance")
            frequency = self.read_constant_value("sweep_frequency")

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

        if (self.applied_compliance_ua is None or not math.isclose(
                compliance_ua, getattr(self, "requested_compliance_ua", None),
                rel_tol=1e-6, abs_tol=1e-12)):
            messagebox.showwarning(
                "Set Limit Compliance",
                "Enter a valid limit compliance and click Set Limit before starting.",
                parent=self.winfo_toplevel())
            return

        compliance_ua = self.applied_compliance_ua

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
                ["Point", "Voltage (V)", "Frequency (kHz)", "Cs (pF)", "Cp (pF)", "Limit Compliance (mA)"],
                excel_base="SMU_HIOKI readings"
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
            f"Starting sweep at {format_decimal(frequency)} kHz...  "
            f"Compliance = {format_decimal(compliance_ua / 1000)} mA"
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
    # RUN SWEEP  
    # ========================================================

    def run_sweep(self, voltage_points, interval_seconds, compliance_ua,
                  frequency_khz):

        total_points = len(voltage_points)
        completed = 0
        put = self.gui_results.put

        try:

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
            put(("status", f"Hioki frequency = {format_decimal(frequency_khz)} kHz"))

            # Verify the explicitly applied limit without changing it.
            compliance_queue = queue.Queue()
            self.smu_worker.commands.put(("read_compliance", compliance_queue))
            result = self.wait_queue(compliance_queue, SMU_TIMEOUT + 2.0)

            if self.stop_requested:
                return
            if result[0] != "OK":
                raise RuntimeError(f"SMU compliance readback error: {result[1]}")
            if not math.isclose(float(result[1]), compliance_ua,
                                rel_tol=1e-6, abs_tol=1e-12):
                self.applied_compliance_ua = None
                raise RuntimeError("Current limit changed on the SMU. Click Set Limit again.")

            compliance_ua = float(result[1])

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
                     f"{voltage:.9g} V  ({format_decimal(frequency_khz)} kHz)  "
                     f"Limit Compliance = {format_compliance(Decimal(str(compliance_ua)) * Decimal('1e-6'))}"))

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

               
                try:
                    self.recorder.add([
                        returned_point,
                        returned_voltage,
                        frequency,
                        cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
                        cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
                        compliance_ua / 1000,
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
            try:
                off_queue = queue.Queue()
                self.smu_worker.commands.put(("output_off", off_queue))
                off_queue.get(timeout=3.0)
            except Exception:
                pass

            try:
                saved_path = self.recorder.finish_excel("SMU_HIOKI readings")
                if saved_path:
                    put(("saved", saved_path))
            except Exception as e:
                put(("error", f"Excel save failed: {e}. Temporary CSV is retained in the readings folder."))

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
        if not (self.smu_worker.connected and self.hioki_worker.connected):
            messagebox.showwarning("Instrument disconnected", "Connect both instruments before starting a measurement.", parent=self.winfo_toplevel())
            return

        try:
            voltage = self.read_constant_value("voltage")
            frequency = self.read_constant_value("frequency")
            compliance_ua = self.read_constant_value("compliance")
            # Constant Control has its own interval field; the shared interval
            # belongs to the voltage sweep controls.
            interval_ms = float(self.const_interval_var.get())
            if compliance_ua <= 0:
                raise ValueError("Compliance must be greater than 0 uA.")
            if frequency <= 0:
                raise ValueError("Frequency must be greater than 0 kHz.")
            if not math.isfinite(interval_ms) or interval_ms < MIN_CONSTANT_INTERVAL_MS:
                raise ValueError("Minimum constant interval is 500 ms.")
        except ValueError as e:
            messagebox.showerror("Invalid Constant Settings",
                                 str(e) or "Enter valid numbers.")
            return

        lock = (frequency, compliance_ua)
        if self.runs and self.graph_mode != "CONSTANT":
            messagebox.showwarning(
                "Graph holds a sweep",
                "The graph holds a sweep.\n"
                "Click 'Clear Graph' first, then start the constant run.",
                parent=self.winfo_toplevel())
            return

        # Constant Control overlays only when frequency is the sole setting
        # changed. Voltage, compliance, or sampling interval changes start a
        # fresh graph so lines with different conditions are not mixed.
        if self.runs and self.graph_mode == "CONSTANT":
            previous = self.runs[-1]
            previous_settings = previous.get("settings", {})
            previous_frequency = float(previous.get("freq", frequency))
            previous_voltage = previous_settings.get("voltage")
            previous_compliance = previous_settings.get("compliance_ua")
            previous_interval = previous_settings.get("interval_ms")
            frequency_changed = not math.isclose(
                previous_frequency, frequency, rel_tol=1e-9, abs_tol=1e-9)
            same_other_settings = (
                previous_voltage is not None
                and math.isclose(float(previous_voltage), voltage, rel_tol=1e-9, abs_tol=1e-9)
                and previous_compliance is not None
                and math.isclose(float(previous_compliance), compliance_ua, rel_tol=1e-9, abs_tol=1e-9)
                and previous_interval is not None
                and math.isclose(float(previous_interval), interval_ms, rel_tol=1e-9, abs_tol=1e-9)
            )
            should_overlay = (
                self.const_overlay_var.get()
                and frequency_changed
                and same_other_settings
            )
            if not should_overlay:
                self.remove_all_runs()
                self.live_var.set("V = ---     Cs = ---     Cp = ---")

        ok, other = acquire(["SMU", "Hioki"], PAGE_OWNER)
        if not ok:
            messagebox.showwarning(
                "Instrument in use",
                f"An instrument is being used by the {other}.\n"
                "Stop it there first.")
            return

        try:
            self.recorder.start(["Point", "Time (s)", "Voltage (V)",
                                 "Frequency (kHz)", "Cs (pF)", "Cp (pF)", "Limit Compliance (mA)"],
                                excel_base="SMU_HIOKI readings")
        except Exception as e:
            release(["SMU", "Hioki"], PAGE_OWNER)
            messagebox.showerror("Recorder Error", str(e))
            return
 
        self.graph_mode = "CONSTANT"
        self.const_lock = lock
        self.sweep_range = None
        self.set_axes_mode("CONSTANT")
        self.selected_parameter = self.parameter_var.get()

        run_settings = {
            "voltage": voltage,
            "compliance_ua": compliance_ua,
            "interval_ms": interval_ms,
        }
        self.new_run(frequency, run_settings, tag=f"{format_decimal(frequency)} kHz")

        for q in (self.hioki_measurements, self.gui_results):
            while True:
                try:
                    q.get_nowait()
                except queue.Empty:
                    break

        self.running_sweep = True          
        self.stop_requested = False
        self.start_button.config(state="disabled")
        self.const_start_button.config(state="disabled")
        self.lock_for("CONSTANT")        
        self.point_status_var.set("Readings: 0")
        self.status_var.set(f"Starting constant {voltage:g} V at {format_decimal(frequency)} kHz...")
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
                result = self._send(worker, command, timeout, what)
                if result is None:
                    return
                if command[0] == "set_compliance":
                    compliance_ua = float(result[1])

            self.frequency_khz = frequency_khz
            put(("status", f"Constant {voltage:g} V at {format_decimal(frequency_khz)} kHz  "
                        f"Limit Compliance = {format_compliance(Decimal(str(compliance_ua)) * Decimal('1e-6'))}"))

            self.sleep_interruptible(FIRST_POINT_SETTLE_S)
            self.run_t0 = time.perf_counter()      # time zero of this line

            point = 0
            slot = 1
            while not self.stop_requested:
                # Schedule against the run start so measurement time does not
                # accumulate as an extra delay after every reading.
                deadline = self.run_t0 + slot * interval_s
                self.sleep_interruptible(max(0.0, deadline - time.perf_counter()))
                if self.stop_requested:
                    break
                point += 1
                # Record the actual request time for both CSV and graph.
                t = time.perf_counter() - self.run_t0
                self.hioki_worker.commands.put(("measure_once", voltage, point))
                m = self.wait_queue(
                    self.hioki_measurements,
                    HIOKI_TIMEOUT * (INVALID_RETRIES + 2) + 3.0)

                if m is None:                       # Stop pressed
                    break
                if m[0] == "ERROR":
                    raise RuntimeError(f"Hioki point {m[2]} error: {m[1]}")

                _, v, cs_pf, cp_pf, freq = m
                completed += 1

                try:
                    self.recorder.add([
                        point, f"{t:.9f}", v, freq,
                        cs_pf if is_valid_pf(cs_pf) else INVALID_TEXT,
                        cp_pf if is_valid_pf(cp_pf) else INVALID_TEXT,
                        compliance_ua / 1000,
                    ])
                except Exception as e:
                    print("CSV add error:", e)

                put(("measurement", point, v, freq, cs_pf, cp_pf, t))
                put(("points", f"Readings: {completed}   t = {t:.1f} s"))

                # Skip elapsed slots if the instrument could not keep up.
                # Never invent readings or issue catch-up measurements.
                elapsed = time.perf_counter() - self.run_t0
                slot = max(slot + 1, math.floor(elapsed / interval_s) + 1)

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
                saved_path = self.recorder.finish_excel("SMU_HIOKI readings")
                if saved_path:
                    put(("saved", saved_path))
            except Exception as e:
                put(("error", f"Excel save failed: {e}. Temporary CSV is retained in the readings folder."))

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
