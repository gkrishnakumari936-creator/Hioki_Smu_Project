import csv
import re
from pathlib import Path
from tkinter import messagebox


# ============================================================
# DOWNLOADS / LOCAL STORAGE
# ============================================================

DOWNLOADS_DIR = Path.home() / "Downloads"

READINGS_DIR = DOWNLOADS_DIR / "ELMACK_Readings"

# Default Excel base name (Hioki page).
# The SMU and Combined pages pass their own name to start().
DEFAULT_EXCEL_BASE = "Hioki readings"


# ============================================================
READINGS_FOLDERS = {
    "Hioki readings": "Hioki",
    "SMU readings": "SMU",
    "SMU_HIOKI readings": "SMU_HIOKI",
}


def readings_folder(excel_base):
    folder = READINGS_DIR / READINGS_FOLDERS[excel_base]
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_readings_excel(excel_base, headers, rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    from openpyxl.utils import get_column_letter

    folder = readings_folder(excel_base)
    number = 1
    while (folder / f"{excel_base} {number}.xlsx").exists():
        number += 1
    path = folder / f"{excel_base} {number}.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = excel_base
    sheet.append(list(headers))
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")
    for row in rows:
        sheet.append(list(row))
    for index, header in enumerate(headers, 1):
        sheet.column_dimensions[get_column_letter(index)].width = max(14, len(str(header)) + 4)
    sheet.freeze_panes = "A2"
    workbook.save(path)
    return path


def csv_cell(value):
    try:
        number = float(value)
        if not __import__("math").isfinite(number):
            return value
        return int(number) if number.is_integer() and abs(number) < 1e15 else number
    except (ValueError, OverflowError):
        return value

# READING RECORDER
# ============================================================
# The CSV is only a TEMPORARY live auto-save (so nothing is lost
# if the program crashes). After the Excel file is saved, call
# remove_csv(csv_path) so that ONLY the Excel file stays.

class ReadingRecorder:

    def __init__(self):
        self.file = None
        self.writer = None
        self.path = None
        self.count = 0

    # --------------------------------------------------------
    # Get next reading filename
    # --------------------------------------------------------

    @staticmethod
    def next_path(excel_base=DEFAULT_EXCEL_BASE):
        folder = readings_folder(excel_base)
        number = 1
        while ((folder / f"reading{number}.csv").exists()
               or (folder / f"{excel_base} {number}.xlsx").exists()):
            number += 1
        return folder / f"reading{number}.csv"

    # --------------------------------------------------------
    # Start recording
    # --------------------------------------------------------

    def start(self, header, excel_base=DEFAULT_EXCEL_BASE):
        """
        Start a new temporary CSV recording.

        excel_base: Excel name used by this page, for example
            "Hioki readings", "SMU readings", "Combined readings".
            It must be the same name that save_excel() uses.
        """

        # Close previous file if any
        self.close()

        # Get next file path
        self.path = self.next_path(excel_base)

        # Reset count
        self.count = 0

        # Open CSV file
        self.file = open(
            self.path,
            "w",
            newline="",
            encoding="utf-8"
        )

        # Create CSV writer
        self.writer = csv.writer(self.file)

        # Write column headers
        self.writer.writerow(header)

        # Immediately save to disk
        self.file.flush()

    # --------------------------------------------------------
    # Add reading
    # --------------------------------------------------------

    def add(self, row):
        """
        Write one reading immediately to the temporary CSV file.
        """

        # Recording not started
        if self.file is None:
            return

        self.count += 1

        # Write reading
        self.writer.writerow(row)

        # Immediately save it to the laptop
        self.file.flush()

    # --------------------------------------------------------
    # Finish recording
    def finish_excel(self, excel_base):
        path = self.finish()
        if path is None:
            return None
        with path.open("r", newline="", encoding="utf-8") as source:
            reader = csv.reader(source)
            headers = next(reader)
            excel_path = save_readings_excel(
                excel_base, headers, ([csv_cell(value) for value in row] for row in reader)
            )
        remove_csv(path)
        return excel_path
    # --------------------------------------------------------

    def finish(self):
        """
        Finish the recording and close the file.

        Returns the temporary CSV Path (give it to save_excel()).

        Returns None if there were no readings.
        """

        if self.file is None:
            return None

        path = self.path
        count = self.count

        # Close file
        self.close()

        # If no readings were received,
        # delete the empty file.
        if count == 0:

            path.unlink(
                missing_ok=True
            )

            return None

        return path

    # --------------------------------------------------------
    # Close recording
    # --------------------------------------------------------

    def close(self):

        if self.file is not None:

            try:
                self.file.close()

            except Exception:
                pass

        self.file = None
        self.writer = None


# ============================================================
# REMOVE THE TEMPORARY CSV
# ============================================================

def remove_csv(path):
    """
    Delete the temporary CSV after the Excel file is saved,
    so only the Excel file is left in the folder.
    """

    try:
        Path(path).unlink(missing_ok=True)

    except Exception:
        pass


# ============================================================
# SAVED FILE POPUP (Excel only)
# ============================================================

def show_saved_popup(parent, saved_path):

    saved_path = Path(saved_path)

    kind = "Excel" if saved_path.suffix.lower() == ".xlsx" else "CSV"

    messagebox.showinfo(
        "Saved",
        f"Data saved successfully:\n\n"
        f"{kind}: {saved_path.name}\n\n"
        f"Location:\n{saved_path.parent}",
        parent=parent
    )