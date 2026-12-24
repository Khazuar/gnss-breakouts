"""Single source of truth for the MAX Breakout: components, values, footprints, LCSC numbers, pin->net mapping.

Used by both the schematic generator and the PCB generator, so they cannot disagree.

Power concept (r0.2, first MAX revision):
  VIN (3.3-6 V) --U2 LDO--> 3V3 (VCC, V_IO)
  VIN --D5--R2--> SCAP (optional supercap on J3, charged from VIN)
  SCAP, VBAT (J2 or J1 pin 5: OBS battery, NiMH, ...) --D4--> VBIN2 --U3 LDO--> VB_LDO
  3V3, VB_LDO --D1--> V_BCKP <--D2-- coin cell BT1 (own diode, never charged)
"""

NC = None

COMPONENTS = [
    # --- GNSS module ---
    dict(ref='U1', sym='RF_GPS:MAX-M10S', value='MAX-M10S / MAX-F10S',
         fp='RF_GPS:ublox_MAX', lcsc='C4153167', jlc=True, side='F', bom='MAX-M10S-00B',
         pins={'1': 'GND', '2': 'TXD', '3': 'RXD_M', '4': 'TIMEPULSE', '5': NC, '6': 'VB', '7': '3V3',
               '8': '3V3', '9': 'RESET', '10': 'GND', '11': 'RF_IN', '12': 'GND', '13': NC,
               '14': 'VCC_RF', '15': NC, '16': NC, '17': NC, '18': 'SAFEBOOT'},
         note='VIO_SEL (15) open = 3.3 V I/O. MAX-F10S has the same pinout (swap the part when ordering).'),
    # --- host connector: same order as GY-NEO6MV2 (VCC RX TX GND), BAT behind GND like VB on the NEO Breakout ---
    dict(ref='J1', sym='Connector_Generic:Conn_01x05', value='VIN RX TX GND BAT',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical', lcsc='', jlc=False, side='F',
         pins={'1': 'VIN', '2': 'RX_IN', '3': 'TXD', '4': 'GND', '5': 'VBAT'}, note='Hand solder. Pin 5 (BAT) is optional and the same net as J2'),
    dict(ref='R1', sym='Device:R', value='1k', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C21190', jlc=True, side='F',
         pins={'1': 'RX_IN', '2': 'RXD_M'}, note='Protects RX input (5 V adapters)'),
    # --- main supply ---
    dict(ref='U2', sym='Regulator_Linear:XC6206PxxxMR', value='XC6206P332MR', fp='Package_TO_SOT_SMD:SOT-23',
         lcsc='C5446', jlc=True, side='F', pins={'1': 'GND', '2': '3V3', '3': 'VIN'}, note='VIN 3.3-6 V -> 3V3'),
    dict(ref='C7', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VIN', '2': 'GND'}, note='LDO input'),
    dict(ref='C1', sym='Device:C', value='10u', fp='Capacitor_SMD:C_0805_2012Metric', lcsc='C15850', jlc=True, side='F',
         pins={'1': '3V3', '2': 'GND'}, note='LDO output'),
    dict(ref='C2', sym='Device:C', value='100n', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C14663', jlc=True, side='F',
         pins={'1': '3V3', '2': 'GND'}, note='at VCC/V_IO'),
    # --- supercap: charged from VIN ---
    dict(ref='D5', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': 'VIN', '2': 'VIN', '3': 'VCHG'}, note='Supercap charge diode (both halves in parallel), blocks back-feeding VIN'),
    dict(ref='R2', sym='Device:R', value='100R', fp='Resistor_SMD:R_0805_2012Metric', lcsc='C17408', jlc=True, side='F',
         pins={'1': 'VCHG', '2': 'SCAP'}, note='Supercap charge current limit (~45 mA peak at 5 V)'),
    dict(ref='J3', sym='Connector_Generic:Conn_01x03', value='Supercap (optional)',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical', lcsc='', jlc=False, side='F',
         pins={'1': 'SCAP', '2': 'GND', '3': 'GND'}, note='DNP. + on pin 1, - on pin 2 (2.54 mm) or pin 3 (5.08 mm pitch)'),
    # --- external battery ---
    dict(ref='J2', sym='Connector_Generic:Conn_01x02', value='Ext. battery (optional)',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', lcsc='', jlc=False, side='F',
         pins={'1': 'VBAT', '2': 'GND'}, note='DNP. 2.2-6 V: OBS battery, 2-4 NiMH, ...'),
    # --- backup LDO: supercap OR battery ---
    dict(ref='D4', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': 'SCAP', '2': 'VBAT', '3': 'VBIN2'}, note='OR: supercap / battery -> backup LDO (no cross-charging)'),
    dict(ref='C4', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VBIN2', '2': 'GND'}, note=''),
    dict(ref='U3', sym='Regulator_Linear:XC6206PxxxMR', value='XC6206P332MR', fp='Package_TO_SOT_SMD:SOT-23',
         lcsc='C5446', jlc=True, side='F', pins={'1': 'GND', '2': 'VB_LDO', '3': 'VBIN2'}, note='Low-Iq LDO for V_BCKP'),
    dict(ref='C5', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VB_LDO', '2': 'GND'}, note=''),
    # --- V_BCKP diode OR ---
    dict(ref='D1', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': 'VB_LDO', '2': '3V3', '3': 'VB'}, note='OR: 3V3 / backup LDO -> V_BCKP'),
    dict(ref='D2', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': 'VCOIN', '2': 'VCOIN', '3': 'VB'}, note='Coin cell -> V_BCKP (both halves in parallel)'),
    dict(ref='C3', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VB', '2': 'GND'}, note='V_BCKP buffer'),
    dict(ref='BT1', sym='Device:Battery_Cell', value='CR2032 (optional)', fp='MAX_Breakout:CR2032_Keystone3034_SmallCenter',
         lcsc='', jlc=False, side='B', pins={'1': 'VCOIN', '2': 'GND'}, note='DNP, bottom, hand solder. Opening at the left edge seen from the front (right edge seen from the back).'),
    # --- antenna ---
    dict(ref='J4', sym='Connector:Conn_Coaxial', value='U.FL', fp='Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',
         lcsc='C88374', jlc=True, side='F', pins={'1': 'RF_IN', '2': 'GND'}, note=''),
    dict(ref='JP1', sym='Jumper:SolderJumper_2_Bridged', value='ANT PWR', fp='Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm',
         lcsc='', jlc=False, side='F', pins={'1': 'VCC_RF', '2': 'VRF_SW'},
         note='Closed = antenna supply on (active antennas). Cut for passive antennas with a DC short.'),
    dict(ref='R5', sym='Device:R', value='10R', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C22859', jlc=True, side='F',
         pins={'1': 'VRF_SW', '2': 'ANT_BIAS'}, note='Antenna supply current limiter'),
    dict(ref='L1', sym='Device:L', value='47nH', fp='Inductor_SMD:L_0603_1608Metric', lcsc='C162553', jlc=True, side='F',
         pins={'1': 'ANT_BIAS', '2': 'RF_IN'}, note='Bias-T, Murata LQG18HN47NJ00D (JLC extended)'),
    dict(ref='C6', sym='Device:C', value='10n', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C57112', jlc=True, side='F',
         pins={'1': 'ANT_BIAS', '2': 'GND'}, note='Antenna supply filter'),
    # --- fix LED on TIMEPULSE (via MOSFET: TIMEPULSE shares SAFEBOOT_N, must not be loaded) ---
    dict(ref='Q1', sym='Transistor_FET:2N7002', value='2N7002', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C8545', jlc=True, side='F',
         pins={'1': 'TIMEPULSE', '2': 'GND', '3': 'LED_K'}, note=''),
    dict(ref='D3', sym='Device:LED', value='LED red', fp='LED_SMD:LED_0603_1608Metric', lcsc='C2286', jlc=True, side='F',
         pins={'1': 'LED_K', '2': 'LED_A'}, note='Timepulse / fix'),
    dict(ref='R4', sym='Device:R', value='1k', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C21190', jlc=True, side='F',
         pins={'1': 'LED_PWR', '2': 'LED_A'}, note=''),
    dict(ref='JP2', sym='Jumper:SolderJumper_2_Bridged', value='LED on', fp='Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm',
         lcsc='', jlc=False, side='F', pins={'1': 'VIN', '2': 'LED_PWR'}, note='Cut = LED off. LED runs from VIN (1-4 mA)'),
    # --- test pads (bottom, SMD: nothing in the way of the coin cell) ---
    dict(ref='TP1', sym='Connector:TestPoint', value='SAFEBOOT', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'SAFEBOOT'}, note=''),
    dict(ref='TP2', sym='Connector:TestPoint', value='RESET', fp='TestPoint:TestPoint_Pad_D1.0mm', lcsc='', jlc=False, side='F',
         pins={'1': 'RESET'}, note='Short to GND = reset'),
    dict(ref='TP4', sym='Connector:TestPoint', value='VB', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'VB'}, note='Measure backup voltage'),
    dict(ref='TP5', sym='Connector:TestPoint', value='GND', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'GND'}, note=''),
]

# nets that need a PWR_FLAG for ERC (driven only by passive pins)
PWR_FLAGS = ['VIN', 'GND', 'VB', 'VBAT', 'SCAP', 'VCOIN']


def nets():
    n = {}
    for c in COMPONENTS:
        for p, net in c['pins'].items():
            if net:
                n.setdefault(net, []).append((c['ref'], p))
    return n


if __name__ == '__main__':
    for k, v in sorted(nets().items()):
        print(f'{k:10s} {v}')
