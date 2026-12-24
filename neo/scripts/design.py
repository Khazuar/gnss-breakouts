"""Single source of truth: components, values, footprints, LCSC numbers, pin->net mapping.

Used by both the schematic generator and the PCB generator, so they cannot disagree.
"""

# (ref, symbol, value, footprint, lcsc, jlc(assemble by JLC?), side, {pin: net}, description)
NC = None

COMPONENTS = [
    # --- GNSS module (hand soldered) ---
    dict(ref='U1', sym='RF_GPS:NEO-M8N', value='NEO-M8N / NEO-F10N / NEO-6M',
         fp='NEO_Breakout:ublox_NEO_HandSolder', lcsc='', jlc=False, side='F',
         opt='module', bom='NEO-', assy_lcsc='', pins={'1': 'SAFEBOOT', '2': NC, '3': 'TIMEPULSE', '4': NC, '5': NC, '6': NC, '7': 'VDD_USB',
               '8': 'RESET', '9': 'VCC_RF', '10': 'GND', '11': 'RF_IN', '12': 'GND', '13': 'GND',
               '14': NC, '15': NC, '16': NC, '17': NC, '18': NC, '19': NC, '20': 'TXD',
               '21': 'RXD_M', '22': 'VB', '23': '3V3', '24': 'GND'},
         note='Hand solder'),
    # --- host connector: same order as GY-NEO6MV2 (VCC RX TX GND) + BAT (backup supply through U2) ---
    dict(ref='J1', sym='Connector_Generic:Conn_01x05', value='3V3 RX TX GND BAT',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical', lcsc='', jlc=False, side='F',
         pins={'1': '3V3', '2': 'RX_IN', '3': 'TXD', '4': 'GND', '5': 'VBIN'}, note='Right-angle header, hand solder'),
    dict(ref='R1', sym='Device:R', value='1k', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C21190', jlc=True, side='F',
         pins={'1': 'RX_IN', '2': 'RXD_M'}, note='Protects RX input (5 V adapters)'),
    dict(ref='C1', sym='Device:C', value='10u', fp='Capacitor_SMD:C_0805_2012Metric', lcsc='C15850', jlc=True, side='F',
         pins={'1': '3V3', '2': 'GND'}, note=''),
    dict(ref='C2', sym='Device:C', value='100n', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C14663', jlc=True, side='F',
         pins={'1': '3V3', '2': 'GND'}, note=''),
    # --- backup supply: diode-OR into VB ---
    dict(ref='U2', sym='Regulator_Linear:XC6206PxxxMR', value='XC6206P332MR', fp='Package_TO_SOT_SMD:SOT-23',
         lcsc='C5446', jlc=True, side='F', pins={'1': 'GND', '2': 'VB_LDO', '3': 'VBIN'}, note='Low-Iq LDO for V_BCKP input'),
    dict(ref='C4', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VBIN', '2': 'GND'}, note=''),
    dict(ref='C5', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VB_LDO', '2': 'GND'}, note=''),
    dict(ref='D1', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': '3V3', '2': 'VB_LDO', '3': 'VB'}, note='OR: VCC / LDO -> VB'),
    dict(ref='D2', sym='Diode:BAV70', value='BAV70', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C68978', jlc=True, side='F',
         pins={'1': 'VCOIN', '2': 'VCOIN', '3': 'VB'}, note='Battery -> VB (both diodes in parallel)'),
    dict(ref='R2', sym='Device:R', value='1.5k', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C22843', jlc=True, side='F',
         pins={'1': 'VB', '2': 'VCHG'}, note='Charge resistor for ML cell / supercap (ML1220: >1.2k)'),
    dict(ref='C3', sym='Device:C', value='1u', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C15849', jlc=True, side='F',
         pins={'1': 'VB', '2': 'GND'}, note='V_BCKP buffer'),
    dict(ref='JP4', sym='Jumper:SolderJumper_2_Open', value='CHG', fp='Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
         lcsc='', jlc=False, side='F', pins={'1': 'VCHG', '2': 'VCOIN'}, note='Close ONLY with rechargeable cell (ML2032/ML1220) or supercap'),
    dict(ref='J2', sym='Connector_Generic:Conn_01x02', value='Coin cell ext. (optional)',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', lcsc='', jlc=False, side='F',
         pins={'1': 'VCOIN', '2': 'GND'}, note='DNP, wire to battery holder'),
    dict(ref='BT1', sym='Device:Battery_Cell', value='CR2032 (optional)', fp='NEO_Breakout:CR2032_Keystone3034_SharedCenter',
         lcsc='', jlc=False, side='B', pins={'1': 'VCOIN', '2': 'GND'}, note='DNP, bottom, hand solder; minus contact = BT2 centre pad'),
    dict(ref='BT2', sym='Device:Battery_Cell', value='CR1220 (optional)', fp='Battery:BatteryHolder_Keystone_3000_1x12mm',
         lcsc='', jlc=False, side='B', pins={'1': 'VC1220', '2': 'GND'}, note='DNP, bottom, hand solder; bridge JP3 when used'),
    dict(ref='JP3', sym='Jumper:SolderJumper_2_Open', value='CR1220 select', fp='',
         lcsc='', jlc=False, side='B', pins={'1': 'VC1220', '2': 'VCOIN'}, note='Solder bridge between BT2 and BT1 tab (no own footprint)'),
    # --- antenna ---
    dict(ref='J4', sym='Connector:Conn_Coaxial', value='U.FL', fp='Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',
         lcsc='C88374', jlc=True, side='F', pins={'1': 'RF_IN', '2': 'GND'}, note=''),
    dict(ref='R5', sym='Device:R', value='10R', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C22859', jlc=True, side='F',
         pins={'1': 'VCC_RF', '2': 'ANT_BIAS'}, note='Antenna supply current limiter (u-blox R8)'),
    dict(ref='L1', sym='Device:L', value='47nH (optional)', fp='Inductor_SMD:L_0603_1608Metric', lcsc='', jlc=False, side='F',
         opt='antenna', bom='47nH Murata LQG18HN47NJ00D - bias feed for ACTIVE antennas (deselect for passive-only use)', assy_lcsc='C162553', pins={'1': 'ANT_BIAS', '2': 'RF_IN'}, note='Antenna bias feed (VCC_RF). Fit for active antennas; harmless with DC-open passive patches'),
    dict(ref='C6', sym='Device:C', value='10n', fp='Capacitor_SMD:C_0603_1608Metric', lcsc='C57112', jlc=True, side='F',
         pins={'1': 'ANT_BIAS', '2': 'GND'}, note='Antenna supply filter (u-blox C14)'),
    # --- fix LED on TIMEPULSE (via MOSFET: F10N TIMEPULSE shares SAFEBOOT, must not be loaded) ---
    dict(ref='Q1', sym='Transistor_FET:2N7002', value='2N7002', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C8545', jlc=True, side='F',
         pins={'1': 'TIMEPULSE', '2': 'GND', '3': 'LED_K'}, note=''),
    dict(ref='D3', sym='Device:LED', value='LED red', fp='LED_SMD:LED_0603_1608Metric', lcsc='C2286', jlc=True, side='F',
         pins={'1': 'LED_K', '2': 'LED_A'}, note='Timepulse / fix'),
    dict(ref='R4', sym='Device:R', value='1k', fp='Resistor_SMD:R_0603_1608Metric', lcsc='C21190', jlc=True, side='F',
         pins={'1': 'LED_PWR', '2': 'LED_A'}, note=''),
    dict(ref='JP2', sym='Jumper:SolderJumper_2_Bridged', value='LED on', fp='Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm',
         lcsc='', jlc=False, side='F', pins={'1': '3V3', '2': 'LED_PWR'}, note='Cut = LED off'),
    # --- VDD_USB: M8N/6M need GND when USB unused, F10N pin is "Reserved" -> open ---
    dict(ref='JP1', sym='Jumper:SolderJumper_2_Open', value='VDD_USB-GND', fp='Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
         lcsc='', jlc=False, side='F', pins={'1': 'VDD_USB', '2': 'GND'}, note='M8N/6M: close, F10N: open'),
    # --- test pads (bottom) ---
    dict(ref='TP1', sym='Connector:TestPoint', value='SAFEBOOT', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'SAFEBOOT'}, note=''),
    dict(ref='TP2', sym='Connector:TestPoint', value='RESET', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'RESET'}, note='Short to GND = reset + cold start'),
    dict(ref='TP4', sym='Connector:TestPoint', value='VB', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'VB'}, note='Measure backup voltage'),
    dict(ref='TP5', sym='Connector:TestPoint', value='GND', fp='TestPoint:TestPoint_Pad_D1.5mm', lcsc='', jlc=False, side='B',
         pins={'1': 'GND'}, note=''),
]

# nets that need a PWR_FLAG for ERC (driven only by passive pins)
PWR_FLAGS = ['3V3', 'GND', 'VB', 'VBIN', 'VDD_USB']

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
