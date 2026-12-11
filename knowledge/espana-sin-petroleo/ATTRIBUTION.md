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

### Contraste con la API en vivo (2026-12-11)

- SHA-256 de la caché: `83b74c7d4901c961617d8adb501671dc620f627ba79debfe1428ebdfa6e954c3`
- `petroleo_gae_ktep` (35 años) y `dependencia_petroleo_pct` (35 años): coinciden exactamente con la API.
- `total_gae_ktep`: Eurostat publicó una revisión el 2026-12-10 que cambia 4 años (2021–2024, por ejemplo 2023: 125017,228 → 125291,688 ktep). La caché refleja la edición del 2026-08-27. Refrescarla es decisión del autor y está **PENDIENTE**.

Evidencia: E3 (fuente pública real, contrastada con la API oficial). No contiene datos simulados.
