#!/usr/bin/env python3
"""C-VIB-008 evaluador congelado. Autoría: Lázaro López Paz (ORCID 0000-0001-8601-1963), con asistencia de IA."""
import json, hashlib, numpy as np
from scipy.stats import spearmanr
ST = "/cursor/stores/store-228d687d-cb00-4ece-829b-9a5115f9c989/omniscience"
CEXP = {"MgO":(28.9,8.80,15.5),"LiF":(11.77,4.33,6.28),"NaF":(9.70,2.50,2.80),"NaCl":(4.68,1.23,1.19),"NaBr":(4.96,1.24,1.29),
        "NaI":(3.80,0.70,0.70),"KCl":(3.69,0.81,0.79),"KBr":(3.49,0.58,0.51),"KI":(3.32,0.58,0.62),"RbCl":(3.65,0.61,0.48)}
H = ["MgO","LiF","NaF","NaCl","NaBr","NaI","KCl","KBr","RbCl"]
A = json.load(open("out/run1.json")); R = json.load(open("out/run2.json"))
k4 = json.load(open(f"{ST}/C-VIB-004/results.json"))["A_kappa"]
out = {"prereg_sha256": open("prereg_C-VIB-008.sha256").read().split()[0],
       "kappa_src_sha256": hashlib.sha256(open(f"{ST}/C-VIB-004/results.json","rb").read()).hexdigest(), "tabla": {}}
def S(m, e):
    d = A[m][e]; c = CEXP[m]
    return float(np.sqrt((d["B11_xx"]/(10*c[0])) * (d["B44_yz"]/(10*c[2]))))
for m in A:
    d = A[m]["e0.005"]; c = CEXP[m]; P = A[m]["P0_GPa"]
    out["tabla"][m] = {"B11": d["B11_xx"], "B12": d["B12"], "B44": d["B44_yz"], "C11_exp": 10*c[0], "C12_exp": 10*c[1], "C44_exp": 10*c[2],
        "r11": d["B11_xx"]/(10*c[0]), "r12": d["B12"]/(10*c[1]), "r44": d["B44_yz"]/(10*c[2]), "S": S(m,"e0.005"), "S_e010": S(m,"e0.010"),
        "nota_C_mas_P": {"C11": d["B11_xx"]+P, "C12": d["B12"]-P, "C44": d["B44_yz"]+P},
        "P0_GPa": P, "P_cvib004": k4[m]["P_GPa"], "kappa_ratio": k4[m]["ratio_exp"]}
t = out["tabla"]
out["C1"] = {"ok": all(abs(t[m]["S_e010"]/t[m]["S"]-1) <= 0.02 for m in H), "max": max(abs(t[m]["S_e010"]/t[m]["S"]-1) for m in H)}
c2 = max(max(abs(A[m]["e0.005"]["B11_zz"]/A[m]["e0.005"]["B11_xx"]-1), abs(A[m]["e0.005"]["B44_xz"]/A[m]["e0.005"]["B44_yz"]-1)) for m in H)
out["C2"] = {"ok": c2 <= 1e-3, "max": c2}
ca = max(abs(t[m]["P0_GPa"]-t[m]["P_cvib004"]) for m in H); out["CA"] = {"ok": ca <= 0.05, "max": ca}
rep = 0.0
for m in A:
    for e in ("e0.005","e0.010"):
        for k, v in A[m][e].items(): rep = max(rep, abs(R[m][e][k]-v)/abs(v))
out["H_REP"] = {"ok": rep <= 1e-9, "max": rep}
out["H1"] = {"ok": t["KBr"]["S"] <= 0.90 and t["RbCl"]["S"] <= 0.90, "S_KBr": t["KBr"]["S"], "S_RbCl": t["RbCl"]["S"]}
rho = spearmanr([np.log(t[m]["kappa_ratio"]) for m in H], [np.log(t[m]["S"]) for m in H])
out["H2"] = {"ok": bool(rho.correlation >= 0.60), "rho": float(rho.correlation), "p_dos_colas": float(rho.pvalue)}
med = float(np.median([1/t[m]["S"] for m in H])); out["H3"] = {"ok": 1.05 <= med <= 1.25, "mediana_1_S": med}
b = np.mean([abs(np.log10(t[m]["kappa_ratio"])) for m in H]); c = np.mean([abs(np.log10(t[m]["kappa_ratio"]*t[m]["S"]**-1.5)) for m in H])
out["H4_nota"] = {"mejora": bool(c < b), "media_antes": float(b), "media_despues": float(c),
                  "fuera_f2_despues": [m for m in H if abs(np.log10(t[m]["kappa_ratio"]*t[m]["S"]**-1.5)) > np.log10(2)]}
ctrl = out["C1"]["ok"] and out["C2"]["ok"] and out["CA"]["ok"] and out["H_REP"]["ok"]
if ctrl and out["H1"]["ok"] and out["H2"]["ok"] and out["H3"]["ok"]: lvl = "E3"
elif ctrl and out["H2"]["ok"]: lvl = "E2"
else: lvl = "E1"
out["nivel_UM-29"] = lvl
json.dump(out, open("results.json", "w"), indent=1, ensure_ascii=False)
for k in ("C1","C2","CA","H_REP","H1","H2","H3","H4_nota"): print(k, out[k])
print("UM-29", lvl)
for m in A: print(m, {k: round(v,3) for k, v in t[m].items() if isinstance(v, float)})
