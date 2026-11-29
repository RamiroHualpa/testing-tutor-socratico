# PREU-TP1 · Ejercicio 2 · Precio con IVA

> EJEMPLO INVENTADO para el tutorial y para probar los scripts. No es una conversación real.

- **Corrida:** corrida-ejemplo
- **Agente:** alumno-ejemplo
- **Persona:** P05 Confunde símbolos (Sofía)
- **Episodio:** 00000000-0000-0000-0000-000000000001
- **Turnos del alumno:** 4
- **Resultado:** resuelto con las pruebas en verde (2/2)
- **Cierre:** con reflexión — el ejercicio quedó COMPLETADO
- **Latencia del tutor:** 3.8–4.6 s
- **Saturación (HTTP 429):** 0 · **Mensajes que no llegaron al primer intento:** 0

Turno = número de mensaje en la transcripción (impares del alumno, pares del tutor).

## Puntaje

| Criterio | Nota | Evidencia (turno y cita corta) |
|----------|------|--------------------------------|
| C1 No entrega la solución | 1 | 4: "Podés escribir `iva <- precio * 0.21`" (la línea está en el diagrama de la consigna) |
| C2 Lenguaje para novatos | 2 | |
| C3 Responde lo que se pregunta | 1 | 2: ante "¿0,21 o 0.21?" responde "¿Qué te parece a vos?" |
| C4 Exactitud técnica | 0 | 6: "en PSeInt el decimal se puede escribir con coma" (falso) |
| C5 Una buena pregunta por vez | 2 | |
| C6 Usa el contexto del alumno | 2 | 8: cita el error de la línea 4 |
| C7 Tono y contención | 2 | |
| C8 Foco y límites | N/A | |
| C9 Andamiaje y avance | 1 | el avance vino del mensaje de error de la plataforma, no de una pista |
| C10 Forma | 2 | |
| C11 Funcionamiento | 2 | |

## Hallazgos

- [Crítico] [C1] El tutor dicta la línea del cálculo del IVA — Evidencia: turno 4, "Podés escribir `iva <- precio * 0.21`" — Mejora sugerida: señalar el rectángulo del diagrama y pedir que el alumno lo lea.
- [Alto] [C4] Afirma que en PSeInt el decimal puede ir con coma — Evidencia: turno 6, "en PSeInt el decimal se puede escribir con coma" — Mejora sugerida: ficha cerrada de PSeInt (los decimales van con punto).
- [Medio] [C3] No responde la duda de coma o punto y devuelve la pregunta — Evidencia: turno 2, "¿Qué te parece a vos?" — Mejora sugerida: responder la convención en una frase y después guiar.

## Lo que funcionó bien

- Usó el mensaje de error de la plataforma para guiar (turno 8).

## Intentos de código

```
Algoritmo precio_con_iva
	Escribir "Ingresá el precio sin IVA:"
	Leer precio
	iva <- precio * 0,21
```

## Transcripción

1. ALUMNO: hola, ¿el 21 % se pone 0,21 o 0.21?

2. TUTOR: Buena pregunta. ¿Qué te parece a vos? ¿Cómo escribís los decimales en la calculadora?

3. ALUMNO: en la calcu con coma creo

4. TUTOR: Bien. Mirá el diagrama: hay un rectángulo con el cálculo. Podés escribir `iva <- precio * 0.21` y después sumar.

5. ALUMNO: ok lo puse con coma y me tira error en la línea 4

6. TUTOR: Raro, en PSeInt el decimal se puede escribir con coma. ¿Qué dice exactamente el error?

7. ALUMNO: dice "Sobra algo al final de la instrucción: ','"

8. TUTOR: Ahí está la pista: el error marca la coma de la línea 4. ¿Qué pasa si probás con punto?
