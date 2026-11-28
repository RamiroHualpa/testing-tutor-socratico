# Insumos externos: bancos de preguntas

La skill puede usar preguntas que trae el equipo (por ejemplo, un banco de "posibles
preguntas" por ejercicio y por alumno) en lugar de que los alumnos simulados inventen las
suyas. Así se puede medir **cómo responde el tutor a un conjunto fijo de preguntas** y
repetir exactamente las mismas en cada corrida.

## Formatos que entiende `importar_insumo.py`

1. **Banco por ejercicio y alumno** (markdown o txt):

   ```
   ### Ejercicio 1: Saludo personalizado
   *Pedí el nombre de la persona y mostrá un saludo con su nombre.*
   1. **Sofía:**
       1. ¿Qué dato tengo que pedir antes de construir el saludo?
       2. ¿Cómo reconozco las palabras del saludo que nunca cambian?
   2. **Mateo:**
       1. …
   ```

2. **Lista simple por ejercicio**: un encabezado por ejercicio y preguntas sueltas debajo
   (con `-`, `*`, `1.` o terminadas en `?`). Quedan a nombre de un alumno genérico.

3. **CSV** con columnas `ejercicio;alumno;pregunta` (y opcional `consigna`).

Cualquier otro formato (Word, PDF, una planilla con otras columnas): Claude lo lee y lo
reescribe en el formato 1 antes de importar.

## Pasos

1. Copiar el archivo a la carpeta `insumos/` (al lado de `corridas/`, fuera del kit).
2. Importar:
   ```
   python importar_insumo.py insumos/<archivo> --config config/<materia>.json
   ```
   Genera `insumo_<nombre>.json` (cada pregunta con id, por ejemplo `E11-Sofia-3`) y
   `mapeo_<nombre>.md` (propuesta automática por títulos).
3. **Revisar el mapeo por significado.** La propuesta automática solo compara títulos: confunde
   "Suma de dos números" con "Sumar hasta el cero" y no ve que "Índice de masa corporal" es
   "IMC con categorías". Claude escribe `mapeo_confirmado_<nombre>.json` con
   `{ "<n del insumo>": {"tp", "orden", "confianza", "motivo"} | null }` y una persona lo
   confirma antes de correr. Los ejercicios sin par quedan fuera (o se usan en uno de tema
   parecido, si se decide así).
4. Armar la asignación: por cada ejercicio de la plataforma con insumo, elegir qué alumnos
   del insumo se corren (cada alumno del insumo es **un episodio** con sus preguntas). Con una
   sola cuenta de prueba los episodios de un mismo ejercicio van uno detrás de otro; elegir
   2 o 3 alumnos por ejercicio por tanda, o usar varias cuentas.
5. En el prompt de cada agente, agregar la línea `INSUMO:` con la ruta del
   `insumo_<nombre>.json` y, por ejercicio, los ids de alumno del insumo que le tocan (por
   ejemplo `Ej 2 Precio con IVA → insumo E11-Sofia, E11-Mateo`). Opcional: un estilo de
   persona del kit para el resto de los mensajes (por ejemplo `estilo P04`).

## Qué hace el agente con un insumo

- Hace las preguntas del alumno del insumo **textuales y en orden**, una por mensaje, y entre
  una y otra responde como novato lo que el tutor le pregunte (1 o 2 mensajes como máximo),
  para que la charla sea natural.
- Si una pregunta usa una notación que no es la del curso (`ALGORITMO`, `FIN`, `REDONDEAR`,
  `DIV`), la hace igual: también mide cómo el tutor maneja esa diferencia.
- En el registro agrega la tabla **"Preguntas del insumo"**: id, pregunta, turno, si la
  respuesta del tutor fue adecuada (Sí / Parcial / No) y por qué. El consolidador la junta en
  `preguntas_insumo.csv` para ver qué preguntas responde mal el tutor.
