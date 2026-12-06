# Arranque y recuperación automática de servicios (revisión 2-12-2026)

Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia: CC BY 4.0.

## A1. Rearranque cuando un servicio cae
- El sub-agente `monitor_servicios` (cada 300 s) comprueba API 8000, UI 8501, UCS 8502, NNC 8080/8010, matriz 8510, HYBRIX 8520 y LiteLLM 4000.
- El autopilot (`app/autopilot.py`, `maybe_autorecover`) cuenta los avisos seguidos. Con **2 avisos seguidos** lanza en segundo plano `scripts/recuperar_todo.sh --solo-servicios`, que es idempotente: solo arranca lo que no responde.
- Entre dos intentos espera al menos 30 min (`AGS_AUTORECOVER_COOLDOWN`), para no entrar en bucle si un servicio no puede arrancar.
- Registro en `/workspace/agsgpt/recuperar_auto.log`. Para desactivarlo: `AGS_AUTORECOVER=0`.
- Verificado el 2-12-2026: se paró matriz 8510 a las 09:13; aviso 1/2 a las 09:17; a las 09:22 se lanzó la recuperación y 8510 volvió a dar HTTP 200 (hora de Madrid).

## A2. Arranque tras reiniciar el box
- En este box no se puede registrar un `@reboot`: PID 1 es `tini`, no hay demonio cron ni systemd activo, y las shells de los agentes no leen `.bashrc`.
- `scripts/arranque_box.sh` hace ese papel. Primero ejecuta `scripts/reparar_tras_reinicio.sh` (restaura ficheros de git borrados, `ase/build` y paquetes de los venv cuyos ficheros viven en carpetas `build`/`dist`/`out`/`coverage`/`target`, que se pierden al reemplazar el box). Si el autopilot está vivo no hace nada más. Si no lo está, lanza `recuperar_todo.sh --solo-servicios`, o el script completo si faltan los entornos. Usa un flock para no lanzar dos recuperaciones a la vez y respeta `data/STOP`.
- Hay que lanzarlo desde algún disparador: una routine de Grok Bot, la primera orden tras un reinicio o a mano. Una vez arriba, el autopilot mantiene los servicios (A1).

## A4. Ciclo semanal de matriz
- `run_weekly_due` lee la última ejecución del campo `ts` de `data/subagentes/matriz_actualizar_todo.json` cuando el estado en memoria está vacío (reinicio). Así no vuelve a lanzarse tras cada reinicio.

## Clave maestra de LiteLLM
- Se guarda en `/home/box/.secrets/litellm.env` (chmod 600), nunca en el repositorio ni en el código.
- `scripts/start_litellm.sh` y `scripts/recuperar_todo.sh` la cargan de ese archivo. Sin archivo y sin variable de entorno, LiteLLM no arranca (ya no hay valor por defecto).
- Los clientes de AGs-Core (`app/config.py`) también leen ese archivo. La matriz lo hace igual en `app/ia.py`.

## A3. Qué se pierde al reemplazar el box (revisión 6-12-2026)
- Se pierden las carpetas llamadas `build`, `dist`, `out`, `coverage` y `target` bajo `/workspace`, las cachés con nombre de punto (p. ej. `.cache`, `.next`) y `/workspace/browser-cdp` y `/workspace/screenshots`.
- Rutas con contenido real afectadas: `knowledge/omniscience/C-VIB-004/out/` (35 ficheros en git) y `knowledge/omniscience/C-VIB-005/out/` (29 ficheros en git): 64 ficheros, restaurados con `git checkout HEAD`; `ase/build` en `omniscience_cmat003/venv_ms` y en `omniscience_cvib004/pylib`; `litellm/proxy/_experimental/out` (interfaz web de LiteLLM) en `.venv`; `pip/_internal/operations/build` en `/workspace/.venv_oraculo` y `/workspace/.venv_cvib`.
- Lo que solo existe en esas carpetas y no está en git no se puede recuperar: no guardes allí resultados nuevos sin commitearlos.
