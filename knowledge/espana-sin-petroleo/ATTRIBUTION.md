# Atribución de datos de terceros — España sin petróleo

**Autoría del proyecto:** Lázaro López Paz, El Prat de Llobregat, Barcelona, España, con asistencia de inteligencia artificial.
**Licencia propia:** MIT (código) · CC BY 4.0 (documentación).

## Eurostat — `data/eurostat_es.json`

`data/eurostat_es.json` es la caché local que genera `eurostat_es` al descargar datos de la API pública de Eurostat (*API dissemination 1.0*). No se ha editado a mano.

| serie | conjunto Eurostat | consulta | actualización registrada en la caché |
| --- | --- | --- | --- |
| `petroleo_gae_ktep` | Complete energy balances [`nrg_bal_c`] | `geo=ES&siec=O4000XBIO&nrg_bal=GAE&unit=KTOE` | 2026-08-27 |
| `total_gae_ktep` | Complete energy balances [`nrg_bal_c`] | `geo=ES&siec=TOTAL&nrg_bal=GAE&unit=KTOE` | 2026-08-27 |
| `dependencia_petroleo_pct` | Energy imports dependency [`nrg_ind_id`] | `geo=ES&siec=O4000XBIO&unit=PC` | 2026-07-16 |

- **Fuente:** © Unión Europea, Eurostat. https://ec.europa.eu/eurostat/databrowser/view/nrg_bal_c/default/table · https://ec.europa.eu/eurostat/databrowser/view/nrg_ind_id/default/table
- **Condiciones de reutilización (verificadas el 2026-12-11):** Eurostat autoriza reutilizar sus datos estadísticos y metadatos con fines comerciales o no comerciales siempre que se cite la fuente (Decisión 2011/833/UE de la Comisión). Las modificaciones de los datos deben indicarse con claridad, junto con un aviso de que Eurostat no es responsable de ellas. Fuente: https://ec.europa.eu/eurostat/help/copyright-notice · https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:32011D0833
- **Datos de España (Estado miembro de la UE):** fuera de las excepciones comerciales que lista Eurostat para países no UE/AELC.
- **Cambios introducidos:** ninguno en los valores. `eurostat_es` solo calcula una trayectoria lineal de reducción a partir de ellos. Esos cálculos son responsabilidad del autor del proyecto, no de Eurostat.

### Actualización desde la API real (2026-12-11, 14:58 CET)

- Se ejecutó `eurostat_es.descargar()`, que descarga las 3 series de la API pública de Eurostat (*API dissemination 1.0*).
- SHA-256 de la caché antes: `83b74c7d4901c961617d8adb501671dc620f627ba79debfe1428ebdfa6e954c3`
- SHA-256 de la caché ahora: `354d588462f7fc442b22fcbffd8bda03b9230e6228b14dfedc8a3b637fe7f8b0`
- Fechas de actualización que indica Eurostat en la caché: `nrg_bal_c` 2026-12-10T23:00:00+01:00; `nrg_ind_id` 2026-07-16T23:00:00+02:00.
- `petroleo_gae_ktep`: 1990–2025 (36 años). Se añade 2025 = 63492,903 ktep.
- `total_gae_ktep`: 1990–2025 (36 años). Se aplica la revisión del 2026-12-10: 2021 = 125654,301; 2022 = 128748,407; 2023 = 125291,688; 2024 = 128569,5 ktep. Se añade 2025 = 130138,367 ktep.
- `dependencia_petroleo_pct`: 1990–2024 (35 años), sin cambios.
- Contraste posterior: las 3 series coinciden exactamente con la API en vivo.
- Nulos en el JSON: 0. La caché es local y git no la sigue.
- Efecto: `run()` toma como año base el último disponible de `petroleo_gae_ktep`, que ahora es **2025** (antes 2024).

Evidencia: E3 (fuente pública real, contrastada con la API oficial). No contiene datos simulados.
