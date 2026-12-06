<!-- etiqueta: SIMULADO — simulación computacional MatterSim-v1; no experimento propio; evidencia E1 -->

# Resultados C-VIB-008 (2026-11-04, Europe/Madrid)
Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de inteligencia artificial (ORCID 0000-0001-8601-1963).
prereg sha256 d308e63b…d394 · código run 6496f346…dfe, eval f607c20c…fa3 · results.json beb3a9d629cb2406aa551cd73eb256cc5eb2fc8fdd018814f1b4a21f43f50ebb
```yaml
meta: {campana: C-VIB-008, fecha: "2026-11-04", modelo: "MatterSim-v1.0.0-5M float64", red: "a_exp", referencia_exp: "Plendl, Appl. Opt. 9, 2768 (1970), Tabla I"}
objetivo: "Ver si el déficit de κL de MatterSim-v1 en sales de roca tiene origen armónico (constantes elásticas a a_exp frente a experimento)"
datos_clave:
  C44_MS_sobre_exp: {MgO: 0.889, LiF: 0.885, NaF: 0.946, NaCl: 0.789, NaBr: 0.671, NaI: 0.837, KCl: 0.737, KBr: 0.405, RbCl: 0.335, KI_nota: 0.024}
  C11_MS_sobre_exp: {MgO: 1.090, LiF: 1.020, NaF: 1.209, NaCl: 1.115, NaBr: 0.921, NaI: 0.932, KCl: 1.274, KBr: 1.076, RbCl: 1.064}
  S_indice: {KBr: 0.660, RbCl: 0.597, mediana_1_S: 1.066}
  H1: "PASA (S_KBr 0.660, S_RbCl 0.597 ≤ 0.90)"
  H2: "PASA (Spearman 0.783, p 0.013, n=9)"
  H3: "PASA (mediana 1/S 1.066 en [1.05, 1.25])"
  H4_nota: "κ·S^-1.5 baja la media |log10| de 0.219 a 0.125 y deja 9/9 dentro de factor 2"
  H_REP: "PASA (réplica idéntica, Δ=0)"
  C1: "FALLA por poco (máx 2.76 %, RbCl)"
  C2: "PASA (3e-14)"
  CA: "PASA (|ΔP| 4e-4 GPa)"
  nivel_UM-29: E1
tareas: ["prerregistro y código congelados 09:03", "2 ejecuciones + evaluación congelada 09:04–09:05"]
riesgos: ["referencia experimental única de 1970", "B incluye presión interna de MatterSim a a_exp (0.4–5 GPa); con C=B+P el C44 de KBr sigue en 0.53 del experimental", "n=9"]
decisiones: ["regla prerregistrada aplicada sin cambios: C1 falla → E1", "nada subido a repositorios"]
proximo_paso: "C-VIB-009: repetir con ε=0.0025/0.005 (linealidad en cizalla blanda) y segunda referencia experimental de constantes elásticas; probar corrección solo de C44 (escala de fuerzas en cizalla) frente al factor global"
```
Interpretación: el ablandamiento de MatterSim-v1 en los haluros alcalinos pesados está concentrado en la cizalla C44 (KBr 0.41, RbCl 0.34 del experimental; KI casi cero), no en C11, y ese déficit ordena el déficit de κ (ρ=0.78). Es una pista física fuerte para KBr/RbCl/KI, pero por la regla congelada la afirmación queda en E1 porque la linealidad falló en esas mismas sales.
