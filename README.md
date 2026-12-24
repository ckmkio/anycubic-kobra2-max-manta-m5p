# Anycubic Kobra 2 Max with a BIGTREETECH Manta M5P

Wiring and Klipper configuration to replace the stock mainboard of the Anycubic Kobra 2 Max with a Manta M5P. The stock harness stays intact:
you build adapters, so the original board can go back in at any time.

> [!WARNING]
> The wiring and configuration were derived from schematics, the stock firmware settings and published hardware documentation. The
> configuration runs in Klipper's offline mode, but it has **not been tested on a real printer yet**. Follow the
> [bring-up checklist](#bring-up-checklist) step by step. You do this at your own risk.

## What you need

- Manta M5P with a CB1 or CM4
- Four TMC2209 driver modules with heat sinks
- PHB 2.0 connectors with 24 and 14 pins, XH 2.54 and PH 2.0 connectors, Dupont housings (2x5, 2x5, 2x4), ferrules
- Crimping tool and multimeter
- A mount for the M5P (137.5 x 95 mm). This repository contains no enclosure. Keep the mainboard fan blowing over the drivers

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
| LIGHT header | optional | Uncomment `[output_pin light]` |
| 4.3" stock display | no | Proprietary connection. Use an HDMI or DSI display with KlipperScreen |
| WiFi and USB of the stock board | replaced | Provided by the CB1 or CM4 and the M5P |
| Buzzer | no | Part of the stock mainboard |

## Wiring

Print the **[wiring diagram (PDF, 5 pages A4)](docs/wiring-diagram.pdf)** and tick off each wire while you build it.

| Sheet | Content |
|:------|:--------|
| [1](assets/wiring/sheet-1.svg) | Overview: where each stock plug goes, and all jumpers |
| [2](assets/wiring/sheet-2.svg) | Power and heated bed |
| [3](assets/wiring/sheet-3.svg) | E-CON: print head |
| [4](assets/wiring/sheet-4.svg) | X-CON and Y-CON |
| [5](assets/wiring/sheet-5.svg) | Z motors, bed sensors, mainboard fan, light |

![Overview](assets/wiring/sheet-1.svg)

`4L` means row 4, left column of a two-row connector, seen on the stock mainboard with the locking side on the right. A plug seen from its wire
side is mirrored, so identify the first pin with a multimeter.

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

- [ ] Continuity from plug to plug for each wire, no short to a neighbour
- [ ] E-CON `H+` to `H-`: about 10 Ω
- [ ] E-CON `T0` to `GND` and T1 plug: about 100 kΩ at 25 °C
- [ ] Motors: a few Ω between `A1` and `A2` and between `B1` and `B2`, open between `A1` and `B1`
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
2. Shorten the adapter and twist `SCLK` with a GND wire.
3. Put a 47 Ω resistor into `SCLK` at the M5P end.
4. Unplug `LEVEL` from EXP2 pin 7 only for the measurement, and do not home Z or probe meanwhile.

## Sources

- [codexnovus](https://github.com/codexnovus/reverse-engineering-the-kobra2-pro): stock connector pinouts, redrawn in the wiring diagram
  ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- [Kobra 2 Max Insights](https://1coderookie.github.io/Kobra2MaxInsights/): hardware details and stock firmware settings
- [BIGTREETECH](https://github.com/bigtreetech/Manta-M5P): M5P schematic, pinout and manual

## License

[MIT](LICENSE). This project is not affiliated with Anycubic or BIGTREETECH. Product names are trademarks of their owners.
