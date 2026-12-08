# Design review

This summarises the AI-assisted schematic review (December 2026) and the schematic-level decisions that came out of it. The PCB layout is being redone, so layout notes are not included here.

---

## Schematic fixes applied

| # | Problem | Fix | Sheet |
|---|---|---|---|
| 1 | **BOOT0 floats** when there's no jumper on J2, so the MCU can boot into the ROM bootloader at random | Added **R32 100k** from BOOT0 to GND. With the J2 jumper fitted, BOOT0 still sees about 3.0 V through R15 10k | mcu |
| 2 | **DRV8320S SDO is open-drain.** The 100k pull-up (R24) gives about 1 µs rise time through the isolator, so SPI read-back fails above a few hundred kHz | **R24 100k → 4.7k** | gate_driver |
| 3 | **CAN connector had no GND pin.** The logic domain is galvanically isolated, so the CAN common mode had no reference. It also had no second connector for daisy-chaining | **J6 "CAN in" + J11 "CAN out": 2× JST-GH 4-pin (SM04B-GHS-TB), pinout 1 NC, 2 CANH, 3 CANL, 4 GND** | can_encoder |
| 4 | **UART header had no GND pin**, for the same reason | **J5 → 3-pin (TX, RX, GND)** | mcu |
| 5 | C15 (ITP0348 3V3 output cap) had the value "?C" | **10 µF** | power |

These were checked with a netlist diff, which showed only these changes. ERC shows no new violations.

## Open items (need a decision)

- [ ] **TVS clamp vs. FET rating.** At its rated pulse current, D3 (SMBJ48CA) clamps at about 77 V. That's above the 60 V rating of the SiR182DP FETs and the DRV8320's 65 V absolute maximum. No SMBJ part clamps below 60 V on a 36 V (≤ 42 V) bus. Options are 80 V FETs, or an SMBJ40A/43A-class part plus more bulk capacitance. A unidirectional part ("A", not "CA") also suits a DC rail better.
- [ ] **Q2/Q3 (DMN10H220L)** have a gate threshold of up to 2.5 V but are driven from 3.3 V. They'll probably work at the ~2 mA LED/optocoupler current, but a logic-level part (BSS138, DMG2302U; same SOT-23 pinout) is safer.
- [ ] **FB1/FB2 have no value.** Pick the ferrite bead the AMC131M03 datasheet recommends.
- [ ] **Temperature sensing.** TH1 is on the logic-side ground, so it measures board temperature, not FET temperature. For FET temperature, put an NTC on the power side into AMC131M03 AIN2, which is unused.
- [ ] **No DC-bus voltage sensing.** The same spare AMC131M03 input (AIN2P, pin 6) could read a resistor divider on the bus.
- [ ] ISO7762 channel A is unused (INA, U9 pin 2, and OUTA, pin 15, after the channel permutation below). Consider tying INA to GND1.
- [ ] AS5047P: the datasheet suggests 100 nF on VDD **and** 1 µF on VDD3V3. Each pin has only 100 nF now.
- [ ] DRV_EN relies on the DRV8320's internal pull-down. An external ~100k to GNDPWR would make it explicit.

Checked and OK: the TIM1 complementary PWM pins, the SPI1/2/3 pin choices, the isolator channel directions, ISO7760**F** (outputs fail low) on the PWM lines, the DRV charge-pump caps, the Kelvin shunt orientation and the CAN pins.

---

## Schematic changes made alongside the layout work

- **MCU pin remap** (net names unchanged, `.ioc` updated): PWM on TIM1 (CH1/CH1N = phase B on PA8/PB13, CH2/CH2N = phase A on PA9/PB14, CH3/CH3N = phase C on PA10/PB15); DRV8320 on SPI3 (PC10/PB4/PC12, CS PA15, FAULT PB5 on EXTI5 falling, EN PB6); AMC131M03 on SPI2 (PB10/PC2/PC3, CS PC1, DRDY PA2, SYNC PA3) clocked by MCO2 (PC9, HSE 8 MHz); AS5047P on SPI1 (PA5/PA6/PA7, CS PA4); CAN1 PB8/PB9; UART header on USART6 (PC6/PC7); T_SENSE on ADC1_IN15 (PC5).
- **U9 (ISO7762) channels permuted:** A unused, B = CS, C = SCLK, D = MOSI (E/F unchanged).
- **SMD reset button and optocoupler:** SW1 is an XKB TS-1187A 5.1 × 5.1 mm tactile switch. U5 uses the gull-wing (SMD) lead form of the same DIP-4 optocoupler (`SMDIP-4_W9.53mm`), with the same pinout.
- **DC-link capacitors:** C11–C13 (3× 10 µF) were removed. The bus keeps 7× 10 µF ceramics, 3× 1 µF hot-loop caps and the 220 µF bulk cap.

## Gate-drive channel mapping (decided: option a)
The DRV8320's gate pins leave the package in the order A (south edge), B (east edge, south), C (east edge, north). The FET column under it runs B / A / C from top to bottom, so the B and C gate bundles crossed. The driver's three channels are identical, so they're rotated instead of moving any parts or copper:

| DRV channel | U4 pins | Drives | FETs | Shunt | Phase pad |
|---|---|---|---|---|---|
| A | 5–8, 25–26 | **phase C** | Q11 / Q12 (bottom pair) | R6 | J9 |
| B | 9–12, 27–28 | **phase A** | Q7 / Q8 (middle pair, under U4) | R4 | J7 |
| C | 13–16, 29–30 | **phase B** | Q9 / Q10 (top pair) | — (SLC tied to GNDPWR) | J8 |

The ISO7760 channels (U8) are reassigned the same way, so its outputs OUTA–OUTF line up one-to-one with U4 pins 25–30. That makes the HV-side PWM links between U8 and U4 crossing-free (before the change there were 3 crossings).

Net names are unchanged everywhere: `INHA_ISO` (TIM1 CH2, PA9) still drives phase A, `A_SENSE` is still phase A's shunt, and so on. Only labels in `gate_driver.kicad_sch` changed, and a note next to U4 records the mapping. Measured on straight-line connections, gate crossings drop from 6 to 1, and total gate length drops from 60 mm to 49 mm. The one remaining crossing is GHC/GLC inside phase C. It goes away because those two gates are on different FETs and leave U4 through separate vias.

**Firmware notes:**
- DRV8320S SPI per-phase fault bits (VDS_HA, VDS_LA, VGS_HA, VGS_LA, … for B and C) use the **driver's** channel letters. Bit "A" means phase C, "B" means phase A and "C" means phase B.
- Use 6x or 3x PWM mode. 1x mode assigns fixed roles to the INHA/INLA… pins (commutation table, hall inputs), and those no longer match the phases.

## Next steps
1. Order U5 in the SMD gull-wing lead form (for example PC817 "S" type or EL817S). Its symbol is generic and has no part number.
2. Optional: rename the sense and CAN nets to `+`/`-` or `P`/`N` (for example `CAN_P`/`CAN_N`). KiCad's interactive differential-pair router and diff-pair rules only recognise those suffixes.
