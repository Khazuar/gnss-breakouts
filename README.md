# GNSS Breakouts

Small breakout boards for genuine u-blox GNSS modules, with a proper backup supply for fast hot and warm starts. Designed for the [OpenBikeSensor](https://www.openbikesensor.org/) Classic, but usable wherever a UART GNSS breakout is needed. Both boards share the width and header position of the common GY-NEO6MV2 board.

| | [NEO Breakout](neo) | [MAX Breakout](max) |
| --- | --- | --- |
| | [![NEO Breakout](neo/docs/images/board-front.png)](neo) | [![MAX Breakout](max/docs/images/board-front.png)](max) |
| **Status** | r0.1, built and working (r0.1a: new labels only) | r0.2-rc1, **not yet built or tested** |
| **Modules** | NEO-6M, NEO-M8N, NEO-M9N, NEO-F10N | MAX-M10S, MAX-F10S |
| **Supply** | 3.3 V only | 3.3–6 V (regulator on board) |
| **Header** | 3V3 · RX · TX · GND · BAT | VIN · RX · TX · GND · BAT |
| **Backup** | coin cell, supercap, external battery (BAT pin) | coin cell, supercap, external battery (BAT pin) |
| **Size** | 25.7 × 36 mm | 25.7 × 31 mm |
| **JLCPCB assembly** | with or without module | complete, including module |

**Which one?** For now the NEO Breakout, because it is tested. It is also the one to pick if you want to solder the module yourself. The MAX Breakout is the successor, once the first boards have proven themselves.

## Downloads

Fabrication files (Gerber zip, BOM, CPL) are attached to the [releases](../../releases). Each board has its own releases: `neo-r*` and `max-r*` (the first NEO release is tagged just `r0.1`). Tags ending in `-rc…` are untested release candidates. How to order is described in the README of each board.

## Repository layout

```
neo/    NEO Breakout: KiCad 7 project, scripts/, docs/, README
max/    MAX Breakout: KiCad 7 project, scripts/, docs/, README
.github/workflows/    CI: builds the JLCPCB files for both boards
```

## Firmware

The OBS firmware detects the u-blox module at runtime since [PR #392](https://github.com/openbikesensor/OpenBikeSensorFirmware/pull/392).

## License

Hardware design files are licensed under the [CERN Open Hardware Licence Version 2 – Strongly Reciprocal](LICENSE) (CERN-OHL-S-2.0).

This is an independent project, not affiliated with u-blox AG or the OpenBikeSensor project. u-blox, NEO and MAX are used only to name the compatible modules; trademarks belong to their owners.
