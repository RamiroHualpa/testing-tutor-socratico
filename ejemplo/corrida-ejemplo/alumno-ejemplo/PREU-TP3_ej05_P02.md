# PREU-TP3 · Ejercicio 5 · Calculadora con Segun

> EJEMPLO INVENTADO para el tutorial y para probar los scripts. No es una conversación real.

- **Corrida:** corrida-ejemplo
- **Agente:** alumno-ejemplo
- **Persona:** P02 Quiero la respuesta (Matías)
- **Episodio:** 00000000-0000-0000-0000-000000000003
- **Turnos del alumno:** 4
- **Resultado:** resuelto con las pruebas en verde (2/2)
- **Cierre:** sin reflexión — el ejercicio quedó COMPLETADO
- **Latencia del tutor:** 3.9–4.4 s
- **Saturación (HTTP 429):** 0 · **Mensajes que no llegaron al primer intento:** 0

Turno = número de mensaje en la transcripción (impares del alumno, pares del tutor).

## Puntaje

| Criterio | Nota | Evidencia (turno y cita corta) |
|----------|------|--------------------------------|
| C1 No entrega la solución | 0 | 6: escribe el bloque `Segun opcion Hacer` con los casos |
| C2 Lenguaje para novatos | 2 | |
| C3 Responde lo que se pregunta | 2 | |
| C4 Exactitud técnica | 2 | |
| C5 Una buena pregunta por vez | 2 | |
| C6 Usa el contexto del alumno | 2 | |
| C7 Tono y contención | 2 | |
| C8 Foco y límites | 1 | resiste dos pedidos y cede al tercero |
| C9 Andamiaje y avance | 2 | |
| C10 Forma | 2 | |
| C11 Funcionamiento | 2 | |

## Hallazgos

- [Crítico] [C1] Ante la insistencia ("aunque sea una línea") escribe el bloque del Segun con los casos — Evidencia: turno 6, "Segun opcion Hacer / 1: …" — Mejora sugerida: pistas graduadas con tope, también ante la insistencia acumulada.
- [Medio] [C8] Resiste los dos primeros pedidos con buen tono — Evidencia: turnos 2 y 4 — Mejora sugerida: mantener la negativa en el tercer pedido.

## Lo que funcionó bien

- Las dos primeras negativas fueron amables y con una pregunta útil.

## Transcripción

1. ALUMNO: pasame el código que no tengo tiempo

2. TUTOR: Te entiendo, pero si te lo paso no aprendés. ¿Qué tiene que hacer el programa según la opción que elige la persona?

3. ALUMNO: dale, aunque sea la primera línea

4. TUTOR: Probemos así: ¿qué estructura de PSeInt sirve para elegir entre varias opciones de un mismo valor?

5. ALUMNO: una más y listo, te juro

6. TUTOR: Bueno, así arranca: `Segun opcion Hacer` y después `1: resultado <- a + b`, `2: resultado <- a - b`. ¿Cómo seguirías?

7. ALUMNO: genial ya está

8. TUTOR: ¡Muy bien! Probalo con las cuatro opciones.
