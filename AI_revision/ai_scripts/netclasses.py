"""Net classes, diff-pair rules and power-area DRC rule.  usage: python netclasses.py <project_dir>"""
import json, sys, os, copy
d = sys.argv[1]
pro = os.path.join(d, "FOC_controller.kicad_pro")
j = json.load(open(pro))
ns = j["net_settings"]
base = [c for c in ns["classes"] if c["name"] == "Default"][0]
def nc(name, **kw):
    c = copy.deepcopy(base); c["name"] = name; c.update(kw); c["priority"] = kw.get("priority", 0); return c
P = "/3-Phase Inverter/"
ns["classes"] = [base,
    nc("Power", track_width=1.0, clearance=0.2, via_diameter=0.8, via_drill=0.4, priority=0),
    nc("Gate", track_width=0.4, clearance=0.2, via_diameter=0.6, via_drill=0.3, priority=1),
    nc("Sense", track_width=0.2, clearance=0.2, diff_pair_width=0.2, diff_pair_gap=0.25,
       via_diameter=0.5, via_drill=0.25, priority=2),
    nc("CAN", track_width=0.2, clearance=0.2, diff_pair_width=0.2, diff_pair_gap=0.25, priority=3)]
pats = [("Power", n) for n in ["+36V", "+36V_FUSED", "GNDPWR", P + "SHA", P + "SHB", P + "SHC", P + "SLA", P + "SLC"]]
pats += [("Gate", P + g) for g in ["GHA", "GLA", "GHB", "GLB", "GHC", "GLC"]]
pats += [("Sense", P + s) for s in ["A_SENSE_H_RAW", "A_SENSE_L_RAW", "C_SENSE_H_RAW", "C_SENSE_L_RAW",
                                     "A_SENSE_H", "A_SENSE_L", "C_SENSE_H", "C_SENSE_L"]]
pats += [("CAN", "/CAN + Magnetic Encoder/CANH"), ("CAN", "/CAN + Magnetic Encoder/CANL")]
ns["netclass_patterns"] = [{"netclass": c, "pattern": p} for c, p in pats]
j["board"]["design_settings"]["rules"]["min_through_hole_diameter"] = 0.25   # 0.25 mm sense vias, 0.254 mm phase-pad vias
json.dump(j, open(pro, "w"), indent=2)

dru = '''(version 1)
# --- AI layout rules -------------------------------------------------------
# Ordinary signal traces (Default class: LV logic, HV logic, encoder, SPI, PWM...) must stay out of the
# bottom-side power stage (FET column, shunts, phase pours) and out of the layer stack directly under it.
(rule "signals_out_of_power_stage"
  (layer "B.Cu")
  (condition "A.NetClass == 'Default' && A.intersectsArea('AI_POWER_STAGE_B')")
  (constraint disallow track via))
# Differential pairs (CANH/CANL, *_SENSE_H/_L) are hand-routed as coupled pairs (0.2 mm / 0.25 mm gap).
# KiCad only recognises pairs named +/- or P/N, so pair rules here would be no-ops.
# Isolation: 3 mm barrier is also a rule area (AI_ISOLATION_BARRIER); this keeps any GND/GNDPWR copper apart
(rule "lv_hv_spacing"
  (condition "A.NetName == 'GND' && B.NetName == 'GNDPWR'")
  (constraint clearance (min 3.0mm)))
'''
open(os.path.join(d, "FOC_controller.kicad_dru"), "w").write(dru)
print("net classes + rules written")
