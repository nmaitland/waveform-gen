# fx-gen rev B – stripboard layout

One board, 24 strips × 56 holes, fits a P217 board (6.5 × 14.5 cm). Generated from `../fx-gen.kicad_sch`: `run_vero.py single` checks every strip, cut, link and wire against the schematic netlist (no opens, no shorts, no lead under another part's body) and redraws the images.

Rows are lettered from the top, columns numbered from the left **as seen from the component side**. The copper-side picture is mirrored, so the numbers run right to left there.

![component side](single_comp.png)
![copper side](single_copper.png)

- Blue lines: bare wire links, straight along a column.
- Magenta dashed lines: insulated wires, soldered at both ends, any route. They carry the Nano's signals to the analog side. Lay them flat and keep them off the output stage (U4, R15–R19) where you can.

## Check before cutting

- **Nano Every pin order.** The Nano sits in two 15-way female headers, A46–O46 and A52–O52, USB toward the top edge. Pin order is taken from KiCad's `Module:Arduino_Nano` footprint, turned 180°: left header top to bottom D13, 3V3, AREF, A0…A7, 5V, RST, GND, VIN; right header D12, D11…D2, GND, RST, RX0, TX1. Check this against the silkscreen on your board before soldering the headers.
- SOP8→DIP adapters (P320) are drawn with 0.3 in rows. If yours are 0.4 in, the layout needs redoing.
- AD9833 module pins in order VCC, DGND, SDATA, SCLK, FSYNC, AGND, OUT, top to bottom (L12–R12). Its board hangs to the left over columns 6–11, so nothing tall goes there.
- PS1 (P125 −5 V module) is drawn as a 3-pin socket in holes J2, K2, L2 = −VO, GND, VIN. Match the module's own pin order; use short wires if it differs.
- Inductors are assumed axial (0410 size) on 0.5 in spacing.
- Two-lead parts spanning one strip (0.1 in) stand on end; C8 and C22-type ceramics on 0.2 in stand on end too.
- U4 (LT1819) decoupling sits at the pins: C15 (V+) at C33–B33, C17 (V−) at F27–G27, both straight onto a GND strip. Row B from 30 to 44 is GND for this; OFS_BIP crosses over the adapter on an insulated wire (D36–B28).
- C22 (2.2 pF across R18) must be C0G/NP0, leads as short as possible. It and C23 (10 nF across R14) keep the LT1819 stable.
- The +5V wire (L45–L14) feeds the whole analog side, about 150 mA: use thicker wire than the signal wires.
- The MUX_OUT wire (O38–T50) is analog: keep it short and flat on the board, away from the Nano.

## Panel wiring

Dupont leads from the board headers to the panel parts.

| Header | Pins | To |
|---|---|---|
| H1 encoder | ENC_SW, ENC_DT, ENC_CLK, GND | KY-040 SW, DT, CLK, GND. Its + goes to H8 |
| H8 | +5V | KY-040 + |
| H3 | BTN_WAVE | WAVE button; its other side to H7 |
| H5 | BTN_MODE, AC_DC, GND | MODE button; AC/DC toggle pole b (AC_DC to GND in DC). MODE and pole b share the GND pin: link them on the panel |
| H7 GND | GND, GND | WAVE button, spare |
| H4 LCD | SDA, SCL, GND, +5V | LCD backpack SDA, SCL, GND, VCC |
| J4 AC/DC | OUT_R, OUT_N | AC/DC toggle pole a. Solder C12 (AC coupling cap) across these two lugs |
| J1 BNC | OUT_N, GND | BNC centre and shell. Better: wire the toggle straight to the BNC and use J1 for GND only |

USB power comes in through the Nano. Earlier two-board drawings (`analog_*`, `digital_*`, `layout_analog.py`, `layout_digital.py`) are kept for reference only.

## Build list
### fx-gen rev B – single board

Board: 24 strips × 56 holes (rows A–X, columns 1–56). Strips run left–right.

**Track cuts (92)**, by column: J7, N11, O11, P11, R11, H13, I13, M13, J15, K15, L15, P15, C20, I20, J20, K20, L20, M21, N21, O21, P21, D22, R22, U23, B24, E24, I25, J25, L25, P25, B29, C29, D29, E29, F29, I29, J29, K29, L29, T29, U29, V29, W29, R32, U32, K33, W33, I34, E35, J35, O36, D37, F37, R37, V37, C38, A41, E41, H41, K41, L41, N41, O41, R44, B45, G45, J45, K45, M45, S48, T48, A49, B49, C49, D49, E49, F49, G49, H49, I49, J49, K49, L49, M49, N49, O49, R52, S52, T52, U52, V52, W52

**Wire links (38)**, component side:

| Link | Net |
|---|---|
| H2–A2 | +5VA |
| H3–S3 | +5VA |
| G1–K1 | GND |
| G37–M37 | GND |
| M4–Q4 | GND |
| E11–G11 | GND |
| B9–E9 | GND |
| J16–O16 | SCK |
| L18–Q18 | GND |
| P16–S16 | +5VA |
| L23–P23 | PGA_OUT |
| J24–N24 | VMID |
| I24–A24 | +5VA |
| M29–Q29 | GND |
| P30–S30 | +5VA |
| I27–J27 | LVL |
| L27–M27 | GND |
| J32–K32 | OFS_V |
| A32–C32 | +5VA |
| I33–P33 | +5VA |
| B38–G38 | GND |
| E40–N40 | VMID |
| R31–U31 | DDS_DIV |
| T32–Q32 | GND |
| V31–W31 | BUF_OUT |
| U26–V26 | VMID |
| V25–N25 | VMID |
| W24–S24 | +5VA |
| U19–Q19 | GND |
| U22–X22 | GND |
| S49–T49 | MUX_OUT |
| W50–X50 | GND |
| P55–R55 | +5VA |
| T55–U55 | GND |
| U56–X56 | GND |
| K42–L42 | +5V |
| M42–N42 | GND |
| J41–M41 | GND |

**Insulated wires (12)**, component side, soldered at both ends:

| From | To | Net |
|---|---|---|
| D36 | B28 | OFS_BIP |
| L45 | L14 | +5V |
| A44 | O14 | SCK |
| D44 | V49 | SEL_SQ |
| B53 | N14 | MOSI |
| C53 | P14 | DDS_FSYNC |
| E53 | S56 | SEL_FILT |
| F53 | I14 | POT_CS |
| G53 | M14 | PGA_CS |
| H53 | H39 | OFS_PWM |
| O38 | T50 | MUX_OUT |
| L55 | M44 | GND |

**Parts**

| Ref | Value | Holes |
|---|---|---|
| PS1 | P125 −5 V module (−VO / GND / VIN; check the module's pin order) | 3 pins J2–L2: J2 −VO, K2 GND, L2 +5V |
| L2 | 10µ | J4 – F4 |
| C4 | 100n | F3 – G3 |
| L1 | 10µ | L5 – H5 |
| C2 | 100n | H7 – G7 |
| C1 | 47µ | H9 (+) – G9 (−) |
| C3 | 47µ | F16 (−) – G16 (+) |
| U1 | AD9833 module | 7 pins L12–R12: L12 1, M12 2, N12 3, O12 4, P12 5, Q12 6, R12 7 |
| U7 | MCP4161-502 | pin 1 at I19, pin 8 at I22 |
| U6 | MCP6S21 | pin 1 at P22, pin 8 at P19 (turned 180°) |
| R6 | 1k | N17 – K17 |
| C20 | 100n | P17 – Q17 |
| C21 | 100n | A23 – B23 |
| R5 | 1M | N26 – O26 |
| U3 | AD8032 | pin 1 at I28, pin 8 at I31 |
| C14 | 100n | I32 – G32 |
| R9 | 10k | H38 – K38 |
| R10 | 10k | K36 – L36 |
| C10 | 100n | K39 – M39 |
| C11 | 100n | L35 – M35 |
| U4 | LT1819 | pin 1 at C28, pin 8 at C31 |
| R19 | 49.9 | C22 – C18 |
| R18 | 4.7k | D25 – C25 |
| C22 | 2.2p | D26 – C26 |
| R17 | 470 | J23 – D23 |
| R15 | 470 | I26 – E26 |
| R16 | 4.7k | B27 – E27 |
| C15 | 100n | C33 – B33 |
| C16 | 10µ | A39 (+) – B39 (−) |
| R14 | 10k | E32 – D32 |
| C23 | 10n | E33 – D33 |
| R13 | 10k | J34 – E34 |
| R11 | 10k | E36 – F36 |
| R12 | 10k | F35 – G35 |
| C18 | 10µ | F20 (−) – G20 (+) |
| C17 | 100n | F27 – G27 |
| J4 |  | 2 pins C12–D12: C12 OUT_R, D12 OUT_N |
| J1 |  | 2 pins D14–E14: D14 OUT_N, E14 GND |
| R20 | 100k | D18 – E18 |
| U2 | AD8032 | pin 1 at W30, pin 8 at W27 (turned 180°) |
| R21 | 1k | R20 – R24 |
| R22 | 1k | R26 – Q26 |
| C13 | 100n | W23 – X23 |
| R7 | 10k | S22 – T22 |
| R8 | 10k | T21 – U21 |
| C9 | 22µ | T17 (+) – U17 (−) |
| R1 | 200 | V33 – R33 |
| C5 | 150p | R34 – Q34 |
| L3 | 15µ | R35 – R40 |
| C6 | 470p | R41 – Q41 |
| L4 | 15µ | R42 – R47 |
| C7 | 150p | R48 – Q48 |
| R2 | 200 | R49 – Q49 |
| R3 | 3.3k | V34 – U34 |
| R4 | 220 | U36 – T36 |
| U5 | CD4066 | pin 1 at R51, pin 14 at R54 |
| C8 | 100n | O37 – O35 |
| C19 | 100n | P53 – Q53 |
| A1 | Nano Every | 30 pins A46–O52: A46 16, A52 15, B46 17, B52 14, C46 18, C52 13, D46 19, D52 12, E46 20, E52 11, F46 21, F52 10, G46 22, G52 9, H46 23, H52 8, I46 24, I52 7, J46 25, J52 6, K46 26, K52 5, L46 27, L52 4, M46 28, M52 3, N46 29, N52 2, O46 30, O52 1 |
| H5 |  | 3 pins E43–G43: E43 BTN_MODE, F43 AC_DC, G43 GND |
| H4 |  | 4 pins H43–K43: H43 SDA, I43 SCL, J43 GND, K43 +5V |
| H8 |  | 1 pins K44–K44: K44 +5V |
| H3 |  | 1 pins D56–D56: D56 BTN_WAVE |
| H1 |  | 4 pins I56–L56: I56 ENC_SW, J56 ENC_DT, K56 ENC_CLK, L56 GND |
| H7 |  | 2 pins L53–L54: L53 GND, L54 GND |
