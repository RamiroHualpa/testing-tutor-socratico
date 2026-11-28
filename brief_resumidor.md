# Brief del agente "resumidor" (para la revisión manual)

Prompt base para los agentes que resumen las conversaciones de una corrida y dan contexto a
cada hallazgo, para que una persona decida a mano cuáles son reales. El orquestador reparte
los registros (8 a 10 por agente) y completa los campos entre llaves.

---

Tarea: resumir conversaciones de testing de un tutor socrático y dar contexto a cada
hallazgo, para que un docente decida a mano si cada hallazgo es real. Todo en español.

Carpeta de la corrida: `{CARPETA_CORRIDA}`
- Cada registro `.md` tiene: encabezado, tabla de puntaje, hallazgos, intentos de código y la
  transcripción (ALUMNO = alumno simulado novato, TUTOR = el tutor que se evalúa).
- `hallazgos_por_registro.json` (generado por `consolidar.py`) tiene, por archivo, la lista de
  hallazgos con su `id` (H001…). Usá esos ids.

Tus registros (rutas relativas a la carpeta de la corrida): {LISTA_DE_REGISTROS}

Por cada registro, leelo completo y escribí UN archivo JSON (UTF-8) en
`{CARPETA_CORRIDA}\resumenes\<carpeta>__<archivo sin .md>.json` con este esquema:

```json
{
  "archivo": "alumno-TP1a/PREU-TP1_ej02_P05.md",
  "resumen": "6 a 10 oraciones en lenguaje llano: qué quería o preguntaba el alumno, cómo respondió el tutor, momentos de traba o de avance, y cómo terminó.",
  "momentos_clave": [{"turno": "12 TUTOR", "cita": "texto TEXTUAL, máx. 220 caracteres", "por_que": "una oración"}],
  "hallazgos": [{"id": "H046", "turno": "…", "cita": "texto TEXTUAL que sostiene o refuta el hallazgo, máx. 260 caracteres", "contexto": "2 a 4 oraciones de antes y después", "opinion": "Se sostiene | Dudoso | No se sostiene", "motivo": "una oración"}],
  "lo_que_funciono": "1 a 3 oraciones",
  "advertencias": "transcripción rearmada o cortada; el alumno simulado afirmó algo falso; el hallazgo depende de la consigna…"
}
```

Reglas:
- 3 a 6 momentos clave por conversación.
- Un elemento en "hallazgos" por CADA id del archivo en `hallazgos_por_registro.json`, en el
  mismo orden. No inventes ids ni omitas ninguno.
- Las citas son copias textuales de la transcripción (se puede recortar con "…"). Si el pasaje
  no está, "cita" vacía y aclararlo en "contexto".
- La "opinion" es independiente del agente que escribió el registro: "No se sostiene" si el
  tutor no hizo lo que dice el hallazgo, si lo causó el alumno simulado o si está exagerado
  (en "motivo", qué severidad sería justa). Los [PLATAFORMA] que no se ven en la transcripción:
  "Dudoso" si no hay forma de verificarlos.
- {DATOS_YA_VERIFICADOS}
- No modifiques los .md ni ningún otro archivo. Verificá que cada JSON parsee.

Respuesta final: archivos escritos, conteo por opinión y problemas.
