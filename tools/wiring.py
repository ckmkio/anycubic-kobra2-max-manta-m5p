#!/usr/bin/env python3
"""Wiring of the Kobra 2 Max stock harness to the Manta M5P.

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

# Stock mainboard connectors, seen from above with the locking side of the
# two-row connectors on the right. Source: codexnovus (see README).
STOCK = {
    "E-CON": [("H+", "H+"), ("H+", "H-"), ("H-", "H-"), ("SCLK", "MISO"),
              ("MOSI", "N/C"), ("LEVEL", "T0"), ("CS", "GND"), ("N/C", "5V"),
              ("F1", "A1"), ("24V", "A2"), ("F0", "B1"), ("CH-GND", "B2")],
    "X-CON": [("N/C", "N/C"), ("N/C", "X LIMIT"), ("N/C", "GND"),
              ("N/C", "A1"), ("CH-GND", "A2"), ("GND", "B1"),
              ("FILAMENT", "B2")],
    "Y-CON": [("A1",), ("A2",), ("B1",), ("B2",), ("GND",), ("LIMIT",),
              ("N/C",)],
    "ZL": [("A1",), ("A2",), ("B1",), ("B2",)],
    "ZR": [("A1",), ("A2",), ("B1",), ("B2",)],
    "ACC-SENSOR": [("GND",), ("MOSI",), ("MISO",), ("SCLK",), ("CS",),
                   ("GND",), ("5V",)],
    "CALIBRATION": [("S",), ("GND",)],
    "T1": [("T1",), ("GND",)],
    "MB-FAN": [("FAN+",), ("FAN-",)],
    "LIGHT": [("24V",), ("LIGHT",)],
}
PLUG = {
    "E-CON": "24-pin PHB 2.0", "X-CON": "14-pin PHB 2.0",
    "Y-CON": "7-pin XH 2.54", "ZL": "4-pin XH 2.54", "ZR": "4-pin XH 2.54",
    "ACC-SENSOR": "7-pin PH 2.0", "CALIBRATION": "2-pin PH 2.0",
    "T1": "2-pin XH 2.54", "MB-FAN": "2-pin XH 2.54", "LIGHT": "2-pin XH 2.54",
}

MOTOR_AWG = "22 AWG"
SIGNAL = "26-28 AWG"


def motor(pins):
    """Rows of a motor connector in physical order. pins: A1 A2 B1 B2."""
    a1, a2, b1, b2 = pins
    return [("2B", b2, PURPLE, MOTOR_AWG, None),
            ("2A", b1, BLUE, MOTOR_AWG, None),
            ("1A", a1, GREEN, MOTOR_AWG, None),
            ("1B", a2, YELLOW, MOTOR_AWG, None)]


# sheet -> [(stock connector, [(M5P connector, note, rows)])]
# row: (M5P terminal, stock pins or None, colour, wire, config option)
# Stock pins are "<row>L"/"<row>R" on two-row connectors, else "<row>".
HARNESS = {
    "E-CON": [("E-CON", [
        ("HE0", "screw terminal", [
            ("VBB", ["1L", "1R", "2L"], RED, "18 AWG", None),
            ("PC5", ["2R", "3L", "3R"], BLACK, "18 AWG",
             "extruder.heater_pin")]),
        ("M4", "XH 2.54, driver slot 4",
         motor([["9R"], ["10R"], ["11R"], ["12R"]])),
        ("FAN0", "XH 2.54, VFAN0 jumper on VBB (24V)", [
            ("+ VFAN0", ["10L"], RED, "22-24 AWG", None),
            ("- PA4", ["11L"], CYAN, "24-26 AWG", "fan.pin")]),
        ("FAN1", "XH 2.54, VFAN1 jumper on VBB (24V)", [
            ("+ VFAN1", None, GREY, "", None),
            ("- PA3", ["9L"], PINK, "24-26 AWG",
             "heater_fan hotend_cooling_fan.pin")]),
        ("TH0", "XH 2.54, no PT1000 jumper", [
            ("GND", ["7R"], BLACK, SIGNAL + ", splice", None),
            ("PA1", ["6R"], BROWN, SIGNAL, "extruder.sensor_pin")]),
        ("EXP1", "2x5 header", [
            ("3 PB3", ["4L"], YELLOW, SIGNAL, "lis2dw head.SCK"),
            ("5 PB5", ["5L"], BLUE, SIGNAL, "lis2dw head.MOSI"),
            ("6 PB4", ["4R"], GREEN, SIGNAL, "lis2dw head.MISO"),
            ("8 PB6", ["7L"], PURPLE, SIGNAL, "lis2dw head.cs_pin"),
            ("9 GND", ["7R"], BLACK, SIGNAL + ", splice", None),
            ("10 5V", ["8R"], ORANGE, SIGNAL, None)]),
        ("EXP2", "2x5 header, LEVEL 5V max", [
            ("7 PC12", ["6L"], CYAN, SIGNAL, "probe.pin")]),
        ("PSU EARTH", "ring terminal, not GND", [
            ("PE", ["12L"], GREEN, "22 AWG", None)]),
    ])],
    "X-CON and Y-CON": [
        ("X-CON", [
            ("M1", "XH 2.54, driver slot 1",
             motor([["4R"], ["5R"], ["6R"], ["7R"]])),
            ("MIN1", "XH 2.54, no DIAG jumper", [
                ("PD3", ["2R"], CYAN, SIGNAL, "stepper_x.endstop_pin"),
                ("GND", ["3R"], BLACK, SIGNAL, None),
                ("5V", None, GREY, "", None)]),
            ("MIN4", "XH 2.54, no DIAG jumper", [
                ("PC2", ["7L"], PINK, SIGNAL,
                 "filament_switch_sensor filament_sensor.switch_pin"),
                ("GND", ["6L"], BLACK, SIGNAL, None),
                ("5V", None, GREY, "", None)]),
            ("PSU EARTH", "ring terminal, not GND", [
                ("PE", ["5L"], GREEN, "22 AWG", None)]),
        ]),
        ("Y-CON", [
            ("M2", "XH 2.54, driver slot 2",
             motor([["1"], ["2"], ["3"], ["4"]])),
            ("MIN2", "XH 2.54, no DIAG jumper", [
                ("PD2", ["6"], CYAN, SIGNAL, "stepper_y.endstop_pin"),
                ("GND", ["5"], BLACK, SIGNAL, None),
                ("5V", None, GREY, "", None)]),
        ]),
    ],
    "Z, bed sensors and fan": [
        ("ZL", [("M3A", "XH 2.54, driver slot 3",
                 motor([["1"], ["2"], ["3"], ["4"]]))]),
        ("ZR", [("M3B", "XH 2.54, driver slot 3",
                 motor([["1"], ["2"], ["3"], ["4"]]))]),
        ("ACC-SENSOR", [("SPI", "2x4 header", [
            ("1 5V", ["7"], ORANGE, SIGNAL, None),
            ("2 GND", ["6"], BLACK, SIGNAL, None),
            ("3 PC0", ["5"], PURPLE, SIGNAL, "lis2dw bed.cs_pin"),
            ("4 PB13", ["4"], YELLOW, SIGNAL, "lis2dw bed.SCK"),
            ("5 PB15", ["2"], BLUE, SIGNAL, "lis2dw bed.MOSI"),
            ("6 PB14", ["3"], GREEN, SIGNAL, "lis2dw bed.MISO"),
            ("8 GND", ["1"], BLACK, SIGNAL, None)])]),
        ("CALIBRATION", [("MIN3", "XH 2.54, no DIAG jumper", [
            ("PC3", ["1"], CYAN, SIGNAL, "stepper_z.endstop_pin"),
            ("GND", ["2"], BLACK, SIGNAL, None),
            ("5V", None, GREY, "", None)])]),
        ("T1", [("TB", "XH 2.54", [
            ("GND", ["2"], BLACK, SIGNAL, None),
            ("PA0", ["1"], BROWN, SIGNAL, "heater_bed.sensor_pin")])]),
        ("MB-FAN", [("FAN", "XH 2.54, always on", [
            ("+ VBB", ["1"], RED, "24 AWG", None),
            ("- GND", ["2"], BLACK, "24 AWG", None)])]),
        ("LIGHT", [("HE1", "optional, screw terminal", [
            ("VBB", ["1"], RED, "24 AWG", None),
            ("PA7", ["2"], PINK, "24 AWG", None)])]),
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


def signal_name(stock, pin):
    row = STOCK[stock][int(pin.rstrip("LR")) - 1]
    return row[1 if pin.endswith("R") else 0]


def draw_stock(sheet, x, y, stock, colours):
    """Physical view of a stock connector. Returns its height."""
    rows = STOCK[stock]
    cell, step = (108, 27) if len(rows[0]) == 2 else (120, 22)
    sheet.text(x, y, stock, 19, bold=True)
    sheet.text(x, y + 18, PLUG[stock], 13, "#555")
    y += 28
    if len(rows[0]) == 2:
        # Locking side, as printed in the original pinout
        sheet.rect(x + 2 * cell, y + 2 * step, 9, (len(rows) - 4) * step,
                   BLACK)
    for i, row in enumerate(rows):
        for j, name in enumerate(row):
            pin = "%d%s" % (i + 1, "LR"[j] if len(row) == 2 else "")
            colour = colours.get(pin)
            sheet.rect(x + j * cell, y + i * step, cell, step,
                       "#ffffff" if colour else "#eeeeee", "#616161")
            if colour:
                sheet.rect(x + j * cell + 3, y + i * step + 4, 7, step - 8,
                           colour)
            sheet.text(x + j * cell + 15, y + i * step + step / 2 + 5, pin,
                       12, "#757575")
            sheet.text(x + (j + 1) * cell - 6, y + i * step + step / 2 + 5,
                       name, 13, "#212121" if colour else "#9e9e9e", "end",
                       bool(colour))
    return 28 + len(rows) * step


GRIDS = {
    "EXP1": [["9", "7", "5", "3", "1"], ["10", "8", "6", "4", "2"]],
    "EXP2": [["9", "7", "5", "3", "1"], ["10", "8", "6", "4", "2"]],
    "SPI": [["8", "7"], ["6", "5"], ["4", "3"], ["2", "1"]],
}


def draw_grid(sheet, x, y, connector, rows):
    """Pin position on a 2-row header, oriented like the M5P pinout."""
    used = {t.split()[0]: colour for t, pins, colour, _, _ in rows if pins}
    for i, line in enumerate(GRIDS[connector]):
        for j, pin in enumerate(line):
            colour = used.get(pin)
            sheet.rect(x + j * 27, y + i * 24, 27, 24, colour or "#fff",
                       "#616161")
            sheet.text(x + j * 27 + 13.5, y + i * 24 + 16, pin, 12,
                       "#fff" if colour else "#9e9e9e", "middle",
                       bool(colour))


def harness_sheet(number, title, stocks):
    sheet = Sheet(number, title,
                  "Left: stock plug, seen on the stock mainboard. Right: "
                  "Manta M5P terminals in the order they sit on the board.")
    left = y = 118
    for stock, targets in stocks:
        start = y
        height = draw_stock(sheet, 40, left + 12, stock, pin_colours(targets))
        for connector, note, rows in targets:
            box = 23 + len(rows) * 23.5
            sheet.rect(990, y, 300, box, "#f5f5f5", "#424242", r=5)
            sheet.text(1000, y + 17, connector, 15, bold=True)
            sheet.text(1282, y + 17, note, 12, "#555", "end")
            for i, (terminal, pins, colour, wire, _) in enumerate(rows):
                ry = y + 23 + i * 23.5 + 10
                sheet.text(1016, ry + 5, terminal, 14,
                           "#212121" if pins else "#9e9e9e", bold=bool(pins))
                if not pins:
                    sheet.text(1282, ry + 5, "leave empty", 12, "#9e9e9e",
                               "end")
                    continue
                name = signal_name(stock, pins[0])
                sheet.line([(620, ry), (1000, ry)], colour,
                           6 if wire.startswith("18") else 4)
                sheet.circle(1003, ry, 6, colour)
                sheet.circle(617, ry, 6, colour)
                sheet.text(600, ry + 5, "%s  %s" % (" + ".join(pins), name),
                           14, anchor="end", bold=True)
                sheet.text(400, ry + 5, stock, 13, "#757575")
                width = len(wire) * 6.4 + 12
                sheet.rect(825 - width / 2, ry - 9, width, 18, "#ffffff")
                sheet.text(825, ry + 4, wire, 12, "#555", "middle")
                sheet.rect(362, ry - 7, 14, 14, "#fff", "#616161")
            if connector in GRIDS:
                draw_grid(sheet, 1304, y, connector, rows)
            y += box + 9
        left = y = max(y, left + 12 + height) + 12
        if stock != stocks[-1][0]:
            sheet.line([(40, y - 9), (1440, y - 9)], "#bdbdbd", 1.5, "6 5")
        assert start < y
    unused = [(s, "%d%s" % (i + 1, "LR"[j] if len(row) == 2 else ""))
              for s, targets in stocks
              for i, row in enumerate(STOCK[s]) for j, n in enumerate(row)
              if "%d%s" % (i + 1, "LR"[j] if len(row) == 2 else "")
              not in pin_colours(targets) and n != "N/C"]
    assert not unused, unused
    assert y < 1022, (title, y)
    sheet.text(40, 1024, "Tick a box when the wire passed the continuity test "
               "from plug to plug and shows no short to its neighbours.",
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
    "E-CON": "#c62828", "X-CON": "#1565c0", "Y-CON": "#2e7d32",
    "ZL": "#6a1b9a", "ZR": "#6a1b9a", "ACC-SENSOR": "#ef6c00",
    "CALIBRATION": "#00838f", "T1": "#6d4c41", "MB-FAN": "#455a64",
    "LIGHT": "#ad1457", "POWER": "#212121", "HOTBED": "#212121",
}


def overview_sheet():
    sheet = Sheet(1, "Overview: which stock plug goes where",
                  "Manta M5P seen from above, orientation as in the "
                  "BIGTREETECH pinout. Grey connectors stay empty.")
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
    sheet.text(lx, ly, "Stock plug", 18, bold=True)
    for stock in ("POWER", "HOTBED", *STOCK):
        ly += 30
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
         "POWER PSU+, 16 AWG"),
        ((795, 295), (1195, 295), BLACK, "24V OUT -", "DCIN GND",
         "POWER PSU-, 16 AWG"),
        ((795, 400), (1195, 400), RED, "CONTROL +", "HB VIN",
         "HOTBED+, 22-24 AWG"),
        ((795, 455), (1195, 455), BLUE, "CONTROL -", "HB PA5",
         "HOTBED-, 22-24 AWG"),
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
            "CHASSIS GND from E-CON 12L and X-CON 5L goes to the earth screw "
            "of the power supply, not to GND of the M5P.",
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
