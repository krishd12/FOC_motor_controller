# FOC_motor_controller

Hardware, firmware, test logs and data files for a custom field-oriented control (FOC) driver for 3-phase brushless motors.

The goal is a compact, galvanically isolated motor controller that can be **daisy-chained** with other units over CAN and shared power. A PC GUI will show the Id/Iq currents and run position and impedance control across several drivers.

> **Status (December 2026):** The schematic is nearly finished and the STM32 pin configuration (`.ioc`) is in place. The PCB layout has started: parts are placed but nothing is routed yet. No firmware or GUI code has been written.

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

The board has two domains separated by a 3 mm isolation barrier (an L-shaped gap in the layout):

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
   │     ├─ TIM8 complementary PWM → isolators → DRV8320S
   │     ├─ SPI1 → DRV8320S configuration (through ISO7762)
   │     ├─ SPI3 → AS5047P magnetic encoder (board centre)
   │     ├─ CAN1 → SN65HVD230 → CAN bus (120 Ω termination jumper)
   │     ├─ ADC1 → NTC thermistor
   │     └─ UART4, SWD, BOOT0 jumper, reset button
   └──────────────────────────────────────────────────────────┘
```

### Schematic sheets (`FOC_controller/`)

| Sheet | File | What it contains |
|---|---|---|
| Power | `Power.kicad_sch` | XT30 input/output (J1, J10), 10 A input fuse (F1), SMBJ48CA TVS, 220 µF bulk + 10× 10 µF DC-link ceramics, ITP0348S3V3 isolated 3.3 V DC/DC, 400 mA fuse (F3), SM2T3V3A TVS on 3.3 V |
| Motor driver | `Motor_driver.kicad_sch` | DRV8320S (SPI) gate driver, ISO7760F/ISO7762 digital isolators, optocoupler for the enable line, fault/status LEDs |
| 3-Phase Inverter | `3_phase_inverter.kicad_sch` | 6× SiR182DP N-MOSFETs, half-bridge decoupling, 1 mΩ Kelvin shunts on phases A and C, AMC131M03 isolated ADC with RC anti-alias filters, phase wire terminals (10–14 AWG) |
| MCU | `mcu.kicad_sch` | STM32F405RGT7, 8 MHz ceramic resonator, SWD/UART/BOOT0 headers, reset button, NTC thermistor |
| CAN + Magnetic Encoder | `CAN_Magentic_Encoder.kicad_sch` | SN65HVD230 CAN transceiver with a jumper for the 120 Ω termination, AS5047P 14-bit magnetic encoder |

### Key parts

| Function | Part | Notes |
|---|---|---|
| MCU | STM32F405RGT7 (Cortex-M4F, LQFP-64) | Runs the FOC maths in hardware floating point |
| Gate driver | TI DRV8320S | 3-phase gate driver, configured over SPI |
| Power FETs | Vishay SiR182DP-T1-RE3 ×6 | 60 V N-channel, PowerPAK SO-8 |
| Current sense | TI AMC131M03 + 1 mΩ 2512 shunts | Isolated 3-channel ΔΣ ADC. Two phases are measured; the third is calculated. The MCU drives its clock from MCO1 |
| Encoder | ams AS5047P | On-axis magnetic encoder at the centre of the board's bottom side |
| CAN | TI SN65HVD230 | For daisy-chaining nodes |
| Isolation | TI ISO7760F, ISO7762, optocoupler | ISO7760**F** outputs go low by default, so the FETs switch off if the logic side loses power |
| Isolated supply | XP Power ITP0348S3V3 | Powers the logic domain from the 36 V bus |

---

## MCU pin plan (`FOC_firmware/FOC_Driver/FOC_Driver.ioc`)

| Peripheral | Pins | Use |
|---|---|---|
| TIM8 CH1–3 / CH1N–3N | PC6, PC7, PC8 / PA5, PB0, PB1 | Complementary PWM for the high-side (INHx) and low-side (INLx) gates |
| SPI1 | PB3 SCK, PA6 MISO, PA7 MOSI, PA10 CS | DRV8320S configuration (isolated) |
| SPI2 | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS | AMC131M03 current-sense ADC |
| SPI3 | PC10 SCK, PB4 MISO, PC12 MOSI, PD2 CS | AS5047P encoder |
| CAN1 | PA11 RX, PA12 TX | CAN bus |
| GPIO | PC4 DRV_EN, PA9 DRV_FAULT (EXTI), PB5 AMC_DRDY, PB6 AMC_SYNC/RESET | Driver control and ADC handshake |
| MCO1 | PA8 | Clock for the AMC131M03 |
| ADC1 IN1 | PA1 | NTC temperature |
| UART4 | PC11 RX | Debug serial |
| SWD | PA13, PA14 | Programming and debugging |
| IWDG | none | Watchdog |

Clock source: 8 MHz external resonator (HSE). The PLL hasn't been set up yet, so the system clock is still 16 MHz.

---

## PCB

- **4 copper layers.** Inner layers are reference planes: In1 is GND / GNDPWR and In2 is +3V3 / +36V.
- **70 × 70 mm** board with an M3 mounting hole in each corner (the version committed now).
- The **encoder sits at the centre of the bottom side**, facing the motor's magnet. The power stage runs along the right edge and bottom of the board.
- Separate net classes for power, gate-drive, current-sense (routed as differential pairs) and CAN traces.
- Status: all parts are placed and no traces are routed yet. A smaller **62 × 62 mm** version is being worked on separately.

---

## Repository layout

```
FOC_controller/          KiCad 10 project (schematic sheets, PCB, project-local symbol/footprint libraries)
  *.kicad_sch            Hierarchical schematic (root: FOC_controller.kicad_sch)
  FOC_controller.kicad_pcb
  FOC_Power.pretty/, FOC_Shunt.pretty/   Custom footprints (e.g. Kelvin shunt)
  <part>_KiCad/, <part>.zip              Vendor symbol/footprint downloads
FOC_firmware/
  FOC_Driver/FOC_Driver.ioc              STM32CubeMX configuration
README.md
```

Open `FOC_controller/FOC_controller.kicad_pro` in **KiCad 10**. The vendor symbol and footprint libraries are referenced through the project-local `sym-lib-table` and `fp-lib-table` files.

---

## Open design questions

- **TVS clamping vs. FET voltage rating.** At its rated pulse current the SMBJ48CA clamps at about 77 V, which is above the 60 V rating of the FETs and the DRV8320S. Options: use 80 V FETs, or a lower-voltage TVS plus more bulk capacitance.
- **Q2/Q3 (DMN10H220L) gate threshold** goes up to 2.5 V, but they're driven from 3.3 V. A logic-level FET would leave more margin.
- **Ferrite bead values** for FB1/FB2 on the AMC131M03 supply haven't been chosen.
- **Temperature sensing.** The NTC is on the logic side, so it measures board temperature, not FET temperature. The AMC131M03's spare channel could read a sensor on the power side instead.
- **DC bus voltage sensing** isn't implemented yet. The same spare AMC131M03 input could measure a resistor divider on the bus.

---

## Roadmap

1. Finish the schematic and decide the open questions above
2. Route the PCB, pass DRC, generate fabrication files
3. Order boards, assemble, bring up power and logic
4. Firmware: drivers for the peripherals → open-loop spin → closed current loop (Id/Iq) → velocity, position and impedance control
5. CAN protocol for multiple daisy-chained nodes
6. GUI for live Id/Iq plots and multi-axis position/impedance commands
7. Test logs and characterisation data
