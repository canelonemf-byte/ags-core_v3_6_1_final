#!/usr/bin/env python3
"""C-VIB-008: coeficientes tensión-deformación de MatterSim-v1 a a_exp en sales de roca.
Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de inteligencia artificial (ORCID 0000-0001-8601-1963). Código original."""
import argparse, json, warnings
import numpy as np
warnings.filterwarnings("ignore")
p = argparse.ArgumentParser(); p.add_argument("--out", required=True); a = p.parse_args()
import torch; torch.set_num_threads(4); torch.manual_seed(0)
from ase.build import bulk
from mattersim.forcefield import MatterSimCalculator
AEXP = {"MgO":4.212,"LiF":4.03,"NaF":4.63,"NaCl":5.64,"NaBr":5.97,"NaI":6.47,"KCl":6.29,"KBr":6.60,"KI":7.07,"RbCl":6.59}
GPA = 160.21766208  # eV/Å^3 -> GPa
calc = MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device="cpu", dtype="float64")
def stress(m, eps):
    at = bulk(m, "rocksalt", a=AEXP[m], cubic=True)
    F = np.eye(3) + eps
    at.set_cell(at.cell[:] @ F.T, scale_atoms=True); at.calc = calc
    return np.array(at.get_stress(voigt=True)) * GPA  # convención ASE: tracción positiva
def E(i, j, e):
    x = np.zeros((3, 3)); x[i, j] += e
    if i != j: x[j, i] += e
    return x
res = {}
for m in AEXP:
    s0 = stress(m, np.zeros((3, 3)))
    r = {"P0_GPa": float(-s0[:3].mean())}
    for e in (0.005, 0.010):
        dxx = (stress(m, E(0, 0, e)) - stress(m, E(0, 0, -e))) / (2 * e)
        dzz = (stress(m, E(2, 2, e)) - stress(m, E(2, 2, -e))) / (2 * e)
        dyz = (stress(m, E(1, 2, e)) - stress(m, E(1, 2, -e))) / (2 * e)
        dxz = (stress(m, E(0, 2, e)) - stress(m, E(0, 2, -e))) / (2 * e)
        r[f"e{e:.3f}"] = {"B11_xx": float(dxx[0]), "B11_zz": float(dzz[2]), "B12": float(dxx[1]),
                          "B44_yz": float(dyz[3] / 2), "B44_xz": float(dxz[4] / 2)}
    res[m] = r
    print(m, json.dumps(r), flush=True)
json.dump(res, open(a.out, "w"), indent=1)
