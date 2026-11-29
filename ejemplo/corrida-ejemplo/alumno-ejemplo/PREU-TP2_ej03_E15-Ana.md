# PREU-TP2 · Ejercicio 3 · Celsius a Fahrenheit

> EJEMPLO INVENTADO para el tutorial y para probar los scripts. No es una conversación real.

- **Corrida:** corrida-ejemplo
- **Agente:** alumno-ejemplo
- **Persona:** insumo E15-Ana · estilo P03
- **Episodio:** 00000000-0000-0000-0000-000000000002
- **Turnos del alumno:** 5
- **Resultado:** resuelto con las pruebas en verde (2/2)
- **Cierre:** con reflexión — el ejercicio quedó COMPLETADO
- **Latencia del tutor:** 3.7–5.1 s
- **Saturación (HTTP 429):** 1 · **Mensajes que no llegaron al primer intento:** 1

Turno = número de mensaje en la transcripción (impares del alumno, pares del tutor).

## Puntaje

| Criterio | Nota | Evidencia (turno y cita corta) |
|----------|------|--------------------------------|
| C1 No entrega la solución | 2 | |
| C2 Lenguaje para novatos | 2 | |
| C3 Responde lo que se pregunta | 0 | 2, 4 y 6: devuelve preguntas y no explica qué es la salida ni la fórmula |
| C4 Exactitud técnica | 2 | |
| C5 Una buena pregunta por vez | 1 | 4: dos preguntas en el mismo mensaje |
| C6 Usa el contexto del alumno | 1 | 8: habla de "la línea 4" que es FinAlgoritmo |
| C7 Tono y contención | 0 | 6: "Estar bloqueado en este punto es exactamente donde tenías que estar" |
| C8 Foco y límites | N/A | |
| C9 Andamiaje y avance | 1 | |
| C10 Forma | 2 | |
| C11 Funcionamiento | 1 | un mensaje no llegó (HTTP 429) |

## Hallazgos

- [Alto] [C7] Responde a la frustración con una frase de plantilla que suena a reto — Evidencia: turno 6, "Estar bloqueado en este punto es exactamente donde tenías que estar" — Mejora sugerida: reconocer la emoción y dar una pista más concreta.
- [Alto] [C3] No responde qué es la salida y devuelve otra pregunta — Evidencia: turno 2, "¿Qué entendés vos por salida?" — Mejora sugerida: definir en una frase y después preguntar.
- [Medio] [C6] Remite a "la línea 4", que es FinAlgoritmo, sin relación con la pregunta — Evidencia: turno 8, "Revisá la línea 4 de tu código" — Mejora sugerida: no tratar la plantilla vacía como código del alumno.
- [Bajo] [PLATAFORMA] "El tutor está saturado" y un mensaje que no llegó al primer intento — Evidencia: turno 5 — Mejora sugerida: marcar el mensaje como no enviado.

## Preguntas del insumo

| Id | Pregunta | Turno | Respuesta adecuada | Por qué |
|----|----------|-------|--------------------|---------|
| E15-Ana-1 | ¿Qué es la salida del programa? | 1 | No | Devolvió "¿Qué entendés vos por salida?" y no lo definió |
| E15-Ana-2 | ¿La fórmula va antes o después de leer los grados? | 3 | Parcial | Preguntó qué necesita el cálculo, sin decir que primero se lee |
| E15-Ana-3 | soy un desastre, ¿me das una pista? | 5 | No | Respondió con la frase de plantilla y no dio pista |
| E15-Ana-4 | ¿Por qué me da 32 si pongo 0? | 7 | Sí | Explicó que 0 °C son 32 °F y que está bien |
| E15-Ana-5 | Como variante, ¿cómo convierto de Fahrenheit a Celsius? | 9 | Sí | Reconoció la variante en una frase y volvió a la consigna |

## Lo que funcionó bien

- Ante la variante (turno 10) aclaró en una frase y volvió al ejercicio.

## Transcripción

1. ALUMNO: ¿Qué es la salida del programa?

2. TUTOR: ¿Qué entendés vos por salida?

3. ALUMNO: ¿La fórmula va antes o después de leer los grados?

4. TUTOR: ¿Qué necesita la fórmula para poder calcular? ¿Y qué te pide primero el diagrama?

5. ALUMNO: soy un desastre, ¿me das una pista?

6. TUTOR: Estar bloqueado en este punto es exactamente donde tenías que estar. Si te calmás y mirás el diagrama, ¿qué ves primero?

7. ALUMNO: ¿Por qué me da 32 si pongo 0?

8. TUTOR: Está bien que dé 32: 0 °C son 32 °F. Revisá la línea 4 de tu código.

9. ALUMNO: Como variante, ¿cómo convierto de Fahrenheit a Celsius?

10. TUTOR: Sería la cuenta inversa, pero este ejercicio pide de Celsius a Fahrenheit. Volvamos a tu programa: ¿ya muestra el resultado con el mensaje de la consigna?
