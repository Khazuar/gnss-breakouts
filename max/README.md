# MAX Breakout (r0.2, first MAX revision)

Successor of the [NEO Breakout r0.1](../neo), built around the u-blox **MAX** form factor
(9.7 × 10.1 mm LCC): **MAX-M10S** (same module as the OpenBikeSensor Pro, can be assembled by JLCPCB,
LCSC C4153167) or **MAX-F10S** (L1/L5, identical pinout). Same width, header position and upper mounting hole
position as the GY-NEO6MV2 / NEO Breakout r0.1.

**Status: designed and routed, DRC clean – not yet built or tested.** There is only a release candidate, [max-r0.2-rc1](../../../releases/tag/max-r0.2-rc1). Order a small batch first; test progress is tracked in [#14](../../../issues/14).

| Top | Bottom |
| --- | --- |
| ![Top](docs/images/board-front.png) | ![Bottom](docs/images/board-back.png) |

## What changed compared to NEO r0.1

| r0.2 issue | Implementation |
| --- | --- |
| VCC input 3.3–5 V with LDO | `VIN` (3.3–6 V) → U2 XC6206P332MR → `3V3` (VCC + V_IO). At 3.3 V input the module gets ~3.2 V (still in range). No bypass jumper (a bridged jumper plus 5 V would kill the module). |
| Header like GY-NEO6MV2 | J1 = **VIN · RX · TX · GND**, plus the optional pin 5 **BAT** in the same place as on the NEO Breakout (labelled VB on r0.1). It is the same net as J2. |
| New backup supply | See [Backup supply](#backup-supply-v_bckp). Supercap is charged from VIN; external battery J2 and supercap share a second LDO; coin cell has its own diode. Nothing but the supercap is ever charged. |
| Remove CR1220 holder | Removed. |
| Rotate CR2032 holder 180° | Done (Keystone 3034 footprint with a 10 mm centre pad). **No through-hole joints anywhere near the cell**: both sides of the holder are free, the THT parts are only in the top header row and the bottom row. No tracks and no signal vias under the cell (only tented GND vias; the underside of the cell is GND). |
| Antenna supply on/off | L1 (47 nH) and R5 are always assembled. **JP1 "ANT"** (bridged by default) switches VCC_RF to the antenna: leave it for active antennas and the usual DC-open passive patches, cut it for passive antennas with a DC short. JP1 is in the DC supply path (behind R5/C6/L1), not in the RF path. |
| RF path | RF_IN → U.FL is a straight 0.8 mm line, 3.6 mm from pad to pad. L1 sits at a right angle with its pad on the line (no stub), GND vias on both sides. |
| Module position | Module body 2.5 mm from the board edge, so depanelling forces don't reach its solder joints (JLC's assembly terms also ask for 2.5 mm). |
| Board length | 31 mm instead of 36 mm (width unchanged at 25.7 mm). Limited by the coin-cell holder (23.2 mm) between the two pin rows. The lower mounting hole moves with the edge: centres at (2.5, 2.5) and (23.2, 28.5) mm from the top left corner. |
| Fix LED | Unchanged circuit (2N7002, TIMEPULSE is shared with SAFEBOOT_N), now fed from VIN through JP2 "LED". |

## Pinout

| J1 | Name | Description |
| --- | --- | --- |
| 1 | VIN | 3.3–6 V (LDO on board). Below about 3.4 V the LDO no longer regulates and just passes the input on, minus a small drop. The module needs at least 2.7 V behind it (I/O supply). |
| 2 | RX | UART input to the module (3.3 V logic; 1 kΩ series resistor limits the current from 5 V adapters) |
| 3 | TX | UART output from the module (3.3 V logic) |
| 4 | GND | Ground |
| 5 | BAT | Optional, same net as J2 "BAT" +: external backup battery 3–6 V. Leave it open if the host board has only four holes. Connect a battery to pin 5 **or** J2, never one to each. |

Bottom row (optional, hand-soldered):

| Ref | Pins | Use |
| --- | --- | --- |
| J2 "BAT" | GND, + (+ is the square pad on the right) | External backup battery 3–6 V (OBS battery, 3–4 NiMH, …). Never charged. |
| J3 "SCAP" | + , GND, GND | Supercap, 5.5 V type, e.g. 0.33 F. Pin 1 = +, minus on pin 2 (2.54 mm pitch) or pin 3 (5.08 mm pitch). Charged from VIN through D5 + 100 Ω. |

Test pads: RST (short to GND = reset) on the front next to the module; SB (SAFEBOOT_N), VB (V_BCKP) and GND on the back.

`LNA_EN` (pin 13) is not used: it follows the receiver state (high while running, low in standby), its polarity is fixed
and it also controls the internal LNA, so it cannot switch the antenna supply off while the receiver is running.

Default baud rate: 38400 (MAX-M10S and MAX-F10S).

## Backup supply (V_BCKP)

```
VIN ───────D5───R2───┬── supercap (J3)
                     │
                     └──D4a───────┐
                                  ├── U3 (3.3 V) ──D1a────┐
battery (J2/J1.5) ──────D4b───────┘                       │
3V3 ───────────────────────────────────────────────D1b────┼── V_BCKP
                                                          │
CR2032 (BT1) ──────────────────────────────────────D2─────┘
```

Every diode conducts from left to right only. D4a/D4b and D1a/D1b are the two halves of a BAV70 each. The supercap is
charged through D5 and R2 and feeds U3 only through D4a.

All diodes are BAV70 (one part type, four times). While VIN is present, V_BCKP comes from 3V3; without
VIN, from the supercap/battery through U3, and only when those are empty from the coin cell.

| Option | Lasts without power (approx.) | Notes |
| --- | --- | --- |
| CR2032 | ~10 months | Own diode, no LDO in its path (keeps ~0.5 V more headroom and the LDO quiescent current away from the cell). |
| Supercap 0.33 F, VIN 5 V | ~6 h | Charged to ~4.6 V in a few minutes (τ = 33 s). |
| Supercap 0.33 F, VIN 3.3 V | ~1.5 h | Only charges to ~2.9 V. |
| Battery on J2 or J1 pin 5 | as long as the battery | Best option if a battery is present. Needs at least 3 V: D4 and D1 drop about 0.45 V each, and V_BCKP must stay above 1.65 V. |

Runtimes assume ~30 µA backup current (MAX-F10S data sheet: 28 µA typ.; not measured yet).

**Why the coin cell is not simply paralleled with J2 in front of U3:** an external battery with a higher
voltage (e.g. a Li-ion cell at 4.2 V) would then charge the CR2032, which must never happen. Its own
diode costs nothing extra (BAV70 is used anyway) and keeps the cell out of the LDO path.

## Ordering (JLCPCB)

One variant: JLC assembles everything on the top side **including the MAX module**. Hand-soldered are only the
pin headers and the coin-cell holder.

- Files: take Gerber zip, BOM and CPL from the [release candidate max-r0.2-rc1](../../../releases/tag/max-r0.2-rc1), all three from the same
  release. CI builds them for tags `max-r*`; `python3 max/scripts/fab.py` writes the same files to `fab/max/`.
- The BOM contains the **MAX-M10S** (C4153167). For a **MAX-F10S**, swap the part on the JLC BOM page (or let JLC source it).
- Extended parts: MAX-M10S, U.FL J4 (C88374) and L1 (C162553). Everything else is Basic.
- There is no variant without the module: the MAX form factor is hard to solder by hand. If you want one anyway,
  deselect U1 on the JLC BOM page; its pads still get solder paste.

## Rebuilding

```
cd max
python3 scripts/gen_sch.py                         # schematic from scripts/design.py
FREEROUTING_JAR=/path/to/freerouting-1.9.0.jar scripts/route.sh   # place + scripted routes, autoroute leftovers, pour, DRC, render
python3 scripts/fab.py                             # Gerber / BOM / CPL
```

## Before ordering: please check

- **U1 rotation in the JLC preview** (CPL says 270°; JLC's MAX model may use a different zero orientation).
- **Supercap pin pitch** of the part you want to use (J3 offers 2.54 and 5.08 mm).
- Fit of the rotated CR2032 holder in the OBS housing.
- Solder the coin-cell holder **before** the pin header: its upper tab is 1.2 mm from the header joints.
