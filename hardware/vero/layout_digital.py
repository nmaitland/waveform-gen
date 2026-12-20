from vero import Board


def build(netlist):
    B = Board("fx-gen rev B – DIGITAL board", 18, 24, netlist)
    o = 2  # design rows were numbered from 2

    def h(r, c):
        return (r - o, c)

    # Nano Every in 2×15 female headers, 0.6 in apart. Pin 1 (D1/TX) top left, pin 30 (VIN) top right.
    pins = {}
    for i in range(15):
        pins[str(1 + i)] = h(3 + i, 6)
        pins[str(30 - i)] = h(3 + i, 12)
    B.part("A1", "MOD", pins, "Nano Every", body=(h(3, 0)[0], 6, h(17, 0)[0], 12), label="A1 Nano Every (USB down)")
    for r in range(3, 18):
        B.cut(*h(r, 9))

    # +5V strip along the top (row 2) from the Nano 5V pin
    B.link(h(2, 14), h(6, 14))

    # Left: encoder header
    B.header("H1", *h(5, 2), ["+5V", "GND", "ENC_CLK", "ENC_DT", "ENC_SW"], label="H1 encoder")
    B.cut(*h(5, 4))
    B.link(h(5, 1), h(2, 1))
    # Left: cable to analog board, part 1
    B.header("H2", *h(10, 2), ["OFS_PWM", "PGA_CS", "POT_CS", "SEL_FILT", "GND", "DDS_FSYNC", "MOSI"],
             label="H2 to analog")
    B.cut(*h(14, 4))
    B.link(h(6, 0), h(14, 0))
    # WAVE button below the Nano
    B.link(h(14, 5), h(18, 5))
    B.link(h(19, 1), h(14, 1))
    B.header("H3", *h(18, 3), ["BTN_WAVE", "GND"], label="H3 WAVE")

    # Right side: free the unused-pin strips that headers use
    for r in (7, 8, 11, 15, 16):
        B.cut(*h(r, 15))
    B.header("H4", *h(7, 18), ["GND", "+5V", "SCL", "SDA"], label="H4 LCD")
    B.header("H5", *h(11, 18), ["GND", "AC_DC", "BTN_MODE"], label="H5 AC/DC, MODE")
    B.header("H6", *h(14, 18), ["SEL_SQ", "GND", "+5V", "SCK"], label="H6 to analog")
    B.link(h(4, 22), h(7, 22))
    B.link(h(7, 23), h(11, 23))
    B.link(h(11, 22), h(15, 22))
    B.link(h(6, 20), h(8, 20))
    B.link(h(8, 21), h(16, 21))
    # join left and right ground along the bottom strip
    B.link(h(15, 23), h(19, 23))
    return B
