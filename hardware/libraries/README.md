# Project libraries

Every part that isn't in KiCad's standard libraries lives here, so the project opens on any machine with KiCad 10 and no extra library setup.

| Path | Contents |
|---|---|
| `FOC_controller.kicad_sym` | Project symbols (nickname `FOC_controller`) |
| `FOC_controller.pretty/` | Project footprints (nickname `FOC_controller`) |
| `3d/` | Vendor STEP models (not linked by the footprints), plus `XP_Power_ITP0348S3V3.step`, which was drawn from the XP Power datasheet and is linked |

Both libraries are registered in the project's `sym-lib-table` and `fp-lib-table` under `${KIPRJMOD}`.

## Parts

| Symbol | Footprint | Source |
|---|---|---|
| STM32F405RGT7TR | `LQFP-64_10x10mm_P0.5mm` | Vendor download; footprint based on the KiCad standard LQFP-64 |
| DRV8320SRTVR | KiCad standard `Package_DFN_QFN:QFN-32-1EP_5x5mm…` | Vendor download (TI) |
| AMC131M03DFMR | `TI_DFM0020A_SOIC20_7.5x12.83mm_P1.27mm` | Drawn from TI package drawing DFM0020A |
| ISO7760FDWR / ISO7762DWR | `ISO7760FDWR_DW16` / `ISO7762DWR_DW16` | TI DW0016B land pattern |
| SIR182DP-T1-RE3 | `TRANS_SIR182DP-T1-RE3` | SnapEDA |
| AS5047P-ATSM | `SOP65P640X120-14N` | SnapEDA |
| SN65HVD230D | `SOIC127P599X175-8N` | SnapEDA |
| SMBJ48CA | `DIOM4336X265N` | SnapEDA |
| CSTNE8M00G550000R0 | `OSC_CSTNE8M00G550000R0` | SnapEDA |
| SM2T3V3A | `SM2T3V3A_STmite_DO216AA` | ST land pattern |
| ITP0348S3V3 | `XP_Power_ITP0348S3V3_SIP6` | XP Power datasheet |
| – | `CSSU2512FT1L00_Kelvin` | Custom: 1 mΩ 2512 shunt with split Kelvin lands |
| – | `Bourns_SF-1206HH1000R-2` | Custom: Bourns SF-1206HH fuse |
| – | `POWER_M2.5` | Phase-wire pad from the [moteus](https://github.com/mjbots/moteus) project (`hw/c1/moteus.pretty`), Apache-2.0 |
