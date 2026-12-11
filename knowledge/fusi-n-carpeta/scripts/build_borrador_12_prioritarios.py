#!/usr/bin/env python3
"""Genera el BORRADOR de pares LoRA para los 12 proyectos prioritarios (2026-12-11).
No fusiona nada en data/train|val|test|simulados: solo escribe
  data/borrador_pares_12_prioritarios.jsonl            (conjunto completo)
  data/borrador_pares/<proyecto>/lora_pares.jsonl      (una carpeta por proyecto, para merge_pares.py --dry-run --input,
                                                        que exige proyecto == nombre de la carpeta padre)
Cada respuesta es LLP JSON compacto y resume hechos leídos en la fuente indicada (sin cifras ni DOI inventados).
Autor: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia MIT."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
AUTOR_META = "Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA"
SUF = " Responde solo con LLP JSON compacto (meta, objetivo, datos_clave, tareas, riesgos, decisiones, proximo_paso; snake_case, sin null)."
K = "knowledge/"

def llp(fuente, proyecto, evidencia, objetivo, datos, tareas=(), riesgos=(), decisiones=(), proximo=""):
    o = {"meta": {"fuente": fuente, "proyecto": proyecto, "autor": AUTOR_META, "evidencia": evidencia},
         "objetivo": objetivo, "datos_clave": list(datos), "tareas": list(tareas), "riesgos": list(riesgos),
         "decisiones": list(decisiones), "proximo_paso": proximo}
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

P = []
def par(proyecto, rel, pregunta, evidencia, objetivo, datos, tareas=(), riesgos=(), decisiones=(), proximo=""):
    fuente = K + proyecto + "/" + rel
    P.append({"instruction": pregunta + SUF,
              "response": llp(fuente, proyecto, evidencia, objetivo, datos, tareas, riesgos, decisiones, proximo),
              "autor": "Lázaro López Paz", "fuente": fuente, "licencia": "CC BY 4.0", "proyecto": proyecto, "simulado": False})

# 1 sensores-cuanticos — Libro Blanco (CC BY 4.0 declarado en el propio documento)
S = "sensores-cuanticos"; F = "docs/Libro_Blanco_Sensores_Cuanticos.md"
par(S, F, "¿Qué tres proyectos encadena el Libro Blanco de Sensores Cuánticos de Lázaro López Paz y qué aporta cada uno?", "E0 (propuesta documental, sin prototipo medido)",
    "resumir la estructura del Libro Blanco de sensores cuánticos (julio de 2026)",
    ["Proyecto 1: sensor cuántico de campo magnético con centros NV en diamante y defectos en hBN",
     "Proyecto 2: sensores OPM-MEG para la detección precoz de neurodegeneración",
     "Proyecto 3: organ-on-a-chip con biosensores cuánticos integrados",
     "los tres forman un continuum: del sensor al registro clínico y a la plataforma celular"],
    proximo="prototipar en laboratorio los sensores NV/hBN y OPM")
par(S, F, "En el Libro Blanco de sensores cuánticos, ¿qué tecnologías de sensado se proponen para neurociencia y cardiología y por qué?", "E0 (propuesta; sensibilidades citadas de literatura, no medidas por el autor)",
    "explicar la motivación técnica de los sensores cuánticos del Libro Blanco",
    ["los campos magnéticos de neuronas y miocardio son muy débiles para sensores convencionales",
     "tecnologías propuestas: centros NV en diamante, defectos cuánticos en materiales 2D (hBN) y magnetómetros ópticamente bombeados (OPM)",
     "fundamentos tratados: efecto Zeeman, lectura óptica y control por microondas, protocolos de calibración"],
    riesgos=["el rango de picotesla procede de referencias del documento, no de mediciones propias: PENDIENTE DE VERIFICACIÓN experimental"],
    proximo="definir el protocolo de calibración del sensor NV")
par(S, F, "¿Cuál es la hoja de ruta prioritaria que fija el Libro Blanco de sensores cuánticos?", "E0 (hoja de ruta, nada ejecutado)",
    "listar las siguientes etapas del programa de sensores cuánticos",
    ["prototipado experimental de sensores NV/hBN y OPM en laboratorio controlado",
     "software de adquisición, calibración y análisis de señales en tiempo real",
     "chips microfluídicos con interfaces cuánticas y validación biológica"],
    tareas=["estudios piloto con muestras clínicas o modelos de enfermedad", "protocolos de ética, privacidad de datos y gobernanza de IA médica"],
    decisiones=["publicar resultados intermedios bajo CC BY 4.0"], proximo="iniciar el prototipado de laboratorio")
par(S, F, "¿Con qué licencia y aviso de autoría se publica el Libro Blanco de sensores cuánticos?", "E1 (declaración del documento)",
    "registrar licencia y autoría del Libro Blanco",
    ["autor: Lázaro López Paz, El Prat de Llobregat, Barcelona, España (julio de 2026)",
     "licencia del documento: Creative Commons Atribución 4.0 Internacional (CC BY 4.0)",
     "aviso: estructura, textos y arquitecturas son obra original del autor, sin copiar contenidos literales de proyectos publicados"],
    decisiones=["cualquier extensión debe respetar la autoría original y la licencia"], proximo="mantener la atribución en derivados")

# 2 quantum-blueprint — plan de producción documental
S = "quantum-blueprint"; F = "docs/Plan_Maestro_de_Ejecucion__The_Quantum_Blueprint.md"
par(S, F, "¿Qué estándares técnicos de imagen fija el Plan Maestro de Ejecución del documental The Quantum Blueprint?", "E0 (plan de producción, no producido)",
    "resumir las especificaciones maestras de imagen del documental",
    ["resolución 4K UHD (3840 x 2160) con relación de aspecto 2.39:1 (Cinemascope)",
     "24 fps como estándar cinematográfico",
     "ciencia del color estilo SpaceX: gama de fríos, negros a 0-5 IRE",
     "interpolación ease-in/ease-out con rampa de 0,5 s en todas las transformaciones"],
    proximo="validar el flujo de color en el montaje")
par(S, F, "¿Cómo se define la mezcla de audio y la locución en el plan de The Quantum Blueprint?", "E0 (plan de producción)",
    "describir la especificación de audio del documental",
    ["voz guiada por SSML a -3 dB con compresión multibanda",
     "música a -18 dB con ducking automático de -4 dB cuando habla la voz",
     "etiquetas prosody en tono documental y pausas break tras conceptos clave"],
    proximo="generar la locución SSML de prueba")
par(S, F, "¿Qué duración y bloques narrativos tiene el cronograma de escenas de The Quantum Blueprint?", "E0 (guion planificado)",
    "resumir el cronograma de escenas del documental",
    ["duración total planificada: 0:00 a 8:00",
     "apertura 0:00-0:22 «El mapa oculto»; 0:22-1:10 «Arquitectura de la realidad»; 1:10-2:30 convergencia IA + cuántica",
     "2:30-6:00 infraestructura criogénica, sensores de precisión, materiales programables y caza de la materia oscura; 6:00-8:00 cierre «Horizonte del futuro»"],
    riesgos=["el plan afirma que todo el material audiovisual es de dominio público o licencias educativas: PENDIENTE DE VERIFICACIÓN clip a clip"],
    proximo="inventariar la licencia de cada clip antes de montar")

# 3 neuroglyq
S = "neuroglyq"; F = "docs/Informe_Tecnico_Integral_Plataforma_de_Neuromodulacion_de_Precision_NeuroGlyQ.md"
par(S, F, "¿En qué principio farmacológico se basa la glicina deuterada de NeuroGlyQ y qué ganancia de semivida declara?", "E1 (declarado en el informe, sin datos propios archivados)",
    "explicar la base farmacocinética de D2-Gly en NeuroGlyQ",
    ["sustituir los hidrógenos en posición alfa por deuterio refuerza el enlace C-D (efecto isotópico cinético primario)",
     "el informe modela la cinética con Eyring y la diferencia de energía de punto cero",
     "declara KIE de 3 a 7 y una semivida de 2,5-3 h para glicina-2,2-d2 frente a 30-45 min de la glicina natural"],
    riesgos=["las cifras de semivida no están respaldadas por ensayo propio: PENDIENTE DE VERIFICACIÓN"],
    proximo="localizar la referencia experimental de la semivida")
par(S, F, "¿Qué composición tiene el vector de microburbujas D2-Gly@MB de NeuroGlyQ?", "E0 (diseño de formulación, no fabricado)",
    "describir la formulación lipídica del vector",
    ["DSPC 90,0 % como monocapa estructural", "DSPE-PEG2000 9,0 % para estabilización estérica",
     "DSPE-PEG2000-Mal-D2Gly 1,0 % como conjugado del fármaco", "gas de llenado perfluorobutano (C4F10)",
     "liberación por ruptura de un enlace tioéster sensible al cizallamiento de la cavitación estable"],
    proximo="definir el ensayo in vitro de liberación por cavitación")
par(S, F, "¿Qué parámetros de ultrasonido propone NeuroGlyQ para activar la liberación?", "E0 (parámetros propuestos)",
    "listar los parámetros acústicos de operación",
    ["frecuencia 220 kHz para regiones profundas y 650 kHz para aplicaciones corticales",
     "presión de pico negativa 0,3 ± 0,05 MPa", "duración de pulso 10 ms y tasa de repetición 1 Hz",
     "dinámica de la burbuja modelada con la ecuación de Rayleigh-Plesset modificada"],
    riesgos=["parámetros sin validación de seguridad en tejido: PENDIENTE DE VERIFICACIÓN"], proximo="simular la respuesta de la burbuja antes de cualquier ensayo")
par(S, "DATOS_PENDIENTES.md", "¿Qué datos faltan en NeuroGlyQ para dimensionar un ensayo clínico?", "E0 (código con huecos explícitos)",
    "enumerar los datos pendientes del cálculo de tamaño muestral",
    ["variable principal del ensayo, diferencia clínicamente relevante y desviación estándar: PENDIENTE",
     "fracción de abandono esperada y datos preclínicos que justifiquen el ensayo: PENDIENTE",
     "alfa 0,05 y potencia 0,8 figuran solo como convención de ejemplo, no como decisión"],
    decisiones=["el código lanza 'PENDIENTE: falta dato X' en lugar de inventar valores"], proximo="rellenar datos_pendientes.yaml con fuentes")

# 4 control-tiempo-gravedad — PLAN_REALIZABLE (fuente sin pares previos)
S = "control-tiempo-gravedad"; F = "PLAN_REALIZABLE.md"
par(S, F, "¿Qué es realizable hoy y qué no en control-tiempo-gravedad según su PLAN_REALIZABLE?", "E0-E3 según afirmación",
    "separar lo medible de lo especulativo en control del tiempo y gravedad",
    ["realizable (E3): la dilatación temporal gravitacional se mide en laboratorio con relojes ópticos (referencias en REFERENCIAS.md)",
     "realizable (E2): la herramienta warpcalc calcula energías negativas de métricas de Alcubierre y Natário",
     "no realizable (E0): control del tiempo, retrocausalidad e información del futuro, por las desigualdades cuánticas"],
    decisiones=["las afirmaciones extraordinarias se etiquetan como hipótesis E0 con su cita, no se borran"], proximo="completar la calculadora de dilatación temporal")
par(S, F, "¿En qué estado están las tareas T1 a T4 del plan realizable de control-tiempo-gravedad?", "E1-E2",
    "resumir el avance de tareas del proyecto",
    ["T1 paquete warpcalc con tests: hecho (E2)", "T2 calculadora de dilatación temporal (GPS, relojes ópticos): en curso (E2)",
     "T3 barrido de parámetros v, R y sigma frente a la cota cuántica: pendiente", "T4 reescritura divulgativa E3/E2/E0: hecho"],
    proximo="cerrar T2 comparando con la medición publicada de relojes ópticos")
par(S, F, "¿Qué riesgos identifica control-tiempo-gravedad y cómo los mitiga?", "E1 (gestión de riesgos documentada)",
    "listar riesgos y mitigaciones del proyecto",
    ["R1 confundir un análogo de laboratorio con un motor warp real: se describe como modelo matemático equivalente",
     "R2 atribuir ideas de Sarfatti como propias: se citan como obra suya en REFERENCIAS.md y NOTICE.md, nivel E0",
     "R3 costes o materiales inventados: no se dan costes sin presupuesto o cita verificable"],
    decisiones=["no se suben PDF de terceros; solo citas y resúmenes propios"], proximo="revisar R1-R3 en cada informe")

# 5 neuro-kinetic-parkinson-alzheimer
S = "neuro-kinetic-parkinson-alzheimer"; F = "docs/Reporte_Tecnico_de_Capacidades__Validacion_de_Protocolos_de_Liberacion_Controlada_Neuroprotectora.md"
par(S, F, "¿Qué objetivos tiene el protocolo de validación de liberación controlada neuroprotectora de Neuro-Kinetic?", "E0 (protocolo descrito, sin ensayo propio)",
    "resumir los objetivos del protocolo de validación",
    ["estandarizar modelos matemáticos para predecir cinéticas de liberación",
     "optimizar los parámetros cinéticos fisicoquímicos que gobiernan la entrega",
     "validar matrices poliméricas de liberación programada",
     "mejorar el perfil farmacocinético en el sistema nervioso central superando la barrera hematoencefálica"],
    proximo="elegir el fármaco modelo del primer ensayo in vitro")
par(S, F, "¿Cómo aplica Neuro-Kinetic el modelo de Higuchi y qué condiciones de validez exige?", "E0 (metodología)",
    "describir el uso del modelo de Higuchi",
    ["ecuación completa Q = sqrt(D·Cs·(2A - Cs)·t) para matrices sólidas con fármaco disperso",
     "C1 matriz homogénea e insoluble; C2 difusión unidimensional; C3 exceso de fármaco (A >> Cs)",
     "C4 sumidero perfecto; C5 difusividad constante; C6 tamaño de partícula despreciable"],
    riesgos=["si falla alguna condición C1-C6 el ajuste de Higuchi no es válido"], proximo="verificar C1-C6 antes de ajustar datos")
par(S, F, "¿Qué exponentes n del modelo de Korsmeyer-Peppas distinguen los mecanismos de transporte según la geometría en Neuro-Kinetic?", "E0 (tabla metodológica)",
    "resumir la interpretación del exponente n",
    ["modelo Mt/Minf = k·t^n para sistemas no puramente fickianos",
     "película delgada: n = 0,50 fickiano, 0,5 < n < 1,0 anómalo, n = 1,00 caso II",
     "cilindro: 0,45 / 0,45-0,89 / 0,89; esfera: 0,43 / 0,43-0,85 / 0,85"],
    proximo="ajustar n con datos de disolución reales")

# 6 hibridacion-ia-biologica-fmo
S = "hibridacion-ia-biologica-fmo"; F = "docs/FMO_Hybrid_AI_Technical_Report.md"
par(S, F, "¿Qué componentes une el pipeline híbrido FMO/HEOM/qHEOM de Lázaro López Paz?", "E2 (pipeline documentado; núcleo HEOM de 3 sitios verificado según el informe)",
    "resumir la arquitectura del pipeline FMO",
    ["dinámica del complejo FMO con HEOM",
     "proyección y dilatación SVD para qHEOM", "mitigación de errores NISQ: TREX, ZNE/PEA, desacoplamiento dinámico y twirling",
     "benchmark FMO-DynClass-v1 con un MLP idéntico sobre rasgos Markov (C1) y HEOM (H1)"],
    proximo="ejecutar el benchmark C1 frente a H1")
par(S, F, "¿Qué modelo de 3 sitios y qué baño usa el informe FMO híbrido?", "E2 (parámetros de modelo, no medición)",
    "documentar el Hamiltoniano y el baño del modelo",
    ["Hamiltoniano de Frenkel en base de sitios con estado inicial rho(0)=|1><1|",
     "modelo de 3 sitios en cm^-1: eps = (280, 420, 0), J12 = -106, J23 = 28, J13 = 8",
     "densidad espectral Drude-Lorentz con expansión de Matsubara",
     "recomendación: 300 K con Nk = 2 y profundidad 2-3; 77 K con Nk >= 4 y profundidad >= 4"],
    proximo="fijar dt con sigma_max(M) <= 0,96-0,97")
par(S, F, "¿Cuándo se afirma una mejora de IA en el benchmark FMO-DynClass-v1?", "E1 (criterio prerregistrado; resultado pendiente)",
    "explicar el criterio de éxito del benchmark",
    ["tres clases: coherencia alta y duradera, transferencia a P3 alta y resto",
     "rasgos de 20 dimensiones y MLP 64-32-3 idéntico para C1 (Markov) y H1 (HEOM)",
     "solo hay mejora si Delta F1 macro (H1 - C1) >= 0,02 en test"],
    decisiones=["la mejora de IA queda condicionada al benchmark medido"], proximo="medir F1 macro con SEED=42")
par(S, F, "¿Qué limitaciones reconoce el informe técnico FMO híbrido?", "E1",
    "registrar las limitaciones del pipeline",
    ["coste de HEOM elevado para 7-8 sitios", "PEA/TREX en hardware requieren IBM Runtime",
     "sigma_max cercano a 1 dificulta la dilatación", "reproducibilidad: SEED=42, umbrales fijos, dataset.npz y métricas JSON"],
    riesgos=["la mejora de IA no está demostrada hasta medir C1 frente a H1"], proximo="publicar las métricas JSON del benchmark")

# 7 lecn-llp-evolucion-cuantica
S = "lecn-llp-evolucion-cuantica"
par(S, "README.md", "¿Qué hallazgo documenta el README de lecn-llp-evolucion-cuantica sobre el término gamma del código original?", "E2 (demostrado por test)",
    "explicar el defecto de calibración detectado en el código original",
    ["en el código original gamma hace que Lambda_final = Lambda_MCMC para todos los planetas",
     "los datos de cada planeta se cancelan", "la implementación lcpb usa gamma = 0 y un test lo demuestra"],
    decisiones=["el índice se clasifica como exploratorio (E0/E1)"], proximo="ejecutar pytest de lcpb tras cada cambio")
par(S, "AVISO_TABLA_V2.md", "Según el aviso de LECN-LLP, ¿por qué no es válida la tabla de resultados LCPB v2.0?", "E2 (demostración algebraica y test)",
    "justificar la invalidez de la tabla v2.0",
    ["gamma = Lambda_media - log10(prod_F/prod_R·S) - delta",
     "al sustituir en Lambda = log10(prod_F/prod_R·S) + delta + gamma queda Lambda = Lambda_media para todos los planetas",
     "la columna Lambda v2.0 y su clasificación no dependen de los datos de cada planeta"],
    tareas=["recalcular con datos de entrada documentados"],
    riesgos=["una calibración real exige referencias externas con biosfera conocida; hoy solo la Tierra"],
    decisiones=["hasta recalcularla, la tabla v2.0 se trata como no válida (E0)"], proximo="documentar los datos de entrada por planeta")
par(S, "README.md", "¿Qué es el sistema LECN-LLP y cómo se ejecuta su código de referencia?", "E1 (descripción) / E2 (tests)",
    "presentar el proyecto LECN-LLP",
    ["Logaritmo Evolutivo Cuántico-Nanotecnológico (sistema LECN-LLP) de Lázaro López Paz, licencia MIT",
     "código ejecutable lcpb: pip install -r requirements.txt y python -m pytest -q",
     "presentaciones LECN-LLP en formato binario siguen pendientes en Drive"],
    proximo="pasar a texto las presentaciones pendientes")

# 8 logarithmus-biologicus-quanticus
S = "logarithmus-biologicus-quanticus"; F = "docs/Logarithmus_Biologicus_Quanticus_v2.0.md"
par(S, F, "¿Qué exactitud real reporta Logarithmus Biologicus Quanticus v2.0 y sobre qué datos?", "E2 (cálculo sobre dataset sintético) / E0 para detección de vida",
    "aclarar el alcance de la cifra de exactitud del LCPB v2.0",
    ["no existe catálogo real de exoplanetas con biosfera confirmada",
     "toda cifra de exactitud procede de un dataset sintético generado con reglas conocidas de habitabilidad",
     "el clasificador de referencia alcanza 65,6 % sobre ese dataset; el 94 % de versiones preliminares no se pudo reproducir"],
    riesgos=["la exactitud mide ajuste a la regla sintética, no capacidad real de detectar vida"], proximo="no citar el 94 %")
par(S, F, "¿Qué algoritmos clásicos y cuánticos integra el LCPB v2.0?", "E1 (arquitectura descrita)",
    "listar la capa algorítmica del índice",
    ["clásicos: Random Forest, XGBoost, PCA de 11 a 5 componentes, MCMC Metropolis-Hastings y fusión Dempster-Shafer",
     "capa cuántica opcional sobre qiskit: QAOA, VQE ADAPT, Grover adaptativo, qPCA y Quantum MCMC",
     "resultados ilustrativos para TRAPPIST-1e, Próxima Centauri b y Kepler-452b"],
    proximo="comparar la capa cuántica con su sustituto clásico")
par(S, F, "¿Qué ocurre en el LCPB v2.0 si qiskit no está instalado y qué aviso de autoría tiene el documento?", "E1",
    "documentar el modo de respaldo clásico y la autoría",
    ["la implementación de referencia corre con numpy, scipy y scikit-learn",
     "si faltan qiskit y qiskit-aer, cada bloque cuántico cae a un sustituto clásico declarado con advertencia",
     "autor y licencia según el README del repositorio: Lázaro López Paz, MIT"],
    riesgos=["el PDF v2.0 conserva el marcador '[Tu nombre]' en la autoría: corregir en la próxima versión"],
    proximo="sustituir el marcador por la autoría correcta")

# 9 nt-000-neuromorphic
S = "nt-000-neuromorphic"; F = "docs/proyecto_nt000_informe_completo.md"
par(S, F, "¿Cómo se estructura el Proyecto NT-000 de nanotubos de carbono?", "E1 (estructura declarada)",
    "resumir la organización del Proyecto NT-000",
    ["marco multidisciplinar de Lázaro López Paz para integrar nanotubos de carbono en computación cuántica, IA neuromórfica y energía",
     "8 paquetes de trabajo (WP) y 16 productos mínimos viables (PMV) declarados",
     "fecha de cierre del informe: 2026-09-23; licencia CC BY 4.0"],
    riesgos=["el marco filosófico 'Universo Consciente' es especulativo (E0)"], proximo="vincular cada PMV a un artefacto verificable")
par(S, F, "¿Qué afirma el informe NT-000 sobre su auditoría de patentes y cómo debe tratarse esa afirmación?", "E1 (declarado sin verificar)",
    "evaluar la afirmación de libertad de operación",
    ["declara un análisis de 158 patentes, 62 de alto riesgo y 54 zonas libres de patentes",
     "sitúa las zonas libres en transistores de 3 terminales con atrapamiento de carga en dieléctricos high-k y en optimización variacional de la interfaz CNT/Li6PS5Cl",
     "el informe concluye 'ejecución total exitosa sin duplicidades'"],
    riesgos=["sin listado de patentes ni informe de un profesional: PENDIENTE DE VERIFICACIÓN", "una licencia CC BY 4.0 no protege frente a patentes de terceros"],
    proximo="archivar el listado de patentes revisadas")
par(S, F, "¿Qué dominios cubren los paquetes de trabajo de NT-000 y con qué estado declarado?", "E1 (estados autodeclarados)",
    "listar paquetes de trabajo y estado",
    ["WP2 simulación VQE del modelo Hubbard en la interfaz CNT/Li6PS5Cl: validado (VQE)",
     "WP4 baterías: transporte iónico y ánodos con CNT: completado",
     "WP5/WP8 topología: simulación BdG y modos cero de Majorana: optimizado",
     "WP-N IA neuromórfica: transistores sinápticos de 3 terminales con regla STDP: declarado 'validado en hardware'"],
    riesgos=["'validado en hardware' sin datos de medida: PENDIENTE DE VERIFICACIÓN"], proximo="reunir evidencias por WP")

# 10 red-neuronal-gpt-pytorch
S = "red-neuronal-gpt-pytorch"; F = "docs/Reporte_Tecnico_Consolidado_AGs_Core.md"
par(S, F, "¿Qué integra la plataforma AGs-Core v3.0 según su reporte técnico consolidado?", "E1 (arquitectura descrita)",
    "resumir la arquitectura de AGs-Core v3.0",
    ["orquestador de IA privado con red generativa propia AGsGPT (Transformer autoregresivo de atención causal)",
     "autoaprendizaje con LoRA, recuperación semántica (RAG) y API REST HTTP",
     "catálogo de 8 sub-agentes especializados con herramientas físicas"],
    proximo="contrastar el reporte con el código de ags-core-v3.6")
par(S, F, "¿Qué sub-agentes cataloga AGs-Core v3.0 y cómo enruta el planificador las peticiones?", "E1",
    "describir sub-agentes y enrutado",
    ["sub-agentes: zero_a, d3he_tokamak, mei_rit, q_matrix, neuroglyq, iqm_he3, ecosistema y captura_co2",
     "el Planner divide instrucciones con expresiones regulares y enruta cada paso por palabras clave",
     "valida cada paso y reintenta añadiendo directivas numéricas si el formato o un parámetro falla"],
    proximo="medir la tasa de reintentos del planificador")
par(S, F, "¿Qué cortacircuitos de seguridad mantiene activos AGs-Core v3.0?", "E1 (límites de software declarados)",
    "listar los límites de seguridad por sub-agente",
    ["mei_rit: voltaje de aceleración iónica limitado a 3,0 kV", "neuroglyq: densidad de corriente cortical acotada a 0,12 mA/cm2",
     "d3he_tokamak: temperatura de ignición acotada a 150 keV", "q_matrix: ancho de línea óptico ajustado a 5,0 MHz"],
    riesgos=["son límites de software, no certificaciones de seguridad física"], proximo="cubrir cada límite con un test")

# 11 api-seguridad-postcuantica (repositorio con Apache-2.0; pares derivados por el mismo autor)
S = "api-seguridad-postcuantica"
par(S, "README-v2.md", "¿Qué componentes tiene el backend Quantum Blueprint v2.1.0 de api-seguridad-postcuantica?", "E1 (arquitectura descrita)",
    "resumir el backend del ecosistema Quantum Blueprint",
    ["FastAPI v2.1.0 con SQLAlchemy y SQLite",
     "rotación de refresh tokens con expiración de 30 días, hash SHA-256 y revocación en cascada por familias",
     "gobernanza de QPU condicionada a HUMAN_APPROVAL=1", "simulación con AerSimulator acelerado por GPU y respaldo en CPU"],
    proximo="ejecutar la suite de pruebas del backend")
par(S, "README-v2.md", "¿Cómo funciona el middleware poscuántico ML-DSA de Quantum Blueprint?", "E1",
    "describir la verificación de firmas poscuánticas",
    ["valida firmas en las cabeceras X-ML-DSA-Signature, X-ML-DSA-Public-Key y X-ML-DSA-ParamSet",
     "verifica tamaños de los conjuntos ML-DSA-44, ML-DSA-65 y ML-DSA-87 (FIPS 204)",
     "admite HashML-DSA con prehash SHA-512 para artefactos pesados"],
    riesgos=["el repositorio está bajo Apache-2.0: licencia del par a confirmar por el autor"], proximo="ejecutar el benchmark HashML-DSA")
par(S, "docs/informe_auditoria_quantum_blueprint.md", "¿Qué secuencia sigue la prueba antirrobo de refresh tokens del informe de auditoría Quantum Blueprint?", "E1 (resultado declarado, sin registros archivados)",
    "resumir la prueba de reutilización de tokens",
    ["1 emisión del token 1 en una familia; 2 rotación legítima: token 1 usado y token 2 emitido",
     "3 reutilización del token 1 por un atacante: HTTP 401 y alerta", "4 revocación en cascada de toda la familia",
     "5 el token 2 del usuario legítimo también se rechaza y exige nuevo login"],
    riesgos=["el informe marca 'VERIFICADO 100 %' sin logs adjuntos: PENDIENTE DE VERIFICACIÓN"], proximo="archivar los logs de la prueba")

# 12 helio3-fusion-qmc-h3
S = "helio3-fusion-qmc-h3"
par(S, "docs/Resumen_del_Proyecto_Maestro__Reactor_de_Fusion_Aneutronica_QMC-H3.md", "¿Qué arquitectura propone el reactor de fusión aneutrónica QMC-H3?", "E0 (concepto)",
    "describir la arquitectura del QMC-H3",
    ["tokamak esférico compacto con combustible D-3He para minimizar neutrones",
     "régimen de beta alto declarado del 10-20 %", "capa cuántica con algoritmos variacionales y Quantum ML",
     "capa de IA clásica con redes informadas por la física (PINNs) y aprendizaje por refuerzo"],
    riesgos=["el resumen mezcla afirmaciones de viabilidad con un modelo que no las sostiene (ver DISCREPANCIAS_QMC_H3.md)"], proximo="contrastar el resumen con el análisis de discrepancias")
par(S, "docs/notebooklm/DISCREPANCIAS_QMC_H3.md", "¿Cuál es el hallazgo principal del análisis de discrepancias del reactor QMC-H3?", "E2 (reproducción numérica del modelo 0D del propio expediente)",
    "separar la retórica del expediente de lo que dice su modelo",
    ["el expediente se declara 'Perfecto / Integrado' y habla de alto Q, pero su propio modelo 0D da Q del orden de 0,04",
     "la potencia de autocalentamiento queda muy por debajo de las pérdidas",
     "los números internos del código cuadran entre sí; lo que no cuadra es el relato"],
    decisiones=["no es un rediseño: es un mapa de contradicciones para la revisión humana"], proximo="corregir el relato del resumen maestro")
par(S, "docs/notebooklm/DISCREPANCIAS_QMC_H3.md", "¿Con qué parámetros se reprodujo el modelo 0D del QMC-H3 en el análisis de discrepancias?", "E2 (entradas del modelo, no medición)",
    "documentar las entradas del modelo 0D reproducido",
    ["R = 2 m, a = 1 m, kappa = 2 (volumen de unos 79 m3)", "n = 5x10^20 m^-3 con mezcla 50/50 y Ti/Te = 70/60 keV",
     "tau_E = 1,5 s x 3 = 4,5 s, P_rad = 2 P_transporte y fracción de autocalentamiento 0,85",
     "reproducción numérica independiente del 30 de agosto de 2026"],
    riesgos=["el radio de Larmor de 55 mm solo corresponde a unos 10 T, no a todo el rango 8-12 T"], proximo="revisar el 1D frente al 0D")

def main():
    # comprobaciones locales: fuente existe, sin null
    for r in P:
        assert (ROOT / r["fuente"]).is_file(), r["fuente"]
        assert all(v is not None for v in r.values())
    out = HERE / "data" / "borrador_pares_12_prioritarios.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in P), encoding="utf-8")
    base = HERE / "data" / "borrador_pares"
    por = {}
    for r in P: por.setdefault(r["proyecto"], []).append(r)
    for proy, rows in por.items():
        d = base / proy; d.mkdir(parents=True, exist_ok=True)
        (d / "lora_pares.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps({"pares": len(P), "proyectos": {k: len(v) for k, v in por.items()}}, ensure_ascii=False))

if __name__ == "__main__":
    main()
