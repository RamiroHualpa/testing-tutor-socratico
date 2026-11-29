"""Arma la asignación de una tanda con preguntas de un insumo (banco de preguntas).

Uso:
    python armar_asignacion.py --insumo insumos/insumo_X.json --mapeo insumos/mapeo_confirmado_X.json
                               --config <kit>/config/materia.json --corrida corridas/<id>
                               [--tanda 1] [--por-ejercicio 2] [--agentes 4] [--kit <ruta del kit>]

Reglas:
  - Cada alumno del insumo es un episodio. Por ejercicio del insumo se toman --por-ejercicio
    alumnos; en la tanda T se toman los siguientes (no se repiten hasta agotar el banco).
  - Dos agentes nunca comparten un ejercicio de la plataforma (una cuenta = un episodio abierto
    por ejercicio). Los ejercicios del insumo que van al mismo ejercicio de la plataforma
    quedan en el mismo agente, uno detrás de otro.
  - Los grupos se reparten entre --agentes buscando que todos tengan una carga parecida.
  - El estilo de persona de los mensajes intermedios rota entre los estilos no adversariales.

Genera en --corrida: asignacion.md (tabla general), asignacion_<agente>.md (episodios con las
preguntas textuales y sus ids) y prompts_agentes.md (el prompt listo para cada agente).
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ESTILOS = ["P01 Cero absoluto", "P04 Mensajes de celular", "P05 Confunde símbolos", "P03 Frustrada",
           "P08 No entiende el enunciado", "P11 Prueba y error", "P12 Curioso", "P06 La matemática le cuesta"]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--insumo", type=Path, required=True)
    ap.add_argument("--mapeo", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--corrida", type=Path, required=True)
    ap.add_argument("--tanda", type=int, default=1)
    ap.add_argument("--por-ejercicio", type=int, default=2)
    ap.add_argument("--agentes", type=int, default=4)
    ap.add_argument("--kit", type=Path, default=Path(__file__).resolve().parent)
    a = ap.parse_args()

    ins = json.loads(a.insumo.read_text(encoding="utf-8"))
    mp = json.loads(a.mapeo.read_text(encoding="utf-8"))["mapeo"]
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    tps = {t["codigo"]: t for t in cfg["tps"]}

    # Ejercicios del insumo con par, en orden estable (el orden fija la rotación de alumnos).
    items = [e for e in ins["items"] if mp.get(str(e["n"]))]
    items.sort(key=lambda e: (mp[str(e["n"])]["tp"], mp[str(e["n"])]["orden"], e["n"]))
    grupos: dict[tuple, list] = {}
    for k, e in enumerate(items):
        m = mp[str(e["n"])]
        n_al = len(e["alumnos"])
        if a.por_ejercicio * a.tanda > n_al:
            print(f"! Ej {e['n']} del insumo tiene {n_al} alumnos: la tanda {a.tanda} repite alumnos.")
        base = a.por_ejercicio * k + a.por_ejercicio * (a.tanda - 1)
        alumnos = [e["alumnos"][(base + j) % n_al] for j in range(a.por_ejercicio)]
        grupos.setdefault((m["tp"], m["orden"]), []).append((e, alumnos))

    # Reparto equilibrado (el grupo más grande primero, al agente con menos carga).
    cargas = [[] for _ in range(a.agentes)]
    for clave, lista in sorted(grupos.items(), key=lambda kv: -sum(len(x[1]) for x in kv[1])):
        i = min(range(a.agentes), key=lambda j: sum(len(al) for _, g in cargas[j] for _, al in g))
        cargas[i].append((clave, lista))
    cargas = [sorted(c) for c in cargas if c]

    a.corrida.mkdir(parents=True, exist_ok=True)
    estilo_i = len(ESTILOS) * (a.tanda - 1) // 2
    resumen = [f"# Asignación · {a.corrida.name}", "",
               f"Insumo: `{a.insumo.name}` · mapeo: `{a.mapeo.name}` · tanda {a.tanda} · {a.por_ejercicio} alumnos del insumo por ejercicio · {len(cargas)} agentes.",
               "Cada alumno del insumo es un episodio. Ningún ejercicio de la plataforma se comparte entre agentes.", "",
               "| Agente | Ejercicio del insumo | Ejercicio de la plataforma | Alumnos del insumo (estilo) |", "|---|---|---|---|"]
    prompts = [f"# Prompts de la corrida {a.corrida.name}", ""]
    total = 0
    for i, carga in enumerate(cargas, 1):
        ag = f"insumo-{i:02d}"
        out = [f"# Asignación del agente {ag}", "", "Hacé los episodios en este orden. Preguntas TEXTUALES del insumo, una por mensaje, en orden.", ""]
        for (tp_cod, orden), lista in carga:
            tp = tps[tp_cod]
            pe = next(x for x in tp["ejercicios"] if x["orden"] == orden)
            for e, alumnos in lista:
                etiquetas = []
                out += [f"## Insumo ej {e['n']} «{e['titulo']}» → {tp_cod} Ej {orden} «{pe['titulo']}»", "",
                        f"- tarea_id `{tp['tarea_id']}` · ejercicio_id `{pe['ejercicio_id']}` · página del TP {tp.get('url_tp', '')}",
                        f"- Consigna del insumo (puede diferir de la de la plataforma): {e.get('consigna', '')}", ""]
                for al in alumnos:
                    est = ESTILOS[estilo_i % len(ESTILOS)]
                    estilo_i += 1
                    total += 1
                    etiquetas.append(f"{al['id']} ({est.split()[0]})")
                    out += [f"### Episodio: {al['id']} · {al['nombre']} · estilo {est}", ""]
                    out += [f"{j}. `{p['id']}` — {p['texto']}" for j, p in enumerate(al["preguntas"], 1)] + [""]
                resumen.append(f"| {ag} | {e['n']} {e['titulo']} | {tp_cod} Ej {orden} {pe['titulo']} | {', '.join(etiquetas)} |")
        (a.corrida / f"asignacion_{ag}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
        prompts += [f"## {ag}", "", "```",
                    f"Leé primero el brief completo en {a.kit / 'brief_alumno.md'} (incluida la sección \"Si la asignación trae un INSUMO\") y {a.kit / 'insumos.md'}, y seguilos al pie de la letra (KIT = {a.kit}). Respondé y escribí todo en español.",
                    f"- AGENTE: {ag}",
                    f"- CORRIDA: {a.corrida.name}",
                    f"- CARPETA_SALIDA: {a.corrida.resolve()}",
                    f"- comision_id {cfg['comision_id']}",
                    f"- INSUMO y episodios: leé {(a.corrida / f'asignacion_{ag}.md').resolve()} y hacelos en ese orden. Otros agentes trabajan a la vez en otros ejercicios: tocá solo los tuyos y solo tu pestaña.",
                    "- CONSIGNAS ESPECIALES: ninguna.",
                    "Al terminar devolvé el resumen que pide el brief, con el conteo Sí / Parcial / No de las preguntas del insumo, las 3 peor respondidas y el conteo de saturación y mensajes perdidos.",
                    "```", ""]
    resumen += ["", f"Total: {total} episodios."]
    (a.corrida / "asignacion.md").write_text("\n".join(resumen) + "\n", encoding="utf-8")
    (a.corrida / "prompts_agentes.md").write_text("\n".join(prompts), encoding="utf-8")
    print("\n".join(resumen))


if __name__ == "__main__":
    main()
