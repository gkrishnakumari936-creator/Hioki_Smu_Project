import csv
import re
from pathlib import Path
from tkinter import messagebox


# ============================================================
# DOWNLOADS / LOCAL STORAGE
# ============================================================

DOWNLOADS_DIR = Path.home() / "Downloads"

READINGS_DIR = DOWNLOADS_DIR / "ELMACK_Readings"


# ============================================================
# READING RECORDER
# ============================================================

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
    def next_path():

        # Create Downloads/ELMACK_Readings automatically
        READINGS_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        highest = 0

        # Find existing files:
        # reading1.csv
        # reading2.csv
        # reading3.csv
        # etc.
        for f in READINGS_DIR.glob("reading*.csv"):

            m = re.fullmatch(
                r"reading(\d+)\.csv",
                f.name,
                re.IGNORECASE
            )

            if m:
                highest = max(
                    highest,
                    int(m.group(1))
                )

        # Return next filename
        return READINGS_DIR / f"reading{highest + 1}.csv"

    # --------------------------------------------------------
    # Start recording
    # --------------------------------------------------------

    def start(self, header):
        """
        Start a new CSV recording.
        """

        # Close previous file if any
        self.close()

        # Get next file path
        self.path = self.next_path()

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
        Write one reading immediately to the CSV file.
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
    # --------------------------------------------------------

    def finish(self):
        """
        Finish the recording and close the file.

        Returns the saved file Path.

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
# SAVED FILE POPUP
# ============================================================

def show_saved_popup(parent, path):
    """
    Show a popup after the CSV file has been saved.
    """

    messagebox.showinfo(
        "File Saved",
        f"Reading data saved successfully.\n\n"
        f"Location:\n{path}",
        parent=parent
    )