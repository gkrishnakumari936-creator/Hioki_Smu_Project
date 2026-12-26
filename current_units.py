"""Current input conversion. Instrument controllers accept microamps."""
import math
from decimal import Decimal
import tkinter as tk
from tkinter import ttk

FACTORS_UA = {"A": 1_000_000.0, "mA": 1000.0, "µA": 1.0, "nA": 0.001}
DISPLAY_FACTORS_UA = {"kA": 1_000_000_000.0, **FACTORS_UA}


def unit_for_current(microamps):
    """Select a display unit from the magnitude of the entered limit."""
    for unit, factor in DISPLAY_FACTORS_UA.items():
        if abs(microamps) >= factor:
            return unit
    return "nA"


def to_microamps(value, unit):
    result = float(value) * FACTORS_UA[unit]
    if not math.isfinite(result) or result <= 0:
        raise ValueError("Current limit must be a finite positive number.")
    return result


def display_current(microamps):
    """Choose a readable SI prefix for a current in microamps."""
    if not math.isfinite(microamps):
        return "--"
    return current_in_unit(microamps, unit_for_current(microamps))


def current_in_unit(microamps, unit):
    """Format a signed measurement in the selected unit."""
    if not math.isfinite(microamps):
        return "--"
    value = f"{microamps / DISPLAY_FACTORS_UA[unit]:.6g}"
    return f"{Decimal(value):f} {unit}"


class CurrentEntry(ttk.Frame):
    """Edit a limit in any supported unit; keep the controller value in µA."""
    def __init__(self, parent, base_var, width=10, fixed_unit=None, show_unit=True, frame_style="TFrame"):
        super().__init__(parent, style=frame_style)
        self.base_var = base_var
        self.fixed_unit = fixed_unit
        self.unit = tk.StringVar(value=fixed_unit or "A")
        self.value = tk.StringVar()
        self._busy = False
        fields = ttk.Frame(self, style=frame_style)
        fields.pack(anchor="w")
        ttk.Entry(fields, textvariable=self.value, width=width).pack(side="left")
        if fixed_unit and show_unit:
            ttk.Label(fields, text=fixed_unit).pack(side="left", padx=(3, 0))
        elif not fixed_unit:
            ttk.Combobox(fields, textvariable=self.unit, values=list(FACTORS_UA),
                         state="readonly", width=4).pack(side="left", padx=(3, 0))
        self.preview = tk.StringVar()
        if not fixed_unit:
            ttk.Label(self, textvariable=self.preview).pack(anchor="w")
        self._from_base()
        self.value.trace_add("write", self._to_base)
        self.unit.trace_add("write", self._change_unit)
        self.base_var.trace_add("write", self._from_base)

    def _from_base(self, *_):
        if self._busy:
            return
        self._busy = True
        try:
            try:
                value = float(self.base_var.get()) / FACTORS_UA[self.unit.get()]
                self.value.set(format(Decimal(f"{value:.12g}"), "f")
                               if self.fixed_unit else f"{value:.12g}")
                self.preview.set(display_current(float(self.base_var.get())))
            except ValueError:
                self.value.set("")
                self.preview.set("")
        finally:
            self._busy = False

    def _to_base(self, *_):
        if self._busy:
            return
        self._busy = True
        try:
            try:
                value = to_microamps(self.value.get(), self.unit.get())
                self.base_var.set(f"{value:.15g}")
                self.preview.set(display_current(value))
            except (ValueError, OverflowError):
                self.base_var.set("")
                self.preview.set("")
        finally:
            self._busy = False

    def _change_unit(self, *_):
        self._from_base()
