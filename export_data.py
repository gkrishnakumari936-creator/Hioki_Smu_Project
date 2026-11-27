import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_FILE = "measurements.db"


# ============================================================
# EXPORT DATA APPLICATION
# ============================================================

class ExportDataApp:

    def __init__(self, root):

        self.root = root

        self.root.title("HIOKI Data Export")
        self.root.geometry("500x300")
        self.root.resizable(False, False)

        self.create_ui()

    # ========================================================
    # UI
    # ========================================================

    def create_ui(self):

        main_frame = ttk.Frame(
            self.root,
            padding=25
        )

        main_frame.pack(
            fill="both",
            expand=True
        )

        # ----------------------------------------------------
        # TITLE
        # ----------------------------------------------------

        title_label = ttk.Label(
            main_frame,
            text="HIOKI DATA EXPORT",
            font=("Arial", 18, "bold")
        )

        title_label.pack(
            pady=(0, 25)
        )

        # ----------------------------------------------------
        # FROM DATE
        # ----------------------------------------------------

        from_frame = ttk.Frame(
            main_frame
        )

        from_frame.pack(
            fill="x",
            pady=8
        )

        ttk.Label(
            from_frame,
            text="From Date:",
            width=15
        ).pack(
            side="left"
        )

        self.from_date_var = tk.StringVar()

        self.from_date_entry = ttk.Entry(
            from_frame,
            textvariable=self.from_date_var,
            width=25
        )

        self.from_date_entry.pack(
            side="left"
        )

        # ----------------------------------------------------
        # TO DATE
        # ----------------------------------------------------

        to_frame = ttk.Frame(
            main_frame
        )

        to_frame.pack(
            fill="x",
            pady=8
        )

        ttk.Label(
            to_frame,
            text="To Date:",
            width=15
        ).pack(
            side="left"
        )

        self.to_date_var = tk.StringVar()

        self.to_date_entry = ttk.Entry(
            to_frame,
            textvariable=self.to_date_var,
            width=25
        )

        self.to_date_entry.pack(
            side="left"
        )

        # ----------------------------------------------------
        # DATE FORMAT
        # ----------------------------------------------------

        format_label = ttk.Label(
            main_frame,
            text="Date format: YYYY-MM-DD",
            foreground="gray"
        )

        format_label.pack(
            pady=(5, 20)
        )

        # ----------------------------------------------------
        # DOWNLOAD BUTTON
        # ----------------------------------------------------

        download_button = ttk.Button(
            main_frame,
            text="Download Data",
            command=self.download_data
        )

        download_button.pack(
            ipadx=20,
            ipady=8
        )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        self.status_var = tk.StringVar(
            value="Ready"
        )

        status_label = ttk.Label(
            main_frame,
            textvariable=self.status_var
        )

        status_label.pack(
            pady=20
        )

    # ========================================================
    # DOWNLOAD DATA
    # ========================================================

    def download_data(self):

        from_date = (
            self.from_date_var
            .get()
            .strip()
        )

        to_date = (
            self.to_date_var
            .get()
            .strip()
        )

        # ----------------------------------------------------
        # CHECK EMPTY
        # ----------------------------------------------------

        if not from_date:

            messagebox.showwarning(
                "Missing Date",
                "Please enter the From Date."
            )

            return

        if not to_date:

            messagebox.showwarning(
                "Missing Date",
                "Please enter the To Date."
            )

            return

        # ----------------------------------------------------
        # VALIDATE DATE
        # ----------------------------------------------------

        try:

            from_datetime = datetime.strptime(
                from_date,
                "%Y-%m-%d"
            )

            to_datetime = datetime.strptime(
                to_date,
                "%Y-%m-%d"
            )

        except ValueError:

            messagebox.showerror(
                "Invalid Date",
                "Please enter dates in this format:\n\n"
                "YYYY-MM-DD\n\n"
                "Example:\n"
                "2026-10-01"
            )

            return

        # ----------------------------------------------------
        # CHECK DATE ORDER
        # ----------------------------------------------------

        if from_datetime > to_datetime:

            messagebox.showerror(
                "Invalid Date Range",
                "From Date cannot be later than To Date."
            )

            return

        # ----------------------------------------------------
        # DATABASE TIME RANGE
        #
        # From Date:
        # YYYY-MM-DD 00:00:00
        #
        # To Date:
        # Next day 00:00:00
        #
        # This includes the complete To Date.
        # ----------------------------------------------------

        start_timestamp = (
            from_datetime.strftime(
                "%Y-%m-%d"
            )
            + " 00:00:00"
        )

        end_datetime = (
            to_datetime
            + timedelta(days=1)
        )

        end_timestamp = (
            end_datetime.strftime(
                "%Y-%m-%d"
            )
            + " 00:00:00"
        )

        # ----------------------------------------------------
        # READ DATABASE
        # ----------------------------------------------------

        try:

            conn = sqlite3.connect(
                DATABASE_FILE
            )

            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT
                    id,
                    timestamp,
                    voltage,
                    frequency,
                    cs,
                    cp
                FROM measurements
                WHERE timestamp >= ?
                  AND timestamp < ?
                ORDER BY timestamp ASC
                """,
                (
                    start_timestamp,
                    end_timestamp
                )
            )

            rows = cursor.fetchall()

            conn.close()

        except sqlite3.Error as error:

            messagebox.showerror(
                "Database Error",
                f"Unable to read database.\n\n{error}"
            )

            return

        # ----------------------------------------------------
        # NO DATA
        # ----------------------------------------------------

        if not rows:

            self.status_var.set(
                "No data found."
            )

            messagebox.showinfo(
                "No Data",
                "No measurements were found "
                "for the selected date range."
            )

            return

        # ----------------------------------------------------
        # SELECT SAVE LOCATION
        # ----------------------------------------------------

        default_filename = (
            f"HIOKI_Data_"
            f"{from_date}_to_{to_date}.txt"
        )

        file_path = filedialog.asksaveasfilename(

            title="Save HIOKI Data",

            defaultextension=".txt",

            initialfile=default_filename,

            filetypes=[
                (
                    "Text Files",
                    "*.txt"
                ),
                (
                    "All Files",
                    "*.*"
                )
            ]
        )

        if not file_path:

            return

        # ----------------------------------------------------
        # CREATE TEXT FILE
        # ----------------------------------------------------

        try:

            with open(
                file_path,
                "w",
                encoding="utf-8"
            ) as file:

                # ------------------------------------------------
                # FILE HEADER
                # ------------------------------------------------

                file.write(
                    "HIOKI CAPACITANCE MEASUREMENT DATA\n"
                )

                file.write(
                    "=" * 105
                    + "\n\n"
                )

                file.write(
                    f"From Date      : {from_date}\n"
                )

                file.write(
                    f"To Date        : {to_date}\n"
                )

                file.write(
                    f"Total Records  : {len(rows)}\n\n"
                )

                # ------------------------------------------------
                # TABLE HEADER
                # ------------------------------------------------

                file.write(
                    "-" * 105
                    + "\n"
                )

                file.write(
                    f"{'ID':<6}"
                    f"{'Timestamp':<27}"
                    f"{'Voltage(V)':<15}"
                    f"{'Frequency(Hz)':<17}"
                    f"{'Cs':<20}"
                    f"{'Cp':<20}"
                    "\n"
                )

                file.write(
                    "-" * 105
                    + "\n"
                )

                # ------------------------------------------------
                # WRITE DATABASE RECORDS
                # ------------------------------------------------

                for row in rows:

                    record_id = row[0]
                    timestamp = row[1]
                    voltage = row[2]
                    frequency = row[3]
                    cs = row[4]
                    cp = row[5]

                    file.write(
                        f"{record_id:<6}"
                        f"{str(timestamp):<27}"
                        f"{voltage:<15.6f}"
                        f"{frequency:<17.2f}"
                        f"{cs:<20.12g}"
                        f"{cp:<20.12g}"
                        "\n"
                    )

                # ------------------------------------------------
                # FILE END
                # ------------------------------------------------

                file.write(
                    "-" * 105
                    + "\n"
                )

                file.write(
                    "End of Data\n"
                )

        except OSError as error:

            messagebox.showerror(
                "File Error",
                f"Unable to save file.\n\n{error}"
            )

            return

        # ----------------------------------------------------
        # SUCCESS
        # ----------------------------------------------------

        self.status_var.set(
            f"{len(rows)} records exported."
        )

        messagebox.showinfo(
            "Export Successful",
            f"Data exported successfully.\n\n"
            f"Records: {len(rows)}\n\n"
            f"File:\n{file_path}"
        )


# ============================================================
# OPEN EXPORT WINDOW
# ============================================================

def open_export_window(parent):

    window = tk.Toplevel(parent)

    window.title("HIOKI Data Export")

    window.geometry("500x300")

    window.resizable(
        False,
        False
    )

    # Keep export window above main window
    window.transient(parent)

    ExportDataApp(window)


# ============================================================
# RUN EXPORT WINDOW DIRECTLY
# ============================================================

if __name__ == "__main__":

    root = tk.Tk()

    open_export_window(root)

    root.mainloop()
