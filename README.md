# FOC_motor_controller

Hardware, firmware, test logs and data files for a custom field-oriented control (FOC) driver for 3-phase brushless motors.

The goal is a compact, galvanically isolated motor controller that can be **daisy-chained** with other units over CAN and shared power. A PC GUI will show the Id/Iq currents and run position and impedance control across several drivers.

> **Status (December 2026):** The V1.0 schematic and 4-layer PCB layout are complete. DRC reports 0 errors, 0 unconnected nets and full schematic parity. The board has not been ordered or tested yet.

<p align="center">
  <img src="docs/images/board-top.png" alt="Render of the top side of the PCB" width="49%">
  <img src="docs/images/board-bottom.png" alt="Render of the bottom side of the PCB" width="49%">
</p>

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
| **Layers** | 4, designed for 2 oz outer and 1 oz inner copper |
| **Mounting** | 3× M2.5 holes, 120° apart, 33 mm from the board centre |
| **Input** | Regulated 36 V supply, 10 A fuse |
| **Phase current** | About 8 A rms continuous (calculated, set by the bulk capacitor's ripple rating; not measured yet) |

### Progress

- [x] Schematic, with a design review
- [x] Component placement and routing of the HV and LV domains
- [x] DRC: 0 errors, 0 unconnected nets, 0 schematic parity issues (8 silkscreen and library warnings)
- [x] Part numbers assigned to every component
- [ ] ERC: 5 "power pin not driven" errors left to review
- [ ] Choose the via-in-pad process with the fab, then order boards
- [ ] Assembly and bring-up
- [ ] Bus-voltage sensing (planned for the next revision)

Open `hardware/FOC_controller.kicad_pro` in **KiCad 10** to view the schematic and layout. Every non-standard part is in the project's own libraries ([`hardware/libraries/`](hardware/libraries/)), so no extra library setup is needed. The STM32CubeMX configuration is `firmware/FOC_Driver/FOC_Driver.ioc`.

The schematic design review is in [`docs/design-review.md`](docs/design-review.md). It covers an earlier revision, so some parts it mentions have since changed.

---

## Bill of materials

147 fitted parts, 54 unique part numbers. The same part numbers are in the schematic's `MPN` and `LCSC` fields. A dash means JLCPCB doesn't list the part, so it has to come from another distributor.

<details open>
<summary><b>Full BOM</b></summary>

| References | Qty | Description | Manufacturer | Part number | JLCPCB # |
|---|---|---|---|---|---|
| C1, C2, C3 | 3 | 1uF | Samsung Electro-Mechanics | CL31B105KCHNNNE | C13832 |
| C4, C5, C6, C7, C8, C9, C10 | 7 | 10uF | TDK | C3216X6S2A106K160AC | C6872041 |
| C14 | 1 | 100uF 63V | Panasonic | EEH-ZU1J101P | C6843595 |
| C25, C26, C47 | 3 | 10nF | Samsung Electro-Mechanics | CL21B103KBANNNC | C1710 |
| C27, C28, C29, C30, C34, C35, C36, C37, C40, C42, C43, C44, C45, C48, C50, C53, C60, C63, C70, C73, C79, C80, C84, C88, C89 | 25 | 100nF | Samsung Electro-Mechanics | CL21B104KBCNNNC | C1711 |
| C31 | 1 | 1uF | YAGEO | CC0805KKX7R0BB105 | C5370002 |
| C32, C41, C46, C49, C52, C59, C62, C69, C72, C83, C87 | 11 | 1uF | Samsung Electro-Mechanics | CL21B105KBFNNNE | C28323 |
| C33 | 1 | 47nF | YAGEO | CC0805JKX7R0BB473 | C1853486 |
| C38, C39 | 2 | 2.2uF | Samsung Electro-Mechanics | CL21B225KAFNNNE | C19110 |
| C57, C58, C67, C68, C77, C78 | 6 | 390pF | YAGEO | CC0805JRNPO9BN391 | C519975 |
| C81 | 1 | 2.2uF 100V | HRE | CIA0805X7R225K101MT | C51295056 |
| C82 | 1 | 100nF 100V | YAGEO | CC0805KKX7R0BB104 | C106243 |
| C85 | 1 | 22uF 10V | Samsung Electro-Mechanics | CL21A226MAYNNNE | C602037 |
| C86 | 1 | 4.7uF | Samsung Electro-Mechanics | CL21A475KAQNNNE | C1779 |
| D1 | 1 | 3.3 V TVS | STMicroelectronics | SM2T3V3A | C970557 |
| D2 | 1 | LED, green | Lite-On | LTST-C170KGKT | C98221 |
| D3 | 1 | 36 V TVS | Bourns | 1.5SMBJ36CA | C3700435 |
| D4 | 1 | LED, red | Lite-On | LTST-C170KRKT | C94868 |
| F1 | 1 | 10 A fuse | Bourns | SF-1206HH1000R-2 | C24236169 |
| F3 | 1 | 400 mA fuse | Bourns | SF-0603S040-2 | C1972655 |
| J2, J5 | 2 | Header 3pos | Wurth Elektronik | 61300311121 | C2915006 |
| J3 | 1 | Header 4pos | Wurth Elektronik | 61300411121 | C5184785 |
| J4 | 1 | Header 2pos | Wurth Elektronik | 61300211121 | C2915055 |
| J6, J11 | 2 | JST-GH 4-pin connector | JST | SM04B-GHS-TB(LF)(SN) | C189895 |
| L1 | 1 | 15uH inductor | Vishay | IFSC1515AHER150M01 | C844950 |
| Q1 | 1 | P-MOSFET | Diodes Incorporated | DMP3099L-7 | C155244 |
| Q2, Q3 | 2 | N-MOSFET | Diodes Incorporated | DMN10H220L-7 | C102615 |
| Q7, Q8, Q9, Q10, Q11, Q12 | 6 | 60 V N-MOSFET | Vishay | SIR182DP-T1-RE3 | C467943 |
| R1, R2, R3, R5, R33, R34 | 6 | 10R | YAGEO | RC0805FR-0710RL | C96347 |
| R4, R6, R28 | 3 | 1 mΩ shunt | Stackpole | CSSU2512FT1L00 | – |
| R7, R9, R27, R47, R48, R15, R16, R17, R18, R26 | 10 | 10k | YAGEO | RC0805FR-0710KL | C84376 |
| R8, R10, R19, R20, R25, R29 | 6 | 1k | YAGEO | RC0805FR-071KL | C95781 |
| R21, R22, R32 | 3 | 100K | YAGEO | RC0805FR-07100KL | C96346 |
| R23 | 1 | 120R | YAGEO | RC0805FR-07120RL | C114245 |
| R24 | 1 | 4.7k | YAGEO | RC0805FR-074K7L | C60816 |
| R30 | 1 | 50k | YAGEO | RC0805FR-0749K9L | C114540 |
| R31 | 1 | 5k | YAGEO | RC0805FR-074K99L | C114542 |
| R35, R37, R39, R41, R43, R45 | 6 | 3.3k | YAGEO | RC0805FR-073K3L | C114531 |
| R36, R38, R40, R42, R44, R46 | 6 | 2.49k | YAGEO | RC0805FR-072K49L | C185290 |
| R50 | 1 | 15.8k | UNI-ROYAL | 0805W8F1582T5E | C17468 |
| SW1 | 1 | Push button | XKB Connection | TS-1187A-B-A-B | C318884 |
| TH1 | 1 | 10k NTC thermistor | Murata | NXFT15XH103FEAB050 | C17314387 |
| U1 | 1 | Microcontroller | STMicroelectronics | STM32F405RGT7TR | C2054405 |
| U2 | 1 | Isolated DC/DC, 3.3 V | XP Power | ITP0348S3V3 | C6280575 |
| U3, U10, U11 | 3 | Isolated current-sense amplifier | Texas Instruments | AMC1302DWVR | C2863209 |
| U4 | 1 | 3-phase gate driver | Texas Instruments | DRV8320SRTVR | C2653535 |
| U5 | 1 | Optocoupler | Lite-On | LTV-817S-TA1-C | C109227 |
| U6 | 1 | Magnetic encoder | ams OSRAM | AS5047P-ATSM | C962063 |
| U7 | 1 | CAN transceiver | Texas Instruments | SN65HVD230DR | C12084 |
| U8 | 1 | Digital isolator, 6-channel | Texas Instruments | ISO7760FDWR | C2878538 |
| U9 | 1 | Digital isolator, 6-channel | Texas Instruments | ISO7762DWR | C5216456 |
| U12 | 1 | Quad op-amp | Texas Instruments | TLV9064IDR | C388176 |
| U13 | 1 | Buck regulator | Texas Instruments | LMR36501F3RPER | – |
| Y1 | 1 | 8 MHz ceramic resonator | Murata Electronics | CSTNE8M00G550000R0 | C341522 |

</details>

- **Not fitted:** C15 (10 µF). J7–J9, J12 and J13 are bare M2.5 pads.
- **Order early:** U2 has a long lead time (about 16 weeks quoted), and C4–C10, C14, D3 and U2 were out of stock at JLCPCB on 22 December 2026.

---

## Roadmap/Next Steps

1. ~~Finish the PCB layout and pass DRC~~ (done)
2. Close the remaining ERC errors, choose the via-in-pad process and generate the final fabrication files
3. Order boards, assemble, bring up power and logic
4. Firmware: drivers for the peripherals → open-loop spin → closed current loop (Id/Iq) → velocity, position and impedance control
5. CAN protocol for multiple daisy-chained nodes
6. GUI for live Id/Iq plots and multi-axis position/impedance commands
7. Test logs and characterisation data
