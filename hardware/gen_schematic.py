"""fx-gen full schematic (MCU, DDS, filter, PGA, pot, output amp, offset, attenuator, power).
Writes a KiCad 7-format schematic (opens in KiCad 7/8/9) plus a symbol library."""
import json, os, sys, uuid

OUT = sys.argv[1]
PROJECT = "fx-gen"
NS = uuid.UUID("6f2c1a8e-3b0d-4a55-9a51-2f0c7e1d9b42")
_n = [0]


def uid(tag=""):
    _n[0] += 1
    return str(uuid.uuid5(NS, f"{tag}#{_n[0]}"))


ROOT = uid("root")
G = 2.54
FONT = "(font (size 1.27 1.27))"
F = f"(effects {FONT})"
FH = f"(effects {FONT} hide)"


def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def r(v):
    return f"{round(v, 3):g}"


def gr(n):
    return round(n * G, 3)


def props(ref, val, desc, ref_at=(0, 0), val_at=(0, 0), hide_ref=False, hide_val=False, rj="", vj=""):
    e = lambda hide, j: f"(effects {FONT}{' (justify ' + j + ')' if j else ''}{' hide' if hide else ''})"
    return [f'(property "Reference" {q(ref)} (at {r(ref_at[0])} {r(ref_at[1])} 0) {e(hide_ref, rj)})',
            f'(property "Value" {q(val)} (at {r(val_at[0])} {r(val_at[1])} 0) {e(hide_val, vj)})',
            f'(property "Footprint" "" (at 0 0 0) {FH})',
            f'(property "Datasheet" "" (at 0 0 0) {FH})',
            f'(property "Description" {q(desc)} (at 0 0 0) {FH})']


def pin(et, x, y, a, ln, name, num, hide=False):
    return (f'(pin {et} line (at {r(x)} {r(y)} {a}) (length {r(ln)}){" hide" if hide else ""} '
            f'(name {q(name)} {F}) (number {q(num)} {F}))')


STROKE = "(stroke (width 0) (type default))"
STROKE_B = "(stroke (width 0.254) (type default))"

# ------------------------------------------------------------------ library
LIB = {}     # name -> sexpr text
PINS = {}    # name -> list of (num, x, y, side, unit)


def add_box(name, ref, desc, w, h, sides, power=False):
    """sides: left/right/top/bottom -> list of (num, name, etype) or None (gap)."""
    body = [f'(symbol {q("fxgen:" + name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes)']
    body += props(ref, name, desc, (0, h + 1.27), (0, -h - 1.27))
    body.append(f'(symbol {q(name + "_0_1")} (rectangle (start {r(-w)} {r(h)}) (end {r(w)} {r(-h)}) '
                f'{STROKE_B} (fill (type background))))')
    body.append(f'(symbol {q(name + "_1_1")}')
    PINS[name] = []
    for side, plist in sides.items():
        n = len(plist)
        for i, p in enumerate(plist):
            if p is None:
                continue
            num, pname, et = p
            off = (n - 1) * G / 2 - i * G
            x, y, a = {"left": (-w - G, off, 0), "right": (w + G, off, 180),
                       "top": (-off, h + G, 270), "bottom": (-off, -h - G, 90)}[side]
            body.append(pin(et, x, y, a, G, pname, num))
            PINS[name].append((num, x, y, side, 1))
    body.append("))")
    LIB[name] = "\n".join(body)


def add_raw(name, ref, desc, gfx, pins, pin_names=True, pin_numbers=True, power=False,
            ref_at=(0, 3.81), val_at=(0, -3.81), hide_ref=False):
    """pins: list of (num, name, etype, x, y, angle, length, side, unit, hidden)."""
    head = f'(symbol {q("fxgen:" + name)}' + (" (power)" if power else "")
    if not pin_numbers:
        head += " (pin_numbers hide)"
    head += " (pin_names (offset 0.254)" + ("" if pin_names else " hide") + ")"
    head += " (in_bom yes) (on_board yes)"
    body = [head] + props(ref, name, desc, ref_at, val_at, hide_ref=hide_ref)
    units = sorted({p[8] for p in pins} | {0})
    body.append(f'(symbol {q(name + "_0_1")} ' + " ".join(gfx.get(0, [])) + ")")
    PINS[name] = []
    for u in units:
        if u == 0:
            continue
        items = list(gfx.get(u, []))
        for num, pname, et, x, y, a, ln, side, unit, hid in pins:
            if unit == u:
                items.append(pin(et, x, y, a, ln, pname, num, hid))
                PINS[name].append((num, x, y, side, unit))
        body.append(f'(symbol {q(f"{name}_{u}_1")} ' + "\n".join(items) + ")")
    body.append(")")
    LIB[name] = "\n".join(body)


def poly(*pts, w=0, fill="none"):
    return (f'(polyline (pts {" ".join(f"(xy {r(x)} {r(y)})" for x, y in pts)}) '
            f'(stroke (width {w}) (type default)) (fill (type {fill})))')


def rect(x1, y1, x2, y2, w=0.254, fill="none"):
    return (f'(rectangle (start {r(x1)} {r(y1)}) (end {r(x2)} {r(y2)}) '
            f'(stroke (width {w}) (type default)) (fill (type {fill})))')


def circ(x, y, rad, fill="none", w=0):
    return f'(circle (center {r(x)} {r(y)}) (radius {r(rad)}) (stroke (width {w}) (type default)) (fill (type {fill})))'


# --- modules / ICs as boxes
bd, inp, out, pas, pin_, pout = "bidirectional", "input", "output", "passive", "power_in", "power_out"
add_box("Arduino_Nano_Every", "A", "Arduino Nano Every (ATmega4809). Same header pinout as Nano v3.", 12.7, 21.59, dict(
    left=[("2", "D0/RX", bd), ("1", "D1/TX", bd), ("5", "D2", bd), ("6", "D3", bd), ("7", "D4", bd),
          ("8", "D5", bd), ("9", "D6", bd), ("10", "D7", bd), ("11", "D8", bd), ("12", "D9", bd),
          ("13", "D10", bd), ("14", "D11/MOSI", bd), ("15", "D12/MISO", bd), ("16", "D13/SCK", bd)],
    right=[("19", "A0", bd), ("20", "A1", bd), ("21", "A2", bd), ("22", "A3", bd), ("23", "A4/SDA", bd),
           ("24", "A5/SCL", bd), ("25", "A6", inp), ("26", "A7", inp), ("18", "AREF", inp),
           ("3", "~{RESET}", inp), ("28", "~{RESET}", inp)],
    top=[("30", "VIN", pin_), ("27", "+5V", pout), ("17", "3V3", pout)],
    bottom=[("4", "GND", pout), ("29", "GND", pas)]))
add_box("AD9833_Module", "U", "AD9833 DDS breakout. VOUT: 0.04-0.65 V sine/triangle; ~0-VDD in square mode.",
        10.16, 7.62, dict(right=[("3", "SDATA", inp), ("4", "SCLK", inp), ("5", "FSYNC", inp), ("7", "OUT", out)],
                          top=[("1", "VCC", pin_)], bottom=[("2", "DGND", pin_), ("6", "AGND", pin_)]))
add_box("LCD1602_I2C", "DS", "16x2 LCD with PCF8574 I2C backpack", 10.16, 7.62,
        dict(left=[("3", "SDA", bd), ("4", "SCL", inp)], top=[("2", "VCC", pin_)], bottom=[("1", "GND", pin_)]))
add_box("KY-040", "SW", "KY-040 rotary encoder module with push switch", 7.62, 7.62,
        dict(right=[("1", "CLK", out), ("2", "DT", out), ("3", "SW", pas)], top=[("4", "+", pin_)],
             bottom=[("5", "GND", pin_)]))
add_box("MCP6S21", "U", "MCP6S21 single-channel SPI PGA, gains 1/2/4/5/8/10/16/32", 7.62, 7.62, dict(
    left=[("2", "CH0", inp), ("3", "VREF", inp), ("5", "~{CS}", inp), ("6", "SI", inp), ("7", "SCK", inp)],
    right=[("1", "VOUT", out)], top=[("8", "VDD", pin_)], bottom=[("4", "VSS", pin_)]))
add_box("MCP4151", "U", "MCP4161-502 8-bit SPI digital potentiometer, non-volatile, 5 kOhm", 10.16, 7.62, dict(
    left=[("5", "P0A", pas), ("7", "P0B", pas), ("1", "~{CS}", inp), ("2", "SCK", inp), ("3", "SDI/SDO", bd)],
    right=[("6", "P0W", pas)], top=[("8", "VDD", pin_)], bottom=[("4", "VSS", pin_)]))
add_box("CD4066", "U", "CD4066B quad bilateral switch", 7.62, 11.43, dict(
    left=[("1", "A", pas), ("13", "CTL_A", inp), ("4", "B", pas), ("5", "CTL_B", inp),
          ("8", "C", pas), ("6", "CTL_C", inp), ("11", "D", pas), ("12", "CTL_D", inp)],
    right=[("2", "A'", pas), None, ("3", "B'", pas), None, ("9", "C'", pas), None, ("10", "D'", pas), None],
    top=[("14", "VDD", pin_)], bottom=[("7", "VSS", pin_)]))
relay_pins = []
for k in range(4):
    for j, nm in enumerate(("COM", "NO", "NC")):
        relay_pins.append((str(5 + 3 * k + j), f"K{k + 1} {nm}", pas))
add_box("Grove_Relay_4ch", "K", "Seeed Grove 4-channel SPDT relay, I2C (default 0x11). Pin numbers are labels, not a real header.",
        10.16, 16.51, dict(left=[("1", "SCL", inp), ("2", "SDA", bd)], right=relay_pins,
                           top=[("3", "VCC", pin_)], bottom=[("4", "GND", pin_)]))
add_box("DCDC_Neg_Module", "PS", "DC-DC inverter module, +5 V in, -5 V out (Part-DB P125)", 7.62, 5.08,
        dict(left=[("1", "VIN", pin_)], right=[("3", "-VOUT", pout)], bottom=[("2", "GND", pin_)]))
add_box("Conn_DC_In", "J", "DC input jack, 7-12 V", 5.08, 3.81,
        dict(right=[("1", "+", pas), ("2", "-", pas)]))

# --- op-amps: unit 1 (A), 2 (B), 3 (power)
def add_opamp(name, desc):
    tri = [poly((-5.08, 5.08), (5.08, 0), (-5.08, -5.08), (-5.08, 5.08), w=0.254, fill="background")]
    pins = []
    for u, (o, m, p) in ((1, ("1", "2", "3")), (2, ("7", "6", "5"))):
        pins += [(p, "+", inp, -7.62, 2.54, 0, 2.54, "left", u, False),
                 (m, "-", inp, -7.62, -2.54, 0, 2.54, "left", u, False),
                 (o, "~", out, 7.62, 0, 180, 2.54, "right", u, False)]
    pins += [("8", "V+", pin_, -2.54, 7.62, 270, 3.81, "top", 3, False),
             ("4", "V-", pin_, -2.54, -7.62, 90, 3.81, "bottom", 3, False)]
    add_raw(name, "U", desc, {1: tri, 2: tri}, pins, pin_names=True, ref_at=(0, 6.35), val_at=(0, -6.35))
add_opamp("AD8032", "AD8032 dual rail-to-rail op-amp, 80 MHz, single 5 V")
add_opamp("LT1819", "LT1819 dual 400 MHz op-amp, +/-5 V")

# --- passives
def two_pin(name, ref, desc, gfx, vertical=True, ln=1.27, et=pas):
    if vertical:
        pins = [("1", "~", et, 0, 3.81, 270, ln, "top", 1, False), ("2", "~", et, 0, -3.81, 90, ln, "bottom", 1, False)]
    else:
        pins = [("1", "~", et, -3.81, 0, 0, ln, "left", 1, False), ("2", "~", et, 3.81, 0, 180, ln, "right", 1, False)]
    add_raw(name, ref, desc, {1: gfx}, pins, pin_names=False, pin_numbers=False,
            ref_at=(2.54, 1.27) if vertical else (0, 2.54), val_at=(2.54, -1.27) if vertical else (0, -2.54))

two_pin("R", "R", "Resistor", [rect(-1.016, 2.54, 1.016, -2.54)])
two_pin("R_H", "R", "Resistor, horizontal", [rect(-2.54, 1.016, 2.54, -1.016)], vertical=False)
two_pin("C", "C", "Capacitor", [poly((-2.032, 0.762), (2.032, 0.762), w=0.508), poly((-2.032, -0.762), (2.032, -0.762), w=0.508)], ln=3.048)
two_pin("C_H", "C", "Capacitor, horizontal", [poly((-0.762, 2.032), (-0.762, -2.032), w=0.508), poly((0.762, 2.032), (0.762, -2.032), w=0.508)], vertical=False, ln=3.048)
two_pin("L_H", "L", "Inductor, horizontal", [rect(-2.54, 0.762, 2.54, -0.762, fill="outline")], vertical=False)
cp_g = [rect(-2.286, 1.016, 2.286, 0.508), rect(-2.286, -0.508, 2.286, -1.016, fill="outline"),
        poly((-1.778, 2.286), (-0.762, 2.286)), poly((-1.27, 2.794), (-1.27, 1.778))]
two_pin("CP", "C", "Polarised capacitor, + at top", cp_g, ln=2.794)
cpn_g = [rect(-2.286, -1.016, 2.286, -0.508), rect(-2.286, 0.508, 2.286, 1.016, fill="outline"),
         poly((-1.778, -2.286), (-0.762, -2.286)), poly((-1.27, -2.794), (-1.27, -1.778))]
two_pin("CP_N", "C", "Polarised capacitor, + at bottom (negative rail)", cpn_g, ln=2.794)
add_raw("SW_Push", "SW", "Push button, normally open",
        {1: [circ(-2.032, 0, 0.508), circ(2.032, 0, 0.508), poly((-3.048, 1.27), (3.048, 1.27)), poly((0, 1.27), (0, 3.048))]},
        [("1", "1", pas, -5.08, 0, 0, 2.54, "left", 1, False), ("2", "2", pas, 5.08, 0, 180, 2.54, "right", 1, False)],
        pin_names=False, pin_numbers=False, ref_at=(0, 5.08), val_at=(0, -2.54))
add_raw("BNC", "J", "BNC socket",
        {1: [circ(0, 0, 2.54, w=0.254), circ(0, 0, 0.508, fill="outline")]},
        [("1", "In", pas, -5.08, 0, 0, 4.572, "left", 1, False), ("2", "Ext", pas, 0, -5.08, 90, 2.54, "bottom", 1, False)],
        pin_names=False, ref_at=(0, 5.08), val_at=(3.81, -3.81))
tog = [circ(-2.032, 0, 0.508), circ(2.032, 0, 0.508), poly((-1.524, 0.254), (1.778, 1.778))]
add_raw("SW_DPST", "SW", "2-pole toggle switch (AC/DC)", {1: tog, 2: tog},
        [("1", "1", pas, -5.08, 0, 0, 2.54, "left", 1, False), ("2", "2", pas, 5.08, 0, 180, 2.54, "right", 1, False),
         ("3", "3", pas, -5.08, 0, 0, 2.54, "left", 2, False), ("4", "4", pas, 5.08, 0, 180, 2.54, "right", 2, False)],
        pin_names=False, pin_numbers=False, ref_at=(0, 3.81), val_at=(0, -2.54))
# --- power symbols
for nm, up in (("+5V", True), ("+5VA", True), ("-5V", True)):
    add_raw(nm, "#PWR", f"Power symbol, global net {nm}",
            {1: [poly((-0.762, 1.27), (0, 2.54), (0.762, 1.27)), poly((0, 0), (0, 2.54))]},
            [("1", nm, pin_, 0, 0, 90, 0, "top", 1, True)], power=True, ref_at=(0, -3.81), val_at=(0, 3.556), hide_ref=True)
add_raw("GND", "#PWR", "Power symbol, ground",
        {1: [poly((0, 0), (0, -1.27), (1.27, -1.27), (0, -2.54), (-1.27, -1.27), (0, -1.27))]},
        [("1", "GND", pin_, 0, 0, 270, 0, "bottom", 1, True)], power=True, ref_at=(0, -6.35), val_at=(0, -3.81), hide_ref=True)
add_raw("PWR_FLAG", "#FLG", "Marks a net as driven by a power source",
        {1: [poly((0, 0), (0, 1.27), (-1.016, 1.905), (0, 2.54), (1.016, 1.905), (0, 1.27))]},
        [("1", "pwr", pout, 0, 0, 90, 0, "top", 1, False)], power=True, pin_names=False, pin_numbers=False,
        ref_at=(0, 1.905), val_at=(0, 3.81), hide_ref=True)

# ------------------------------------------------------------------ schematic model
items, wires, labels, ncs, juncs, texts = [], [], [], [], [], []
counters = {}


def nref(prefix):
    counters[prefix] = counters.get(prefix, 0) + 1
    return f"{prefix}{counters[prefix]}"


def rot_pt(px, py, rot):
    return {0: (px, py), 90: (-py, px), 180: (-px, -py), 270: (py, -px)}[rot]


class Sym:
    def __init__(self, lib, ref, value, x, y, unit=1, rot=0, fp="", power=False, fields=None):
        self.__dict__.update(lib=lib, ref=ref, value=value, x=round(x, 3), y=round(y, 3), unit=unit, rot=rot,
                             fp=fp, power=power, fields=fields)
        items.append(self)

    def p(self, num):
        for n, px, py, side, u in PINS[self.lib]:
            if n == num and u in (self.unit, 0):
                dx, dy = rot_pt(px, py, self.rot)
                return (round(self.x + dx, 3), round(self.y - dy, 3)), side
        raise KeyError((self.ref, num))


def W(*pts):
    for a, b in zip(pts, pts[1:]):
        wires.append(((round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))))


def J(pt):
    juncs.append((round(pt[0], 3), round(pt[1], 3)))


def PWR(kind, pt, rot=0):
    if kind == "PWR_FLAG":
        Sym("PWR_FLAG", nref("#FLG"), "PWR_FLAG", pt[0], pt[1], rot=rot, power=True)
    else:
        Sym(kind, nref("#PWR"), kind, pt[0], pt[1], rot=rot, power=True)


DIRS = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}
RAILS = ("+5V", "+5VA", "-5V")


def C_(s, num, net, length=2 * G):
    """Connect pin to a net: label, power symbol, or no-connect."""
    p, side = s.p(num)
    dx, dy = DIRS[side]
    if net is None:
        ncs.append(p)
        return p
    if net == "GND" or net in RAILS:
        if side in ("top", "bottom"):
            e = (p[0], p[1] + dy * G)
            W(p, e)
        else:
            m = (p[0] + dx * G, p[1])
            down = net == "GND"
            e = (m[0], m[1] + (G if down else -G))
            W(p, m, e)
        going_down = e[1] > p[1]
        PWR(net, e, 180 if (net in RAILS and going_down) else 0)
        return e
    e = (p[0] + dx * length, p[1] + dy * length)
    W(p, e)
    labels.append((net, e, {"left": 180, "right": 0, "top": 90, "bottom": 270}[side]))
    return e


def LBL(net, pt, ang):
    labels.append((net, (round(pt[0], 3), round(pt[1], 3)), ang))


def TXT(s, x, y, size=1.27, bold=False):
    texts.append((s, x, y, size, bold))


def part(lib, prefix, value, x, y, fp="", **kw):
    return Sym(lib, nref(prefix), value, x, y, fp=fp, **kw)


FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D3.0mm_W1.6mm_P2.50mm"
FP_CP = "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"
FP_L = "Inductor_THT:L_Axial_L5.3mm_D2.2mm_P7.62mm_Horizontal_Vishay_IM-1"
FP_SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
FP_MSOP8 = "Package_SO:MSOP-8_3x3mm_P0.65mm"


def R_H(value, x, y):   # pins at x-3.81 / x+3.81
    return part("R_H", "R", value, x, y, FP_R)


def R_V(value, x, y):   # pins at y-3.81 (1, top) / y+3.81 (2, bottom)
    return part("R", "R", value, x, y, FP_R)


def C_V(value, x, y, lib="C"):
    return part(lib, "C", value, x, y, FP_CP if lib.startswith("CP") else FP_C)


def shunt_gnd(node, value, lib="C", kind="C"):
    """Vertical part from node down to GND."""
    s = (R_V if kind == "R" else lambda v, x, y: C_V(v, x, y, lib))(value, node[0], node[1] + 3.81)
    C_(s, "2", "GND")
    return s


# ------------------------------------------------------------------ op-amp stage builders
def follower(ref, unit, lib, X, Y, in_net, out_net):
    u = Sym(lib, ref, lib, X, Y, unit=unit, fp=FP_SO8)
    C_(u, "3" if unit == 1 else "5", in_net)
    o = (X + 7.62, Y)
    jn = (X + 10.16, Y)
    W(o, jn)
    W(jn, (X + 10.16, Y + 5.08), (X - 10.16, Y + 5.08), (X - 10.16, Y + 2.54), (X - 7.62, Y + 2.54))
    J(jn)
    W(jn, (X + 15.24, Y))
    LBL(out_net, (X + 15.24, Y), 0)
    return u


def feedback(X, Y, nm, rf_val, out_extra=5.08, cf=None):
    """Feedback R (and optional C, cf=(ref, value)) from inverting node nm (X-12.7, Y+2.54) to the output;
    returns output junction."""
    W(nm, (X - 12.7, Y + 7.62), (X - 3.81, Y + 7.62))
    R_H(rf_val, X, Y + 7.62)
    jn = (X + 10.16, Y)
    W((X + 3.81, Y + 7.62), (X + 10.16, Y + 7.62), jn)
    if cf:
        W((X - 12.7, Y + 7.62), (X - 12.7, Y + 12.7), (X - 3.81, Y + 12.7))
        Sym("C_H", cf[0], cf[1], X, Y + 12.7, fp=FP_C)
        W((X + 3.81, Y + 12.7), (X + 10.16, Y + 12.7), (X + 10.16, Y + 7.62))
        J((X - 12.7, Y + 7.62)); J((X + 10.16, Y + 7.62))
    W((X + 7.62, Y), jn)
    J(jn)
    J(nm)
    return jn


def inverting(ref, unit, lib, X, Y, rin, rf, in_net, vplus_net, out_net, cf=None):
    u = Sym(lib, ref, lib, X, Y, unit=unit, fp=FP_SO8)
    C_(u, "3" if unit == 1 else "5", vplus_net)
    nm = (X - 12.7, Y + 2.54)
    W(nm, (X - 7.62, Y + 2.54))
    R_H(rin, X - 16.51, Y + 2.54)
    a = (X - 20.32, Y + 2.54)
    W(a, (X - 22.86, Y + 2.54))
    LBL(in_net, (X - 22.86, Y + 2.54), 180)
    jn = feedback(X, Y, nm, rf, cf=cf)
    W(jn, (X + 15.24, Y))
    LBL(out_net, (X + 15.24, Y), 0)
    return u


def diffamp(ref, unit, lib, X, Y, r1, r2, pos_net, ref_net, neg_net, cf=None):
    """Vout = (r2/r1)(pos - neg) + ref. Returns output junction point."""
    u = Sym(lib, ref, lib, X, Y, unit=unit, fp=FP_SO8)
    np_ = (X - 12.7, Y - 2.54)
    W(np_, (X - 7.62, Y - 2.54))
    R_H(r1, X - 16.51, Y - 2.54)
    W((X - 20.32, Y - 2.54), (X - 22.86, Y - 2.54))
    LBL(pos_net, (X - 22.86, Y - 2.54), 180)
    R_V(r2, X - 12.7, Y - 6.35)
    W((X - 12.7, Y - 10.16), (X - 12.7, Y - 12.7))
    LBL(ref_net, (X - 12.7, Y - 12.7), 90)
    J(np_)
    nm = (X - 12.7, Y + 2.54)
    W(nm, (X - 7.62, Y + 2.54))
    R_H(r1, X - 16.51, Y + 2.54)
    W((X - 20.32, Y + 2.54), (X - 22.86, Y + 2.54))
    LBL(neg_net, (X - 22.86, Y + 2.54), 180)
    return feedback(X, Y, nm, r2, cf=cf)


def opamp_power(ref, lib, X, Y, neg="GND"):
    u = Sym(lib, ref, lib, X, Y, unit=3, fp=FP_SO8)
    C_(u, "8", "+5VA")
    C_(u, "4", neg)
    return u


def decouple(x, y, rail):
    """100 nF from rail (top) to GND (bottom), standalone."""
    c = C_V("100n", x, y)
    C_(c, "1", rail)
    C_(c, "2", "GND")


def heading(s, x, y):
    TXT(s, x, y, 2.0, True)


# ================================================================== the circuit
# ---------------- MCU and UI ----------------
heading("MCU and user interface", 15.24, 17.78)
A1 = Sym("Arduino_Nano_Every", "A1", "Arduino Nano Every", gr(26), gr(28), fp="Module:Arduino_Nano")
mcu = {"5": "ENC_CLK", "6": "ENC_DT", "7": "ENC_SW", "8": "OFS_PWM", "9": "PGA_CS", "10": "POT_CS",
       "11": "SEL_FILT", "12": "BTN_WAVE", "13": "DDS_FSYNC", "14": "MOSI", "16": "SCK",
       "19": "SEL_SQ", "20": "BTN_MODE", "21": "AC_DC", "23": "SDA", "24": "SCL", "27": "+5V"}
for pn, _, _, _, _ in PINS["Arduino_Nano_Every"]:
    if pn in ("4", "29"):
        continue
    C_(A1, pn, mcu.get(pn))
# GND bus
g1, _ = A1.p("4"); g2, _ = A1.p("29")
e1, e2 = (g1[0], g1[1] + G), (g2[0], g2[1] + G)
W(g1, e1); W(g2, e2); W(e1, e2); W(e1, (e1[0], e1[1] + G)); J(e1); PWR("GND", (e1[0], e1[1] + G))

DS1 = Sym("LCD1602_I2C", "DS1", "LCD1602 I2C (0x27)", gr(44), gr(13),
          fp="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
for k, v in {"3": "SDA", "4": "SCL", "2": "+5V", "1": "GND"}.items():
    C_(DS1, k, v)
SW1 = Sym("KY-040", "SW1", "KY-040 encoder", gr(10), gr(50), fp="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical")
for k, v in {"1": "ENC_CLK", "2": "ENC_DT", "3": "ENC_SW", "4": "+5V", "5": "GND"}.items():
    C_(SW1, k, v)
counters["SW"] = 1
for nm, net, yy in (("WAVE", "BTN_WAVE", 50), ("MODE", "BTN_MODE", 56)):
    s = Sym("SW_Push", nref("SW"), nm, gr(32), gr(yy), fp="Button_Switch_THT:SW_PUSH_6mm")
    C_(s, "2", net)
    C_(s, "1", "GND")

# ---------------- Power ----------------
heading("Power", 15.24, gr(64))
TXT("+5V comes from the Nano Every's USB (no other input)", gr(8), gr(66))
# +5V -> L -> +5VA
a = (gr(8), gr(72)); PWR("+5V", a)
W(a, (gr(8) + 2.54, a[1]))
part("L_H", "L", "10u", gr(8) + 6.35, a[1], FP_L)
b = (gr(8) + 12.7, a[1])
W((gr(8) + 10.16, a[1]), b); J(b)
C_V("47u", b[0], b[1] + 3.81, "CP"); C_(items[-1], "2", "GND")
c = (b[0] + 7.62, b[1]); W(b, c); J(c)
C_V("100n", c[0], c[1] + 3.81); C_(items[-1], "2", "GND")
d = (c[0] + 7.62, c[1]); W(c, d)
PWR("+5VA", d); PWR("PWR_FLAG", d)
# -5V module -> L -> -5V
PS1 = Sym("DCDC_Neg_Module", "PS1", "+5V to -5V (P125)", gr(14), gr(82))
C_(PS1, "1", "+5V"); C_(PS1, "2", "GND")
vo, _ = PS1.p("3")
W(vo, (vo[0] + 2.54, vo[1]))
part("L_H", "L", "10u", vo[0] + 6.35, vo[1], FP_L)
b2 = (vo[0] + 12.7, vo[1]); W((vo[0] + 10.16, vo[1]), b2); J(b2)
C_V("47u", b2[0], b2[1] + 3.81, "CP_N"); C_(items[-1], "2", "GND")
c2 = (b2[0] + 7.62, b2[1]); W(b2, c2); J(c2)
C_V("100n", c2[0], c2[1] + 3.81); C_(items[-1], "2", "GND")
d2 = (c2[0] + 7.62, c2[1]); W(c2, d2)
PWR("-5V", d2); PWR("PWR_FLAG", d2)

# ---------------- DDS, buffer, filter, square divider, selector ----------------
X0 = gr(58)
heading("DDS, buffer, 5th-order 3.4 MHz LPF, waveform selector", X0, 17.78)
U1 = Sym("AD9833_Module", "U1", "AD9833 module", X0 + gr(4), gr(14),
         fp="Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical")
for k, v in {"3": "MOSI", "4": "SCK", "5": "DDS_FSYNC", "7": "DDS_OUT", "1": "+5V"}.items():
    C_(U1, k, v)
p2, _ = U1.p("2"); p6, _ = U1.p("6")
e1, e2 = (p2[0], p2[1] + G), (p6[0], p6[1] + G)
W(p2, e1); W(p6, e2); W(e1, e2); W(e1, (e1[0], e1[1] + G)); J(e1); PWR("GND", (e1[0], e1[1] + G))

follower("U2", 1, "AD8032", X0 + gr(20), gr(14), "DDS_DIV", "BUF_OUT")

# DDS output divider (halves the level so the PGA never slews at 2.5 MHz); fixed refs keep the others stable
dx, dy = X0 + gr(12), gr(26)
LBL("DDS_OUT", (dx, dy), 180)
W((dx, dy), (dx + 2.54, dy)); Sym("R_H", "R21", "1k", dx + 6.35, dy, fp=FP_R)
dn = (dx + 12.7, dy); W((dx + 10.16, dy), dn); J(dn)
rb = Sym("R", "R22", "1k", dn[0], dn[1] + 3.81, fp=FP_R); C_(rb, "2", "GND")
W(dn, (dn[0] + 5.08, dy)); LBL("DDS_DIV", (dn[0] + 5.08, dy), 0)

# filter
fx, fy = X0 + gr(34), gr(14)
LBL("BUF_OUT", (fx, fy), 180)
W((fx, fy), (fx + 2.54, fy)); R_H("200", fx + 6.35, fy)
n1 = (fx + 12.7, fy); W((fx + 10.16, fy), n1); J(n1); shunt_gnd(n1, "150p")
W(n1, (n1[0] + 2.54, fy)); part("L_H", "L", "15u", n1[0] + 6.35, fy, FP_L)
n2 = (n1[0] + 12.7, fy); W((n1[0] + 10.16, fy), n2); J(n2); shunt_gnd(n2, "470p")
W(n2, (n2[0] + 2.54, fy)); part("L_H", "L", "15u", n2[0] + 6.35, fy, FP_L)
n3 = (n2[0] + 12.7, fy); W((n2[0] + 10.16, fy), n3); J(n3); shunt_gnd(n3, "150p")
n4 = (n3[0] + 7.62, fy); W(n3, n4); J(n4); shunt_gnd(n4, "200", kind="R")
W(n4, (n4[0] + 5.08, fy)); LBL("FILT_OUT", (n4[0] + 5.08, fy), 0)

# square divider
sy = gr(26)
LBL("BUF_OUT", (fx, sy), 180)
W((fx, sy), (fx + 2.54, sy)); R_H("3.3k", fx + 6.35, sy)
s1 = (fx + 12.7, sy); W((fx + 10.16, sy), s1); J(s1); shunt_gnd(s1, "220", kind="R")
W(s1, (s1[0] + 5.08, sy)); LBL("SQ_DIV", (s1[0] + 5.08, sy), 0)

U5 = Sym("CD4066", "U5", "CD4066", X0 + gr(70), gr(20), fp="Package_DIP:DIP-14_W7.62mm")
for k, v in {"1": "FILT_OUT", "13": "SEL_FILT", "4": "SQ_DIV", "5": "SEL_SQ", "2": "MUX_OUT", "3": "MUX_OUT",
             "9": None, "10": None,
             "14": "+5VA", "7": "GND"}.items():
    C_(U5, k, v)

ends = []
for pn in ("8", "6", "11", "12"):
    p, _ = U5.p(pn)
    e = (p[0] - 2.54, p[1]); W(p, e); ends.append(e)
for a_, b_ in zip(ends, ends[1:]):
    W(a_, b_)
for e in ends[1:-1]:
    J(e)
J(ends[-1])
W(ends[-1], (ends[-1][0], ends[-1][1] + 2.54)); PWR("GND", (ends[-1][0], ends[-1][1] + 2.54))
TXT("C, D unused", ends[0][0] - 17.78, ends[0][1] - 1.27)

# ---------------- coupling, PGA, pot, wiper buffer, VMID ----------------
Y2 = gr(46)
heading("Gain: AC coupling, PGA (x1-x10), digital pot, mid-rail reference", X0, Y2 - gr(9))
cx = X0 + gr(2)
LBL("MUX_OUT", (cx, Y2), 180)
W((cx, Y2), (cx + 2.54, Y2))
L = (cx + 2.54, Y2)
part("C_H", "C", "100n", L[0] + 3.81, Y2, FP_C)
Rn = (L[0] + 7.62, Y2)
nb = (Rn[0] + 5.08, Y2); W(Rn, nb); J(nb)
R_V("1M", nb[0], nb[1] - 3.81)
W((nb[0], nb[1] - 7.62), (nb[0], nb[1] - 10.16)); LBL("VMID", (nb[0], nb[1] - 10.16), 90)
W(nb, (nb[0] + 5.08, Y2)); LBL("PGA_IN", (nb[0] + 5.08, Y2), 0)

U6 = Sym("MCP6S21", "U6", "MCP6S21", X0 + gr(30), Y2 + gr(2), fp=FP_SO8)
for k, v in {"2": "PGA_IN", "3": "VMID", "5": "PGA_CS", "6": "MOSI", "7": "SCK", "1": "PGA_OUT",
             "8": "+5VA", "4": "GND"}.items():
    C_(U6, k, v)
U7 = Sym("MCP4151", "U7", "MCP4161-502", X0 + gr(52), Y2 + gr(2), fp="Package_DIP:DIP-8_W7.62mm")
for k, v in {"5": "PGA_OUT", "7": "VMID", "1": "POT_CS", "2": "SCK", "6": "WIPER", "8": "+5VA", "4": "GND"}.items():
    C_(U7, k, v)
sdi, _ = U7.p("3")
W(sdi, (sdi[0] - 2.54, sdi[1]))
R_H("1k", sdi[0] - 6.35, sdi[1])
W((sdi[0] - 10.16, sdi[1]), (sdi[0] - 12.7, sdi[1])); LBL("MOSI", (sdi[0] - 12.7, sdi[1]), 180)

follower("U3", 1, "AD8032", X0 + gr(72), Y2, "WIPER", "LVL")

# VMID: divider + buffer
vx = X0 + gr(86)
top = (vx, Y2 - 7.62)
R_V("10k", vx, Y2 - 3.81)
C_(items[-1], "1", "+5VA")
nv = (vx, Y2); J(nv)
R_V("10k", vx, Y2 + 3.81); C_(items[-1], "2", "GND")
W(nv, (vx + 7.62, Y2)); J((vx + 7.62, Y2))
C_V("22u", vx + 7.62, Y2 + 3.81, "CP"); C_(items[-1], "2", "GND")
W((vx + 7.62, Y2), (vx + 12.7, Y2)); LBL("VMID_RAW", (vx + 12.7, Y2), 0)
follower("U2", 2, "AD8032", vx + gr(12), Y2, "VMID_RAW", "VMID")

# ---------------- offset + output amp ----------------
Y3 = gr(74)
heading("Offset (PWM DAC) and output amplifier, gain 10, +/-5 V", X0, Y3 - gr(9))
ox = X0 + gr(2)
LBL("OFS_PWM", (ox, Y3), 180)
W((ox, Y3), (ox + 2.54, Y3)); R_H("10k", ox + 6.35, Y3)
o1 = (ox + 12.7, Y3); W((ox + 10.16, Y3), o1); J(o1); shunt_gnd(o1, "100n")
W(o1, (o1[0] + 2.54, Y3)); R_H("10k", o1[0] + 6.35, Y3)
o2 = (o1[0] + 12.7, Y3); W((o1[0] + 10.16, Y3), o2); J(o2); shunt_gnd(o2, "100n")
W(o2, (o2[0] + 5.08, Y3)); LBL("OFS_RC", (o2[0] + 5.08, Y3), 0)
follower("U3", 2, "AD8032", X0 + gr(26), Y3, "OFS_RC", "OFS_V")

hx = X0 + gr(38)
W((hx, Y3 - 10.16), (hx, Y3 - 7.62)); LBL("VMID", (hx, Y3 - 10.16), 90)
R_V("10k", hx, Y3 - 3.81)
nh = (hx, Y3); J(nh)
R_V("10k", hx, Y3 + 3.81); C_(items[-1], "2", "GND")
W(nh, (hx + 5.08, Y3)); LBL("VHALF", (hx + 5.08, Y3), 0)

inverting("U4", 2, "LT1819", X0 + gr(58), Y3, "10k", "10k", "OFS_V", "VHALF", "OFS_BIP", cf=("C23", "10n"))

jo = diffamp("U4", 1, "LT1819", X0 + gr(84), Y3, "470", "4.7k", "LVL", "OFS_BIP", "VMID", cf=("C22", "2.2p C0G"))
W(jo, (jo[0] + 2.54, jo[1])); R_H("49.9", jo[0] + 6.35, jo[1])
W((jo[0] + 10.16, jo[1]), (jo[0] + 15.24, jo[1])); LBL("OUT_R", (jo[0] + 15.24, jo[1]), 0)

# ---------------- output: AC/DC ----------------
Y4 = gr(96)
heading("Output: 50 ohm, AC/DC toggle", X0, Y4 - gr(9))
x4 = X0 + gr(4)
LBL("OUT_R", (x4, Y4), 180)
a = (x4 + 5.08, Y4); W((x4, Y4), a); J(a)
W(a, (a[0] + 2.54, Y4)); part("C_H", "C", "C_AC (TBD, bipolar)", a[0] + 6.35, Y4, "")
b = (a[0] + 12.7, Y4); W((a[0] + 10.16, Y4), b); J(b)
s1a = Sym("SW_DPST", "SW4", "AC/DC", a[0] + 6.35, Y4 - 7.62, unit=1, fp="")
W(a, (a[0], Y4 - 7.62), (a[0] + 1.27, Y4 - 7.62))
W((a[0] + 11.43, Y4 - 7.62), (b[0], Y4 - 7.62), b)
TXT("closed = DC", a[0] + 1.27, Y4 - 13.97)
c = (b[0] + 5.08, Y4); W(b, c); J(c)
shunt_gnd(c, "100k", kind="R")
J1 = Sym("BNC", "J1", "OUTPUT 50R", c[0] + 10.16, Y4, fp="Connector_Coaxial:BNC_Amphenol_B6252HB-NPP3G-50_Horizontal")
W(c, J1.p("1")[0])
C_(J1, "2", "GND")
s1b = Sym("SW_DPST", "SW4", "AC/DC", a[0] + 6.35, Y4 + gr(6), unit=2, fp="")
C_(s1b, "3", "AC_DC")
C_(s1b, "4", "GND")
TXT("SW4B open = AC (A2 high)", a[0] + 1.27, Y4 + gr(6) + 3.81)
# ---------------- op-amp power units and decoupling ----------------
Y5 = gr(97)
heading("Op-amp supplies and decoupling (at the IC pins)", 15.24, gr(89))
px = gr(8)
for ref, lib, neg in (("U2", "AD8032", "GND"), ("U3", "AD8032", "GND"), ("U4", "LT1819", "-5V")):
    opamp_power(ref, lib, px, Y5, neg)
    px += gr(10)
px = gr(6)
Y6 = gr(108)
for rail, val, lib in (("+5VA", "100n", "C"), ("+5VA", "100n", "C"), ("+5VA", "100n", "C"), ("+5VA", "10u", "CP"),
                       ("-5V", "100n", "C"), ("-5V", "10u", "CP_N"), ("+5VA", "100n", "C"), ("+5VA", "100n", "C"),
                       ("+5VA", "100n", "C")):
    c_ = C_V(val, px, Y6, lib)
    C_(c_, "1", rail)
    C_(c_, "2", "GND")
    px += gr(5)
TXT("U2, U3, U4 (+5VA: 100n + 10u), U4 (-5V: 100n + 10u), U5, U6, U7", gr(6), Y6 + gr(5))

NOTES = [
    "fx-gen rev B. Design notes: waveform-gen/hardware/README.md. Stripboard, SOIC on SOP8-DIP adapters.",
    "Levels: AD9833 ~0.55 Vpp -> /2 -> LPF 0.14 Vpp -> PGA x1,2,4,5 -> MCP4161 -> x10 -> 6 Vpp open circuit, 3 Vpp into 50R.",
    "VMID ~2.5 V. OUT = 10(LVL - VMID) + OFS_BIP, OFS_BIP = VMID - OFS_V (about +/-2.4 V). PGA <= 0.7 Vpp: no slew limit to 2.5 MHz.",
    "SPI: AD9833 mode 2, MCP6S21 and MCP4161 mode 0. D12/MISO unused. D5 PWM: TCA0 at ~19.5 kHz, 10-bit.",
    "USB power only, about 150 mA. Check: LT1819 swing and input range on +/-4.8 V, MCP6S21 pinout.",
]
TXT("\n".join(NOTES), X0 + gr(48), gr(91), 1.27)

# ================================================================== emit
def instance(s):
    rot = s.rot
    head = (f'(symbol (lib_id {q("fxgen:" + s.lib)}) (at {r(s.x)} {r(s.y)} {rot}) (unit {s.unit}) '
            f'(in_bom {"no" if s.power else "yes"}) (on_board {"no" if s.power else "yes"}) (dnp no) (uuid {uid(s.ref)})')
    out = [head]
    lib = s.lib
    x, y = s.x, s.y
    if s.power:
        down = rot == 180 or lib == "GND"
        vy = y + (3.81 if down else -3.556)
        if lib == "PWR_FLAG":
            vy = y - 3.81
        out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y)} 0) {FH})')
        out.append(f'(property "Value" {q(s.value)} (at {r(x)} {r(vy)} 0) {F})')
    elif lib in ("R", "C", "CP", "CP_N"):
        out.append(f'(property "Reference" {q(s.ref)} (at {r(x + 2.54)} {r(y - 1.27)} 0) (effects {FONT} (justify left)))')
        out.append(f'(property "Value" {q(s.value)} (at {r(x + 2.54)} {r(y + 1.27)} 0) (effects {FONT} (justify left)))')
    elif lib in ("R_H", "C_H", "L_H"):
        out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y - 2.54)} 0) {F})')
        out.append(f'(property "Value" {q(s.value)} (at {r(x)} {r(y + 2.54 + (0.5 if lib == "C_H" else 0))} 0) {F})')
    elif lib in ("AD8032", "LT1819"):
        if s.unit == 3:
            out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y - 1.27)} 0) (effects {FONT} (justify left)))')
            out.append(f'(property "Value" {q(s.value)} (at {r(x)} {r(y + 1.27)} 0) (effects {FONT} (justify left)))')
        else:
            out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y - 6.35)} 0) {F})')
            out.append(f'(property "Value" {q(s.value)} (at {r(x + 1.27)} {r(y + 2.54)} 0) (effects {FONT} hide))')
    elif lib == "SW_DPST":
        out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y - 3.81)} 0) {F})')
        out.append(f'(property "Value" {q(s.value)} (at {r(x)} {r(y + 2.54)} 0) {F})')
    elif lib in ("SW_Push", "BNC"):
        out.append(f'(property "Reference" {q(s.ref)} (at {r(x)} {r(y - 5.08)} 0) {F})')
        out.append(f'(property "Value" {q(s.value)} (at {r(x + (0 if lib == "SW_Push" else 3.81))} {r(y + (2.54 if lib == "SW_Push" else 3.81))} 0) '
                   f'(effects {FONT}{"" if lib == "SW_Push" else " (justify left)"}))')
    else:  # boxes
        txt = LIB[lib]
        import re
        m = re.search(r'\(rectangle \(start (\S+) (\S+)\) \(end (\S+) (\S+)\)', txt)
        w, h = abs(float(m.group(1))), abs(float(m.group(2)))
        tops = [px for _, px, _, side, _ in PINS[lib] if side == "top"]
        yy = y - h - 1.27
        if tops:
            out.append(f'(property "Reference" {q(s.ref)} (at {r(x + min(tops) - 1.27)} {r(yy)} 0) (effects {FONT} (justify right)))')
            out.append(f'(property "Value" {q(s.value)} (at {r(x + max(tops) + 1.27)} {r(yy)} 0) (effects {FONT} (justify left)))')
        else:
            out.append(f'(property "Reference" {q(s.ref)} (at {r(x - w)} {r(yy)} 0) (effects {FONT} (justify left)))')
            out.append(f'(property "Value" {q(s.value)} (at {r(x + w)} {r(yy)} 0) (effects {FONT} (justify right)))')
    out.append(f'(property "Footprint" {q(s.fp)} (at {r(x)} {r(y)} 0) {FH})')
    out.append(f'(property "Datasheet" "" (at {r(x)} {r(y)} 0) {FH})')
    for n, _, _, _, u in PINS[lib]:
        if u in (s.unit, 0):
            out.append(f'(pin {q(n)} (uuid {uid()}))')
    out.append(f'(instances (project {q(PROJECT)} (path {q("/" + ROOT)} (reference {q(s.ref)}) (unit {s.unit})))))')
    return "\n".join(out)


body = [
    "(kicad_sch (version 20230121) (generator eeschema)",
    f"(uuid {ROOT})",
    '(paper "A3")',
    '(title_block (title "fx-gen: AD9833 function generator") (date "2026-12-07") (rev "B")',
    ' (comment 1 "Firmware: waveform-gen/src/fx-gen.cpp") (comment 2 "Part-DB project: Signal generator")',
    ' (comment 3 "Rev B proposal, not built or simulated yet"))',
    "(lib_symbols\n" + "\n".join(LIB.values()) + "\n)",
]
for a, b in wires:
    body.append(f'(wire (pts (xy {r(a[0])} {r(a[1])}) (xy {r(b[0])} {r(b[1])})) {STROKE} (uuid {uid()}))')
for x, y in sorted(set(juncs)):
    body.append(f'(junction (at {r(x)} {r(y)}) (diameter 0) (color 0 0 0 0) (uuid {uid()}))')
for net, (x, y), ang in labels:
    just = "left bottom" if ang in (0, 90) else "right bottom"
    body.append(f'(label {q(net)} (at {r(x)} {r(y)} {ang}) (fields_autoplaced) '
                f'(effects {FONT} (justify {just})) (uuid {uid()}))')
for x, y in ncs:
    body.append(f'(no_connect (at {r(x)} {r(y)}) (uuid {uid()}))')
for s, x, y, size, bold in texts:
    body.append(f'(text {q(s)} (at {r(x)} {r(y)} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) '
                f'(justify left top)) (uuid {uid()}))')
for s in items:
    body.append(instance(s))
body.append('(sheet_instances (path "/" (page "1")))')
body.append(")")

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write("\n".join(body) + "\n")
lib_txt = ["(kicad_symbol_lib (version 20220914) (generator fxgen)"]
for t in LIB.values():
    lib_txt.append(t.replace('(symbol "fxgen:', '(symbol "', 1))
lib_txt.append(")")
open(os.path.join(OUT, PROJECT + ".kicad_sym"), "w", encoding="utf-8", newline="\n").write("\n".join(lib_txt) + "\n")
open(os.path.join(OUT, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(
    '(sym_lib_table\n  (version 7)\n  (lib (name "fxgen")(type "KiCad")(uri "${KIPRJMOD}/fx-gen.kicad_sym")(options "")(descr "fx-gen symbols"))\n)\n')
json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 1}, "sheets": [[ROOT, "Root"]]},
          open(os.path.join(OUT, PROJECT + ".kicad_pro"), "w"), indent=2)
print("symbols", len(items), "wires", len(wires), "labels", len(labels), "nc", len(ncs))
