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

---

## PCB

![3D view of the PCB](docs/images/board-iso.png)

| Top | Bottom (motor side) |
|---|---|
| ![Top side of the PCB](docs/images/board-top.png) | ![Bottom side of the PCB](docs/images/board-bottom.png) |

Open `hardware/FOC_controller.kicad_pro` in **KiCad 10**. Every non-standard part is in the project's own libraries ([`hardware/libraries/`](hardware/libraries/)), so no extra library setup is needed. The STM32CubeMX configuration is `firmware/FOC_Driver/FOC_Driver.ioc`.

The design review and the next layout decisions are in [`docs/design-review.md`](docs/design-review.md).

---

## Roadmap/Next Steps

1. Decide the open items in the [design review](docs/design-review.md)
2. Add stitching vias, pass DRC, generate fabrication files
3. Order boards, assemble, bring up power and logic
4. Firmware: drivers for the peripherals → open-loop spin → closed current loop (Id/Iq) → velocity, position and impedance control
5. CAN protocol for multiple daisy-chained nodes
6. GUI for live Id/Iq plots and multi-axis position/impedance commands
7. Test logs and characterisation data
