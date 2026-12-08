# FOC_motor_controller

Hardware, firmware, test logs and data files for a custom field-oriented control (FOC) driver for 3-phase brushless motors.

The goal is a compact, galvanically isolated motor controller that can be **daisy-chained** with other units over CAN and shared power. A PC GUI will show the Id/Iq currents and run position and impedance control across several drivers.

> **Status (December 2026):** The schematic has been through a design review and the STM32 pin configuration (`.ioc`) is in place. The PCB has been re-laid out at 70 × 60 mm (layout v5) and is fully routed: 0 DRC errors, 0 unconnected, schematic parity clean, 0 ERC errors.

---

## Scope

| Area | In scope |
|---|---|
| **Hardware** | 4-layer controller PCB: 36 V input, 3-phase MOSFET inverter, isolated current sensing, on-board absolute magnetic encoder, CAN bus, isolated logic domain |
| **Firmware** | STM32F405 FOC firmware: current loop (Id/Iq), velocity, position and impedance control, CAN protocol for multiple nodes |
| **GUI** | Desktop tool to plot Id/Iq currents and send position or impedance commands to several daisy-chained drivers |
| **Test** | Bring-up logs, current and thermal measurements, control-loop tuning data |

---

## System architecture

The board has two domains separated by a 1.5 mm isolation barrier (an L-shaped gap in the layout):

- **HV / power domain** (`GNDPWR`, +36 V): the gate driver, the power FETs, the current shunts and the high-voltage side of the current-sense ADC.
- **LV / logic domain** (`GND`, +3.3 V): the MCU, the encoder, CAN and the debug connectors.

The only parts that cross the barrier are the digital isolators, an optocoupler, the isolated DC/DC module and the isolated ADC.

```
            +36 V in (XT30) ──┬── XT30 out (daisy-chain power)
                              │
                    10 A fuse · TVS · bulk caps
                              │
   ┌──────────── HV domain ───┴───────────────────────────────┐
   │  DRV8320S gate driver ──► 6× SiR182DP 60 V MOSFETs ──► Phase A/B/C
   │        ▲  SPI / EN / FAULT                │ 1 mΩ Kelvin shunts (A, C)
   │        │                                  ▼
   │        │                       AMC131M03 isolated ΔΣ ADC
   └────────┼──────────────────────────────────┼──────────────┘
      ISO7760F (6× PWM, fail-low)               │ (isolated internally)
      ISO7762  (SPI + FAULT)                    │
      Optocoupler (DRV_EN)                      │
      ITP0348S3V3 isolated DC/DC                │
   ┌────────┼──── LV domain ───────────────────┼──────────────┐
   │   STM32F405RGT ◄─── SPI2 ───────────────────┘
   │     ├─ TIM1 complementary PWM → isolators → DRV8320S
   │     ├─ SPI3 → DRV8320S configuration (through ISO7762)
   │     ├─ SPI1 → AS5047P magnetic encoder (board centre)
   │     ├─ CAN1 → SN65HVD230 → CAN bus (120 Ω termination jumper)
   │     ├─ ADC1 → NTC thermistor
   │     └─ USART6, SWD, BOOT0 jumper, reset button
   └──────────────────────────────────────────────────────────┘
```

### Schematic sheets (`hardware/`)

| Sheet | File | What it contains |
|---|---|---|
| Power | `power.kicad_sch` | XT30 input/output (J1, J10), 10 A input fuse (F1), SMBJ48CA TVS, 220 µF bulk + 7× 10 µF DC-link ceramics, ITP0348S3V3 isolated 3.3 V DC/DC, 400 mA fuse (F3), SM2T3V3A TVS on 3.3 V |
| Motor driver | `gate_driver.kicad_sch` | DRV8320S (SPI) gate driver, ISO7760F/ISO7762 digital isolators, optocoupler for the enable line, fault/status LEDs |
| 3-Phase Inverter | `inverter.kicad_sch` | 6× SiR182DP N-MOSFETs, half-bridge decoupling, 1 mΩ Kelvin shunts on phases A and C, AMC131M03 isolated ADC with RC anti-alias filters, phase wire terminals (10–14 AWG) |
| MCU | `mcu.kicad_sch` | STM32F405RGT7, 8 MHz ceramic resonator, SWD/UART/BOOT0 headers, reset button, NTC thermistor |
| CAN + Magnetic Encoder | `can_encoder.kicad_sch` | SN65HVD230 CAN transceiver with a jumper for the 120 Ω termination, AS5047P 14-bit magnetic encoder |

### Key parts

| Function | Part | Notes |
|---|---|---|
| MCU | STM32F405RGT7 (Cortex-M4F, LQFP-64) | Runs the FOC maths in hardware floating point |
| Gate driver | TI DRV8320S | 3-phase gate driver, configured over SPI |
| Power FETs | Vishay SiR182DP-T1-RE3 ×6 | 60 V N-channel, PowerPAK SO-8 |
| Current sense | TI AMC131M03 + 1 mΩ 2512 shunts | Isolated 3-channel ΔΣ ADC. Two phases are measured; the third is calculated. The MCU drives its clock from MCO2 |
| Encoder | ams AS5047P | On-axis magnetic encoder at the centre of the board's bottom side |
| CAN | TI SN65HVD230 | For daisy-chaining nodes |
| Isolation | TI ISO7760F, ISO7762, optocoupler | ISO7760**F** outputs go low by default, so the FETs switch off if the logic side loses power |
| Isolated supply | XP Power ITP0348S3V3 | Powers the logic domain from the 36 V bus |

---

## PCB

![3D view of the PCB](docs/images/board-iso.png)

| Top | Bottom (motor side) |
|---|---|
| ![Top side of the PCB](docs/images/board-top.png) | ![Bottom side of the PCB](docs/images/board-bottom.png) |

- **70 × 60 mm, 4 copper layers** (layout v5, down from 70 × 68 mm), with an M3 mounting hole in each corner.
- **Isolation:** an L-shaped 1.5 mm barrier with no copper on any layer. The isolators sit across it, right next to the gate driver.
- **Inner layers are planes.** In1 is GND (logic side) and GNDPWR (power side). In2 is +3V3 (logic side) and +36V, which is only under the power stage. The rest of In2 on the power side is GNDPWR.
- **+36V pass-through:** the unfused bus from J1 to J10 (for daisy-chaining) and to the fuse is a copper pour on F.Cu and In2. It runs between the DC-link caps and the phase pads, so the bottom-side phase pours stay whole.
- **Silkscreen blocks:** every functional area has a box with a knockout title. Top: SWD, UART, RESET, BOOT, NTC, 3V3 IN, CAN BUS, MCU, ISO DC/DC, DIGITAL ISOLATION, DRV ENABLE, CURRENT SENSE, ADC HV SUPPLY, FAULT, GATE DRIVER, DC LINK and BULK. Bottom: INVERTER, SHUNTS, SPI ISOLATOR, ENCODER and I-SENSE TP, plus a title block. The phase outputs (A/B/C), the polarity of J1/J10 and the LV/HV barrier are labelled. In the densest passive grids some reference designators are left off the silkscreen; they are still on the Fab layer.
- **Encoder at the centre of the bottom side**, facing the motor's magnet, with the SPI isolator (U9) just above it. In v5 the encoder (U6) is rotated 180°, so the firmware's encoder angle offset must be calibrated for this board. The FETs and phase pads are along one edge.
- **Net classes:** Power, Gate, Sense (differential pairs) and CAN. A custom DRC rule (`FOC_controller.kicad_dru`) stops logic traces from running through the power stage.
- **Status:** fully routed, DRC 0 errors and 0 unconnected, schematic parity clean. A sparse GND stitching grid is in the logic area; a denser grid can still be added by hand. Planned fab: JLCPCB 4-layer, 2 oz outer copper, ENIG.

Open `hardware/FOC_controller.kicad_pro` in **KiCad 10**. Every non-standard part is in the project's own libraries ([`hardware/libraries/`](hardware/libraries/)), so no extra library setup is needed. The STM32CubeMX configuration is `firmware/FOC_Driver/FOC_Driver.ioc`.

The design review and the next layout decisions are in [`docs/design-review.md`](docs/design-review.md). The AI-assisted revision that produced this layout is archived as-is on the [`ai-revision`](https://github.com/krishd12/FOC_motor_controller/tree/ai-revision) branch, along with its scripts and pre-edit backups.

---

## Roadmap

1. Decide the open items in the [design review](docs/design-review.md)
2. Add stitching vias, pass DRC, generate fabrication files
3. Order boards, assemble, bring up power and logic
4. Firmware: drivers for the peripherals → open-loop spin → closed current loop (Id/Iq) → velocity, position and impedance control
5. CAN protocol for multiple daisy-chained nodes
6. GUI for live Id/Iq plots and multi-axis position/impedance commands
7. Test logs and characterisation data
