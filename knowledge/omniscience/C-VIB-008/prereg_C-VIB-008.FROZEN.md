---
meta:
  campana: C-VIB-008
  titulo: "Origen armónico del ablandamiento de MatterSim-v1: constantes elásticas a a_exp frente a experimento y correlación con el déficit de κL(300 K) en sales de roca"
  fecha: "2026-11-04"
  zona_horaria: "Europe/Madrid (UTC+1)"
  autoria: "Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de inteligencia artificial"
  orcid: "0000-0001-8601-1963"
  afirmaciones: ["UM-29 (nueva)", UM-27, UM-28, UM-25]
  campana_previa: "C-VIB-007 (UM-28 E1; KBr 0.509 y RbCl 0.406 siguen fuera de factor 2; próximo paso: diagnosticar KBr/RbCl)"
  variante_elegida: "Diagnóstico armónico barato (tensión-deformación con MatterSim, segundos por sal) en lugar de DFT o 4 fonones: la máquina tiene 8 núcleos y ~2 GB libres"
objetivo: "Comprobar si la subestimación de κL de MatterSim-v1 a a_exp, peor en KBr y RbCl, va acompañada de rigidez elástica (ramas acústicas) menor que la experimental, y si el déficit elástico explica el factor de escala s*≈1.15 de C-VIB-006"
datos_clave:
  metodo: "MatterSim-v1.0.0-5M float64 CPU; celda convencional de 8 átomos a a_exp (mismos valores AEXP que C-VIB-004/007); deformaciones simétricas ε=±0.005 y ±0.010 (cell' = (I+ε)·cell, posiciones fraccionarias fijas: en sal de roca no hay relajación interna por centrosimetría); tensión de Cauchy del calculador; coeficientes tensión-deformación B_ij = −Δσ/Δε por diferencias centradas (primario ε=0.005). B11 de ε_xx (y control con ε_zz), B12 de σ_yy bajo ε_xx, B44 de ε_yz (γ=2ε) con control ε_xz. Notación Voigt, GPa."
  indice_blandura: "S = sqrt( (B11_MS/C11_exp) · (B44_MS/C44_exp) ) (rigidez longitudinal y transversal acústica)"
  materiales_H: [MgO, LiF, NaF, NaCl, NaBr, NaI, KCl, KBr, RbCl]
  material_nota: "KI se calcula solo como nota (κ no física en C-VIB-004/006, excluido a priori)"
  materiales_sin_dato_exp: "CaO, SrO, BaO, KF, PbS, PbSe, PbTe no están en la tabla de referencia elegida; no se usan"
  C_exp: "Plendl, Appl. Opt. 9, 2768 (1970), Tabla I (constantes elásticas de la compilación de Simmons), en 10^11 dyn/cm² (×10 = GPa): MgO 28.9/8.80/15.5; LiF 11.77/4.33/6.28; NaF 9.70/2.50/2.80; NaCl 4.68/1.23/1.19; NaBr 4.96/1.24/1.29; NaI 3.80/0.70/0.70; KCl 3.69/0.81/0.79; KBr 3.49/0.58/0.51; KI 3.32/0.58/0.62; RbCl 3.65/0.61/0.48 (C11/C12/C44). URL https://opg.optica.org/abstract.cfm?uri=ao-9-12-2768"
  kappa_ratio: "κ_MS/κ_exp a a_exp, s=1, de C-VIB-004/results.json (sha256 5fccfbca…e73e)"
hipotesis:
  H1: "S_KBr ≤ 0.90 y S_RbCl ≤ 0.90"
  H2: "Spearman(ln(κ_MS/κ_exp), ln S) sobre las 9 sales ≥ 0.60"
  H3: "mediana sobre las 9 sales de 1/S en [1.05, 1.25] (compatible con s*≈1.15 de C-VIB-006)"
  H4_nota: "corrección κ·S^(-1.5) (exponente de C-VIB-006) reduce la media |log10(κ/κexp)| de las 9 sales (solo nota)"
  H_REP: "segunda ejecución completa idéntica: |Δ|/valor ≤ 1e-9 en todos los B"
controles:
  C1: "linealidad: S con ε=0.010 difiere ≤ 2 % de S con ε=0.005 en 9/9"
  C2: "simetría cúbica: B11(ε_xx) vs B11(ε_zz) y B44(yz) vs B44(xz) con diferencia relativa ≤ 1e-3 en 9/9"
  CA: "presión de MatterSim a a_exp (−traza σ/3, sin deformar) igual a P_GPa de C-VIB-004 con |Δ| ≤ 0.05 GPa en 9/9"
  ausentes: "lo ausente cuenta como fallo del criterio afectado"
regla_decision:
  UM-29: "afirmación nueva: 'La subestimación de κL de MatterSim-v1 en sales de roca a a_exp tiene origen armónico: sus coeficientes elásticos son más blandos que los experimentales y el déficit elástico ordena el déficit de κ'. E3 si C1, C2, CA, H_REP, H1, H2 y H3 pasan; E2 si C1, C2, CA, H_REP y H2 pasan pero H1 o H3 fallan; E1 en otro caso (resultado negativo registrado)."
  UM-27: "E3 sin cambio; se anota si H3 da origen físico al factor s*"
  UM-28: "E1 sin cambio"
  UM-25: "E3 sin cambio; se amplía la nota de alcance si UM-29 ≥ E2"
riesgos:
  - "Referencia experimental única y antigua (compilación de 1970, temperatura ambiente, adiabática); las de MatterSim son estáticas (0 K de potencial) a volumen experimental"
  - "MatterSim a a_exp está bajo presión interna positiva (0.4–5 GPa): B incluye ese efecto; se registra también C = B ± P como nota"
  - "Solo 9 sales con dato: Spearman con n=9 tiene poca potencia"
  - "Rigidez acústica no es el único factor de κ (fc3, brecha acústico-óptica)"
decisiones:
  - "Ningún umbral se ajusta tras ver resultados"
  - "Prerregistro y código hasheados antes de calcular"
  - "Nada se sube a repositorios"
proximo_paso: "Congelar sha256 del prerregistro y del código; ejecutar run y réplica; evaluar"
---
