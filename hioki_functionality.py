# ============================================================
# hioki_functionality.py
# ============================================================

import socket
import threading
import queue
import time
import re
import select
import tkinter as tk

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment


_sock_lock = threading.Lock()     #Multiple threads may interfere with shared socket or connection management
_shared_sockets = {}

_event_lock = threading.Lock()      #Concurrent event operations may interfere
_events = []                      

_owner_lock = threading.RLock()      #Multiple threads may incorrectly update or read ownership information
_owners = {}                     


INSTRUMENTS = ("SMU", "Hioki")

MONITOR_INTERVAL_S = 2.0

_monitor_running = False
_monitor_thread = None


# ---------------- events (popup messages) ----------------

def _add_event(name, reason):    #Background threads have no common function to add popup messages
    with _event_lock:
        _events.append((name, reason))


def pop_events():                #GUI has no function to collect and clear pending messages
    with _event_lock:
        events = _events[:]
        _events.clear()
    return events


# ---------------- ownership ---------------- #Avoid two pages controlling the same instrument at the same time, which could cause communication conflicts and incorrect readings.

def acquire(names, owner):
    if isinstance(names, str):
        names = [names]

    with _owner_lock:
        for name in names:
            current = _owners.get(name)
            if current not in (None, owner):
                return False, current

        for name in names:
            _owners[name] = owner

        return True, None


def release(names, owner):    #free an instrument when a Tkinter page finishes using it, so another page can use that instrument

    if isinstance(names, str):
        names = [names]

    with _owner_lock:
        for name in names:
            if _owners.get(name) == owner:
                del _owners[name]


def busy_other(name, owner):      # Check whether another page is using an instrument
    current = _owners.get(name)
    return current if current not in (None, owner) else None


def get_users():                                                      #Get the ownership status of all instruments
    return {name: _owners.get(name) for name in INSTRUMENTS}


def is_link_error(e):
    return isinstance(e, OSError) and not isinstance(e, socket.timeout)

# ---------------- sockets ----------------

def _enable_keepalive(sock):    #To detect disconnected instruments faster and avoid keeping a dead network connection for too long.
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

        if hasattr(socket, "SIO_KEEPALIVE_VALS"):        # Windows
           sock.ioctl(socket.SIO_KEEPALIVE_VALS, (1, 10000, 5000))
        else:                                            # Linux / Mac
            for option, value in (
                ("TCP_KEEPIDLE", 10),
                ("TCP_KEEPINTVL", 5),
                ("TCP_KEEPCNT", 6),
            ):
                if hasattr(socket, option):
                    sock.setsockopt(
                        socket.IPPROTO_TCP, getattr(socket, option), value
                    )
    except Exception:
        pass


def _drain(sock):                   #clears unread old data from the socket buffer and checks whether the connection between Python and the Hioki instrument is still alive.
    old_timeout = sock.gettimeout()
    alive = True
    try:
        sock.setblocking(False)
        while True:
            try:
                data = sock.recv(8192)
                if not data:
                    alive = False
                    break
            except BlockingIOError:
                break
            except OSError:
                alive = False
                break
    finally:
        try:
            sock.settimeout(old_timeout)
        except Exception:
            pass
    return alive


def get_socket(name, ip, port, timeout, connect_timeout=None, drain=True):  #reuses or creates a TCP connection to the Hioki instrument and returns it for communication.
    with _sock_lock:
        sock = _shared_sockets.get(name)

        if sock is not None and drain and name not in _owners:
            try:
                if not _drain(sock):
                    raise ConnectionError("closed by instrument")
            except Exception:
                try:
                    sock.close()
                except Exception:
                    pass
                _shared_sockets.pop(name, None)
                _add_event(name, "The instrument closed the connection.")
                sock = None

        if sock is None:
            sock = socket.create_connection(
                (ip, port), timeout=connect_timeout or timeout
            )
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            _enable_keepalive(sock)
            _shared_sockets[name] = sock

        sock.settimeout(timeout)
        return sock


def drop_socket(name, reason="Connection lost", notify=True):   #closes and removes the existing instrument connection when it is disconnected, encounters a communication error, or is no longer needed.
    with _sock_lock:
        sock = _shared_sockets.pop(name, None)

    if sock:
        try:
            # Force a clean TCP close so the instrument can release its
            # single-client LAN session before the next manual reconnect.
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            sock.close()
        except Exception:
            pass

        if notify:
            _add_event(name, reason)


def is_connected(name):             #checks whether a particular instrument's socket connection exists in
    return name in _shared_sockets


def get_status():                                #checks the connection status of all instruments.
    return {name: (name in _shared_sockets) for name in INSTRUMENTS}


class StatusBadge(tk.Frame):                        #creates a small connection-status display in your application showing whether the Hioki and SMU instruments are connected or disconnected, using coloured dots (green/red).

    def __init__(self, parent, names=("Hioki", "SMU"), interval_ms=500):
        super().__init__(parent)
        self.interval_ms = interval_ms
        self.dots = {}

        for n in names:
            tk.Label(self, text=n, font=("Arial", 10, "bold")).pack(
                side="left", padx=(8, 2)
            )
            dot = tk.Label(self, text="●", font=("Arial", 12))
            dot.pack(side="left", padx=(0, 6))
            self.dots[n] = dot

        self._refresh()

    def _refresh(self): #updates their status dots (green for connected, red for disconnected), and repeats every 500 milliseconds until the window is closed
        try:
            status = get_status()
            for n, dot in self.dots.items():
                dot.config(fg="#1a9a3a" if status.get(n) else "#d62828")
            self.after(self.interval_ms, self._refresh)
        except tk.TclError:
            pass   # window was closed

def _is_alive(sock):             #checks whether the socket connection is still alive without removing or consuming any incoming data from the socket buffer.
    try:
        readable, _, _ = select.select([sock], [], [], 0)
        if not readable:
            return True
        return sock.recv(1, socket.MSG_PEEK) != b""
    except socket.timeout:
        return True
    except Exception:
        return False


def _monitor_loop():
    """Check existing sockets only; user Connect buttons create sockets."""
    while _monitor_running:
        for name in INSTRUMENTS:

            with _sock_lock:
                sock = _shared_sockets.get(name)

            if sock is not None:
                if _is_alive(sock):
                    continue

                # connection is dead -> drop it (only if nobody replaced it)
                dropped = False

                with _sock_lock:
                    if _shared_sockets.get(name) is sock:
                        _shared_sockets.pop(name, None)
                        dropped = True

                try:
                    sock.close()
                except Exception:
                    pass

                if dropped:
                    _add_event(
                        name,
                        "The instrument stopped responding "
                        "(switched off, cable unplugged or network lost).",
                    )

        time.sleep(MONITOR_INTERVAL_S)


def start_monitor():
    """Start health checks for sockets that were opened by an explicit Connect."""
    global _monitor_running, _monitor_thread

    if _monitor_running:
        return

    _monitor_running = True
    _monitor_thread = threading.Thread(target=_monitor_loop, daemon=True)
    _monitor_thread.start()


def close_all():            #stops the background monitoring loop and closes all existing instrument socket connections when the application is shutting down.
    global _monitor_running
    _monitor_running = False

    for name in list(_shared_sockets):
        drop_socket(name, notify=False)


# ============================================================
# HIOKI SETTINGS
# ============================================================

IP_ADDRESS = ""
PORT = 3500

# name used for the "who is using the instrument" rule
OWNER = "Hioki page"

DEFAULT_FREQUENCY_KHZ = 100.00
DEFAULT_INTERVAL_MS = 1

GRAPH_UPDATE_MS = 50
MAX_POINTS = 10000
HOVER_PIXELS = 18

HIOKI_SPEED = "FAST"
READ_MODE = "AUTO_OUTPUT"

PARAMETERS = [
    "Z", "Y", "θ", "Cs", "Cp", "D", "Ls", "Lp", "Q",
    "Rs", "Rp", "G", "X", "B", "Rdc", "σ", "ε", "OFF"
]

DEFAULT_PARAMETERS = ["Cs", "Cp", "OFF", "OFF"]

START_TEXT = "▶ Start Live"
STOP_TEXT = "■ Stop"

EXCEL_FOLDER = "readings"
EXCEL_BASE_NAME = "Hioki readings"


# ============================================================
# EXCEL SAVE FUNCTION
# ============================================================

def save_excel(headers, rows, csv_path=None):
    """
    Save one live run as Hioki readings N.xlsx.
    """

    number = None

    if csv_path:
        folder = Path(csv_path).parent
        match = re.search(r"(\d+)\s*$", Path(csv_path).stem)

        if match:
            number = int(match.group(1))

    else:
        folder = Path(EXCEL_FOLDER)

    folder.mkdir(parents=True, exist_ok=True)

    if number is None:
        number = 1

        while (folder / f"{EXCEL_BASE_NAME} {number}.xlsx").exists():
            number += 1

    path = folder / f"{EXCEL_BASE_NAME} {number}.xlsx"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Hioki readings"

    sheet.append(headers)

    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for row in rows:
        sheet.append(row)

    for index, header in enumerate(headers, start=1):
        letter = sheet.cell(row=1, column=index).column_letter
        sheet.column_dimensions[letter].width = max(
            14, len(str(header)) + 4
        )

    sheet.freeze_panes = "A2"

    workbook.save(path)

    return path


# ============================================================
# HIOKI WORKER
# ============================================================

class HiokiWorker(threading.Thread):

    def __init__(self, result_queue):       #initialize and store all the required settings and states for the HiokiWorker,

        super().__init__(daemon=True)

        self.result_queue = result_queue
        self.command_queue = queue.Queue()

        self.sock = None
        self.connected = False

        self.running = True
        self.live_measurement = False
        self.live_read_retrying = False
        self.manual_connect_pending = False
        self.manual_connect_attempt = 0
        self.manual_connect_at = 0.0
        self.last_idn_response = ""
        self.last_connection_error = ""

        self.measurement_interval = DEFAULT_INTERVAL_MS / 1000.0

        self.last_emit_time = None
        self.next_emit_time = None

        self.read_buffer = b""

        self.frequency_khz = DEFAULT_FREQUENCY_KHZ
        self.ip_address = IP_ADDRESS
        self.parameters = DEFAULT_PARAMETERS.copy()

    # --------------------------------------------------------
    # SEND COMMAND
    # --------------------------------------------------------

    def send_command(self, command):   #send SCPI commands from your Python application to the Hioki IM3536 through the socket connection.

        if not self.sock:
            raise ConnectionError("Hioki is not connected.")

        data = (command + "\r\n").encode("ascii")

        self.sock.sendall(data)

    # --------------------------------------------------------
    # QUERY COMMAND
    # --------------------------------------------------------

    def query(self, command, timeout=5):  #sends a SCPI command to the Hioki instrument, waits for its response, receives the data, converts it into readable text, and returns the response.

        if not self.sock:
            raise ConnectionError("Hioki is not connected.")

        old_timeout = self.sock.gettimeout()

        try:
            self.flush_input()   

            self.sock.settimeout(timeout)

            self.send_command(command)

            response = b""

            while True:

                chunk = self.sock.recv(4096)

                if not chunk:
                    raise ConnectionError(
                        "Hioki closed the connection."
                    )

                response += chunk

                if b"\r" in response or b"\n" in response:
                    break

            return response.decode(
                "ascii", errors="ignore"
            ).strip()

        finally:

            self.sock.settimeout(old_timeout)

    # --------------------------------------------------------
    # FLUSH OLD DATA
    # --------------------------------------------------------

    def flush_input(self):   #clears any old unread data from the Hioki socket buffer and the worker's read buffer so that previous readings don't interfere with new measurements.

        if not self.sock:
            return

        try:

            old_timeout = self.sock.gettimeout()

            self.sock.setblocking(False)

            while True:

                try:

                    data = self.sock.recv(4096)

                    if not data:
                        break

                except BlockingIOError:
                    break

                except OSError:
                    break

            self.sock.settimeout(old_timeout)

        except Exception:
            pass

        self.read_buffer = b""

    def run_with_retry(self, action):
        if not self.connected or not self.sock:
            raise ConnectionError("Click Connect before controlling the Hioki.")
        return action()
    # --------------------------------------------------------
    # CHECK CONNECTION
    # --------------------------------------------------------

    def check_connection(self):               #verifies whether the Hioki instrument is communicating properly and updates its connection status in the GUI.

        try:

            response = self.query("*IDN?")

            if "HIOKI" in response.upper():

                self.connected = True

                self.result_queue.put(
                    ("connection", True, response)
                )

                return True

            self.connected = False

            self.result_queue.put(
                ("connection", False, response)
            )

            return False

        except Exception as e:

            self.connected = False

            self.result_queue.put(
                ("connection", False, str(e))
            )

            return False

    # --------------------------------------------------------
    # CONNECT
    # --------------------------------------------------------

    def connect(self, notify=True, retain_owner_on_failure=False,
                attempts=2, timeout=5.0):  #connects and verifies the Hioki LAN session.

        acquired = False
        stage = f"Opening TCP connection to {self.ip_address}:{PORT}"
        try:
            acquired, other_owner = acquire("Hioki", OWNER)
            if not acquired:
                raise RuntimeError(f"Hioki is in use by {other_owner}.")
            last_error = None
            for attempt in range(attempts):
                try:
                    # Never reuse an earlier page/session socket. A short
                    # pause lets the IM3536 release its previous LAN client.
                    drop_socket("Hioki", notify=False)
                    self.sock = None
                    self.read_buffer = b""
                    time.sleep(0.25 if attempt == 0 else 0.75)
                    self.sock = get_socket(
                        "Hioki", self.ip_address, PORT, timeout)

                    # A previous run may have left AUTO output active after
                    # its TCP reader was lost. Stop that stream before asking
                    # for *IDN?*, otherwise measurement records can be mixed
                    # ahead of the identification response and keep the
                    # instrument's transmission-error beeper sounding.
                    self.send_command(":MEASure:OUTPut:AUTO OFF")
                    self.send_command(":TRIGger EXTernal")
                    time.sleep(0.1)
                    self.flush_input()

                    stage = f"Waiting for the Hioki reply to *IDN? at {self.ip_address}:{PORT}"
                    response = self.query("*IDN?", timeout=timeout)

                    if "HIOKI" not in response.upper():
                        raise ConnectionError(
                            "Connected, but device is not HIOKI."
                        )

                    # Keep instrument sounds disabled for this app session.
                    self.send_command(":BEEPer:KEY OFF")
                    self.send_command(":BEEPer:JUDGment OFF")
                    self.send_command(":REM")
                    self.connected = True
                    self.last_idn_response = response
                    self.last_connection_error = ""
                    if notify:
                        self.result_queue.put(("connection", True, response))
                    return True
                except (OSError, ConnectionError) as e:
                    last_error = e
                    if self.sock is not None and _shared_sockets.get("Hioki") is self.sock:
                        drop_socket("Hioki", notify=False)
                    self.sock = None
                    self.read_buffer = b""
                    if attempt == attempts - 1:
                        raise
            if last_error:
                raise last_error

        except Exception as e:

            self.connected = False
            self.last_connection_error = str(e)

            if self.sock is not None and _shared_sockets.get("Hioki") is self.sock:
                drop_socket("Hioki", f"Hioki communication error: {e}")

            self.sock = None
            if acquired and not retain_owner_on_failure:
                release("Hioki", OWNER)

            detail = f"{stage} timed out after {timeout:g} seconds." if isinstance(e, socket.timeout) else str(e)
            self.last_connection_error = detail
            if notify:
                self.result_queue.put(("connection", False, detail))

            return False

    # --------------------------------------------------------
    # RESET AND CONFIGURE
    # --------------------------------------------------------

    def reset_and_configure(self):    #sends instructions; the Hioki instrument executes those instructions and changes its own settings.

       
        if busy_other("Hioki", OWNER):

            self.result_queue.put(("reset_done",))

            return

        try:

            if not self.connected:
                self.result_queue.put(("error", "Click Connect before resetting the Hioki."))
                return

            try:
                self.send_command(
                    ":MEASure:OUTPut:AUTO OFF"
                )
            except Exception:
                pass

            try:
                self.send_command(":TRIGger EXTernal")
            except Exception:
                pass

            time.sleep(0.05)

            self.flush_input()

            self.send_command("*RST")

            time.sleep(2.0)

            self.query("*OPC?")

            self.send_command(":FORMat:DATA ASCii")
            self.send_command(":HEADer OFF")
            self.send_command(":MODE LCR")

            self.send_command(":PARameter1 CS")
            self.send_command(":PARameter2 CP")
            self.send_command(":PARameter3 OFF")
            self.send_command(":PARameter4 OFF")

            self.send_command(":MEASure:ITEM 0,0,0")

            self.send_command(":SPEEd FAST")

            self.set_frequency(DEFAULT_FREQUENCY_KHZ)

            self.send_command(":TRIGger:DELay 0")
            self.send_command(":SSOurce OFF")
            self.send_command(":CCHeck:VERify OFF")
            self.send_command(":WAVE OFF")

            try:
                self.send_command(":BEEPer:KEY OFF")
            except Exception:
                pass

            try:
                self.send_command(":BEEPer:JUDGment OFF")
            except Exception:
                pass

            self.query("*OPC?")

            self.flush_input()

            self.result_queue.put(("reset_done",))

        except Exception as e:

            self.result_queue.put(
                ("error", f"Reset/configuration failed:\n{e}")
            )

    # --------------------------------------------------------
    # SET FREQUENCY
    # --------------------------------------------------------

    def set_frequency(self, frequency_khz): #converts the frequency from kHz to Hz, sends that frequency setting to the Hioki IM3536, and stores the selected frequency in Python.

        frequency_hz = frequency_khz * 1000.0

        self.send_command(
            f":FREQuency {frequency_hz:.10g}"
        )

        self.frequency_khz = frequency_khz

    # --------------------------------------------------------
    # SET PARAMETER
    # --------------------------------------------------------

    def set_parameter(self, parameter_no, parameter):   #to measure and store that selected parameter in the Python application.

        parameter_map = {
            "Z": "Z",
            "Y": "Y",
            "θ": "PHASE",
            "Cs": "CS",
            "Cp": "CP",
            "D": "D",
            "Ls": "LS",
            "Lp": "LP",
            "Q": "Q",
            "Rs": "RS",
            "Rp": "RP",
            "G": "G",
            "X": "X",
            "B": "B",
            "Rdc": "RDC",
            "σ": "S",
            "ε": "E",
            "OFF": "OFF"
        }

        value = parameter_map.get(parameter, "OFF")

        self.send_command(
            f":PARameter{parameter_no} {value}"
        )

        self.parameters[parameter_no - 1] = parameter

    # --------------------------------------------------------
    # APPLY THIS PAGE'S SETTINGS (another page may have changed them)
    # --------------------------------------------------------

    def apply_settings(self):    #wait until the instrument finishes applying them, and clear any old response data.

        self.send_command(":FORMat:DATA ASCii")
        self.send_command(":HEADer OFF")
        self.send_command(":MODE LCR")

        for number, parameter in enumerate(
            list(self.parameters), start=1
        ):
            self.set_parameter(number, parameter)

        # Make automatic output follow the parameters shown on the meter.
        # With ITEM=0,0,0 the IM3536 returns the displayed parameter slots.
        # VALID=2 returns measurement values only, so status/panel numbers
        # cannot be mistaken for Cs/Cp by parse_measurement().
        self.send_command(":MEASure:ITEM 0,0,0")
        self.send_command(":MEASure:VALid 2")

        self.set_frequency(self.frequency_khz)

        self.query("*OPC?")

        self.flush_input()

    # --------------------------------------------------------
    # START REAL LIVE ACQUISITION
    # --------------------------------------------------------

    def start_live(self, notify=True, retain_owner_on_failure=False):      #configure request/response live measurement

        if not self.connected:
            raise ConnectionError("Hioki is not connected.")

        # Only ONE page can use the Hioki at a time
        ok, other = acquire("Hioki", OWNER)

        if not ok:
            raise RuntimeError(
                f"The Hioki is being used by the {other}.\n"
                "Stop it there first."
            )

        try:

            try:
                self.send_command(":MEASure:OUTPut:AUTO OFF")
            except Exception:
                pass

            self.flush_input()

            self.apply_settings()

            # Keep instrument sounds off while repeated measurements run.
            self.send_command(":BEEPer:KEY OFF")
            self.send_command(":BEEPer:JUDGment OFF")

            # Keep automatic output OFF so the meter never sends unsolicited
            # data. Each PC request triggers one sample and reads it back.
            self.send_command(":MEASure:OUTPut:AUTO OFF")
            self.send_command(":TRIGger EXTernal")

        except Exception:
            if not retain_owner_on_failure:
                release("Hioki", OWNER)

            raise

        self.live_measurement = True
        self.live_read_retrying = False

        self.last_emit_time = None
        self.next_emit_time = None

        self.read_buffer = b""

        if notify:
            self.result_queue.put(("live_started",))

    # --------------------------------------------------------
    # STOP LIVE
    # --------------------------------------------------------

    def stop_live(self):    #Tells the Hioki to stop sending live readings, stops the Python live-measurement state

        self.live_measurement = False

        try:

            # never send anything while ANOTHER page is measuring
            if self.sock and not busy_other("Hioki", OWNER):

                self.send_command(
                    ":MEASure:OUTPut:AUTO OFF"
                )

                self.send_command(":TRIGger EXTernal")

                time.sleep(0.3)
                self.flush_input()
                time.sleep(0.1)
                self.flush_input()

        except Exception:
            pass

        release("Hioki", OWNER)

        self.result_queue.put(("live_stopped",))

    # --------------------------------------------------------
    # EXTRACT TWO MEASUREMENT VALUES
    # --------------------------------------------------------

    def parse_measurement(self, text):  #This function converts the raw text received from the Hioki into two usable numerical measurement values

        text = text.strip()

        if not text:
            return None

        upper_text = text.upper()

        if (
            upper_text.startswith("ERROR")
            or upper_text.startswith("EXECUTION")
            or upper_text.startswith("COMMAND")
            or upper_text.startswith("QUERY")
        ):
            return None

        number_pattern = (
            r"[-+]?"
            r"(?:"
            r"(?:\d+(?:\.\d*)?)"
            r"|"
            r"(?:\.\d+)"
            r")"
            r"(?:[Ee][-+]?\d+)?"
        )

        matches = re.findall(number_pattern, text)

        if len(matches) < 1:
            return None

        try:

            # up to 4 values: Parameter 1, 2, 3, 4
            return [float(m) for m in matches[:4]]

        except ValueError:

            return None

    # --------------------------------------------------------
    # PROCESS MEASUREMENT RESPONSE DATA
    # --------------------------------------------------------

    def process_received_data(self, data):

        if not data:
            return

        self.read_buffer += data

        while True:

            positions = []

            for separator in (b"\r\n", b"\n", b"\r"):

                pos = self.read_buffer.find(separator)

                if pos >= 0:
                    positions.append((pos, len(separator)))

            if not positions:
                break

            pos, sep_len = min(
                positions,
                key=lambda x: x[0]
            )

            message = self.read_buffer[:pos]

            self.read_buffer = self.read_buffer[pos + sep_len:]

            if not message:
                continue

            try:
                text = message.decode(
                    "ascii", errors="ignore"
                ).strip()
            except Exception:
                continue

            parsed = self.parse_measurement(text)

            if parsed is None:
                continue

            values = parsed

            timestamp = time.perf_counter()

            if (
                self.next_emit_time is not None
                and timestamp < self.next_emit_time
            ):
                continue

            if self.next_emit_time is None:

                self.next_emit_time = (
                    timestamp + self.measurement_interval
                )

            else:

                self.next_emit_time += self.measurement_interval

                if self.next_emit_time <= timestamp:

                    self.next_emit_time = (
                        timestamp + self.measurement_interval
                    )

            self.last_emit_time = timestamp

            self.result_queue.put(
                ("measurement", timestamp, values)
            )

    # --------------------------------------------------------
    # REQUEST ONE MEASUREMENT WITHOUT AUTOMATIC OUTPUT
    # --------------------------------------------------------

    def try_manual_connect(self):
        """Keep trying a user-requested connection until it succeeds/cancels."""
        if not self.manual_connect_pending or not self.running:
            return

        self.manual_connect_attempt += 1
        if self.connect(
                notify=False,
                retain_owner_on_failure=True,
                attempts=1,
                timeout=3.0):
            self.manual_connect_pending = False
            self.manual_connect_attempt = 0
            self.manual_connect_at = 0.0
            self.result_queue.put((
                "connection", True,
                self.last_idn_response or "Hioki connected."
            ))
            return

        delay = 1.0
        self.manual_connect_at = time.monotonic() + delay
        self.result_queue.put((
            "connection_retrying",
            self.manual_connect_attempt,
            self.last_connection_error or "No response from the Hioki yet.",
            delay,
        ))

    def read_live_data(self):   #extracts Cs and Cp values from the live data received from Hioki and sends them to the GUI at the specified measurement interval.

        if not self.sock:
            return

        try:
            # Hioki's documented EXT trigger sequence performs one sample
            # and returns it in the :MEASure? response. No background output
            # remains pending if the PC pauses reading.
            request_started = time.monotonic()
            response = self.query(
                ":TRIGger EXTernal;*TRG;:MEASure?", timeout=5.0
            )
            self.process_received_data((response + "\r\n").encode("ascii"))
            if self.live_read_retrying:
                self.live_read_retrying = False
                self.result_queue.put(("live_read_resumed",))
            remaining_interval = self.measurement_interval - (
                time.monotonic() - request_started
            )
            if remaining_interval > 0:
                time.sleep(remaining_interval)
        except (socket.timeout, TimeoutError) as e:
            # A single delayed response must not end a long live run. Keep
            # the existing socket and retry the next request after draining
            # any late response at query() startup.
            if not self.live_read_retrying:
                self.live_read_retrying = True
                self.result_queue.put(("live_read_retrying", str(e)))
            time.sleep(0.25)
        except Exception as e:
            # Keep the TCP socket open. The user decides when to close it with
            # Disconnect or by closing this page.
            self.live_measurement = False
            self.connected = False
            self.result_queue.put(("live_communication_error", str(e)))

    # --------------------------------------------------------
    # WORKER MAIN LOOP
    # --------------------------------------------------------

    def run(self):

        while self.running:

            if (
                self.connected
                and self.sock is not None
                and self.sock is not _shared_sockets.get("Hioki")
            ):
                self.live_measurement = False
                self.connected = False
                self.sock = None
                self.read_buffer = b""
                release("Hioki", OWNER)
                self.result_queue.put(
                    ("connection", False, "Connection reset. Click Connect to reconnect.")
                )
            # PROCESS COMMANDS

            try:

                while True:

                    command = self.command_queue.get_nowait()

                    command_type = command[0]

                    if command_type == "connect":
                        self.manual_connect_pending = True
                        self.manual_connect_attempt = 0
                        self.manual_connect_at = time.monotonic()
                        continue

                    if command_type == "disconnect":
                        self.manual_connect_pending = False
                        self.stop_live()
                        other_owner = busy_other("Hioki", OWNER)
                        if self.sock and other_owner is None:
                            try:
                                self.send_command(":LOC")
                            except Exception:
                                pass
                        if other_owner is None:
                            # The worker may have lost its local reference
                            # while the shared socket is still registered.
                            drop_socket("Hioki", notify=False)
                        self.sock = None
                        self.connected = False
                        self.read_buffer = b""
                        release("Hioki", OWNER)
                        self.result_queue.put(("connection", False, "Disconnected by user"))
                        continue

                    # RESET

                    if command_type == "reset":

                        self.reset_and_configure()

                    # FREQUENCY

                    elif command_type == "frequency":

                        frequency = command[1]

                        try:

                            if busy_other("Hioki", OWNER):

                                self.frequency_khz = frequency

                            else:

                                if self.live_measurement:
                                    self.stop_live()

                                def apply_frequency():
                                    self.set_frequency(frequency)
                                    self.query("*OPC?")

                                self.run_with_retry(apply_frequency)

                            self.result_queue.put(
                                ("frequency_set", frequency)
                            )

                        except Exception as e:

                            self.result_queue.put(
                                ("error", f"Frequency setting failed:\n{e}")
                            )

                    # PARAMETER

                    elif command_type == "parameter":

                        parameter_no = command[1]
                        parameter = command[2]

                        try:

                            if busy_other("Hioki", OWNER):

                                self.parameters[parameter_no - 1] = parameter

                            else:

                                if self.live_measurement:
                                    self.stop_live()

                                def apply_parameter():
                                    self.set_parameter(
                                        parameter_no, parameter
                                    )
                                    self.query("*OPC?")

                                self.run_with_retry(apply_parameter)

                            self.result_queue.put(
                                ("parameter_set", parameter_no, parameter)
                            )

                        except Exception as e:

                            self.result_queue.put(
                                ("error", f"Parameter setting failed:\n{e}")
                            )

                    # MEASUREMENT INTERVAL

                    elif command_type == "set_measurement_interval":

                        interval = command[1]

                        self.measurement_interval = interval

                        self.last_emit_time = None
                        self.next_emit_time = None

                        self.result_queue.put(
                            ("interval_set", interval)
                        )

                    # START

                    elif command_type == "start":

                        try:

                            self.start_live()

                        except Exception as e:

                            self.result_queue.put(
                                ("live_start_failed", str(e))
                            )

                    # STOP

                    elif command_type == "stop":
                        self.manual_connect_pending = False
                        self.stop_live()

            except queue.Empty:
                pass

            # A manual Connect keeps retrying in the background instead of
            # ending in a one-time TCP timeout. Disconnect cancels the retries.
            if (self.manual_connect_pending
                    and time.monotonic() >= self.manual_connect_at):
                self.try_manual_connect()

            # READ REAL DATA FROM HIOKI

            if self.live_measurement and self.sock:

                self.read_live_data()

            else:

                time.sleep(0.001)

        # CLEANUP

        try:

            if self.sock:

                # never send anything while ANOTHER page is measuring
                if not busy_other("Hioki", OWNER):

                    try:
                        self.send_command(
                            ":MEASure:OUTPut:AUTO OFF"
                        )
                    except Exception:
                        pass

                    try:
                        self.send_command(":TRIGger EXTernal")
                    except Exception:
                        pass

                # do NOT close the shared socket here.
                # Only let go of it; it stays connected.
                self.sock = None

        except Exception:
            pass

        release("Hioki", OWNER)

    # --------------------------------------------------------
    # STOP THREAD
    # --------------------------------------------------------

    def shutdown(self):

        self.running = False
        self.manual_connect_pending = False

        if not busy_other("Hioki", OWNER):
            self.stop_live()
            if self.sock:
                try:
                    self.send_command(":LOC")
                except Exception:
                    pass
            # Close the registered socket even if this worker's local
            # reference was cleared during a communication error.
            drop_socket("Hioki", notify=False)
        self.sock = None
        self.connected = False
        self.read_buffer = b""
        release("Hioki", OWNER)

        try:
            self.command_queue.put(("stop",))
        except Exception:
            pass





