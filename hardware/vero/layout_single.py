from vero import Board

# Coordinates are (row, column), both from 0: row 0 = A, column 0 = 1.


def build(netlist):
    B = Board("fx-gen rev B – single board", 25, 57, netlist)
    link, cut = B.link, B.cut

    def R(ref, a, b, v, **k):
        return B.two(ref, "R", a, b, v, **k)

    def C(ref, a, b, v, **k):
        return B.two(ref, "C", a, b, v, **k)

    def L(ref, a, b, v, **k):
        return B.two(ref, "L", a, b, v, **k)

    def E(ref, a, b, v, plus="1", dia=2.0, **k):
        p = B.two(ref, "E", a, b, v, **k)
        p["plus"], p["dia"] = plus, dia
        return p

    # ---------------------------------------------------------------- power, top left
    # rails: A = +5VA, F = −5V (to U4), G = GND, H(left) = +5VA, J(left) = −5V raw, K = GND, L = +5V, M = GND
    B.header("PS1", 9, 2, [None, None, None], "P125 −5 V module", kind="HDR", pin_ids=["3", "2", "1"],
             label="PS1 −5V", note="−VO / GND / VIN; check the module's pin order")
    for pid, n in (("3", "N$L2.1"), ("2", "GND"), ("1", "+5V")):
        B.parts[-1]["nets"][pid] = n
    cut(9, 7)
    L("L2", (9, 4), (5, 4), "10µ")
    C("C4", (5, 3), (6, 3), "100n")
    L("L1", (11, 5), (7, 5), "10µ")
    C("C2", (7, 7), (6, 7), "100n")
    E("C1", (7, 9), (6, 9), "47µ", plus="1", dia=3.2)
    E("C3", (5, 16), (6, 16), "47µ", plus="2", dia=3.2)        # + to GND
    cut(7, 13)
    link((7, 2), (0, 2))       # +5VA up to rail A
    link((7, 3), (18, 3))      # +5VA down to rail S
    link((6, 1), (10, 1))      # GND G - K
    link((6, 37), (12, 37))    # GND G - M (right)
    link((12, 4), (16, 4))     # GND M - Q
    link((4, 11), (6, 11))     # GND E - G
    link((1, 9), (4, 9))       # GND B(left) - E

    # ---------------------------------------------------------------- AD9833 module and cable headers
    B.header("U1", 11, 12, [None] * 7, "AD9833 module", kind="MOD",
             pin_ids=[str(i) for i in range(1, 8)], body=(11, 6, 17, 12), label="U1 AD9833")
    for r in (13, 14, 15, 17):
        cut(r, 11)
    # J2/J3 holes L14-P14, H14-I14 are now wire ends from the Nano (see bottom)
    cut(12, 13)

    cut(8, 13)

    # ---------------------------------------------------------------- SPI stack: U7 (pot) over U6 (PGA)
    B.dip("U7", 8, 19, value="MCP4161-502", adapter=True)
    B.dip("U6", 12, 19, rot=True, value="MCP6S21", adapter=True)
    for r in (9, 10, 11, 15):
        cut(r, 15)
    link((9, 16), (14, 16))    # SCK to U7
    R("R6", (10, 17), (13, 17), "1k")
    link((11, 18), (16, 18))   # U7 VSS to GND
    link((15, 16), (18, 16))   # U6 VDD from +5VA
    C("C20", (15, 17), (16, 17), "100n")
    link((11, 23), (15, 23))   # PGA_OUT  U6 VOUT -> U7 P0A
    link((9, 24), (13, 24))    # VMID     U6 VREF -> U7 P0B
    link((8, 24), (0, 24))     # U7 VDD from rail A
    C("C21", (0, 23), (1, 23), "100n")
    R("R5", (13, 26), (14, 26), "1M")
    cut(15, 25)
    link((12, 29), (16, 29))   # GND N - Q
    link((15, 30), (18, 30))   # +5VA S -> row P (right part)

    # ---------------------------------------------------------------- U3: wiper buffer (A), PWM buffer (B)
    B.dip("U3", 8, 28, value="AD8032", adapter=True)
    for r in (8, 9, 11):
        cut(r, 25)
    link((8, 27), (9, 27))     # LVL
    link((11, 27), (12, 27))   # U3 GND
    link((9, 32), (10, 32))    # OFS_V
    C("C14", (8, 32), (6, 32), "100n")
    cut(8, 34)
    cut(9, 35)
    cut(10, 33)
    R("R9", (7, 38), (10, 38), "10k")
    R("R10", (10, 36), (11, 36), "10k")
    C("C10", (10, 39), (12, 39), "100n")
    C("C11", (11, 35), (12, 35), "100n")
    for r in (7, 10, 11):
        cut(r, 41)

    # ---------------------------------------------------------------- U4 LT1819: output amp (A), offset inverter (B)
    B.dip("U4", 2, 28, value="LT1819", adapter=True)
    cut(1, 24)
    cut(1, 29)                 # row B 30-44 becomes GND, next to U4 V+
    cut(2, 20)
    cut(3, 22)
    cut(4, 24)
    R("R19", (2, 18), (2, 22), "49.9")      # lies along row C over the cut at C21
    R("R18", (2, 25), (3, 25), "4.7k")["lab"] = "left"
    C("C22", (2, 26), (3, 26), "2.2p")["lab"] = "above"   # C0G, across R18
    R("R17", (3, 23), (9, 23), "470")
    R("R15", (4, 26), (8, 26), "470")
    R("R16", (1, 27), (4, 27), "4.7k")
    B.wire((3, 36), (1, 28))   # OFS_BIP over the adapter to R16 (insulated)
    link((0, 32), (2, 32))     # U4 V+ from rail A
    link((8, 33), (15, 33))    # U3 V+ from row P (+5VA)
    C("C15", (2, 33), (1, 33), "100n")      # U4 V+ decoupling, 2 holes from pin 8
    E("C16", (0, 39), (1, 39), "10µ", plus="1")
    link((1, 38), (6, 38))     # GND row B (right) - G
    cut(2, 38)
    cut(3, 37)
    cut(4, 35)
    cut(5, 37)
    R("R14", (3, 32), (4, 32), "10k")["lab"] = "below"
    C("C23", (3, 33), (4, 33), "10n")        # across R14
    R("R13", (4, 34), (9, 34), "10k")
    R("R11", (4, 36), (5, 36), "10k")
    R("R12", (5, 35), (6, 35), "10k")
    link((4, 40), (13, 40))    # VMID to row E (right)
    E("C18", (5, 20), (6, 20), "10µ", plus="2")
    C("C17", (5, 27), (6, 27), "100n")      # U4 V- decoupling, next to pin 4

    # ---------------------------------------------------------------- output headers (to AC/DC switch and BNC)
    B.header("J4", 2, 12, ["OUT_R", "N$C12.2"], label="J4 AC/DC")
    B.header("J1", 3, 14, ["N$C12.2", "GND"], label="J1 BNC")
    R("R20", (3, 18), (4, 18), "100k")

    # ---------------------------------------------------------------- U2: DDS buffer (A), VMID buffer (B)
    B.dip("U2", 19, 27, rot=True, value="AD8032", adapter=True)
    R("R21", (17, 20), (17, 24), "1k")      # DDS_OUT -> DDS_DIV over the cut at R23
    cut(17, 22)
    R("R22", (17, 26), (16, 26), "1k")
    link((17, 31), (20, 31))   # DDS_DIV -> +INA
    cut(17, 32)
    cut(20, 32)
    link((19, 32), (16, 32))   # U2 GND
    link((21, 31), (22, 31))   # BUF_OUT
    link((20, 26), (21, 26))   # VMID
    link((21, 25), (13, 25))   # VMID up to row N
    link((22, 24), (18, 24))   # U2 V+
    C("C13", (22, 23), (23, 23), "100n")
    cut(20, 23)
    R("R7", (18, 22), (19, 22), "10k")
    R("R8", (19, 21), (20, 21), "10k")
    E("C9", (19, 17), (20, 17), "22µ", plus="1")
    link((20, 19), (16, 19))   # GND row U(left) - Q
    link((20, 22), (23, 22))   # GND row U(left) - X

    # ---------------------------------------------------------------- 5th-order LC filter along row R, shunts to row Q (GND)
    R("R1", (21, 33), (17, 33), "200")
    C("C5", (17, 34), (16, 34), "150p")
    L("L3", (17, 35), (17, 40), "15µ")
    cut(17, 37)
    C("C6", (17, 41), (16, 41), "470p")
    L("L4", (17, 42), (17, 47), "15µ")
    cut(17, 44)
    C("C7", (17, 48), (16, 48), "150p")
    R("R2", (17, 49), (16, 49), "200")
    # square-wave divider
    R("R3", (21, 34), (20, 34), "3.3k")
    R("R4", (20, 36), (19, 36), "220")
    cut(21, 37)
    cut(22, 33)
    cut(19, 48)
    cut(18, 48)

    # ---------------------------------------------------------------- U5 CD4066 selector
    B.dip("U5", 17, 51, n=14, value="CD4066", nocut=(23,))
    link((18, 49), (19, 49))   # MUX_OUT: A' = B'
    C("C8", (14, 35), (14, 37), "100n")      # PGA_IN (O35) to MUX_OUT island O37-O40, wired to U5
    cut(14, 36)
    link((22, 50), (23, 50))   # CTL_C to GND
    link((15, 55), (17, 55))   # VDD from row P
    C("C19", (15, 53), (16, 53), "100n")
    link((19, 55), (20, 55))   # CTL_D = D
    link((20, 56), (23, 56))   # to GND


    # ---------------------------------------------------------------- Nano Every, top right, USB to the top edge
    # Female headers on columns 47 and 53 (index 46/52), rows A-O. Pin order from KiCad Module:Arduino_Nano, turned 180°.
    left = ["D13", "3V3", "AREF", "A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "5V", "RST", "GND", "VIN"]
    right = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3", "D2", "GND", "RST", "RX0", "TX1"]
    pins, names = {}, {}
    for i in range(15):
        pins[str(16 + i)] = (i, 46); names[str(16 + i)] = left[i]
        pins[str(15 - i)] = (i, 52); names[str(15 - i)] = right[i]
    nano = B.part("A1", "MOD", pins, "Nano Every", body=(0, 46, 14, 52), label="A1 Nano Every (USB up)")
    nano["pin_names"] = names
    for r in range(15):
        cut(r, 49)                     # between the two header rows
    for r in (0, 4, 13, 14):
        cut(r, 41)                     # free the strips left of the Nano from the analog side
    for r in (1, 6, 9, 10, 12):
        cut(r, 45)                     # GND strips stop short of the Nano's unused pins
    link((10, 42), (11, 42))           # +5V onto row K for the LCD header
    link((12, 42), (13, 42))           # Nano GND (row N) to GND row M
    link((9, 41), (12, 41))            # GND onto row J for the LCD header

    # panel headers (Dupont leads to the panel parts)
    B.header("H5", 4, 43, ["BTN_MODE", "AC_DC", "GND"], label="H5")
    B.header("H4", 7, 43, ["SDA", "SCL", "GND", "+5V"], label="H4 LCD")
    B.header("H8", 10, 44, ["+5V"], label="H8")
    B.header("H3", 3, 56, ["BTN_WAVE"], label="H3")
    B.header("H1", 8, 56, ["ENC_SW", "ENC_DT", "ENC_CLK", "GND"], label="H1 encoder")
    B.part("H7", "HDR", {"1": (11, 53), "2": (11, 54)}, nets={"1": "GND", "2": "GND"}, label="H7 GND")

    # insulated wires from the Nano to the analog side
    wire = B.wire
    wire((11, 45), (11, 14))           # +5V to the analog +5V strip (old J2 pin 1); use thicker wire
    wire((0, 44), (14, 14))            # SCK
    wire((3, 44), (21, 49))            # SEL_SQ to U5 CTL_B
    wire((1, 53), (13, 14))            # MOSI
    wire((2, 53), (15, 14))            # DDS_FSYNC
    wire((4, 53), (18, 56))            # SEL_FILT to U5 CTL_A
    wire((5, 53), (8, 14))             # POT_CS
    wire((6, 53), (12, 14))            # PGA_CS
    wire((7, 53), (7, 39))             # OFS_PWM to R9's strip
    wire((14, 38), (19, 50))           # MUX_OUT to C8 (analog, keep it short and low)
    wire((11, 55), (12, 44))           # right-hand GND strip to GND row M
    B.alias = {"N$C12.2": "OUT_N", "N$L2.1": "−VO"}
    B.crop()
    return B
