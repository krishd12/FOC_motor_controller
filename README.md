# FOC_motor_controller

Hardware, firmware, test logs and data files for a custom field-oriented control (FOC) driver for 3-phase brushless motors.

The goal is a compact, galvanically isolated motor controller that can be **daisy-chained** with other units over CAN and shared power. A PC GUI will show the Id/Iq currents and run position and impedance control across several drivers.

> **Status (December 2026):** The V1.0 schematic and 6-layer PCB layout are complete. DRC reports 0 errors, 0 unconnected nets and full schematic parity. The board has not been ordered or tested yet.

<p align="center">
  <img src="docs/images/board-top.png" alt="Render of the top side of the PCB" width="49%">
  <img src="docs/images/board-bottom.png" alt="Render of the bottom side of the PCB" width="49%">
</p>

---

## Scope

| Area | In scope |
|---|---|
| **Hardware** | 6-layer controller PCB: 36 V input, 3-phase MOSFET inverter, isolated current sensing, on-board absolute magnetic encoder, CAN bus, isolated logic domain |
| **Firmware** | STM32F405 FOC firmware: current loop (Id/Iq), velocity, position and impedance control, CAN protocol for multiple nodes |
| **GUI** | Desktop tool to plot Id/Iq currents and send position or impedance commands to several daisy-chained drivers |
| **Test** | Bring-up logs, current and thermal measurements, control-loop tuning data |

---

## System architecture

The board has two domains separated by an isolation barrier (the dashed line on the silkscreen):

- **HV / power domain** (`GNDPWR`, +36 V): the gate driver, the power FETs, the current shunts and the high-voltage side of the current-sense amplifiers.
- **LV / logic domain** (`GND`, +3.3 V): the MCU, the encoder, CAN and the debug connectors.

The only parts that cross the barrier are the digital isolators, an optocoupler, the isolated DC/DC module and the isolated current-sense amplifiers.

```
 +36 V in (J13 +, J12 -) ──► 10 A fuse · TVS · bulk caps
                                      │
   ┌──────────── HV domain ───────────┴───────────────────────┐
   │  DRV8320S gate driver ──► 6× SiR182DP 60 V MOSFETs ──► Phase A/B/C
   │        ▲  SPI / EN / FAULT             │ 3× 1 mΩ Kelvin shunts
   │        │                               ▼
   │        │                   3× AMC1302 isolated amplifiers
   └────────┼───────────────────────────────┼─────────────────┘
      ISO7760F (6× PWM, fail-low)            │ (isolated internally)
      ISO7762  (SPI + FAULT)                 │
      Optocoupler (DRV_EN)                   │
      ITP0348S3V3 isolated DC/DC             ▼
   ┌────────┼──── LV domain ──── TLV9064 op-amp ──────────────┐
   │   STM32F405RGT ◄─── ADC (ISENSE_A/B/C) ─────┘
   │     ├─ TIM1 complementary PWM → isolators → DRV8320S
   │     ├─ SPI3 → DRV8320S configuration (through ISO7762)
   │     ├─ SPI1 → AS5047P magnetic encoder (board centre)
   │     ├─ CAN1 → SN65HVD230 → CAN in / CAN out (120 Ω termination jumper)
   │     ├─ ADC → NTC thermistor
   │     └─ USART6, SWD, BOOT0 jumper, reset button
   └──────────────────────────────────────────────────────────┘
```

### Schematic sheets (`hardware/`)

| Sheet | File | What it contains |
|---|---|---|
| Power | `power.kicad_sch` | +36 V and GNDPWR input pads (J13, J12), 10 A input fuse (F1), 1.5SMBJ36CA TVS, 100 µF polymer hybrid bulk capacitor + 7× 10 µF DC-link ceramics, ITP0348S3V3 isolated 3.3 V DC/DC, 400 mA fuse (F3), SM2T3V3A TVS on 3.3 V |
| Motor driver | `gate_driver.kicad_sch` | DRV8320S (SPI) gate driver, ISO7760F/ISO7762 digital isolators, optocoupler for the enable line, fault/status LEDs |
| 3-Phase Inverter | `inverter.kicad_sch` | 6× SiR182DP N-MOSFETs, half-bridge decoupling, 1 mΩ Kelvin shunts on all three phases, 3× AMC1302 isolated amplifiers, TLV9064 op-amp stage to the MCU ADC, LMR36501 3.3 V supply for the amplifiers, phase wire pads (J7–J9) |
| MCU | `mcu.kicad_sch` | STM32F405RGT7, 8 MHz ceramic resonator, SWD/UART/BOOT0 headers, reset button, NTC thermistor |
| CAN + Magnetic Encoder | `can_encoder.kicad_sch` | SN65HVD230 CAN transceiver with a jumper for the 120 Ω termination, AS5047P 14-bit magnetic encoder |

---

## PCB

| | |
|---|---|
| **Size** | 69.1 × 66.5 mm including the mounting tabs, 1.6 mm thick |
| **Layers** | 6, designed for 2 oz outer and 1 oz inner copper |
| **Vias** | 0.3 mm holes, to be ordered epoxy filled and capped because many sit in power pads |
| **Mounting** | 3× M2.5 holes, 120° apart, 33 mm from the board centre |
| **Input** | Regulated 36 V supply, 10 A fuse |
| **Phase current** | About 8 A rms continuous (calculated, set by the bulk capacitor's ripple rating; not measured yet) |

### Layer stack

| Layer | HV domain | LV domain |
|---|---|---|
| F.Cu | Parts, power polygons | Parts, signals |
| In1 | GNDPWR plane | GND plane |
| In2 | +36 V plane | +3.3 V plane |
| In3 | +36 V plane | Signals with GND fill |
| In4 | GNDPWR plane | GND plane |
| B.Cu | MOSFETs, gate driver, phase polygons | Parts, signals |

### Progress

- [x] Schematic, with a design review
- [x] Component placement and routing of the HV and LV domains
- [x] DRC: 0 errors, 0 unconnected nets, 0 schematic parity issues (8 silkscreen and library warnings)
- [x] Part numbers assigned to every component
- [x] ERC: 0 errors (11 symbol-library, grid and net-name warnings)
- [x] Move to 6 layers, which includes filled and capped vias at the fab
- [x] Fabrication files: [Gerbers and BOM](hardware/production/6-layer/)
- [ ] Order boards
- [ ] Assembly and bring-up
- [ ] Bus-voltage sensing (planned for the next revision)

Open `hardware/FOC_controller.kicad_pro` in **KiCad 10** to view the schematic and layout. Every non-standard part is in the project's own libraries ([`hardware/libraries/`](hardware/libraries/)), so no extra library setup is needed. The STM32CubeMX configuration is `firmware/FOC_Driver/FOC_Driver.ioc`.

---

## Roadmap/Next Steps

1. ~~Finish the PCB layout and pass DRC~~ (done)
2. ~~Choose the via-in-pad process and generate the fabrication files~~ (done)
3. Order boards, assemble, bring up power and logic
4. Firmware: drivers for the peripherals → open-loop spin → closed current loop (Id/Iq) → velocity, position and impedance control
5. CAN protocol for multiple daisy-chained nodes
6. GUI for live Id/Iq plots and multi-axis position/impedance commands
7. Test logs and characterisation data
