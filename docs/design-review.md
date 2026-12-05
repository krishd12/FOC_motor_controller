# Design review & layout notes

This summarises the AI-assisted schematic review and layout v2 (December 2026). The full working notes, scripts and pre-edit backups are on the [`ai-revision`](https://github.com/krishd12/FOC_motor_controller/tree/ai-revision) branch, under `AI_revision/`.

---

## Schematic fixes applied

| # | Problem | Fix | Sheet |
|---|---|---|---|
| 1 | **BOOT0 floats** when there's no jumper on J2, so the MCU can boot into the ROM bootloader at random | Added **R32 100k** from BOOT0 to GND. With the J2 jumper fitted, BOOT0 still sees about 3.0 V through R15 10k | mcu |
| 2 | **DRV8320S SDO is open-drain.** The 100k pull-up (R24) gives about 1 µs rise time through the isolator, so SPI read-back fails above a few hundred kHz | **R24 100k → 4.7k** | gate_driver |
| 3 | **CAN connector had no GND pin.** The logic domain is galvanically isolated, so the CAN common mode had no reference | **J6 → 3-pin (CANL, CANH, GND)** | can_encoder |
| 4 | **UART header had no GND pin**, for the same reason | **J5 → 3-pin (TX, RX, GND)** | mcu |
| 5 | C15 (ITP0348 3V3 output cap) had the value "?C" | **10 µF** | power |

These were checked with a netlist diff, which showed only these changes. ERC shows no new violations.

## Open items (need a decision)

- [ ] **TVS clamp vs. FET rating.** At its rated pulse current, D3 (SMBJ48CA) clamps at about 77 V. That's above the 60 V rating of the SiR182DP FETs and the DRV8320's 65 V absolute maximum. No SMBJ part clamps below 60 V on a 36 V (≤ 42 V) bus. Options are 80 V FETs, or an SMBJ40A/43A-class part plus more bulk capacitance. A unidirectional part ("A", not "CA") also suits a DC rail better.
- [ ] **Q2/Q3 (DMN10H220L)** have a gate threshold of up to 2.5 V but are driven from 3.3 V. They'll probably work at the ~2 mA LED/optocoupler current, but a logic-level part (BSS138, DMG2302U; same SOT-23 pinout) is safer.
- [ ] **FB1/FB2 have no value.** Pick the ferrite bead the AMC131M03 datasheet recommends.
- [ ] **Temperature sensing.** TH1 is on the logic-side ground, so it measures board temperature, not FET temperature. For FET temperature, put an NTC on the power side into AMC131M03 AIN2, which is unused.
- [ ] **No DC-bus voltage sensing.** The same spare AMC131M03 input (AIN2P, pin 6) could read a resistor divider on the bus.
- [ ] ISO7762 IND (U9 pin 5) is unused. Consider tying it to GND1.
- [ ] AS5047P: the datasheet suggests 100 nF on VDD **and** 1 µF on VDD3V3. Each pin has only 100 nF now.
- [ ] DRV_EN relies on the DRV8320's internal pull-down. An external ~100k to GNDPWR would make it explicit.

Checked and OK: the TIM8 complementary PWM pins, the SPI1/2/3 pin choices, the isolator channel directions, ISO7760**F** (outputs fail low) on the PWM lines, the DRV charge-pump caps, the Kelvin shunt orientation and the CAN pins.

---

## Layout v2 (62 × 62 mm)

### Floor plan
- The encoder U6 is at the exact centre of the board on the bottom side, which faces the magnet. M3 mounting holes are 3.5 mm in from each corner.
- An **L-shaped 3 mm isolation barrier** separates the logic block (where the MCU and encoder are) from the power strip and the bottom power band. The barrier area allows no copper on any layer. Only U2 (DC/DC), U3 (AMC131M03), U5 (optocoupler), U8 and U9 (isolators) cross it.
- The isolators sit across the barrier right next to the DRV8320, so its logic pins reach them in a few millimetres and no logic trace crosses the power stage.
- The half-bridge caps are oriented with VM beside each high-side drain and GND beside each low-side source. Each shunt's force pad is beside its low-side source.
- The AMC131M03 RC filters are directly under its input pins. Test points TP4–TP7 for the current-sense lines are on the bottom side.

### Stack-up
| Layer | Logic side | Power side |
|---|---|---|
| F.Cu | signals | DC-link strips under C4–C9 |
| In1.Cu | GND plane | GNDPWR plane |
| In2.Cu | +3V3 plane | +36V_FUSED under the power stage, GNDPWR elsewhere |
| B.Cu | signals | VM, GNDPWR, shunt-sense (SLx) and switch-node (SHx) pours to the phase pads |

### Net classes
| Class | Nets | Track / clearance |
|---|---|---|
| Power | +36V, +36V_FUSED, GNDPWR, SHA/B/C, SLA, SLC | 1.0 / 0.2 mm, via 0.8 / 0.4 |
| Gate | GHx, GLx | 0.4 / 0.2 mm |
| Sense | `*_SENSE_H/L`, `*_RAW` | 0.2 mm, pair gap 0.25 mm, via 0.5 / 0.25 |
| CAN | CANH, CANL | 0.2 mm, pair gap 0.25 mm |

The custom rule `signals_out_of_power_stage` in `FOC_controller.kicad_dru` reports any Default-class track or via on B.Cu inside the power-stage area as a DRC error. The minimum drill size is set to 0.25 mm for the sense vias, so check this against your fab's minimum.

### Routed so far
- **CANH/CANL:** coupled pair on B.Cu, running from J6 to U7, with stubs to R23, J4, TP2 and TP3.
- **Phase A sense:** from R4's Kelvin pads to the RC filter, on F.Cu over the In1 GNDPWR plane.
- **Phase C sense:** from R6 to the RC filter, on B.Cu.

### Gate-drive channel mapping (decided: option a)
The DRV8320's gate pins leave the package in the order A (south edge), B (east edge, south), C (east edge, north). The FET column under it runs B / A / C from top to bottom, so the B and C gate bundles crossed. The driver's three channels are identical, so they're rotated instead of moving any parts or copper:

| DRV channel | U4 pins | Drives | FETs | Shunt | Phase pad |
|---|---|---|---|---|---|
| A | 5–8, 25–26 | **phase C** | Q11 / Q12 (bottom pair) | R6 | J9 |
| B | 9–12, 27–28 | **phase A** | Q7 / Q8 (middle pair, under U4) | R4 | J7 |
| C | 13–16, 29–30 | **phase B** | Q9 / Q10 (top pair) | — (SLC tied to GNDPWR) | J8 |

The ISO7760 channels (U8) are reassigned the same way, so its outputs OUTA–OUTF line up one-to-one with U4 pins 25–30. That makes the HV-side PWM links between U8 and U4 crossing-free (before the change there were 3 crossings).

Net names are unchanged everywhere: `INHA_ISO` (TIM8 CH1, PC6) still drives phase A, `A_SENSE` is still phase A's shunt, and so on. Only labels in `gate_driver.kicad_sch` changed, and a note next to U4 records the mapping. Measured on straight-line connections, gate crossings drop from 6 to 1, and total gate length drops from 60 mm to 49 mm. The one remaining crossing is GHC/GLC inside phase C. It goes away because those two gates are on different FETs and leave U4 through separate vias.

**Firmware notes:**
- DRV8320S SPI per-phase fault bits (VDS_HA, VDS_LA, VGS_HA, VGS_LA, … for B and C) use the **driver's** channel letters. Bit "A" means phase C, "B" means phase A and "C" means phase B.
- Use 6x or 3x PWM mode. 1x mode assigns fixed roles to the INHA/INLA… pins (commutation table, hall inputs), and those no longer match the phases.

### Next steps
1. Route the gate loops: each GHx with its SHx and each GLx with its SLx/GNDPWR, as via pairs right beside U4. Keep the gate vias together so the In2 +36V plane under the FETs stays solid.
2. Route the remaining ~240 connections (MCU, encoder, isolator logic, SPI, PWM and supplies). Never cross the barrier except through the parts that bridge it.
3. Optional: rename the sense and CAN nets to `+`/`-` or `P`/`N` (for example `CAN_P`/`CAN_N`). KiCad's interactive differential-pair router and diff-pair rules only recognise those suffixes.
4. Mechanical: check that the motor and magnet holder clear the bottom-side parts. The tallest are the SOIC-16W isolators (about 2.65 mm) and the FETs (about 1 mm).
