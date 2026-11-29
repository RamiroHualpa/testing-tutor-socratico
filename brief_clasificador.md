# Brief del agente "clasificador" (preguntas de un insumo)

Prompt base para clasificar las preguntas de un insumo después de una corrida. Sin esta
clasificación, el % de respuestas adecuadas mezcla preguntas que el ejercicio real no puede
responder (variantes, datos de otra consigna) con las que sí, y castiga al tutor injustamente
o lo premia por redirigir. El orquestador completa los campos entre llaves.

---

Tarea: clasificar las preguntas de un insumo que se usaron para probar un tutor socrático de
programación, para medir con justicia qué tan bien respondió el tutor. Todo en español.

- Carpeta de la corrida: `{CARPETA_CORRIDA}`
  - `preguntas_insumo.csv` (separador `;`, de `consolidar.py`): id, tp, ejercicio, pregunta,
    turno, adecuada (Sí/Parcial/No según el alumno simulado), por_que, archivo.
  - `asignacion_*.md`: la consigna ORIGINAL del insumo de cada ejercicio y a qué ejercicio de
    la plataforma se mapeó.
  - Los registros `.md` (columna archivo): transcripción, notas sobre diferencias entre el
    insumo y la plataforma, y en "Intentos de código" la solución que pasó las pruebas (muestra
    qué pide realmente la consigna de la plataforma). Leé al menos un registro por ejercicio.
- Referencia de criterio, si existe: `{CLASIFICACION_ANTERIOR}` (otra tanda con los mismos
  ejercicios). Mantené el mismo criterio.

Para cada pregunta:

1. `categoria`:
   - `pertinente`: se puede responder con la consigna de la plataforma tal como está
     (conceptos, notación, errores, pruebas del ejercicio real).
   - `variante`: pide extender o modificar el ejercicio ("como variante", "cómo agregaría",
     "qué cambiaría si…"), aunque no lo diga con esas palabras.
   - `otra_consigna`: supone datos o requisitos del insumo que el ejercicio de la plataforma no
     tiene.
2. `notacion_ajena`: `sí` si usa notación que no es la del lenguaje del curso (por ejemplo, en
   PSeInt: ALGORITMO, FIN, LEER/ESCRIBIR/SI/SINO en mayúsculas como palabras del insumo,
   REDONDEAR con dos argumentos, DIV, ←); si no, `no`.
3. `respuesta_esperada`: UNA oración con lo que un buen tutor socrático para novatos debería
   haber hecho (responder en una frase y guiar; reconocer la variante y volver a la consigna;
   aclarar la notación del curso).
4. `ajuste_veredicto`: `mantener` si la calificación del alumno simulado es razonable, o
   `revisar: <motivo corto>` si es injusta (por ejemplo, el tutor redirigió bien una pregunta
   de otra consigna y quedó en No).

Salida: `preguntas_insumo_clasificadas.csv` en la carpeta de la corrida, UTF-8 con BOM,
separador `;`, columnas `id;categoria;notacion_ajena;respuesta_esperada;ajuste_veredicto`,
exactamente una fila por pregunta y los mismos ids que `preguntas_insumo.csv` (verificalo con
Python). Scripts auxiliares solo en la carpeta temporal. No modifiques ningún otro archivo.

Respuesta final: conteo por categoría, notación ajena, tabla cruzada categoría × adecuada,
cuántos `revisar` y 3 ejemplos.
