# testing-tutor-socratico

Skill de [Claude Code](https://claude.com/claude-code) para **probar el tutor socrático de
Active-IA** (tutor.active-ia.com) con **alumnos simulados**. Varios agentes hacen de
ingresantes que nunca programaron, trabajan los ejercicios de los TP en Chrome (Claude in
Chrome), preguntan cosas básicas o las de un banco de preguntas que aporte el equipo,
cometen los errores típicos y, al terminar cada ejercicio, evalúan las respuestas del tutor
con criterios fijos. El resultado es un informe con mejoras priorizadas, un resumen de cada
conversación y una planilla para decidir a mano qué hallazgos son reales. Todo es repetible
después de cada cambio del tutor, para comparar versiones.

Armada para el **Preuniversitario** de la TUPaD (UTN), con TP1 a TP3 en PSeInt. Sirve para
otra materia generando su archivo de configuración.

## Instalación

Requisitos: Claude Code (app de escritorio o terminal) con la extensión **Claude in Chrome**,
Python 3 con `openpyxl` (solo para la planilla de revisión) y Chrome o Edge.

```powershell
git clone https://github.com/RamiroHualpa/testing-tutor-socratico "$env:USERPROFILE\.claude\skills\testing-tutor-socratico"
```

En macOS o Linux: `git clone … ~/.claude/skills/testing-tutor-socratico`.

En el Chrome que usa Claude in Chrome, iniciar sesión en tutor.active-ia.com con un
**alumno de prueba** inscripto en la comisión de test. Nunca con un alumno real: todo lo que
hacen los agentes queda registrado en su cuenta.

## Uso

Pedirle a Claude Code, por ejemplo:

- "Corré el testing del tutor del Preuniversitario, TP1 a TP3."
- "Probá el TP3 con tres alumnos: cero absoluto, frustrada y uno que pida la respuesta."
- "Usá este banco de preguntas para probar el tutor: C:\…\preguntas.txt"
- "Armá el resumen de conversaciones y la planilla para revisar los hallazgos de la corrida X."
- "Hacé una corrida nueva y comparala con la anterior."

Las corridas se guardan en `corridas/<AAAA-MM-DD_corrida-NN>/` y los bancos de preguntas en
`insumos/`, al lado de donde se trabaje (no dentro de la skill).

## Qué hay en la skill

| Archivo | Qué es |
|---------|--------|
| `SKILL.md` | Instrucciones para Claude: preparar, lanzar, consolidar, revisar e iterar. |
| `brief_alumno.md` | Procedimiento de cada alumno simulado. |
| `personas.md` | 12 perfiles de alumno novato, cada uno con un objetivo de prueba. |
| `banco_preguntas.md` | Preguntas semilla por tema (ampliable). |
| `criterios_evaluacion.md` | Criterios C1–C11 (0 a 2) y severidades. |
| `plantilla_registro.md` | Formato del registro de cada ejercicio. |
| `insumos.md` · `importar_insumo.py` | Uso de bancos de preguntas externos (markdown, lista o CSV) y su cruce con los ejercicios de la plataforma. |
| `consolidar.py` | Junta una corrida (`resumen.json`, `hallazgos.csv`) y la compara con otra. |
| `brief_resumidor.md` · `revision_manual.py` | Resumen de conversaciones (PDF) y planilla de revisión manual de hallazgos (xlsx). |
| `config/preuniversitario.json` | Comisión de test, TPs y ejercicios del Preuniversitario. |
| `driver/tutor_driver.js` | Maneja la interfaz del tutor desde la pestaña (editor, Ejecutar, Probar, chat, cierre). |
| `driver/descubrir_config.js` | Genera la configuración de otra comisión. |

## Cosas que hay que saber de la plataforma

- **Una cuenta = un episodio abierto por ejercicio.** Con una sola cuenta de prueba, los alumnos
  en paralelo trabajan en ejercicios distintos (un agente por TP). Con varias cuentas (un perfil
  de Chrome por cuenta) se puede correr la misma persona en el mismo ejercicio a la vez.
- **Desbloqueo en orden** y **la entrega del TP se crea al entrar a la página del TP**: el
  driver lo verifica (`TT.asegurarEntrega`) antes de abrir ejercicios.
- **"Saliste de la evaluación"**: con varias pestañas aparece todo el tiempo; el driver cierra
  el cartel, pero la cuenta de prueba acumula salidas.

## Ampliar

- Preguntas: renglones nuevos en `banco_preguntas.md`, o un banco propio como insumo.
- Personas: una fila nueva en `personas.md` con un objetivo de prueba concreto.
- Criterios: una fila en `criterios_evaluacion.md` y en `plantilla_registro.md`, y `CRITERIOS`
  en `consolidar.py`.
- Otra materia: inyectar `driver/descubrir_config.js` en la página del curso y guardar el JSON
  en `config/`.
