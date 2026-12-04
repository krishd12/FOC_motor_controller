# AI revision — review & handoff notes

Working copy: `C:/FOC_controller/FOC_motor_controller/AI_revision/` (originals untouched).
Backups of every file before AI edits: `ai_backup_before_edits/`. Scripts used: `ai_scripts/`.
KiCad MCP setup status: `%USERPROFILE%/.kicad-mcp/setup-progress.md` (phases 1–6 done, extras skipped).

Run scripts with KiCad's Python: `"C:/Program Files/KiCad/10.0/bin/python.exe" <script> ...`
CLI: `"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"`.

---

## Step 1 — Copy: DONE
`AI_revision/FOC_controller` (KiCad) and `AI_revision/FOC_firmware` (STM32 IOC).

## Step 2 — Schematic review: DONE (fixes applied, ERC adds no new violations)

### Fixed in the schematic
| # | Problem | Fix | Sheet |
|---|---------|-----|-------|
| 1 | **BOOT0 floats** when no jumper sits on J2 → MCU can randomly boot into the ROM bootloader | Added **R32 100k** BOOT0→GND (with J2 to 3V3 through R15 10k, BOOT0 still sees ~3.0 V) | mcu |
| 2 | **DRV8320S SDO is open-drain**; the 100k pull-up (R24) gives a ~1 µs rise time through the isolator → SPI read-back fails above a few 100 kHz | **R24 100k → 4.7k** | Motor_driver |
| 3 | **CAN connector had no GND pin.** The LV domain is galvanically isolated (ITP0348 + isolators), so without a ground reference the CAN common mode floats | **J6 → 3-pin (CANL, CANH, GND)**, PinSocket_1x03 | CAN_Magentic_Encoder |
| 4 | **UART header had no GND** (same isolated-domain issue; adapter needs a reference) | **J5 → 3-pin (TX, RX, GND)**, PinHeader_1x03 | mcu |
| 5 | C15 (ITP0348 3V3 output cap) had value "?C" | **10uF** | Power |

Verified: netlist diff shows only these changes; ERC violations identical to before (all pre-existing ones were
lib-symbol-mismatch / off-grid warnings and excluded power-pin errors).

### Flagged, NOT changed (needs your decision)
- **D3 SMBJ48CA clamps at ~77 V** at rated pulse current, above the 60 V rating of the SiR182DP FETs and the 65 V abs-max of DRV8320. For a 36 V (≤42 V) bus there is no SMBJ part that clamps below 60 V; options are 80 V FETs, or an SMBJ40A/43A-class part plus bulk capacitance. Also consider a unidirectional part ("A", not "CA") on a DC rail.
- **Q2/Q3 DMN10H220L** have Vgs(th) up to 2.5 V; they're driven from 3.3 V. They will probably work at the ~2 mA LED/opto current, but a logic-level FET (e.g. BSS138 / DMG2302U, same SOT-23 pinout) is safer.
- **FB1/FB2 have no value** — pick the ferrite bead from the AMC131M03 datasheet's recommendation.
- **TH1** is on the LV ground, so it can't sit on the FETs. It now measures board temperature near the barrier. For true FET temperature, use an NTC on the HV side into AMC131M03 AIN2 (currently unused).
- **No DC-bus voltage sense.** AMC131M03 AIN2P/GPO (pin 6) is free and could take a VM divider.
- ISO7762 IND (U9 pin 5) is unused; consider tying it to GND1.
- AS5047P: datasheet suggests 100 nF on VDD **and** 1 µF on VDD3V3 (only 100 nF per pin now).
- The DRV_EN optocoupler output relies on the DRV8320's internal ENABLE pull-down; an external ~100k to GNDPWR on DRV_EN would make it explicit.
- Checked OK: TIM8 complementary PWM pin mapping, SPI1/2/3 pin choices, isolator channel directions,
  ISO7760**F** (fail-low outputs) on the PWM lines, DRV charge-pump caps, Kelvin shunt orientation, CAN pins.

## Step 4 — Layout v2 (62 × 62 mm) + routing: IN PROGRESS

Request: smaller board, CAN connector, differential routing for CAN + sense lines, route the board,
no digital/analog signal over high-current copper. v1 (70 × 70) board kept in
`ai_backup_before_edits/FOC_controller_layout_v1_70x70.kicad_pcb`, its renders in `renders/v1_70x70/`.

### Board
- Outline 62 × 62 mm (x 119–181, y 69–131), centre (150,100) = encoder U6 (bottom). M3 holes 3.5 mm in from each corner.
- Same L-shaped 3 mm isolation barrier: vertical gap x 153–156 (y < 116.5), horizontal gap y 113.5–116.5 (x < 156).
  `check_domains.py` passes (only U2's fixed pin pitch touches the gap edge by 0.01 mm).
- **CAN connector J6 (CANL / CANH / GND)** on the left edge, termination jumper J4 below it, U7 transceiver right behind it (bottom).

### What moved vs v1 (and why)
- **Isolators U8 (top) and U9 (bottom) now straddle the vertical barrier next to the gate driver** (x≈152.6). The DRV8320's
  logic pins (INx on its west side, SPI on its north side) reach the isolators' HV pins in a few mm, so no logic
  trace has to cross the power stage. The LV side of both isolators faces the MCU.
- U4 (DRV8320) rotated so logic faces west/north and gate pins face east/south (towards the FETs).
- Half-bridge caps C1/C2/C3 reoriented: VM pad next to the high-side drain, GND pad next to the low-side source / shunt GND.
- Shunts R4/R6 moved so their force pad (SLx) is beside the low-side sources.
- AMC131M03 RC filters rebuilt directly under U3 AIN pins 7–10 (C25/R1/R2 = phase A, C26/R3/R5 = phase C) with the RAW
  inputs facing the shunts; sense test points TP4–TP7 on the bottom under them.
- HV support parts (pull-ups, fault LED, test points) moved to a column east of the SPI channel; charge-pump and VM caps
  in a block under U4.

### Stack-up / copper
- In1: GND (LV) | GNDPWR (HV) — solid reference under both outer layers.
- In2: +3V3 (LV) | HV: **+36V_FUSED only under the power stage** (`AI_VM_IN2`), GNDPWR elsewhere in HV (quiet ref under the
  sense pairs and HV logic).
- In1/In2 are marked as *power* layers (planes) so an autorouter won't route on them.
- Bottom power pours (`AI_B_*`): VM islands (high-side drains + EP + cap), GNDPWR islands, SLA, SLC, and SHA/SHB/SHC pours
  from the switch nodes to the phase pads J7/J8/J9.
- Top: DC-link VM / GNDPWR strips under C4–C9 (`AI_F_*_DCLINK`), VM pour at the fuse output.
- Keepouts: `AI_ISOLATION_BARRIER` (no copper of any kind in the gap, all layers);
  `AI_POWER_STAGE_B` (named area used by the custom DRC rule below).

### Net classes / rules (`FOC_controller.kicad_pro`, `FOC_controller.kicad_dru`)
| Class | Nets | Track / clearance |
|---|---|---|
| Power | +36V, +36V_FUSED, GNDPWR, SHA/B/C, SLA, SLC | 1.0 / 0.2 mm, via 0.8/0.4 |
| Gate | GHx, GLx | 0.4 / 0.2 mm |
| Sense | *_SENSE_H/L and *_RAW | 0.2 mm, pair gap 0.25 mm, via 0.5/0.25 |
| CAN | CANH, CANL | 0.2 mm, pair gap 0.25 mm |
- Custom DRC rule `signals_out_of_power_stage`: any Default-class (logic/analog) track or via on B.Cu inside the power
  stage area is a DRC **error**. On F.Cu the signals are separated from the bottom power copper by the solid In1 plane.
- Min through-hole drill lowered 0.3 → 0.25 mm (sense vias are 0.5/0.25; the moteus phase-pad footprint already used 0.254 mm
  vias — this also clears the old 24 drill errors). Check your fab's minimum.
- KiCad only recognises diff pairs named `+/-` or `P/N`; these nets are `_H/_L` and `CANH/CANL`, so the pairs were routed as
  coupled geometry by script, not with the interactive diff-pair router. Renaming the nets in the schematic (e.g. `CAN_P/CAN_N`)
  would let KiCad's diff-pair tools and rules work on them.

### Routed (all locked, by `ai_scripts/route_pairs.py`) — DRC clean
- **CANH/CANL:** coupled 0.2/0.25 mm on B.Cu from J6 to U7, stubs to R23 (termination), J4 (jumper), TP2/TP3.
- **Phase A sense (R4 → filter):** Kelvin pads → vias → coupled pair on F.Cu along the HV side of the barrier (over the In1
  GNDPWR plane, beside — not over — the shunts/caps), then along the bottom edge into R1/R2.
- **Phase C sense (R6 → filter):** coupled pair on B.Cu, vias up at R3/R5.
- Filtered side: U3 AIN0/1 → C25/C26 → R1/R2/R3/R5, plus TP4–TP7.
- The ~9 mm uncoupled stretch at the start of each sense pair comes from the shunt's Kelvin pads being 4.5 mm apart.

### NOT routed yet (blocked)
- ~240 remaining connections (MCU, encoder, isolator logic, SPI, PWM, supplies, gate drive).
- The KiCad MCP `autoroute` tool needs **Java 21 + Freerouting** (`~/.kicad-mcp/freerouting.jar`); neither is installed.
  Installing was refused by the session's permission check, so it needs your OK:
  `winget install --id EclipseAdoptium.Temurin.21.JRE -e` and the Freerouting 2.0.1 jar (see the setup guide).
- **Gate drive needs a decision:** the DRV8320 pin order runs A → B → C around the package, but on the board the FET column
  is B (top) / A (middle) / C (bottom) and each FET's gate is on the opposite column for high vs low side, so the gate
  bundles can't fan out on one layer without crossing. Options: (a) reorder the phases to C / B / A top-to-bottom
  (removes the B/C crossing; phase A still needs a via hop); (b) keep the order and give each crossing a short via hop,
  with gate traces on B.Cu only inside their own source pour (GHx inside SHx, GLx inside SLx/GND). (b) is what I'd do next.
- DRV_EN (U5 → U4) is long; it runs along the bottom band and up the HV corridor on F.Cu.

### Re-running v2 from scratch
```
python ai_scripts/place.py       FOC_controller/FOC_controller.kicad_pcb   # sch sync (J5/J6/R32/values) — run on the original board once
python ai_scripts/netclasses.py  FOC_controller                            # net classes + .kicad_dru
python ai_scripts/place2.py      FOC_controller/FOC_controller.kicad_pcb   # 62 x 62 outline + placement (removes all tracks!)
python ai_scripts/zones2.py      FOC_controller/FOC_controller.kicad_pcb   # planes, power pours, keepouts, silk
python ai_scripts/route_pairs.py FOC_controller/FOC_controller.kicad_pcb   # CAN + sense pairs
python ai_scripts/check_domains.py FOC_controller/FOC_controller.kicad_pcb
```
DRC after v2 (`drc_v2.rpt`): 0 errors except unconnected items; warnings are silk overlaps/clipping, one footprint-library
mismatch (U4) and two tiny isolated In2 copper islands.

---

## Step 3 — Layout v1 (70 × 70, superseded by Step 4): placement + planes; NOT routed

PCB had no tracks, so this is placement only. Board: 70 × 70 mm (x 115–185, y 65–135), 4 layers, M3 holes at corners (unchanged).
Renders: `renders/top.png`, `renders/bottom.png`, `renders/iso.png`.

### Floor plan
The encoder (LV) must sit at the board centre (150, 100), but the old layout's HV area began at x≈140, so the encoder was in HV.
New **L-shaped isolation barrier, 3 mm gap**:
- vertical gap x 154.5–157.5 for y 65–118
- horizontal gap y 115–118 for x 115–157.5
- **LV** = top-left block (x<154.5, y<115), which includes the centre. **HV** = right strip + bottom band.
- Parts that bridge the barrier: U2 DC/DC (THT, bottom-left; its own pin pitch gives a 2.98 mm pad gap, the only 0.01 mm "violation"),
  U3 AMC131M03 (top), U8 + U9 isolators (bottom), U5 optocoupler (THT, top-centre).

### Sides
- **Bottom (encoder / motor side):** U6 encoder at exact centre (150,100); U1 MCU (rot 180, SPI2/PWM side facing the isolators), Y1 on the OSC pins,
  U7 CAN beside the CAN connector, D1, U8, U9; power stage Q7–Q12 (unchanged XY), shunts R4/R6 and half-bridge caps C1–C3, D3.
  *Exception:* R4/R6/C1–C3 are passives on the bottom on purpose: they're in the high-current/commutation loop and must hug the FETs.
- **Top:** all other passives in grids over the IC they serve (MCU grid over U1, encoder caps/pull-ups over U6, AMC LV caps above U3, AMC HV
  network + isolator VCC2 caps below U3, 2×5 DC-link bank, DRV charge-pump caps beside U4); U4 gate driver directly above the FET column;
  headers SWD/UART/BOOT along the top edge; SW1 top-left; CAN J6/J4 on the left edge; C14 bulk cap + F1 at top-right by the input connector.

### Planes / keepout (zones named `AI_*`)
- In1.Cu: `GND` (LV block) | `GNDPWR` (HV L-shape)
- In2.Cu: `+3V3` (LV block) | `+36V_FUSED` (HV L-shape)
- `AI_ISOLATION_BARRIER` rule area over the gap: no tracks, vias or pours on any copper layer (pads allowed).

### Verification
- `ai_scripts/check_domains.py`: every pad is on its own side of the gap (only U2 pins 3/5 touch the gap edge by 0.01 mm, which is fixed by the module's pin pitch).
- DRC errors left: 24 × `drill_out_of_range` (0.254 mm vias inside the moteus POWER_M2.5 phase-pad footprint, **pre-existing**) and unrouted connections.
  No courtyard overlaps, no clearance errors. A few silk overlap warnings remain (cosmetic).
- Grid passives' reference designators were moved to F.Fab/B.Fab to keep the silkscreen clean (they're still in the assembly drawing).

### Re-running from scratch
```
copy ai_backup_before_edits/FOC_controller.kicad_pcb FOC_controller/
python ai_scripts/place.py      FOC_controller/FOC_controller.kicad_pcb   # sync sch changes + placement
python ai_scripts/zones_silk.py FOC_controller/FOC_controller.kicad_pcb   # planes, keepout, silk
python ai_scripts/finish.py     FOC_controller/FOC_controller.kicad_pcb   # label tweaks, refill
python ai_scripts/check_domains.py FOC_controller/FOC_controller.kicad_pcb
```
(Use KiCad's python. Don't keep helper files named like stdlib/pcbnew modules in `ai_scripts/`.)

### Next steps for you
1. Open `AI_revision/FOC_controller/FOC_controller.kicad_pro` in KiCad, then run **Tools → Update PCB from Schematic** (should report no changes; accept harmless net renames).
2. Route. Suggested: gate traces U4 (top) → FET gates (bottom) through vias right under U4; Kelvin pairs from R4/R6 to the RC network under U3;
   wide pours on B.Cu for SHx/VM/GNDPWR around the FET column; via-stitch GND planes. Never route across the barrier except through the bridging parts.
3. Decide on the flagged items in Step 2 (TVS clamp vs 60 V FETs, Q2/Q3 logic-level FET, FB values, VBUS sense).
4. Mechanical: the encoder side faces the magnet. Check that the motor/magnet holder clears the bottom-side parts (tallest are the SOIC-16W isolators, ~2.65 mm, and the FETs, ~1 mm).
