# fx-gen hardware, rev B

AD9833 function generator with a filtered, buffered 50 Ω output, digital amplitude and offset control, and an AC/DC switch. Runs from the Nano Every's USB 5 V. Built on stripboard, SOIC parts on SOP8→DIP adapters.

Schematic: [fx-gen.kicad_sch](fx-gen.kicad_sch) (KiCad 7+, custom symbols in `fx-gen.kicad_sym`). Part-DB project: Signal generator.

## Spec

| | |
|---|---|
| Power | 5 V from Nano Every USB only. No relays, no DC jack |
| Waveforms | Sine, triangle (filtered), square (bypasses the filter) |
| Frequency | 10 Hz – 2.5 MHz sine at full amplitude. Triangle clean to ~200 kHz; square edges ~0.1–0.25 µs |
| Amplitude | ~5 mVpp – 6 Vpp open circuit (3 Vpp into 50 Ω). Steps < 1 % down to ~0.7 Vpp, 5.3 mV absolute below |
| Offset | ±2.4 V in ~5 mV steps (DC mode only) |
| Output | 50 Ω, BNC, AC/DC toggle |

## Block diagram

```
AD9833 ─► 1k/1k ÷2 ─► U2A buffer ─┬─► 5th-order LPF 3.4 MHz ──► CD4066 A ─┐
                                  └─► ÷16 divider (square) ───► CD4066 B ─┴─► 100n + 1M to VMID
   ─► MCP6S21 PGA ×1, 2, 4, 5 (ref VMID) ─► MCP4161 pot (PGA_OUT↔VMID) ─► U3A buffer (LVL)
   ─► U4A diff amp ×10: OUT = 10·(LVL − VMID) + OFS_BIP ─► 49.9 Ω ─► AC/DC switch ─► BNC

PWM D5 ─► 2× RC ─► U3B buffer (OFS_V) ─► U4B: OFS_BIP = VMID − OFS_V
+5VA ─► 10k/10k + 22µ ─► U2B buffer ─► VMID (2.5 V)
```

## Stages

1. **DDS, U1 (AD9833 module).** Sine/triangle 0.04–0.65 V (0.6 Vpp). Square mode: about 0 V to the supply. Module clock probably 25 MHz (check the crystal), giving about 0.09 Hz resolution.
2. **Divider and buffer.** R21/R22 (1k/1k) halve the DDS output (sine 0.27 Vpp, square 2.5 Vpp) so the PGA never has to swing more than 0.7 Vpp (see 7). U2A (AD8032, +5VA) follower, so the filter and divider don't load it.
3. **LPF (sine/triangle).** 5th-order Butterworth LC, 200 Ω both ends, fc ≈ 3.4 MHz: 200 Ω series, 150 pF shunt, 15 µH, 470 pF shunt, 15 µH, 150 pF shunt, 200 Ω load. Make 150 pF from 100 p + 47 p. Output 0.14 Vpp (the terminations halve it). −0.2 dB at 2.5 MHz, about −80 dB at 24 MHz, the first alias at 1 MHz out. A 7th-order filter isn't needed.
4. **Square path.** 3.3 kΩ / 220 Ω divider: about 0.16 Vpp, same DC level as the filter output (~78 mV), so switching waveform doesn't step the output.
5. **Selector, U5 (CD4066, +5VA).** Switch A: filter output (D8, SEL_FILT). Switch B: square divider (A0, SEL_SQ). Never both on. C and D unused, tied to GND.
6. **AC coupling.** 100 nF series, 1 MΩ to VMID: fc = 1.6 Hz. MCP6S21 input bias is pA, so 1 MΩ adds no offset.
7. **Coarse gain, U6 (MCP6S21, VREF = VMID).** Gains 1, 2, 4, 5 used: 0.14–0.68 Vpp around 2.5 V. DC level doesn't change with gain. Slew rate is 4 V/µs at ×1–2 and 11 V/µs at ×4–10. At 2.5 MHz the worst cases (×2 at 0.27 Vpp, ×5 at 0.68 Vpp) need about half that, so no slew distortion.
8. **Fine level, U7 (MCP4161-502, 5 kΩ, 257 steps, non-volatile wiper).** P0A = PGA_OUT, P0B = VMID, P0W = WIPER. SDI/SDO pin from MOSI through 1 kΩ, write-only.
9. **Level buffer, U3A (AD8032).** Buffers the wiper so the 5 kΩ pot isn't loaded. Output net LVL.
10. **VMID, U2B (AD8032).** 10k/10k divider from +5VA with 22 µF, then a follower: about 2.4–2.5 V. No capacitor directly on the op-amp output.
11. **Offset.** D5 10-bit PWM at ~19.5 kHz (firmware sets TCA0) → 2 × RC (10k / 100 nF), ripple < 1 mV → U3B follower (OFS_V, 0–5 V) → U4B (LT1819, ±5 V) inverting, 10k/10k, + input at VHALF = VMID/2: OFS_BIP = VMID − OFS_V ≈ ±2.4 V. C23 (10 nF) across the 10k feedback keeps this 400 MHz amp stable on stripboard and filters the PWM ripple further.
12. **Output amp, U4A (LT1819, ±5 V).** Difference amplifier, 470 Ω in / 4.7k feedback: OUT = 10·(LVL − VMID) + OFS_BIP. The gain sits here because the LT1819 has slew rate to spare (6 Vpp at 2.5 MHz needs 47 V/µs). C22 (2.2 pF C0G) across the 4.7k feedback rolls it off at ~15 MHz (−0.1 dB at 2.5 MHz) and stops stray strip capacitance at the − input making it oscillate. Up to ±3 V signal plus offset; firmware keeps |peak| + |offset| ≤ ~3.3 V. DC errors in LVL − VMID (op-amp and PGA offsets) are ×10, up to tens of mV: calibrate them out with the offset DAC.
13. **Output.** 49.9 Ω back-termination → S1 (2-pole toggle) → BNC. DC: S1a shorts the AC capacitor. AC: capacitor in series (value to be chosen), 100 kΩ bleed from BNC to GND. S1b to A2 (INPUT_PULLUP): the LCD shows AC/DC, and offset is forced to 0 in AC mode.

## Levels

| Point | Sine/triangle | Square |
|---|---|---|
| AD9833 VOUT (2k load) | ~0.55 Vpp | ~5 Vpp |
| After ÷2 | 0.27 Vpp | 2.5 Vpp |
| After LPF / divider | 0.14 Vpp | 0.16 Vpp |
| PGA ×1, 2, 4, 5 | 0.14–0.68 Vpp | 0.16–0.78 Vpp |
| Pot × k/256 | 0–0.68 Vpp | 0–0.78 Vpp |
| BNC, open circuit (×10) | 0–6.0 Vpp (clamped) | 0–6.0 Vpp (clamped) |

Amplitude: pick the smallest PGA gain that reaches the target, then set the pot. That keeps the wiper code ≥ 128, so steps are ≤ 0.8 %. Calibrate one level constant per waveform group and a gain error per PGA gain. Above ~1 MHz the pot (2 MHz −3 dB at mid-scale into the datasheet's 30 pF; the load here is smaller) and the PGA roll off a little: store a level correction against frequency, measured once with a scope. U7 is the non-volatile MCP4161: write only the volatile wiper (address 0x00). The EEPROM wiper (0x02) sets the power-up level; program it once to a low code if a quiet start is wanted.

## Power (USB, about 4.75–5.25 V)

| Rail | From | Feeds |
|---|---|---|
| +5V | USB via the Nano Every | Nano, LCD, encoder, AD9833 module, P125 input |
| +5VA | +5V → 10 µH → 47 µF + 100 nF | AD8032 ×2, LT1819 V+, CD4066, MCP6S21, MCP4161, VMID divider |
| −5V | P125 inverter → 10 µH → 47 µF (+ to GND) + 100 nF | LT1819 V− |

100 nF at every IC supply pin, plus 10 µF at the LT1819. Estimated total about 150 mA.

## Nano Every pins

| Pin | Net | Pin | Net |
|---|---|---|---|
| D2 | ENC_CLK (interrupt) | D10 | DDS_FSYNC |
| D3 | ENC_DT (interrupt) | D11 | MOSI (all three SPI parts) |
| D4 | ENC_SW, step size | D12 | free (MISO unused) |
| D5 | OFS_PWM (TCA0) | D13 | SCK |
| D6 | PGA_CS | A0 | SEL_SQ |
| D7 | POT_CS | A1 | BTN_MODE, next field |
| D8 | SEL_FILT | A2 | AC/DC sense |
| D9 | BTN_WAVE | A4/A5 | I2C, LCD 0x27 |

## Firmware changes (`src/fx-gen.cpp`)

- `platformio.ini`: platform `atmelmegaavr`, board `nano_every`.
- SPI transactions per device: AD9833 mode 2, MCP6S21 and MCP4161 mode 0.
- Waveform change: set AD9833 OPBITEN for square and switch the CD4066 at the same time.
- TCA0: 10-bit PWM at ~19.5 kHz on D5 (D9 and D10 share the timer but are only used as a button and a chip select).
- UI: MODE cycles frequency / amplitude / offset; the encoder sets the value; encoder push sets the step; WAVE cycles the waveform; read and show AC/DC.
- Calibration in EEPROM: DDS level per waveform, PGA gain errors, output offset per PGA gain, PWM code for 0 V, offset volts per code, level correction against frequency above 1 MHz.
- Amplitude: PGA gains 1, 2, 4, 5 only (higher gains clip the ×10 output stage).

## Parts

| Part | Part-DB | Qty |
|---|---|---|
| Arduino Nano Every | P048 | 1 |
| AD9833 module | P167 | 1 |
| LCD1602 + I2C backpack | P077 | 1 |
| KY-040 encoder | P162 | 1 |
| Push buttons | P166 | 2 |
| 2-pole toggle switch | P166? | 1 |
| AD8032 | P328 | 2 |
| LT1819 | P317 / P323 | 1 |
| MCP6S21 | P321 | 1 |
| CD4066 | P099 | 1 |
| MCP4161-502E | P389 (on order, SOIC) | 1 |
| SOP8→DIP adapters | P320 | 5 (MCP4161 is SOIC, E/SN) |
| −5 V inverter module | P125 | 1 |
| Inductors 15 µH ×2, 10 µH ×2 | P337 | 4 |
| MLCC 100p, 47p, 470p, 10n, 100n (~12), 2.2p C0G | P017 | |
| 47 µF ×2 | P021 | 2 |
| 22 µF | P019 | 1 |
| BNC socket | P375 | 1 |
| Stripboard | P217 / P374 | 1 |
| AC output capacitor | to source | 1 |

Resistors (1 % metal film; no general resistor kit is recorded in Part-DB): 10k ×8, 1k ×3, 470 Ω ×2, 4.7k ×2, 200 Ω ×2, and one each of 3.3k, 220 Ω, 49.9 Ω, 100k, 1M. The 470 Ω pair and the 4.7k pair set the output stage's balance: match each pair with a meter.

## Check while building

- LT1819 on about ±4.8 V: output swing into 100 Ω. Its inputs now sit at 2–3 V. If the swing is tight, lower the firmware maximum.
- LT1819 stability: with no signal, look at OUT_R on a scope of 100 MHz or more. Fuzz means oscillation: shorten C22's leads or try 3.3 pF.
- AD9833 module: square-mode amplitude, and any parts on its VOUT pin. The ÷2 assumes OUT is the chip's VOUT (internal 200 Ω load); if the levels differ much from the table, change R22.
- MCP6S21 pinout against the datasheet before wiring the adapter.
- D5 on TCA0 in the Nano Every core's pin map.
- Stripboard: short tracks around the LT1819 adapter, cut unused strip ends, decoupling right at the pins.
