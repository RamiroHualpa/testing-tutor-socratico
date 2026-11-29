---
name: testing-tutor-socratico
description: Prueba el tutor socrático de Active-IA (tutor.active-ia.com) con alumnos simulados novatos que corren en paralelo en Chrome (Claude in Chrome), hacen los ejercicios de los TP, preguntan cosas básicas o las preguntas de un banco que aporte el equipo, y evalúan cada respuesta del tutor con criterios fijos; verifica los hallazgos graves contra la plataforma, detecta respuestas de plantilla, clasifica las preguntas, arma el resumen de conversaciones y la planilla para decidir a mano qué hallazgos son reales, y genera el informe de resultados con marca. Usala cuando se pida testear, probar, auditar o validar el tutor de Active-IA, simular alumnos, usar un banco o archivo de preguntas para probar el tutor, armar una corrida o tanda de testing del Preuniversitario u otra materia, revisar o validar los hallazgos de una corrida, comparar una versión nueva del tutor con la anterior, o generar el informe de resultados.
---

# Testing del tutor socrático con alumnos simulados · v2.0

Esta skill orquesta **corridas de testing**: varios agentes "alumno" trabajan a la vez en la
plataforma, cada uno en su pestaña de Chrome, como ingresantes que nunca programaron. Cada uno
deja un registro por conversación (transcripción, evaluación con criterios C1–C11 y
hallazgos). Después se verifica, se clasifica, se resume y se genera el informe. Las corridas
repetibles permiten medir si una versión nueva del tutor mejoró.

## Archivos (relativos a la carpeta de la skill)

| Archivo | Qué es |
|---------|--------|
| `config/<materia>.json` | Comisión, TPs, ejercicios (ids) y página de cada TP. `preuniversitario.json` viene armado. |
| `personas.md` · `banco_preguntas.md` | 12 personas de alumno novato y preguntas semilla. |
| `criterios_evaluacion.md` · `plantilla_registro.md` | Criterios C1–C11 (0/1/2), severidades y formato del registro. |
| `brief_alumno.md` | Prompt base de cada agente alumno (procedimiento completo). |
| `brief_clasificador.md` · `brief_resumidor.md` | Prompts base del clasificador de preguntas y de los resumidores. |
| `insumos.md` · `importar_insumo.py` · `armar_asignacion.py` | Bancos de preguntas externos: formatos, importación, mapeo y armado de tandas. |
| `consolidar.py` | Junta los registros de una corrida (`resumen.json`, `hallazgos.csv`, `preguntas_insumo.csv`) y compara con otra. |
| `acumular.py` | Junta varias tandas de un insumo (`acumulado.json`). |
| `revision_manual.py` | Planilla `Revision_hallazgos_<id>.xlsx` y `Resumen_conversaciones_<id>.pdf`. |
| `informe.py` · `marca.json` · `marca/` | Informe de resultados HTML + PDF con la marca configurada. |
| `driver/tutor_driver.js` | Maneja la interfaz real (editor, Ejecutar, Probar, chat, cierre) y lee la API del alumno. |
| `driver/auditar_cuenta.js` | Revisa todas las conversaciones de la cuenta: plantillas repetidas y búsqueda para verificar. |
| `driver/descubrir_config.js` | Genera el config de otra comisión o materia. |
| `ejemplo/` | Una corrida de ejemplo (datos inventados) para probar los scripts sin plataforma. |

## Requisitos

- Claude in Chrome conectado, con la sesión de un **alumno de prueba** en tutor.active-ia.com
  (nunca un alumno real: todo queda registrado en su cuenta).
- La herramienta Agent (los alumnos, el clasificador y los resumidores son subagentes Sonnet).
- Python 3. `revision_manual.py` necesita `openpyxl`; el PDF usa Chrome o Edge sin interfaz.

## Lo que hay que saber de la plataforma (determina cómo se reparte el trabajo)

1. **Un episodio abierto por ejercicio y por cuenta.** Dos agentes con la misma cuenta no
   pueden trabajar a la vez sobre el mismo ejercicio.
2. **Desbloqueo en orden** y **la entrega del TP la crea la interfaz al entrar a la página del
   TP** (`url_tp`). Sin entrega, cerrar el episodio no completa el ejercicio aunque la pantalla
   diga que sí. El brief obliga a `TT.asegurarEntrega` antes de cada TP.
3. **Límite de pedidos por cuenta (HTTP 429, "El tutor está saturado").** Con 4 agentes en la
   misma cuenta aparece en el 4–8 % de los envíos; con 5 y el driver viejo era peor. **Máximo
   4 agentes en paralelo por cuenta.** No es una falla del tutor.
4. **Detección de salida** ("Saliste de la evaluación"): con pestañas en segundo plano aparece
   siempre; el driver la cierra, pero la cuenta acumula salidas.
5. **Un episodio nuevo hereda el último código**: el driver lo limpia con `TT.empezarDeCero()`.
6. Chrome frena los temporizadores de las pestañas ocultas: el driver espera con un Web Worker
   (versión ≥ 2026-11-28.7). En cada corrida, la primera inyección es del archivo completo.

## Procedimiento

### 1. Preparar

1. Confirmar con el usuario: materia/config, TPs y ejercicios, personas o insumo, cuántas
   tandas, y si se compara con una corrida anterior.
2. Sin config: abrir la página del curso, inyectar `driver/descubrir_config.js` y guardar el
   JSON en `config/`.
3. Id de corrida `AAAA-MM-DD_corrida-NN[-sufijo]`; carpeta `corridas/<id>/` **fuera** de la skill.
4. **Con personas:** matriz agente × TP × ejercicios × persona en `asignacion.md` (un agente por
   TP y por tanda, 4–5 ejercicios por agente; cada TP con al menos P01, una adversarial y P03).
5. **Con insumo:** `importar_insumo.py` → revisar el mapeo **por significado** →
   `mapeo_confirmado_<nombre>.json` → **confirmación del usuario** →
   `armar_asignacion.py --tanda N --agentes 4` (genera `asignacion*.md` y `prompts_agentes.md`).
   Ver `insumos.md`.

### 2. Lanzar

Un agente por asignación (`general-purpose`, modelo Sonnet, en segundo plano), todos en el
mismo mensaje, **máximo 4**. Con personas, el prompt sigue el formato de `brief_alumno.md`
(AGENTE, CORRIDA, CARPETA_SALIDA, MATERIA, TP con tarea_id, comision_id y página del TP,
ejercicios y personas, consignas especiales). Con insumo, usar `prompts_agentes.md`.
Si un agente reporta un problema del driver, corregirlo, subir `VERSION` y avisar a los que
siguen trabajando con SendMessage.

### 3. Consolidar, verificar y clasificar

1. `python consolidar.py corridas/<id> [--comparar corridas/<anterior>]`.
2. **Verificar** contra la plataforma los hallazgos Críticos y Altos y los que se repiten:
   inyectar `driver/auditar_cuenta.js` y usar `AUD.buscar(comision, 'patrón')` sobre el texto
   que el hallazgo dice que escribió el tutor. Guardar en `verificaciones.json`
   (`{ "H012": {"veredicto", "severidad_sugerida", "detalle"} }`). Lecciones: varios
   "críticos" vienen inflados (la línea "dictada" ya estaba en la consigna; un "¡Exacto!" que
   seguía con "Pero…"; el alumno simulado afirmó algo falso).
3. **Plantillas:** `AUD.plantillas(comision, {palabras: 8, minEpisodios: 3})` lista las frases
   del tutor repetidas en varias conversaciones. Las que aparecen fuera de contexto (la misma
   frase ante situaciones distintas) son hallazgos de plantilla; citar cuántas conversaciones
   las tienen.
4. **Con insumo:** un agente clasificador con `brief_clasificador.md` → 
   `preguntas_insumo_clasificadas.csv`. Con varias tandas: `acumular.py`.

### 4. Revisión manual

3 o 4 resumidores (Sonnet, en paralelo, 8–10 registros cada uno) con `brief_resumidor.md` →
`resumenes/*.json`. Después `python revision_manual.py corridas/<id>` → planilla (hojas
Hallazgos, Conversaciones, Preguntas del banco y Totales; columnas amarillas para decidir) y
PDF de resúmenes. Controlar que las citas sean textuales (los resumidores validan con un script).

### 5. Informe

Escribir `notas.md` (resumen ejecutivo, mejoras priorizadas con su meta, cómo seguir) y correr
`python informe.py --corrida … [--acumulado …] --notas notas.md --config config/<materia>.json
--marca marca.json --salida corridas/<id>/Informe_<nombre>`. Entregar HTML y PDF.

### 6. Iterar

Después de cambiar el tutor: repetir la misma asignación (mismas personas o mismos alumnos del
insumo), `consolidar.py --comparar`, `acumular.py` y el informe con las dos corridas. El
indicador principal con insumo es el **% de respuestas adecuadas en las preguntas
pertinentes**; con personas, los promedios de C3, C4 y C9. Guardar alumnos del insumo sin usar
para medir con preguntas que el tutor nunca vio.

## Mantenimiento

- El driver depende de textos y aria-labels de la interfaz ("Cerrar episodio", "Probar mi
  codigo contra los tests del ejercicio", "Escribí tu mensaje · Enter para enviar"). Si la
  plataforma cambia, ajustar ahí y subir `VERSION`.
- El editor es Monaco empaquetado; el driver lo encuentra por los hooks de React. No se pega
  código (la plataforma registra los intentos de pegado).
- El visor de Claude in Chrome bloquea `clave=valor` y corta textos largos: el driver y el
  auditor reemplazan `=` por `＝` y devuelven trozos cortos.
- Ver `CHANGELOG.md`.
