# Anycubic Kobra 2 Max with a BIGTREETECH Manta M5P

English | [繁體中文](README.zh-Hant.md)

Wiring and Klipper configuration to replace the stock mainboard of the Anycubic Kobra 2 Max with a Manta M5P. All signal
cables are made new and run directly from each component to the M5P. Keep the old cables uncut, and the original board can go back in.

> [!WARNING]
> The wiring and configuration were derived from schematics, the stock firmware settings and published hardware documentation. The
> configuration runs in Klipper's offline mode, but it has **not been tested on a real printer yet**. Follow the
> [bring-up checklist](#bring-up-checklist) step by step. You do this at your own risk.

## What you need

- Manta M5P with a CB1 or CM4
- Four TMC2209 driver modules with heat sinks
- The [connectors and wires](#connectors-and-wires) below
- Crimping tool for XH, PH and Dupont contacts, a tool or vice for the IDC plug, ferrule crimping tool, multimeter
- A mount for the M5P (137.5 x 95 mm). This repository contains no enclosure. Keep the mainboard fan blowing over the drivers

### Connectors and wires

The connectors on the components and on the M5P are all male, so every cable gets a **female plug on both ends**. Nothing has to be soldered
except one splice. Quantities are exact, without spares.

**Component side**

| Female plug | Quantity | For | Contacts |
|:------------|---------:|:----|---------:|
| IDC 2.54, 2x9, with strain relief | 1 | Print head | 18, pressed on |
| PH 2.0 housing, 6 pins | 5 | Motors X, Y, Z left, Z right, extruder | 20 |
| PH 2.0 housing, 7 pins | 1 | Bed accelerometer | 7 |
| PH 2.0 housing, 2 pins | 1 | Nozzle height switch | 2 |
| XH 2.54 housing, 3 pins | 3 | X switch, Y switch, filament sensor | 6 |

**M5P side**

| Part | Quantity | For | Contacts |
|:-----|---------:|:----|---------:|
| XH 2.54 housing, 4 pins | 5 | M1, M2, M3A, M3B, M4 | 20 |
| XH 2.54 housing, 3 pins | 4 | MIN1-MIN4 | 8 |
| XH 2.54 housing, 2 pins | 3 | FAN0, FAN1, TH0 | 5 |
| Dupont housing, 2x5 | 2 | EXP1, EXP2 | 7 |
| Dupont housing, 2x4 | 1 | SPI | 7 |
| Ferrule, 0.5 mm² | 2 | HE0, three ribbon wires each | |
| Ring terminal | 2 | Earth screw of the power supply | |

Female contacts in total: **39 XH, 29 PH, 14 Dupont**.

**Cables**

| Cable | Pieces | Wires | For |
|:------|-------:|------:|:----|
| Ribbon, 18 wires, 1.27 mm pitch, 28 AWG | 1 | 18 | Print head |
| 4 wires, 24 AWG | 5 | 20 | Motors |
| 7 wires, 26 AWG | 1 | 7 | Bed accelerometer |
| 2 wires, 26 AWG | 4 | 8 | X switch, Y switch, filament sensor, nozzle height switch |
| 1 wire, 22 AWG | 1 | 1 | Chassis ground of the X axis |
| Short piece, 26 AWG | 1 | 1 | Splits the print head `GND` to TH0 and EXP1 |

- Measure the length on the old cables, along their full path.
- The print head, the X axis and the bed move. Use highly flexible cable there. Ordinary hook-up wire breaks after a while.
- PH contacts take 24 AWG at most, with insulation up to 1.5 mm. Do not use thicker motor wire.
- The bed thermistor and the mainboard fan have their own leads with XH plugs. They go straight into `TB` and `FAN`.
- `POWER`, `HOTBED` and the thick bed wires stay as they are.

> [!NOTE]
> The type of the motor, switch and height switch plugs was determined from photos, partly of the Kobra 2 Pro. Measure the sockets on your
> printer before you order, from the centre of the first pin to the centre of the last pin:
>
> | Socket | Pins fitted | Expected | Otherwise |
> |:-------|------------:|:---------|:----------|
> | Motors | 4 | 6.0 mm: PH 2.0 | 7.5 mm: XH 2.54 |
> | Motors | 6 | 10.0 mm: PH 2.0 | 12.5 mm: XH 2.54 |
> | X and Y switch | 3 | 5.0 mm: XH 2.54 | 4.0 mm: PH 2.0 |
> | Nozzle height switch | 2 | 2.0 mm: PH 2.0 | 2.5 mm: XH 2.54 |
> | Print head, one row | 9 | 20.3 mm: IDC 2.54 | 16.0 mm: IDC 2.0 |
>
> A motor socket can have six positions with only four pins fitted. Order the housing by the number of positions.

### Which wire goes into which hole

Keep the old cables next to you, uncut. Most plugs can be copied by looking at them.

| Component | What to do |
|:----------|:-----------|
| Motors | Motor hole 1 to M5P hole 1, 3 to 2, 4 to 3 and 6 to 4. Holes 2 and 5 of the motor plug stay empty. Check this against the old plug: if its wires sit in other holes, use those in the same order |
| X switch, filament sensor | Use the same two holes as the old plug. It does not matter which of the two wires is which |
| Y switch | `S` and `G`, printed on its board |
| Nozzle height switch | Two wires, either way round |
| Bed accelerometer | Printed on its board |
| Print head | Pinout and orientation test on [sheet 3](assets/wiring/sheet-3.svg). Do not skip the test |
| Mainboard fan | Compare the polarity with `+` and `-` of `FAN` on the M5P. If it is reversed, swap the two contacts in the plug |
| Chassis ground of the X axis | Follow the wire from X-CON 5L of the old cable to its end |

Holes 1, 3, 4 and 6 come from a photo of the stock cable of a Kobra Neo. They are not confirmed for the Kobra 2 Max, so the old plug decides:

- The motor turns the wrong way: add or remove `!` at `dir_pin`.
- The motor only vibrates: switch the power off and swap the wires in holes 2 and 3 of the M5P plug.
- A socket with six pins is normal. The stock cable uses four of them.
- Make both Z cables identical. The old Z cables also fit `M3A` and `M3B` directly if they are long enough.

Never plug or unplug a motor while the printer is powered. This destroys the driver.

## Hardware support

| Stock hardware | Supported | Notes |
|:---------------|:----------|:------|
| X, Y, extruder motors | yes | |
| Both Z motors | yes | One driver. A timing belt links the lead screws, so `z_tilt` is not possible |
| X, Y switches, filament sensor | yes | |
| Nozzle height switch | yes | Used as Z endstop |
| Inductive probe | yes | Bed mesh, limited to the printed area |
| Hotend, bed, both thermistors | yes | Bed through the stock MOSFET board |
| Part cooling, heat sink and mainboard fan | yes | Mainboard fan always runs |
| Both accelerometers | yes, please verify | Each on its own SPI bus |
| Silicone nozzle wiper | after setup | Measure its position and enter it in `_KOBRA_VARS` |
| Light | optional | Connect a 24V light to `HE1` and uncomment `[output_pin light]` |
| 4.3" stock display | no | Proprietary connection. Use an HDMI or DSI display with KlipperScreen |
| WiFi and USB of the stock board | replaced | Provided by the CB1 or CM4 and the M5P |
| Buzzer | no | Part of the stock mainboard |

## Wiring

Print the **[wiring diagram (PDF, 5 pages A4)](docs/wiring-diagram.pdf)** and tick off each wire while you build it.

| Sheet | Content |
|:------|:--------|
| [1](assets/wiring/sheet-1.svg) | Overview: where each cable goes, and all jumpers |
| [2](assets/wiring/sheet-2.svg) | Power and heated bed |
| [3](assets/wiring/sheet-3.svg) | Print head and extruder motor |
| [4](assets/wiring/sheet-4.svg) | X and Y axis, filament sensor |
| [5](assets/wiring/sheet-5.svg) | Z motors, bed sensors, mainboard fan |

![Overview](assets/wiring/sheet-1.svg)

`4L` means row 4, left column of the print head connector, seen into the header with the key notch on the left. The plug is the mirror image of
the header. In the ribbon, neighbouring wires alternate between the two columns.

### Direction of the PH and XH plugs

Sheets 3 to 5 show both plugs of each cable with all their holes. Hold the plug with the **wires towards you** and the **ribs on the left**. The
holes are then in the same order as in the drawing, from top to bottom. Seen from the other side, the order is mirrored.

| M5P plug | Hole 1 (top) | Hole 2 | Hole 3 | Hole 4 | Notches on the board |
|:---------|:-------------|:-------|:-------|:-------|:---------------------|
| M1, M2, M3A, M3B, M4 | motor hole 1 | motor hole 3 | motor hole 4 | motor hole 6 | left |
| MIN1-MIN4 | empty | GND | signal | | right |
| FAN0, FAN | - | + | | | right |
| FAN1 | - | empty | | | right |
| TH0, TB | signal | GND | | | top |

The hole numbers are counted from the top in this position. They are not the numbers moulded into some housings.
The ribs of the plug go into the notches of the socket. "Notches on the board" refers to the board oriented as on sheet 1, where white marks show
them. `EXP1`, `EXP2` and `SPI` have two rows of holes: the wires carry the hole number, and the small grid next to them shows where that hole is.

The order `V`, `G`, `S` of the Y switch comes from a photo of the Kobra 2 Pro, so compare it with the print on your board. For the bed
accelerometer, follow the print on its board.

### Three things that can destroy hardware

1. **The bed must stay on the external MOSFET board.** It draws about 17 A and `HB` is rated for 10 A. The two thin wires from the stock
   `HOTBED` terminal lead to the `CONTROL` input of that board, and only those go to `HB`. If your wires lead to the bed itself, fit an external
   MOSFET first.
2. **Both `VFAN0` and `VFAN1` jumpers must be on `VBB` (24V).** The print head shares one 24V wire for both fans and the probe. If the jumpers
   differ, 24V can flow back into the 5V or 12V rail.
3. **Measure `LEVEL` before you connect it.** The inductive sensor runs on 24V. The print head board should reduce its signal to logic level, but
   no schematic is available. `PC12` tolerates 5V at most.

## Configuration

1. Build Klipper for `STM32G0B1`, `8KiB bootloader`, `8 MHz crystal`, `USB (on PA11/PA12)`. Copy `out/klipper.bin` as `firmware.bin` to a FAT32
   SD card, insert it into the MCU card slot of the M5P and power on.
2. Copy [printer.cfg](config/printer.cfg) and [macros.cfg](config/macros.cfg) next to `mainsail.cfg`.
3. Enter your `serial` in `printer.cfg`.
4. Read the resistor marking on your TMC2209 modules. `R110` is configured. For `R075` change all four `sense_resistor` values to `0.075`. A
   wrong value changes the real motor current by more than a quarter.
5. Add the start and end G-code from the top of [macros.cfg](config/macros.cfg) to your slicer.

The motor currents are deliberately lower than in KobraOS (X 1.4, Y 1.9, Z 1.8, extruder 0.8 A). If a motor skips steps, raise its `run_current`
in steps of 0.1 A and cool the drivers.

After changing pins, run `python3 tools/wiring.py`. It checks `printer.cfg` against the wiring and redraws the diagram.

## Bring-up checklist

Stop at the first step that fails. Unplug the printer for every change to the wiring.

**1. Wires, power off, plugs not yet connected to the M5P**

- [ ] The print head passed the orientation test on sheet 3
- [ ] Continuity from end to end for each wire, no short to a neighbour
- [ ] Plug the cables in at the components, then measure the following at the M5P end
- [ ] `H+` to `H-`: about 10 Ω
- [ ] `T0` to `GND` and the bed thermistor plug: about 100 kΩ at 25 °C
- [ ] Motor plugs: a few Ω between `1A` and `1B` and between `2A` and `2B`, open between `1A` and `2A`
- [ ] 24V and GND of every plug: no short

**2. Board only**

- [ ] Jumpers set as on sheet 1
- [ ] Connect only `DCIN`, check polarity, power on
- [ ] EXP1 pin 9 to pin 10: 5V. FAN0 `+` to GND: 24V. SPI header pin 1 to pin 2: 5V
- [ ] Klipper connects to the MCU

**3. Print head and sensors, motor plugs M1-M4 not connected**

- [ ] Connect everything else except `LEVEL`. Measure `LEVEL` to `GND` with and without metal below the sensor. Connect it only if it never
      exceeds 5V
- [ ] `QUERY_PROBE`: `open`, and `TRIGGERED` with metal below the sensor
- [ ] `QUERY_ENDSTOPS`: X, Y and Z `open`, and `TRIGGERED` while you press each switch by hand
- [ ] Filament sensor changes when you insert filament
- [ ] Both thermistors show room temperature

If `QUERY_PROBE` is inverted, change `pin: PC12` to `pin: !PC12`. Never home Z while the Z switch or the probe behaves differently.

**4. Motors**

- [ ] Move the head to the middle by hand, then `STEPPER_BUZZ STEPPER=stepper_x`, likewise `stepper_y`, `stepper_z` and `extruder`
- [ ] The first movement of each buzz goes: X head to the right, Y bed to the front, Z up. Otherwise add or remove `!` at `dir_pin`
- [ ] Both Z motors turn in the same direction
- [ ] `G28 X`, then `G28 Y`, with a hand on the power switch
- [ ] `G28 Z`: the nozzle must be centred above the height switch. Otherwise correct `home_xy_position`. Press the switch by hand during the
      first attempt to see the axis stop

**5. Heaters**

- [ ] Set the hotend to 50 °C, then the bed to 40 °C. Only the heated part gets warm
- [ ] The heat sink fan starts at 50 °C, `M106 S255` starts the part cooling fan
- [ ] `PID_CALIBRATE HEATER=extruder TARGET=220`, `SAVE_CONFIG`
- [ ] `PID_CALIBRATE HEATER=heater_bed TARGET=60`, `SAVE_CONFIG`
- [ ] After ten minutes at 60 °C, the wires at `HB` and `DCIN` are not hot

**6. Calibration**

- [ ] `CALIBRATE_Z`, paper test, `ACCEPT`, `SAVE_CONFIG`
- [ ] `CALIBRATE_PROBE`, paper test, `ACCEPT`, `SAVE_CONFIG`
- [ ] `BED_MESH_CALIBRATE`
- [ ] `CHECK_ACCELEROMETERS`: about 9800 mm/s² in total for each sensor
- [ ] `CALIBRATE_SHAPER`, `SAVE_CONFIG`, then raise `max_accel` to the suggested value or less
- [ ] [Extruder rotation distance](https://www.klipper3d.org/Rotation_Distance.html#calibrating-rotation_distance-on-extruders)

Use the `CALIBRATE_` macros instead of the plain Klipper commands. After homing, the nozzle is above the height switch and not above the bed.

## Troubleshooting: `Invalid lis2dw id`

Klipper expects the ID `44`. `0` or `ff` usually means a missing or swapped wire. Any other value means that the sensor answers, but the reply is
damaged by interference. The print head cable is prone to this, because `LEVEL` runs directly between `SCLK` and `MOSI`. That is why each
sensor has its own SPI bus here and runs at 1 MHz, like in the stock firmware.

If the error appears for the print head, try this in order:

1. Set `spi_speed: 500000` in `[lis2dw head]`.
2. Split the ribbon as late as possible, so that the loose ends at the M5P stay short.
3. Put a 47 Ω resistor into `SCLK` at the M5P end.
4. Unplug `LEVEL` from EXP2 pin 7 only for the measurement, and do not home Z or probe meanwhile.

## Sources

- [codexnovus](https://github.com/codexnovus/reverse-engineering-the-kobra2-pro): stock connector pinouts, redrawn in the wiring diagram
  ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- [Kobra 2 Max Insights](https://1coderookie.github.io/Kobra2MaxInsights/): hardware details and stock firmware settings
- [BIGTREETECH](https://github.com/bigtreetech/Manta-M5P): M5P schematic, pinout and manual

## License

[MIT](LICENSE). This project is not affiliated with Anycubic or BIGTREETECH. Product names are trademarks of their owners.
