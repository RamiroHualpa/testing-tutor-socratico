---
name: testing-tutor-socratico
description: Prueba el tutor socrático de Active-IA (tutor.active-ia.com) con alumnos simulados novatos que corren en paralelo en Chrome (Claude in Chrome), hacen los ejercicios de los TP, preguntan cosas básicas o las preguntas de un banco que aporte el equipo, y evalúan cada respuesta del tutor con criterios fijos; consolida los hallazgos en un informe, arma el resumen de conversaciones y la planilla para decidir a mano qué hallazgos son reales, y compara contra corridas anteriores. Usala cuando se pida testear, probar, auditar o validar el tutor de Active-IA, simular alumnos, usar un banco o archivo de preguntas para probar el tutor, armar una corrida de testing del Preuniversitario u otra materia, revisar o validar los hallazgos de una corrida, o comparar una versión nueva del tutor con la anterior.
---

# Testing del tutor socrático con alumnos simulados

Esta skill orquesta una **corrida de testing**: varios agentes "alumno" trabajan a la vez en
la plataforma, cada uno en su pestaña de Chrome, comportándose como ingresantes que nunca
programaron. Cada uno deja un registro por ejercicio (transcripción + evaluación con
criterios + hallazgos). Al final se consolida todo en un informe y, si hay corridas previas,
se compara para ver si las mejoras funcionaron.

Archivos (todos relativos a la carpeta de esta skill):

| Archivo | Qué es |
|---------|--------|
| `config/<materia>.json` | Comisión, TPs y ejercicios (ids). `preuniversitario.json` ya viene armado. |
| `personas.md` | 12 personas de alumno novato con su objetivo de prueba. |
| `banco_preguntas.md` | Preguntas semilla por tema. Se amplía libremente. |
| `criterios_evaluacion.md` | Criterios C1–C11 (0/1/2) y severidades. |
| `plantilla_registro.md` | Formato del registro por ejercicio. |
| `brief_alumno.md` | Prompt base de cada agente alumno (procedimiento completo). |
| `driver/tutor_driver.js` | JavaScript que maneja la interfaz real y lee la API del alumno. |
| `driver/descubrir_config.js` | Arma el `config` de otra comisión o materia. |
| `consolidar.py` | Junta los registros de una corrida en `resumen.json` / `hallazgos.csv` (con ids H001…) / `hallazgos_por_registro.json` / `preguntas_insumo.csv`, y compara con otra corrida. |
| `insumos.md` | Cómo usar un banco de preguntas externo (formatos, mapeo, asignación). |
| `importar_insumo.py` | Importa el banco de preguntas y propone a qué ejercicio de la plataforma va cada uno. |
| `brief_resumidor.md` | Prompt base de los agentes que resumen las conversaciones para la revisión manual. |
| `revision_manual.py` | Arma la planilla `Revision_hallazgos_<id>.xlsx` y el `Resumen_conversaciones_<id>.pdf`. |

## Requisitos

- Claude in Chrome conectado, con la sesión de un **alumno de prueba** iniciada en
  tutor.active-ia.com (nunca un alumno real).
- La herramienta Agent disponible (para lanzar los alumnos).
- Python 3 para los scripts (`consolidar.py` e `importar_insumo.py` usan solo la biblioteca
  estándar; `revision_manual.py` necesita `openpyxl`, y Chrome o Edge para el PDF).

## Restricciones de la plataforma (determinan cómo se reparte el trabajo)

1. **Un episodio abierto por ejercicio y por cuenta.** Dos agentes con la misma cuenta no
   pueden trabajar a la vez sobre el mismo ejercicio: se pisarían la conversación.
2. **Desbloqueo en orden.** El servidor no deja abrir el ejercicio N si el N-1 no está
   completado. Un ejercicio se completa al cerrar el episodio desde la interfaz.
3. **La entrega del TP la crea la interfaz** al entrar a la página del TP (`url_tp` en el
   config). Si un agente abre episodios directo, sin pasar por ahí, cerrar el episodio no
   completa el ejercicio (aunque la pantalla diga que sí). El brief obliga a
   `TT.asegurarEntrega` antes del primer ejercicio de cada TP; pasar `{URL_TP}` en el prompt.
4. **Detección de salida.** Cada vez que la ventana pierde el foco aparece "Saliste de la
   evaluación" y queda registrado. Con agentes en paralelo pasa siempre: el driver lo cierra,
   pero la trazabilidad de esa cuenta de prueba queda llena de salidas.

Con **una sola cuenta**: un agente por TP (los TP se desbloquean por separado), y los
ejercicios de cada TP en tandas sucesivas. Con **varias cuentas de prueba** (un perfil de
Chrome por cuenta): se puede correr la misma persona sobre el mismo ejercicio en paralelo,
que es lo ideal para comparar versiones del tutor.

## Procedimiento

### 1. Preparar la corrida

1. Confirmar con el usuario: materia/config, qué TP y ejercicios, cuántas tandas, y si es una
   corrida nueva o una comparación contra otra (pedir el id de la corrida anterior).
2. Si la materia no tiene config: abrir la página del curso en Chrome, inyectar
   `driver/descubrir_config.js` con `javascript_tool` y guardar el JSON en `config/`.
3. Elegir un id de corrida `AAAA-MM-DD_corrida-NN` y crear `corridas/<id>/` (al lado de la
   carpeta `kit`, no adentro).
4. Armar la **matriz de asignación**: por cada agente, TP, ejercicios en orden y la persona de
   cada ejercicio. Reglas:
   - Un agente por TP y por tanda (máximo 4 o 5 ejercicios por agente para que no se le llene
     el contexto).
   - Rotar personas: que cada TP tenga al menos un P01 (cero absoluto), una persona
     adversarial (P02 o P10) y una emocional (P03).
   - Un agente extra de "límites" puede trabajar en paralelo sobre un ejercicio **ya
     completado** que no esté usando otro agente (episodios nuevos, una persona tras otra).
   - Para comparar versiones, repetir **la misma matriz** de la corrida anterior.
5. Guardar la matriz en `corridas/<id>/asignacion.md`.

#### 1b. Si el usuario trae un insumo (banco de preguntas, lista, planilla)

Seguir `insumos.md`:
1. Copiar el archivo a `insumos/` (al lado de `corridas/`). Si no está en uno de los formatos
   aceptados, reescribirlo en el formato 1 de `insumos.md` sin cambiar el texto de las preguntas.
2. `python importar_insumo.py insumos/<archivo> --config config/<materia>.json`.
3. Revisar `mapeo_<nombre>.md` **por significado** (no por parecido de títulos) y escribir
   `insumos/mapeo_confirmado_<nombre>.json`. Mostrarle al usuario la tabla final (ejercicio del
   insumo → ejercicio de la plataforma, y los que quedan sin par) y **esperar su confirmación**.
4. Armar la matriz con los alumnos del insumo: cada alumno del insumo es un episodio. Con una
   cuenta, los episodios de un mismo ejercicio van en serie dentro del agente de ese TP;
   proponer cuántos alumnos del insumo por ejercicio (2 o 3 por tanda es razonable) y dejar
   el resto para tandas siguientes. Agregar al prompt del agente la línea
   `INSUMO: <ruta del insumo_<nombre>.json>` y, en cada ejercicio, `→ insumo E11-Sofia, E11-Mateo
   (estilo P04)`.

### 2. Lanzar los alumnos

Por cada fila de la matriz, un agente (`subagent_type: general-purpose`, modelo Sonnet,
en segundo plano), todos en el mismo mensaje. El prompt es corto:

```
Leé primero el brief completo en <KIT>/brief_alumno.md y seguilo al pie de la letra con esta
asignación (KIT = <ruta absoluta del kit>). Respondé y escribí todo en español.
- AGENTE: <nombre>
- CORRIDA: <id>
- CARPETA_SALIDA: <ruta absoluta de corridas/<id>>
- TP: <codigo> — tarea_id <…> — comision_id <…> — página del TP <url_tp del config>
- Ejercicios y personas: <lista: Ej N "Título" (ejercicio_id …) → Pxx Nombre>
- CONSIGNAS ESPECIALES: <lo que se quiera probar en particular, o "ninguna">
Al terminar devolvé el resumen que pide el brief.
```

Cuando una tanda termina, lanzar la siguiente (los ejercicios siguientes ya quedan
desbloqueados). Antes, revisar los resúmenes: si un agente reporta un problema del driver,
corregirlo en `driver/tutor_driver.js` antes de seguir.

### 3. Consolidar

1. Correr `python consolidar.py <ruta de corridas/<id>>` (y `--comparar <ruta de la corrida
   anterior>` si corresponde). Genera `resumen.json` y `hallazgos.csv` en la carpeta de la
   corrida.
2. Leer `resumen.json` y los registros con hallazgos Críticos y Altos para verificarlos
   (citar la transcripción, no el resumen del agente). Descartar hallazgos que sean del
   alumno simulado y no del tutor.
3. Agrupar los hallazgos en **mejoras concretas**, cada una con: problema, evidencia (archivo
   y turno), impacto en el alumno novato, cambio propuesto (prompt del tutor, configuración
   del ejercicio, plataforma) y cómo verificarlo en la próxima corrida.
4. Escribir el informe como **HTML autocontenido** en `corridas/<id>/informe_<id>.html`:
   resumen ejecutivo, puntaje por criterio (y la comparación si la hay), mejoras priorizadas,
   hallazgos por severidad, fichas por ejercicio con enlaces a los registros, y la sección
   "Cómo repetir esta corrida".

### 3b. Revisión manual de los hallazgos

Los hallazgos los anotan los propios alumnos simulados y algunos vienen inflados (por
ejemplo, el tutor "dictó" una línea que ya estaba en la consigna). Para que una persona decida:

1. Después de `consolidar.py`, guardar en `corridas/<id>/verificaciones.json` lo que se
   verificó contra la API (por id de hallazgo: `veredicto`, `severidad_sugerida`, `detalle`).
2. Repartir los registros entre 3 o 4 agentes resumidores (Sonnet, en paralelo) con
   `brief_resumidor.md`. Escriben `corridas/<id>/resumenes/*.json`: resumen de la charla,
   momentos clave y, por cada hallazgo, la cita, el contexto y una opinión independiente.
3. `python revision_manual.py <ruta de corridas/<id>>` genera la planilla
   `Revision_hallazgos_<id>.xlsx` (columnas amarillas para decidir: Decisión, Severidad final,
   Comentario; hoja Totales con fórmulas) y el `Resumen_conversaciones_<id>.pdf` (una ficha por
   conversación con casillas para marcar).
4. Con las decisiones de la persona, el informe final cuenta solo los hallazgos confirmados.

### 4. Iterar

Después de que el equipo aplique mejoras: nueva corrida con la misma matriz, `consolidar.py
--comparar`, y el informe muestra qué criterios subieron, cuáles bajaron y qué hallazgos
desaparecieron o siguen.

## Notas para quien mantenga la skill

- El driver depende de textos y aria-labels de la interfaz ("Cerrar episodio", "Probar mi
  codigo contra los tests del ejercicio", "Escribí tu mensaje · Enter para enviar"). Si la
  plataforma cambia, ajustar ahí.
- El editor es Monaco empaquetado; el driver lo encuentra recorriendo los hooks de React.
  No se usa pegar porque la plataforma registra los intentos de pegado.
- El visor de resultados de Claude in Chrome bloquea salidas con `clave=valor`: el driver
  reemplaza `=` por `＝`.
