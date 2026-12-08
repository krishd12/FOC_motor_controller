# Design review & layout notes

This summarises the AI-assisted schematic review and the current layout (December 2026). The full working notes, scripts and pre-edit backups are on the [`ai-revision`](https://github.com/krishd12/FOC_motor_controller/tree/ai-revision) branch, under `AI_revision/`.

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

## Layout (v3 → v5, now 70 × 60 mm)

### Floor plan
- The encoder U6 is at the exact centre of the board on the bottom side, which faces the magnet. M3 mounting holes are 3.5 mm in from each corner.
- An **L-shaped 1.5 mm isolation barrier** separates the logic block (where the MCU and encoder are) from the power strip and the bottom power band. The barrier area allows no copper on any layer. Only U2 (DC/DC), U3 (AMC131M03), U5 (optocoupler), U8 and U9 (isolators) cross it.
- The isolators sit across the barrier right next to the DRV8320, so its logic pins reach them in a few millimetres and no logic trace crosses the power stage.
- The half-bridge caps are oriented with VM beside each high-side drain and GND beside each low-side source. Each shunt's force pad is beside its low-side source.
- The AMC131M03 RC filters are directly under its input pins. Test points TP4–TP7 for the current-sense lines are on the bottom side.

### Stack-up (decided: JLCPCB 4-layer, 2 oz outer copper, ENIG)
| Layer | Logic side | Power side |
|---|---|---|
| F.Cu | signals + GND pour | DC-link strips under C4–C9, +36V pass-through bus (J1 → F1 and J1 → J10), GNDPWR pour elsewhere |
| In1.Cu | GND plane | GNDPWR plane |
| In2.Cu | +3V3 plane | +36V_FUSED under the power stage, +36V pass-through strip beside the phase pads, GNDPWR elsewhere |
| B.Cu | signals + GND pour | VM, GNDPWR, shunt-sense (SLx) and switch-node (SHx) pours to the phase pads, GNDPWR pour elsewhere |

The outer GND/GNDPWR pours have the lowest priority, so they only fill what the signals and power pours leave free. The stitching-via grid that tied them to In1 was removed in v3 and is to be added by hand. Rule `outer_2oz_minimums` in the `.kicad_dru` holds outer-layer tracks and clearances to 0.2 mm for 2 oz etching. Confirm the 2 oz 4-layer stack-up and its minimums with JLCPCB when you order.

### Layout changes in this pass
- **CAN:** J6 (in) and J11 (out) are on the left edge with U7's bus pins facing them. CANH/CANL run as a straight 0.2 mm / 0.25 mm-gap pair on F.Cu. CANL makes one short B.Cu hop near J11, and the J4 termination jumper sits right on the bus.
- **Resonator:** Y1 is right under the MCU clock pins (OSC_IN/OSC_OUT a few mm long, 45° entries). The rule area `AI_Y1_KEEPOUT` removes every plane and pour on all four layers under it, as the resonator datasheet asks. Its GND goes through one short stub and via outside the keepout.
- **MCU decoupling** moved to the bottom side, directly under U1, so the top side has room for clean fan-out.
- **LEDs:** D2 (EN) is on the left edge below the CAN block, and D4 (FAULT) is at the top right beside its driver Q1, both with silk labels. "CAN IN"/"CAN OUT" and the LV/HV domain labels are on the silkscreen too.
- **Stitching vias:** the general GND/GNDPWR grid was removed in v3 (to be added by hand). Vias that carry current or join a pour to its plane were kept: the DC-link strips, the high-side drain pours to the In2 VM plane and the low-side GNDPWR pours to In1.
- **Gate drive:** all 11 gate-loop nets (GHx/SHx/GLx/SLx) run from U4 straight down through one via each into the bottom-side FETs. To make room, the cap columns beside U4 moved apart. In v3, C32/C33 were re-placed further left so the charge-pump nets (CPL, CPH, VCP) run on F.Cu without crossings, and GHC drops to B.Cu just below Q8.

### Layout v4 changes
- **SMD only for the reset button and the enable optocoupler:** SW1 is an XKB TS-1187A 5.1 × 5.1 mm tactile switch. U5 uses the gull-wing (SMD) lead form of the same DIP-4 optocoupler (`SMDIP-4_W9.53mm`), with the same pinout, still straddling the barrier.
- **+36V pass-through bus:** J1 → F1 and J1 → J10 were 0.2 mm tracks, and the B.Cu one cut through the SHA/SHB/SHC pours. They are now a pour on F.Cu (about 2 mm wide beside the phase pads, wider at the connector pins) and a matching strip on In2, so the bottom-side phase pours are no longer split. The D3 GND via moved off the fuse neck, and three extra vias tie the fuse output to the In2 VM plane.
- **DC-link caps:** C4–C9 stay as one column on F.Cu over the FETs' switch-node side, with a via between every pair of caps on each side: VM vias down to the In2 plane that feeds the high-side drains, and GND vias down to In1. The column's GND pour also reaches J1's GND pin. The top side directly above the high-side drains carries the DRV gate and sense fan-out. The bottom side beside them already holds the 1 µF hot-loop caps C1–C3 and the shunts, so there was no space to put the bulk caps there. C11–C13 (3× 10 µF) were removed from the schematic and the board. C10 and C31 stay beside U4 as its local VM decoupling. The bus keeps 7× 10 µF ceramics, 3× 1 µF hot-loop caps and the 220 µF bulk cap.
- **Sense links:** the redundant SHx traces from the FET side to the phase pads were removed (they crossed the new +36V bus). U4's SHx pins still reach the switch nodes through their vias into the bottom-side phase pours.
- **Top silkscreen:** boxed, titled blocks for every functional area, pin labels on the SWD/UART/BOOT0 headers, A/B/C phase labels, VBUS IN/OUT, and LV/HV and isolation-barrier labels. D2/R19 moved below the CAN block so it could be boxed.

### Layout v5 changes (70 × 60 mm)
- **Board shrunk from 70 × 68 to 70 × 60 mm** by removing the empty strip along the top edge. Topology, pinout and the isolation barrier are unchanged.
- **Isolators:** U8 (ISO7760F, PWM) moved down onto the top side right beside the MCU, straddling the barrier. U9 (SPI isolator) is on the bottom side directly above the encoder.
- **Encoder:** U6 is centred on the bottom side at the board centre and **rotated 180°** so its SPI pins face U9 without crossings. The magnet angle reading shifts by 180°, so the firmware's encoder offset must be calibrated on this board (it has to be calibrated per board anyway).
- **LV passives** were packed into grid-aligned blocks on the top side (NTC, 3V3 IN, BOOT, DRV ENABLE, ADC HV SUPPLY, CURRENT SENSE). R21/R22 (encoder pull-ups) sit just below U6 on the bottom side.
- **U8 decoupling:** C42 (VCC1) is about 6 mm from U8's VCC1 pin, at the edge of the DIGITAL ISOLATION block. It connects through the +3V3 (In2) and GND (In1) planes, which have very low impedance over that distance.
- **Gate inputs:** INHA_ISO and INLB_ISO were rerouted around the new U8/U6 positions. INLA_ISO runs on In2 for about 11 mm, which cuts a thin slot in the +3V3 plane. Check that no fast signal on F.Cu crosses over that slot.
- **HV side:** the DC-link column (C4–C9), the gate driver block and the phase outputs B/A/C are on one evenly spaced grid. The six FETs and two shunts form straight columns on the bottom side.
- **Silkscreen:** every block has a box with a knockout (reversed-out) title on both sides, dashed LV/HV barrier lines with labels, and a title block on the bottom. Reference designators that had no room in the densest grids (C18, C21, C25, D2, FB1, FB2, R1, R2, R3, R5, R10, R17, R20) are only on the Fab layer.
- **Clean-up:** GND islands without a connection were stitched to In1, and leftover zero-length and dead-end track stubs were removed.

### Net classes
| Class | Nets | Track / clearance |
|---|---|---|
| Power | +36V, +36V_FUSED, GNDPWR, SHA/B/C, SLA, SLC | 1.0 / 0.2 mm, via 0.8 / 0.4 |
| Gate | GHx, GLx | 0.4 / 0.2 mm |
| Sense | `*_SENSE_H/L`, `*_RAW` | 0.2 mm, pair gap 0.25 mm, via 0.5 / 0.25 |
| CAN | CANH, CANL | 0.2 mm, pair gap 0.25 mm |

The custom rule `signals_out_of_power_stage` in `FOC_controller.kicad_dru` reports any Default-class track or via on B.Cu inside the power-stage area as a DRC error. The minimum drill size is set to 0.25 mm for the sense vias, so check this against your fab's minimum.

### Routing status
Layout v5 is **fully routed: 0 DRC errors, 0 unconnected, 0 schematic parity issues**, and the schematic passes ERC with 0 errors. There is a sparse GND stitching grid in the logic area; a denser grid along the barrier and board edges can still be added by hand.

- **MCU pin remap** (net names unchanged, `.ioc` updated): PWM on TIM1 (CH1/CH1N = phase B on PA8/PB13, CH2/CH2N = phase A on PA9/PB14, CH3/CH3N = phase C on PA10/PB15); DRV8320 on SPI3 (PC10/PB4/PC12, CS PA15, FAULT PB5 on EXTI5 falling, EN PB6); AMC131M03 on SPI2 (PB10/PC2/PC3, CS PC1, DRDY PA2, SYNC PA3) clocked by MCO2 (PC9, HSE 8 MHz); AS5047P on SPI1 (PA5/PA6/PA7, CS PA4); CAN1 PB8/PB9; UART header on USART6 (PC6/PC7); T_SENSE on ADC1_IN15 (PC5).
- **U9 (ISO7762) channels permuted:** A unused, B = CS, C = SCLK, D = MOSI (E/F unchanged).
- **HV logic:** PWM runs on F.Cu from U8 to U4 crossing-free. DRV SPI goes through vias beside U9, then F.Cu into U4's top pins. DRV_EN runs from U5 along the bottom edge on B.Cu and up a free F.Cu column at x≈159. The MISO pull-up R24 sits beside the U9 vias; the FAULT pull-up and LED driver (R7, R8, Q1, R25, D4) sit on the outer side of the bundle.
- **Moves:** U2 moved up 2.4 mm (its +36V_FUSED pin is now connected); C44/C45 moved to B.Cu under U8; C32/C33 re-placed for the charge pump; GHC uses B.Cu below Q8.
- **No 45° part rotation.** After the pin remap, the MCU fan-out to every peripheral and to the isolators runs without crossings, so rotating U1 or the isolators wasn't needed. A 45° LQFP-64 would also take more area and make the 0.5 mm-pitch fan-out harder.

### Gate-drive channel mapping (decided: option a)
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

### Next steps
1. Add stitching vias, refill zones and re-run DRC.
2. Run **Update PCB from Schematic** once. It clears the two parity warnings (empty Description fields on J5 and R32).
3. Recommendations for the power stage:
   - There are only a few thermal vias under the high-side drain tabs, because the DRV cluster sits above them on the top side. If the FETs run hot, move C41/C10/C31–C33 to open more via sites.
   - Add an extra 100 nF HF cap per half-bridge, as close as possible to each HS drain / LS source pair.
   - Several gate vias land in or right next to FET pads. Ask JLCPCB for via plugging (epoxy fill + cap) so solder doesn't wick away from the bottom-side FETs.
4. Fix the two remaining bottom-side silkscreen overlaps (Q12/R6) before ordering.
5. Order U5 in the SMD gull-wing lead form (for example PC817 "S" type or EL817S). Its symbol is generic and has no part number.
6. Optional: rename the sense and CAN nets to `+`/`-` or `P`/`N` (for example `CAN_P`/`CAN_N`). KiCad's interactive differential-pair router and diff-pair rules only recognise those suffixes.
7. Mechanical: check that the motor and magnet holder clear the bottom-side parts. The tallest are the SOIC-16W isolators (about 2.65 mm) and the FETs (about 1 mm).
