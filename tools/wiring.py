#!/usr/bin/env python3
"""Wiring of the Kobra 2 Max components to the Manta M5P.

The tables below are the single source for the wiring diagram.

  python3 tools/wiring.py          check config/printer.cfg, then write the
                                   SVG sheets (and the PDF if rsvg-convert
                                   is installed)
  python3 tools/wiring.py --check  only check config/printer.cfg
"""
import re
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "printer.cfg"
SHEETS = ROOT / "assets" / "wiring"
PDF = ROOT / "docs" / "wiring-diagram.pdf"

RED, BLACK, ORANGE = "#d32f2f", "#212121", "#ef6c00"
GREEN, YELLOW, BLUE, PURPLE = "#2e7d32", "#c9a400", "#1565c0", "#7b1fa2"
CYAN, PINK, BROWN, GREY = "#00838f", "#c2185b", "#6d4c41", "#9e9e9e"

# Connectors on the components. All of them are male, so the cable has a female
# plug on both ends. Names and print head pins: codexnovus (see README).
# PRINT HEAD is drawn as seen into the header, with the key notch on the left.
# Holes of a motor plug, counted from the top, plug held as on the sheets.
# The stock cable of the Kobra Neo uses 1, 3, 4 and 6; coils 1+3 and 4+6.
MOTOR_PINS = [("1",), ("3",), ("4",), ("6",)]
MOTOR_PLUG = "6-hole PH 2.0"
CONTACT = [("wire 1",), ("wire 2",)]
STOCK = {
    "PRINT HEAD": [("MISO", "T0"), ("SCLK", "LEVEL"), ("MOSI", "CS"),
                   ("GND", "5V"), ("CH-GND", "F1"), ("F0", "24V"),
                   ("H-", "H-"), ("H-", "H+"), ("H+", "H+")],
    "E MOTOR": MOTOR_PINS, "X MOTOR": MOTOR_PINS, "Y MOTOR": MOTOR_PINS,
    "Z MOTOR L": MOTOR_PINS, "Z MOTOR R": MOTOR_PINS,
    "X SWITCH": CONTACT,
    "Y SWITCH": [("S",), ("G",)],
    "FILAMENT": CONTACT,
    "X CHASSIS": [("CH-GND",)],
    "BED ACCEL": [("5V",), ("GND",), ("CS",), ("SCLK",), ("MISO",),
                  ("MOSI",), ("GND",)],
    "HEIGHT SW": CONTACT,
    "BED NTC": [("T1",), ("GND",)],
    "BOARD FAN": [("FAN+",), ("FAN-",)],
}
PLUG = {
    "PRINT HEAD": "2x9 IDC 2.54", "E MOTOR": MOTOR_PLUG,
    "X MOTOR": MOTOR_PLUG, "Y MOTOR": MOTOR_PLUG, "Z MOTOR L": MOTOR_PLUG,
    "Z MOTOR R": MOTOR_PLUG, "X SWITCH": "3-hole XH 2.54",
    "Y SWITCH": "3-hole XH 2.54", "FILAMENT": "3-hole XH 2.54",
    "X CHASSIS": "as on the old cable", "BED ACCEL": "7-hole PH 2.0",
    "HEIGHT SW": "2-hole PH 2.0", "BED NTC": "own lead, XH 2.54",
    "BOARD FAN": "own lead, XH 2.54",
}
# Connectors whose pins are called by name instead of a position number
MEASURE = {name for name in STOCK
           if name not in ("PRINT HEAD", "BED ACCEL")}

# Component plugs, holes from top to bottom: wires towards you, ribs on the
# left. None is a hole that stays empty.
HOLES = {name: ["1", None, "3", "4", None, "6"]
         for name in STOCK if "MOTOR" in name}
HOLES.update({
    "X SWITCH": [None, "wire 2", "wire 1"],
    "Y SWITCH": [None, "G", "S"],
    "FILAMENT": [None, "wire 2", "wire 1"],
    "HEIGHT SW": ["wire 2", "wire 1"],
    "BED ACCEL": ["1", "2", "3", "4", "5", "6", "7"],
    "BED NTC": ["T1", "GND"], "BOARD FAN": ["FAN-", "FAN+"],
    "X CHASSIS": ["CH-GND"],
})
HOLE_TEXT = {"Y SWITCH": ["empty", "G", "S"],
             "BED ACCEL": [row[0] for row in STOCK["BED ACCEL"]],
             "BOARD FAN": ["-", "+"]}
# Hints next to the component name
HINTS = {name: ["Old plug has wires in other holes?",
                "Then use those, in the same order.",
                "Only vibrates? Power off, then swap",
                "the wires of holes 3 and 4."]
         for name in STOCK if "MOTOR" in name}
HINTS.update({
    "X SWITCH": ["Old plug uses other holes?", "Then use those two holes."],
    "Y SWITCH": ["G and S: print on its board.", "V stays empty."],
    "FILAMENT": ["Use the two holes that have", "a wire in the old plug."],
    "HEIGHT SW": ["Either wire in either hole."],
    "BED ACCEL": ["Follow the print on its board,", "starting at 5V."],
    "BED NTC": ["Plug in the existing lead."],
    "BOARD FAN": ["Existing lead. Check + and -."],
    "X CHASSIS": ["End as on the old cable."],
})
# M5P sockets: side of the notches, board oriented as on sheet 1. Source:
# "BIGTREETECH MANTA M5P V1.0-SIZE-top.pdf"
NOTCH = {"M1": "left", "M2": "left", "M3A": "left", "M3B": "left",
         "M4": "left", "MIN1": "right", "MIN2": "right", "MIN3": "right",
         "MIN4": "right", "FAN0": "right", "FAN1": "right", "FAN": "right",
         "TH0": "top", "TB": "top", "EXP1": "top", "EXP2": "top"}
# Shown below the connector drawing
NOTES = {"PRINT HEAD": [
    "Seen into the header on the print head,",
    "key notch on the left.",
    "",
    "Check the orientation before crimping,",
    "print head unplugged:",
    "8L beeps with 7L and 7R, not with 9L.",
    "8R beeps with 9L and 9R, not with 7R.",
    "7L to 9L: about 10 ohm (heater).",
    "1R to 4L: about 100k (thermistor).",
    "If this does not match, stop: left and",
    "right or top and bottom are swapped."]}

MOTOR_AWG = "24 AWG"
SIGNAL = "26 AWG"
RIBBON = "28 AWG ribbon"
OWN = "own lead"


def motor():
    """Rows of a motor connector in the order of the M5P terminals."""
    return [("2B", ["1"], PURPLE, MOTOR_AWG, None),
            ("2A", ["3"], BLUE, MOTOR_AWG, None),
            ("1A", ["4"], GREEN, MOTOR_AWG, None),
            ("1B", ["6"], YELLOW, MOTOR_AWG, None)]


def switch(pin, option, colour=CYAN, wires=("wire 1", "wire 2")):
    signal, ground = wires
    return [(pin, [signal], colour, SIGNAL, option),
            ("GND", [ground], BLACK, SIGNAL, None),
            ("5V", None, GREY, "", None)]


# sheet -> [(component, [(M5P connector, note, rows)])]
# row: (M5P terminal, component pins or None, colour, wire, config option)
# Component pins are "<row>L"/"<row>R" on two-row connectors, the signal name
# for connectors in MEASURE, else "<row>".
HARNESS = {
    "Print head": [
        ("PRINT HEAD", [
            ("HE0", "screw terminal", [
                ("VBB", ["8R", "9L", "9R"], RED, "3x " + RIBBON, None),
                ("PC5", ["7L", "7R", "8L"], BLACK, "3x " + RIBBON,
                 "extruder.heater_pin")]),
            ("FAN0", "XH 2.54, VFAN0 jumper on VBB (24V)", [
                ("+ VFAN0", ["6R"], RED, RIBBON, None),
                ("- PA4", ["6L"], CYAN, RIBBON, "fan.pin")]),
            ("FAN1", "XH 2.54, VFAN1 jumper on VBB (24V)", [
                ("+ VFAN1", None, GREY, "", None),
                ("- PA3", ["5R"], PINK, RIBBON,
                 "heater_fan hotend_cooling_fan.pin")]),
            ("TH0", "XH 2.54, no PT1000 jumper", [
                ("GND", ["4L"], BLACK, RIBBON + ", splice", None),
                ("PA1", ["1R"], BROWN, RIBBON, "extruder.sensor_pin")]),
            ("EXP1", "2x5 header", [
                ("3 PB3", ["2L"], YELLOW, RIBBON, "lis2dw head.SCK"),
                ("5 PB5", ["3L"], BLUE, RIBBON, "lis2dw head.MOSI"),
                ("6 PB4", ["1L"], GREEN, RIBBON, "lis2dw head.MISO"),
                ("8 PB6", ["3R"], PURPLE, RIBBON, "lis2dw head.cs_pin"),
                ("9 GND", ["4L"], BLACK, RIBBON + ", splice", None),
                ("10 5V", ["4R"], ORANGE, RIBBON, None)]),
            ("EXP2", "2x5 header, LEVEL 5V max", [
                ("7 PC12", ["2R"], CYAN, RIBBON, "probe.pin")]),
            ("PSU EARTH", "ring terminal, not GND", [
                ("PE", ["5L"], GREEN, RIBBON, None)]),
        ]),
        ("E MOTOR", [("M4", "XH 2.54, driver slot 4", motor())]),
    ],
    "X and Y axis": [
        ("X MOTOR", [("M1", "XH 2.54, driver slot 1", motor())]),
        ("X SWITCH", [("MIN1", "XH 2.54, no DIAG jumper",
                       switch("PD3", "stepper_x.endstop_pin"))]),
        ("FILAMENT", [("MIN4", "XH 2.54, no DIAG jumper", switch(
            "PC2", "filament_switch_sensor filament_sensor.switch_pin",
            PINK))]),
        ("X CHASSIS", [("PSU EARTH", "ring terminal, not GND", [
            ("PE", ["CH-GND"], GREEN, "22 AWG", None)])]),
        ("Y MOTOR", [("M2", "XH 2.54, driver slot 2", motor())]),
        ("Y SWITCH", [("MIN2", "XH 2.54, no DIAG jumper",
                       switch("PD2", "stepper_y.endstop_pin", wires="SG"))]),
    ],
    "Z axis, bed and fan": [
        ("Z MOTOR L", [("M3A", "XH 2.54, driver slot 3", motor())]),
        ("Z MOTOR R", [("M3B", "XH 2.54, driver slot 3", motor())]),
        ("BED ACCEL", [("SPI", "2x4 header, no notch, as on sheet 1", [
            ("1 5V", ["1"], ORANGE, SIGNAL, None),
            ("2 GND", ["2"], BLACK, SIGNAL, None),
            ("3 PC0", ["3"], PURPLE, SIGNAL, "lis2dw bed.cs_pin"),
            ("4 PB13", ["4"], YELLOW, SIGNAL, "lis2dw bed.SCK"),
            ("5 PB15", ["6"], BLUE, SIGNAL, "lis2dw bed.MOSI"),
            ("6 PB14", ["5"], GREEN, SIGNAL, "lis2dw bed.MISO"),
            ("8 GND", ["7"], BLACK, SIGNAL, None)])]),
        ("HEIGHT SW", [("MIN3", "XH 2.54, no DIAG jumper", switch(
            "PC3", "stepper_z.endstop_pin"))]),
        ("BED NTC", [("TB", "plug in directly", [
            ("GND", ["GND"], BLACK, OWN, None),
            ("PA0", ["T1"], BROWN, OWN, "heater_bed.sensor_pin")])]),
        ("BOARD FAN", [("FAN", "check polarity, then plug in", [
            ("+ VBB", ["FAN+"], RED, OWN, None),
            ("- GND", ["FAN-"], BLACK, OWN, None)])]),
    ],
}

# M5P driver slots: step, dir, enable, uart
SLOTS = {
    "stepper_x": ("PC8", "PC9", "PA15", "PD9"),
    "stepper_y": ("PA10", "PA14", "PA13", "PD8"),
    "stepper_z": ("PC6", "PC7", "PA9", "PB10"),
    "extruder": ("PB12", "PB11", "PA8", "PB2"),
}
SPI_BUSES = {"spi1a": ("PB4", "PB5", "PB3"), "spi2": ("PB14", "PB15", "PB13")}


# ------------------------------------------------------------- config check

def read_config(path):
    values, section = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("#*#"):
            line = line[3:].strip()
        line = line.split("#", 1)[0].rstrip()
        if m := re.match(r"\[(.+)\]$", line):
            section = " ".join(m[1].split())
        elif section and (m := re.match(r"(\w+)\s*[:=]\s*(.+)$", line)):
            values["%s.%s" % (section, m[1])] = m[2].strip()
    return values


def check_config():
    cfg = read_config(CONFIG)
    expected = {"heater_bed.heater_pin": "PA5"}
    for stocks in HARNESS.values():
        for _, targets in stocks:
            for _, _, rows in targets:
                for terminal, _, _, _, option in rows:
                    if option:
                        expected[option] = terminal.split()[-1]
    for name, (step, direction, enable, uart) in SLOTS.items():
        expected.update({name + ".step_pin": step, name + ".dir_pin": direction,
                         name + ".enable_pin": enable,
                         "tmc2209 %s.uart_pin" % name: uart})
    for chip in ("lis2dw head", "lis2dw bed"):
        bus = SPI_BUSES.get(cfg.get(chip + ".spi_bus"), ("?",) * 3)
        cfg.update(zip((chip + ".MISO", chip + ".MOSI", chip + ".SCK"), bus))

    errors = []
    for option, pin in sorted(expected.items()):
        found = cfg.get(option, "missing").lstrip("^~!")
        if found != pin:
            errors.append("%s is %s, but the diagram uses %s"
                          % (option, found, pin))
    users = {}
    for option, value in cfg.items():
        if re.fullmatch(r"[\^~!]*P[A-F]\d+", value):
            users.setdefault(value.lstrip("^~!"), []).append(option)
    errors += ["%s is used by %s" % (pin, " and ".join(options))
               for pin, options in users.items() if len(options) > 1]
    for error in errors:
        print("ERROR:", error)
    if not errors:
        print("printer.cfg matches the wiring (%d pins checked)"
              % len(expected))
    return not errors


# ------------------------------------------------------------------ drawing

class Sheet:
    W, H = 1480, 1040

    def __init__(self, number, title, subtitle):
        self.items = []
        self.rect(0, 0, self.W, self.H, "#ffffff")
        self.text(40, 52, title, 28, bold=True)
        self.text(40, 80, subtitle, 15, "#555")
        self.text(self.W - 40, 52, "Sheet %d" % number, 18, "#555", "end")
        self.text(self.W - 40, 76, "Kobra 2 Max / Manta M5P", 14, "#555",
                  "end")

    def rect(self, x, y, w, h, fill, stroke="none", sw=1.5, r=0, dash=""):
        self.items.append(
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" '
            'fill="%s" stroke="%s" stroke-width="%s"%s/>'
            % (x, y, w, h, r, fill, stroke, sw,
               ' stroke-dasharray="%s"' % dash if dash else ""))

    def text(self, x, y, s, size=14, fill="#212121", anchor="start",
             bold=False):
        self.items.append(
            '<text x="%.1f" y="%.1f" font-size="%s" fill="%s" '
            'text-anchor="%s"%s>%s</text>'
            % (x, y, size, fill, anchor,
               ' font-weight="bold"' if bold else "", escape(s)))

    def line(self, points, stroke, sw=4, dash=""):
        self.items.append(
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linejoin="round"%s/>'
            % (" ".join("%.1f,%.1f" % p for p in points), stroke, sw,
               ' stroke-dasharray="%s"' % dash if dash else ""))

    def circle(self, x, y, r, fill, stroke="none"):
        self.items.append('<circle cx="%.1f" cy="%.1f" r="%s" fill="%s" '
                          'stroke="%s" stroke-width="1.5"/>'
                          % (x, y, r, fill, stroke))

    def svg(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" '
                'height="%d" viewBox="0 0 %d %d" font-family="Helvetica, '
                'Arial, sans-serif">\n%s\n</svg>\n'
                % (self.W, self.H, self.W, self.H, "\n".join(self.items)))


def pin_colours(targets):
    return {pin: colour for _, _, rows in targets
            for _, pins, colour, _, _ in rows for pin in pins or []}


def pin_id(stock, row, column):
    names = STOCK[stock][row]
    if stock in MEASURE:
        return names[column]
    return "%d%s" % (row + 1, "LR"[column] if len(names) == 2 else "")


def signal_name(stock, pin):
    return next(name for i, row in enumerate(STOCK[stock])
                for j, name in enumerate(row) if pin_id(stock, i, j) == pin)


def draw_stock(sheet, x, y, stock, colours):
    """View into a component connector. Returns its height."""
    rows = STOCK[stock]
    cell, step = (108, 27) if len(rows[0]) == 2 else (120, 22)
    sheet.text(x, y, stock, 19, bold=True)
    sheet.text(x, y + 18, PLUG[stock], 13, "#555")
    y += 28
    if len(rows[0]) == 2:
        # Key notch
        sheet.rect(x - 9, y + 3.5 * step, 9, 2 * step, BLACK)
    for i, row in enumerate(rows):
        for j, name in enumerate(row):
            pin = pin_id(stock, i, j)
            colour = colours.get(pin)
            sheet.rect(x + j * cell, y + i * step, cell, step,
                       "#ffffff" if colour else "#eeeeee", "#616161")
            if colour:
                sheet.rect(x + j * cell + 3, y + i * step + 4, 7, step - 8,
                           colour)
            if stock not in MEASURE:
                sheet.text(x + j * cell + 15, y + i * step + step / 2 + 5,
                           pin, 12, "#757575")
            sheet.text(x + (j + 1) * cell - 6, y + i * step + step / 2 + 5,
                       name, 13, "#212121" if colour else "#9e9e9e", "end",
                       bool(colour))
    notes = NOTES.get(stock, [])
    for i, note in enumerate(notes):
        sheet.text(x, y + len(rows) * step + 26 + i * 19, note, 14, "#b71c1c")
    return 28 + len(rows) * step + len(notes) * 19


GRIDS = {
    "EXP1": [["9", "7", "5", "3", "1"], ["10", "8", "6", "4", "2"]],
    "EXP2": [["9", "7", "5", "3", "1"], ["10", "8", "6", "4", "2"]],
    "SPI": [["8", "7"], ["6", "5"], ["4", "3"], ["2", "1"]],
}


PITCH = 25


def draw_plug(sheet, x, y, cells, ribs=True, holes_right=False):
    """Plug seen from the wire side with the ribs on the left.

    cells from top to bottom: (label, colour or None for an empty hole).
    holes_right puts the labels on the left, clear of wires to the right."""
    hole_x, text_x = (x + 48, x + 25) if holes_right else (x + 8, x + 50)
    height = len(cells) * PITCH
    sheet.rect(x, y - 4, 74, height + 8, "#fafafa", BLACK, 3, 3)
    if ribs:
        inset = 14 if len(cells) > 1 else height / 2
        for ry in (y + inset - 1, y + height - inset + 1):
            sheet.rect(x - 9, ry - 5, 9, 10, BLACK)
    for i, (label, colour) in enumerate(cells):
        cy = y + (i + 0.5) * PITCH
        sheet.rect(hole_x, cy - 9, 18, 18, colour or "#fff",
                   BLACK if colour else "#bdbdbd", 1.5)
        sheet.text(hole_x + 9, cy + 5, str(i + 1), 13,
                   "#fff" if colour else "#9e9e9e", "middle", bool(colour))
        sheet.text(text_x, cy + 5, label, 13,
                   "#212121" if colour else "#9e9e9e", "middle", bool(colour))


def plug_rows(connector, rows):
    """Rows in the order of the holes, ribs on the left."""
    return rows if NOTCH.get(connector, "left") == "left" else rows[::-1]


def draw_grid(sheet, x, y, connector, rows):
    """Pin position on a 2-row header, oriented like the M5P pinout."""
    if connector in NOTCH:
        # Wall with the single key notch in the middle
        sheet.line([(x - 1, y - 5), (x + 52, y - 5)], BLACK, 3)
        sheet.line([(x + 83, y - 5), (x + 136, y - 5)], BLACK, 3)
    used = {t.split()[0]: colour for t, pins, colour, _, _ in rows if pins}
    for i, line in enumerate(GRIDS[connector]):
        for j, pin in enumerate(line):
            colour = used.get(pin)
            sheet.rect(x + j * 27, y + i * 24, 27, 24, colour or "#fff",
                       "#616161")
            sheet.text(x + j * 27 + 13.5, y + i * 24 + 16, pin, 12,
                       "#fff" if colour else "#9e9e9e", "middle",
                       bool(colour))


def draw_wire(sheet, x0, x1, y, colour, wire, y0=None):
    """Wire that ends at height y; y0 is its height at the left plug."""
    y0 = y if y0 is None else y0
    sheet.line([(x0, y0), (420, y0), (530, y), (x1, y)] if y0 != y
               else [(x0, y), (x1, y)], colour, 6 if wire.startswith("3x") else 4)
    width = len(wire) * 6.4 + 12
    mid = 760
    sheet.rect(mid - width / 2, y - 9, width, 18, "#ffffff")
    sheet.text(mid, y + 4, wire, 12, "#555", "middle")
    sheet.rect(560, y - 7, 14, 14, "#fff", "#616161")


def terminal_text(connector, row):
    """Plain label next to a hole of an M5P plug."""
    if not row[1]:
        return "empty"
    if connector == "HE0":
        return {"VBB": "+", "PC5": "-"}[row[0]]
    if connector in ("M1", "M2", "M3A", "M3B", "M4"):
        return ""
    name = row[0].split()[0]
    return "signal" if re.fullmatch(r"P[A-F]\d+", name) else name


def draw_target(sheet, y, connector, note, rows):
    """M5P plug with its name. Returns the y position of each row."""
    x, positions = 1010, {}
    for i, row in enumerate(rows):
        positions[row[0]] = y + (i + 0.5) * PITCH
    cells = [(terminal_text(connector, row), row[2] if row[1] else None)
             for row in rows]
    if connector in GRIDS:
        # Two rows of holes: number the wires, the grid shows the real plug
        for terminal, _, colour, _, _ in rows:
            cy = positions[terminal]
            sheet.rect(x + 8, cy - 11, 66, 22, colour, BLACK, 1.5, 3)
            sheet.text(x + 41, cy + 5, "hole " + terminal.split()[0], 13,
                       "#fff", "middle", True)
    else:
        draw_plug(sheet, x, y, cells, connector in NOTCH)
    sheet.text(x + 90, y + 15, connector, 18, bold=True)
    sheet.text(x + 90, y + 33, note, 12, "#555")
    if connector in GRIDS:
        draw_grid(sheet, 1304, y + 6, connector, rows)
        sheet.text(1304, y + 6 + len(GRIDS[connector]) * 24 + 16,
                   "wires to you, key up" if connector in NOTCH
                   else "board as on sheet 1", 13, "#b71c1c")
    return positions


def direct_cable(sheet, y, stock, targets):
    """One component plug wired hole by hole to one M5P plug."""
    (connector, note, rows), = targets
    rows = plug_rows(connector, rows)
    colours = pin_colours(targets)
    holes = HOLES[stock]
    if connector == "SPI":
        rows = sorted(rows, key=lambda row: holes.index(row[1][0]))
    # Centre the smaller plug if one of them has more holes
    lead = (len(holes) - len(rows)) / 2 if "MOTOR" in stock else \
        len(holes) - len(rows)
    left, right = y + max(-lead, 0) * PITCH, y + max(lead, 0) * PITCH
    text = HOLE_TEXT.get(stock, [""] * len(holes))
    draw_plug(sheet, 330, left, [
        (label if label or pin else "empty", colours.get(pin))
        for label, pin in zip(text, holes)],
        stock not in ("BED ACCEL", "X CHASSIS"), holes_right=True)
    sheet.text(40, y + 15, stock, 19, bold=True)
    sheet.text(40, y + 33, PLUG[stock], 13, "#555")
    for i, hint in enumerate(HINTS[stock]):
        sheet.text(40, y + 54 + i * 17, hint, 13, "#b71c1c")
    positions = draw_target(sheet, right, connector, note, rows)
    for terminal, pins, colour, wire, _ in rows:
        if pins:
            start = left + (holes.index(pins[0]) + 0.5) * PITCH
            draw_wire(sheet, 396, 1018, positions[terminal], colour, wire,
                      start)
    return max(left + len(holes) * PITCH, right + len(rows) * PITCH,
               y + 40 + len(HINTS[stock]) * 17)


def head_cable(sheet, y, stock, targets):
    height = draw_stock(sheet, 40, y + 12, stock, pin_colours(targets))
    bottom = y + 12 + height
    for connector, note, rows in targets:
        rows = plug_rows(connector, rows)
        positions = draw_target(sheet, y, connector, note, rows)
        for terminal, pins, colour, wire, _ in rows:
            if pins:
                ry = positions[terminal]
                draw_wire(sheet, 500, 1018, ry, colour, wire)
                sheet.text(490, ry + 5, "%s  %s" % (
                    " + ".join(pins), signal_name(stock, pins[0])), 14,
                    anchor="end", bold=True)
        y += max(len(rows), 2) * PITCH + 17
    return max(y, bottom)


def harness_sheet(number, title, stocks):
    sheet = Sheet(number, title,
                  "Left: plug for the component. Right: plug for the Manta "
                  "M5P. Every wire goes from hole to hole as drawn.")
    sheet.text(40, 108, "PH and XH plugs: wires towards you, ribs (black tabs) "
               "on the left. Hole 1 is then at the top, as in the drawing.", 16, "#b71c1c", bold=True)
    y = 138
    for stock, targets in stocks:
        draw = direct_cable if stock in HOLES else head_cable
        y = draw(sheet, y, stock, targets) + 14
        if stock != stocks[-1][0]:
            sheet.line([(40, y), (1440, y)], "#bdbdbd", 1.5, "6 5")
        y += 16
    unused = [(s, pin_id(s, i, j)) for s, targets in stocks
              for i, row in enumerate(STOCK[s]) for j in range(len(row))
              if pin_id(s, i, j) not in pin_colours(targets)]
    assert not unused, unused
    assert y < 1010, (title, y)
    sheet.text(40, 1024, "Tick a box when the wire passed the continuity test "
               "from end to end and shows no short to its neighbours.",
               14, "#555")
    return sheet


# Connector rectangles in the pixel coordinates of the pinout image published
# by BIGTREETECH ("BIGTREETECH MANTA M5P V1.0-Pin.png")
BOARD = (343, 210, 1445, 973)
PLACES = {
    "SPI": (697, 318, 737, 403), "EXP2": (748, 316, 916, 388),
    "EXP1": (918, 316, 1083, 388), "Probe": (753, 400, 880, 450),
    "RGB2": (886, 402, 970, 450), "RGB1": (972, 402, 1055, 450),
    "IND-DET": (757, 460, 802, 544), "FAN1": (757, 548, 806, 613),
    "FAN0": (757, 615, 806, 680), "Pi-FAN": (757, 682, 806, 747),
    "FAN": (757, 749, 806, 812), "TB": (757, 836, 823, 888),
    "HB": (780, 895, 865, 973), "DCIN": (867, 895, 950, 973),
    "TH0": (1028, 823, 1092, 872), "TH1": (1094, 823, 1160, 872),
    "HE0": (1016, 895, 1105, 973), "HE1": (1107, 895, 1194, 973),
    "HV IN": (1203, 895, 1288, 973),
    "MIN1": (1098, 240, 1153, 322), "MIN2": (1098, 378, 1153, 460),
    "MIN3": (1098, 517, 1153, 597), "MIN4": (1098, 655, 1153, 735),
    "M1": (1398, 262, 1445, 372), "M2": (1398, 375, 1445, 483),
    "M3A": (1398, 485, 1445, 590), "M3B": (1398, 592, 1445, 697),
    "M4": (1398, 700, 1445, 800), "M5": (1398, 803, 1445, 912),
}
SOURCE_COLOURS = {
    "PRINT HEAD": "#c62828", "E MOTOR": "#ef6c00", "X MOTOR": "#1565c0",
    "X SWITCH": "#1565c0", "FILAMENT": "#ad1457", "X CHASSIS": "#1565c0",
    "Y MOTOR": "#2e7d32", "Y SWITCH": "#2e7d32", "Z MOTOR L": "#6a1b9a",
    "Z MOTOR R": "#6a1b9a", "HEIGHT SW": "#6a1b9a", "BED ACCEL": "#00838f",
    "BED NTC": "#6d4c41", "BOARD FAN": "#455a64", "POWER": "#212121",
    "HOTBED": "#212121",
}


def overview_sheet():
    sheet = Sheet(1, "Overview: which cable goes where",
                  "Manta M5P seen from above, orientation as in the "
                  "BIGTREETECH pinout. Grey connectors stay empty. White marks: "
                  "notch side of the socket.")
    scale, ox, oy = 0.93, 40, 105

    def place(rect):
        x0, y0, x1, y1 = rect
        return (ox + (x0 - BOARD[0]) * scale, oy + (y0 - BOARD[1]) * scale,
                (x1 - x0) * scale, (y1 - y0) * scale)

    x, y, w, h = place(BOARD)
    sheet.rect(x, y, w, h, "#eceff1", "#37474f", 2, 10)
    x, y, w, h = place((425, 410, 745, 860))
    sheet.rect(x, y, w, h, "#e0e0e0", "#9e9e9e", r=6)
    sheet.text(x + w / 2, y + h / 2, "CB1 / CM4", 18, "#616161", "middle")
    for i, name in enumerate(("X", "Y", "Z", "E", "unused")):
        x, y, w, h = place((1200, 212 + 138 * i, 1365, 342 + 138 * i))
        sheet.rect(x, y, w, h, "#fff", "#9e9e9e")
        sheet.text(x + w / 2, y + h / 2, "Driver %d" % (i + 1), 14, "#424242",
                   "middle", True)
        sheet.text(x + w / 2, y + h / 2 + 18, name, 14, "#616161", "middle")

    sources = {"DCIN": ["POWER"], "HB": ["HOTBED"]}
    for stocks in HARNESS.values():
        for stock, targets in stocks:
            for connector, _, _ in targets:
                sources.setdefault(connector, []).append(stock)
    for connector, rect in PLACES.items():
        x, y, w, h = place(rect)
        stock = sources.get(connector, [None])[0]
        sheet.rect(x, y, w, h, SOURCE_COLOURS.get(stock, "#cfd8dc"),
                   "#263238", r=3)
        side = NOTCH.get(connector) if stock else None
        for t in (0.25, 0.75) if side and "EXP" not in connector else (0.5,):
            if side == "top":
                sheet.rect(x + w * t - 5, y - 2, 10, 7, "#fff", BLACK, 1)
            elif side:
                sheet.rect(x - 2 if side == "left" else x + w - 5,
                           y + h * t - 5, 7, 10, "#fff", BLACK, 1)
        size = 11 if w < 50 and len(connector) > 4 else 13
        colour = "#fff" if stock else "#607d8b"
        lines = connector.split("-") if size == 11 else [connector]
        for i, part in enumerate(lines):
            sheet.text(x + w / 2, y + h / 2 + 5 + (i - (len(lines) - 1) / 2)
                       * 13, part, size, colour, "middle", True)

    jumpers = [
        ("1", (809, 504, 876, 546)), ("2", (809, 552, 872, 605)),
        ("2", (809, 618, 872, 660)), ("3", (785, 212, 810, 262)),
        ("5", (1062, 788, 1086, 820)), ("5", (1137, 788, 1161, 820)),
    ]
    jumpers += [("4", (1163, 322 + 138 * i, 1196, 344 + 138 * i))
                for i in range(4)]
    for label, rect in jumpers:
        x, y, w, h = place(rect)
        sheet.rect(x, y, w, h, "#ffeb3b", "#f57f17", r=3)
        sheet.text(x + w / 2, y + h / 2 + 5, label, 13, anchor="middle",
                   bold=True)

    lx, ly = 1100, 122
    sheet.text(lx, ly, "Component", 18, bold=True)
    for stock in ("POWER", "HOTBED", *STOCK):
        ly += 27
        where = [c for c, s in sources.items() if stock in s]
        if "PSU EARTH" in where:
            where = [c for c in where if c != "PSU EARTH"] + ["earth"]
        sheet.rect(lx, ly - 14, 18, 18, SOURCE_COLOURS[stock], r=3)
        sheet.text(lx + 28, ly, stock, 14, bold=True)
        words, lines = where, [""]
        for word in words:
            if len(lines[-1]) + len(word) > 26:
                lines.append("")
            lines[-1] += (", " if lines[-1] else "") + word
        for i, line in enumerate(lines):
            sheet.text(lx + 140, ly, line, 14)
            if i < len(lines) - 1:
                ly += 18

    ly += 44
    sheet.text(lx, ly, "Driver modules", 18, bold=True)
    for line in ("TMC2209 in slots 1-4, UART mode:",
                 "one jumper per slot, as shown in the",
                 "M5P manual, page 12.",
                 "Motor supply jumpers M1-VM to M4-VM:",
                 "VBB (24V)."):
        ly += 22
        sheet.text(lx, ly, line, 14)

    y = 858
    sheet.text(40, y, "Jumpers (yellow) - set these before connecting any "
               "plug", 18, bold=True)
    for number, line in (
            ("1", "VIND: remove. IND-DET is not used."),
            ("2", "VFAN1 and VFAN0: both on VBB (24V). A mismatch can feed "
                  "24V into the 5V or 12V rail."),
            ("3", "VUSB: remove. The board gets its 5V from DCIN."),
            ("4", "DIAG of MIN1-MIN4: remove. Otherwise the drivers "
                  "interfere with the switches."),
            ("5", "PT1000 of TH0 and TH1: remove. The stock hotend uses a "
                  "100k NTC.")):
        y += 28
        sheet.rect(40, y - 16, 22, 21, "#ffeb3b", "#f57f17", r=3)
        sheet.text(51, y, number, 14, anchor="middle", bold=True)
        sheet.text(74, y, line, 15)
    return sheet


def power_sheet():
    sheet = Sheet(2, "Power and heated bed",
                  "The external MOSFET board stays in the printer. Only the "
                  "two mainboard ends (POWER and HOTBED) move to the M5P.")

    def box(x, y, w, h, title, note=""):
        sheet.rect(x, y, w, h, "#f5f5f5", "#424242", 2, 8)
        sheet.text(x + w / 2, y + 28, title, 18, anchor="middle", bold=True)
        sheet.text(x + w / 2, y + 48, note, 13, "#555", "middle")

    def terminal(x, y, label, colour):
        sheet.rect(x - 52, y - 15, 104, 30, "#fff", colour, 2.5, 4)
        sheet.text(x, y + 5, label, 14, anchor="middle", bold=True)

    box(40, 330, 210, 210, "Power supply", "24V, 21A, 500W")
    box(430, 150, 420, 600, "MOSFET board",
        "NF013_Heating-Platform, under the printer")
    box(1140, 150, 300, 370, "Manta M5P", "")
    box(1140, 560, 300, 190, "Heated bed", "about 410W, 17A")

    links = [
        ((195, 420), (485, 420), RED, "V+", "DC IN +", "existing"),
        ((195, 480), (485, 480), BLACK, "V-", "DC IN -", "existing"),
        ((795, 240), (1195, 240), RED, "24V OUT +", "DCIN VIN",
         "stock POWER wire +"),
        ((795, 295), (1195, 295), BLACK, "24V OUT -", "DCIN GND",
         "stock POWER wire -"),
        ((795, 400), (1195, 400), RED, "CONTROL +", "HB VIN",
         "stock HOTBED wire +"),
        ((795, 455), (1195, 455), BLUE, "CONTROL -", "HB PA5",
         "stock HOTBED wire -"),
        ((795, 640), (1195, 640), RED, "HOTBED +", "Bed +", "existing"),
        ((795, 700), (1195, 700), BLACK, "HOTBED -", "Bed -", "existing"),
    ]
    for (x0, y0), (x1, y1), colour, a, b, note in links:
        heavy = note == "existing"
        sheet.line([(x0, y0), (x1, y1)], colour, 10 if heavy else 5)
        mid = (x0 + 52 + x1 - 52) / 2
        width = len(note) * 8 + 14
        sheet.rect(mid - width / 2, y0 - 11, width, 22, "#fff")
        sheet.text(mid, y0 + 5, note, 13, "#424242", "middle")
        terminal(x0, y0, a, colour)
        terminal(x1, y1, b, colour)
    sheet.rect(40, 790, 1400, 205, "#ffebee", "#c62828", 2, 8)
    sheet.text(60, 822, "Fire hazard: never connect the bed itself to HB",
               19, "#b71c1c", bold=True)
    for i, line in enumerate((
            "The bed draws about 17A. HB on the M5P is rated for 10A. HB may "
            "only switch the CONTROL input of the MOSFET board.",
            "Before connecting HOTBED, follow the two wires. They must be "
            "thin and end at CONTROL. If they run to the bed, stop and fit an "
            "external MOSFET.",
            "Check every screw terminal with a multimeter against the "
            "silkscreen. Swapped DCIN polarity destroys the board.",
            "CHASSIS GND of the print head and the X axis goes to the earth "
            "screw of the power supply, not to GND of the M5P.",
            "Mains voltage is exposed at the power supply terminals. Unplug "
            "the printer before you open the cover.")):
        sheet.text(60, 852 + i * 28, line, 15)
    return sheet


def main():
    ok = check_config()
    if "--check" in sys.argv[1:] or not ok:
        return 0 if ok else 1
    sheets = [overview_sheet(), power_sheet()]
    sheets += [harness_sheet(i, title, stocks)
               for i, (title, stocks) in enumerate(HARNESS.items(), 3)]
    SHEETS.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, sheet in enumerate(sheets, 1):
        paths.append(SHEETS / ("sheet-%d.svg" % i))
        paths[-1].write_text(sheet.svg())
    print("Wrote %d sheets to %s" % (len(paths), SHEETS.relative_to(ROOT)))
    if shutil.which("rsvg-convert"):
        PDF.parent.mkdir(exist_ok=True)
        subprocess.run(["rsvg-convert", "-f", "pdf", "--page-width", "297mm",
                        "--page-height", "210mm", "--width", "297mm",
                        "--height", "210mm", "--keep-aspect-ratio",
                        "-o", str(PDF), *map(str, paths)], check=True)
        print("Wrote", PDF.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
