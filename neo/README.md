# NEO Breakout

A drop-in replacement for the GY-NEO6MV2 GPS board, built around genuine u-blox NEO modules. It was designed for the [OpenBikeSensor](https://www.openbikesensor.org/) Classic, but works anywhere a 3.3 V UART GNSS breakout is needed.

**Status: r0.1 – 5 boards built and working with a NEO-F10N.** See [Known issues](#known-issues) before ordering. The files here are **r0.1a: only the printed labels changed** (see [Labels](#labels)); copper, drills, solder mask, paste and parts are identical to the tested r0.1. No new features are planned for the NEO board: the r0.2 improvements (regulator, reworked backup supply, …) went into the [MAX Breakout](../max).

| Built r0.1 (NEO-F10N, patch antenna) | Back with CR2032 holder |
| --- | --- |
| ![Built board, top](docs/images/photo-front.jpg) | ![Built board, back](docs/images/photo-back.jpg) |
| ![Top](docs/images/board-front.png) | ![Bottom](docs/images/board-back.png) |

## Features

- **Same footprint as the GY-NEO6MV2** (25.7 × 36 mm, header 3V3 · RX · TX · GND, plus BAT).
- **One footprint, several modules:** NEO-6M, NEO-M8N, NEO-M9N, NEO-F10N (u-blox NEO form factor, 12.2 × 16 mm LCC). Hand-solder pads with extended length.
- **Only the NEO-F10N has been tested so far.** The others are expected to fit (same NEO form factor); see [Known issues](#known-issues) for the NEO-M9N.
- **NEO-F10N:** dual-band L1/L5 (GPS, Galileo, BeiDou, QZSS, NavIC), metre-level accuracy in urban areas.
- **Backup supply (V_BCKP)** for hot/warm starts, diode-ORed from:
  - the 3V3 pin,
  - the BAT pin through an on-board LDO (3–5.5 V, e.g. the OBS battery),
  - a coin cell on the back (CR2032 or CR1220 holder),
  - an external cell or supercap on J2.
- **Antenna:** U.FL connector. Passive antennas work as-is; active antennas need L1 (see below).
  With a NEO-F10N, a passive L1 patch and a cheap active L1 antenna also received L5/E5a/B2a, about 10–18 dB weaker than L1. For real dual-band use, take an L1/L5 antenna.
- **Fix LED** driven from TIMEPULSE (can be disabled).
- **M2 mounting holes**, JLCPCB tooling holes.

## Pinout

| Pin | Name | Description |
| --- | --- | --- |
| 1 | 3V3 | Module supply, **3.3 V only** (no regulator in r0.1!) |
| 2 | RX | UART input to the module (3.3 V logic) |
| 3 | TX | UART output from the module |
| 4 | GND | Ground |
| 5 | BAT (r0.1: VB) | Optional backup supply, 3–5.5 V, absolute maximum 6 V (LDO → V_BCKP) |

J2 **CELL+** (r0.1: B+) is **not** the same as BAT: it goes to V_BCKP without a regulator. Connect only a 3 V cell or, with JP4 closed, a supercap – never the OBS battery.

### Labels

| r0.1 | r0.1a | Why |
| --- | --- | --- |
| VB (pin 5) | BAT | Same name and position as on the [MAX Breakout](../max), where VB is the V_BCKP test pad |
| B+ (J2) | CELL+ | Avoids confusion with BAT; no regulator behind it |
| VCC 3.3 V only! | 3V3 max 3.6V, BAT max 6V, CELL 3V | Uses the names printed at the pins |
| – | github.com/Khazuar/gnss-breakouts | Link to this documentation |

Pin 1 keeps the name 3V3 (VIN on the MAX Breakout), because there is no regulator behind it.

Default baud rate: NEO-6M/M8N 9600, NEO-M9N/F10N 38400.

## Solder jumpers and options

| Ref | Label | Default | Purpose |
| --- | --- | --- | --- |
| JP1 | VUSB to GND | open | Close for NEO-6M / M8N (VDD_USB must be tied to GND when USB is unused). Leave **open** for NEO-F10N (pin reserved). For NEO-M9N, check the datasheet. |
| JP2 | LED on | closed | Cut to disable the fix LED. |
| JP3 | CR1220 select | open | No pads of its own: when using the CR1220 holder (BT2), bridge its tab pad to the neighbouring BT1 pad with solder. |
| JP4 | CHG | open | Charges the backup cell from V_BCKP through 1.5 kΩ (~3.0 V). **Close only for rechargeable cells (ML2032/ML1220) or a supercap. Never with CR primary cells!** |
| L1 | (Act Ant) | in JLC BOM | 47 nH RF inductor (Murata LQG18HN47NJ00D, LCSC C162553, JLC Extended part) feeds ~3.1 V from VCC_RF to the antenna. Needed for active antennas; harmless with the usual DC-open passive patch antennas. A passive antenna with a DC path to GND burns R5 (acts as a fuse). Deselect L1 at JLC if you only use passive antennas. |

Test points on the back: RST (short to GND = reset), SB (SAFEBOOT), VBCKP, GND.

### Backup options

| Option | Lasts without power (approx.) | Notes |
| --- | --- | --- |
| CR2032 (JP4 open) | ~10 months | Recommended default. |
| CR1220 (JP3 closed, JP4 open) | ~7 weeks | |
| ML2032 (JP4 closed) | ~10 weeks | Only recharged while powered; not enough for occasional use without BAT. |
| Supercap 0.33 F on J2 (JP4 closed) | ~4 h | Fully charged after ~25 min; enough for a hot start after short stops. |
| BAT from the OBS battery | as long as the battery | Best option if a battery is present. |

Runtimes assume ~30 µA backup current (not yet measured).

## Ordering (JLCPCB)

Download the fabrication files from the [release neo-r0.1a](../../../releases/tag/neo-r0.1a). ([r0.1](../../../releases/tag/r0.1) is the same board with the old labels.) They are built by CI ([`fab.yml`](../.github/workflows/fab.yml)) from the KiCad files; every release has Gerber zip, BOM and CPL for two variants:

| Variant | Assembled by JLC | Hand-soldered |
| --- | --- | --- |
| `standard` | passives, LED, LDO, diodes, U.FL, L1 | NEO module, pin header, coin-cell holder |
| `with-module` | as standard + NEO module (U1) | pin header, coin-cell holder |

Always use the three files of the **same** variant. Both variants are top-side only, so Economic PCBA works.

Step by step:

1. Upload `…_Gerber.zip`. Keep the defaults except:
   - Surface finish: **LeadFree HASL** or **ENIG** (with leaded HASL, Economic PCBA can't be selected).
   - Enable **PCB Assembly** (Economic, top side).
   - Tooling holes: **Added by Customer**.
2. On the next page upload `…_BOM.csv` and `…_CPL.csv`.
3. **L1** (47 nH, antenna bias): only needed for **active** antennas. Deselect it if you only use passive patches. L1 is an Extended part (one-off fee per order); deselected, its pads still get paste and come out tinned – harmless, and handy if you fit it later.
4. `with-module` only – **U1 has no LCSC number on purpose**, choose the module yourself: search for `NEO-` (the BOM comment is prefilled as search term) and filter by manufacturer **u-blox**. Supported: NEO-6M, NEO-M8N, NEO-M9N, NEO-F10N. Stock and prices vary a lot; modules out of stock can often be sourced by JLC ("global sourcing") at a higher price.
5. **Check the placement preview**: orientation of Q1, D1, D2, U2 and especially **J4 (U.FL)** – the CPL contains a correction for JLC's U.FL model; if it still looks off, move/rotate it in the preview so the connector sits on its three pads (signal pad towards U1).

Hand-soldered parts:

| Part | Example | Notes |
| --- | --- | --- |
| Pin header | 1×4 or 1×5, 2.54 mm, right angle | |
| CR2032 holder (BT1) | Keystone 3034 | Generic nickel-plated SMD clips (23 × 15 mm) also fit; tin the tabs first. |
| CR1220 holder (BT2) | Keystone 3000 | Uses the same area as BT1 – fit **one** of them. |

## Firmware

The OBS firmware detects the u-blox module at runtime since [PR #392](https://github.com/openbikesensor/OpenBikeSensorFirmware/pull/392) (firmware v0.23 line): NEO-6M, M8N, M9N and F10N work with the same build. Older firmware releases only support the NEO-6M/M8N (legacy UBX-CFG messages; the NEO-F10N only supports CFG-VALSET).

## Known issues

- **No regulator on 3V3:** 5 V on the 3V3 pin exceeds the module's absolute maximum (also on V_BCKP via D1). Fixed on the [MAX Breakout](../max).
- TIMEPULSE of the NEO-F10N shares its pin with SAFEBOOT_N; boot behaviour with the LED circuit still to be confirmed over more boards.
- Backup current of the NEO-F10N not yet measured.
- **NEO-M9N not tested.** Before using it, check pins 2 (D_SEL), 7 (V_USB, see JP1) and 14 against its integration manual; they differ from the NEO-F10N.

## Rebuilding

The schematic and board are generated by scripts (`scripts/gen_sch.py`, `scripts/gen_pcb.py`, routing with Freerouting via `scripts/route.sh`; `scripts/design.py` is the single source of truth). Fab outputs: `python3 neo/scripts/fab.py` (writes `fab/neo/`, not committed – CI builds them for each push, and for releases tagged `neo-r*`). You can also edit the KiCad files directly; the scripts are not required.

## License

Hardware design files are licensed under the [CERN Open Hardware Licence Version 2 – Strongly Reciprocal](../LICENSE) (CERN-OHL-S-2.0).

This is an independent project and not an official OpenBikeSensor product. u-blox and NEO are trademarks of u-blox AG.
