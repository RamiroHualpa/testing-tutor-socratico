# Cambios

## 2.0 · 2026-11-29

Lo aprendido en tres corridas reales (98 conversaciones, 320 preguntas de un banco del equipo).

**Nuevo**
- `armar_asignacion.py`: arma las tandas de un insumo. Reparte entre N agentes sin compartir
  ejercicios de la plataforma, rota alumnos sin repetir entre tandas y escribe los prompts.
- `acumular.py`: junta varias tandas; el indicador comparable es el % de respuestas adecuadas
  en las preguntas pertinentes.
- `informe.py` + `marca.json` + `marca/`: informe de resultados HTML + PDF con marca
  configurable (logo incrustado), a partir de los datos y de un `notas.md`.
- `driver/auditar_cuenta.js`: `AUD.plantillas()` encuentra frases del tutor repetidas entre
  conversaciones (respuestas de plantilla) y `AUD.buscar()` verifica un hallazgo contra la
  conversación guardada en el servidor.
- `brief_clasificador.md`: clasifica las preguntas de un insumo en pertinente, variante u otra
  consigna, con la respuesta esperada.
- `ejemplo/`: corrida de ejemplo con datos inventados y todos sus productos, para probar los
  scripts sin plataforma.
- `docs/`: tutorial de uso y de lectura de resultados (HTML interactivo, PDF y video).
- Hoja "Preguntas del banco" en la planilla de revisión.

**Cambios**
- Driver 2026-11-29.8:
  - esperas con Web Worker, porque Chrome frenaba las pestañas ocultas y se perdían mensajes;
  - `empezarDeCero()`, para que un episodio nuevo no herede la solución anterior;
  - `ultimaRespuesta()` informa el resultado del envío por API (por ejemplo, HTTP 429);
  - transcripción en páginas de 700 caracteres;
  - versión verificable con `TT.version`.
- Brief del alumno:
  - un solo `preguntar` por llamada;
  - qué hacer ante "SIN RESPUESTA" y ante el límite 429;
  - turno = número de mensaje de la transcripción;
  - las preguntas del insumo se juzgan con la consigna real;
  - se cuentan la saturación y los mensajes perdidos;
  - la materia es configurable.
- `consolidar.py`: ids estables de hallazgos (H001…), `hallazgos_por_registro.json`,
  `preguntas_insumo.csv`, parser tolerante y omisión de los archivos de asignación.
- `SKILL.md` v2.0: flujo completo, máximo 4 agentes por cuenta, verificación contra la
  plataforma antes de informar, clasificación antes de medir.

## 1.0 · 2026-11-28

Primera versión: personas, banco semilla, criterios C1–C11, driver de la interfaz,
consolidación, resumen de conversaciones y planilla de revisión manual, importación de insumos.
