#!/usr/bin/env bash
# arranque_box.sh — A2 (revisión 2-12-2026): arranque tras reiniciar el box, idempotente y barato.
# Autoría: Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de IA. Licencia: MIT.
#
# En este box no hay cron ni init de usuario (PID 1 = tini; no hay crontab ni systemd activos), así que
# un "@reboot" no se puede registrar. Este script hace el mismo papel y se puede lanzar sin riesgo
# desde cualquier disparador (routine de Grok Bot, una sesión de shell, a mano):
#   - primero repara lo que se pierde al reemplazar el box (carpetas build/dist/out/coverage/target: ficheros
#     de git borrados, ase/build, paquetes de los venv) con scripts/reparar_tras_reinicio.sh (idempotente, ~3 s);
#   - si el autopilot está vivo, no hace más (el propio autopilot ya rearranca servicios caídos, A1);
#   - si no lo está (típico tras un reinicio), lanza recuperar_todo.sh --solo-servicios en segundo plano;
#   - si faltan los entornos Python, lanza recuperar_todo.sh completo (los recrea).
# Un flock evita dos recuperaciones simultáneas. Respeta data/STOP. Nunca imprime claves.
# Uso: scripts/arranque_box.sh [--esperar]   (--esperar: espera a que termine y devuelve su código)
set -uo pipefail
ROOT=/workspace/agsgpt
REPO=$ROOT/ags-core-v3.6
LOG=$ROOT/arranque_box.log
LOCK=/tmp/ags_arranque_box.lock
log() { printf '[arranque_box %s] %s\n' "$(date '+%F %T %Z')" "$*" | tee -a "$LOG"; }

if [ -x "$REPO/scripts/reparar_tras_reinicio.sh" ]; then
  bash "$REPO/scripts/reparar_tras_reinicio.sh" >> "$LOG" 2>&1 && log "reparar_tras_reinicio: ok" || log "AVISO: reparar_tras_reinicio terminó con error (ver $LOG)"
fi
if [ -f "$REPO/data/STOP" ]; then log "existe data/STOP: no arranco nada"; exit 0; fi
p="$(cat "$ROOT/autopilot.pid" 2>/dev/null || true)"
if [ -n "$p" ] && kill -0 "$p" 2>/dev/null && tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q "app.autopilot"; then
  log "autopilot vivo (pid $p): nada que hacer"; exit 0
fi
modo=--solo-servicios
[ -x "$ROOT/.venv/bin/python" ] || modo=""
log "autopilot no vivo: lanzo recuperar_todo.sh ${modo:-(completo, faltan venvs)}"
run() { flock -n 9 || { log "ya hay una recuperación en curso"; exit 0; }; bash "$REPO/scripts/recuperar_todo.sh" $modo >> "$LOG" 2>&1; }
if [ "${1:-}" = "--esperar" ]; then
  ( run ) 9>"$LOCK"; rc=$?; log "recuperar_todo terminó (rc=$rc)"; exit $rc
else
  # setsid + nohup: sobrevive al cierre de la shell que lo lanzó
  setsid nohup bash "$0" --esperar > /dev/null 2>&1 < /dev/null &
  log "recuperación lanzada en segundo plano (log $LOG)"
fi
