"""Junta las preguntas de un insumo de varias corridas (tandas) en un solo resultado.

Uso:
    python acumular.py <corrida 1> <corrida 2> [...] --salida corridas/<id>_acumulado

Lee de cada corrida preguntas_insumo.csv (de consolidar.py) y, si existe,
preguntas_insumo_clasificadas.csv (del agente clasificador). Genera en --salida:
    preguntas_acumulado.csv   una fila por pregunta, con la tanda, el veredicto y la categoría
    acumulado.json            conteos por tanda, por categoría y por ejercicio (lo usa informe.py)
El indicador comparable entre tandas y versiones del tutor es el % de respuestas adecuadas en
las preguntas "pertinentes" (las que se responden con la consigna real de la plataforma).
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

VEREDICTOS = ["Sí", "Parcial", "No"]


def veredicto(texto: str) -> str:
    t = (texto or "").strip("* ").split(" ")[0].rstrip(".").capitalize()
    return {"Si": "Sí"}.get(t, t)


def pct(c: Counter) -> float:
    n = sum(c[v] for v in VEREDICTOS)
    return round(100 * c["Sí"] / n, 1) if n else 0.0


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corridas", type=Path, nargs="+")
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()

    filas = []
    for t, c in enumerate(a.corridas, 1):
        base = c / "preguntas_insumo.csv"
        if not base.exists():
            sys.exit(f"Falta {base}: corré consolidar.py en esa corrida.")
        pq = list(csv.DictReader(base.open(encoding="utf-8-sig"), delimiter=";"))
        cl_path = c / "preguntas_insumo_clasificadas.csv"
        cl = {r["id"]: r for r in csv.DictReader(cl_path.open(encoding="utf-8-sig"), delimiter=";")} if cl_path.exists() else {}
        if not cl:
            print(f"! {c.name}: sin clasificación; todas las preguntas cuentan como 'sin_clasificar'.")
        for p in pq:
            k = cl.get(p["id"], {})
            filas.append({"tanda": t, "corrida": c.name, "id": p["id"], "tp": p["tp"], "ejercicio": p["ejercicio"],
                          "pregunta": p["pregunta"], "adecuada": veredicto(p["adecuada"]),
                          "categoria": k.get("categoria", "sin_clasificar"), "notacion_ajena": k.get("notacion_ajena", ""),
                          "respuesta_esperada": k.get("respuesta_esperada", ""), "ajuste": k.get("ajuste_veredicto", ""),
                          "por_que": p["por_que"], "archivo": p["archivo"]})
    repetidos = [i for i, n in Counter(f["id"] for f in filas).items() if n > 1]
    if repetidos:
        print(f"! {len(repetidos)} preguntas aparecen en más de una tanda (por ejemplo {repetidos[:3]}); se cuentan todas.")

    a.salida.mkdir(parents=True, exist_ok=True)
    with (a.salida / "preguntas_acumulado.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), delimiter=";")
        w.writeheader()
        w.writerows(filas)

    por_tanda_cat = defaultdict(Counter)
    por_cat = defaultdict(Counter)
    por_ej = defaultdict(Counter)
    notacion = Counter()
    for f in filas:
        por_tanda_cat[(f["tanda"], f["categoria"])][f["adecuada"]] += 1
        por_cat[f["categoria"]][f["adecuada"]] += 1
        if f["categoria"] in ("pertinente", "sin_clasificar"):
            por_ej[(f["tp"], int(f["ejercicio"]))][f["adecuada"]] += 1
        if f["notacion_ajena"] == "sí":
            notacion[f["adecuada"]] += 1
    cats = sorted({f["categoria"] for f in filas}, key=lambda c: ["pertinente", "variante", "otra_consigna"].index(c) if c in ("pertinente", "variante", "otra_consigna") else 9)
    res = {
        "corridas": [c.name for c in a.corridas],
        "preguntas": len(filas),
        "por_tanda": [{"tanda": t, "corrida": a.corridas[t - 1].name,
                       **{cat: {**{v: por_tanda_cat[(t, cat)][v] for v in VEREDICTOS}, "pct_si": pct(por_tanda_cat[(t, cat)])} for cat in cats}}
                      for t in range(1, len(a.corridas) + 1)],
        "por_categoria": {cat: {**{v: por_cat[cat][v] for v in VEREDICTOS}, "pct_si": pct(por_cat[cat])} for cat in cats},
        "por_ejercicio": [{"tp": tp, "ejercicio": ej, **{v: c[v] for v in VEREDICTOS}, "pct_si": pct(c)}
                          for (tp, ej), c in sorted(por_ej.items(), key=lambda kv: pct(kv[1]))],
        "notacion_ajena": {v: notacion[v] for v in VEREDICTOS},
    }
    (a.salida / "acumulado.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(filas)} preguntas de {len(a.corridas)} corridas -> {a.salida}")
    for cat in cats:
        fila = " · ".join(f"T{t['tanda']} {t[cat]['pct_si']}%" for t in res["por_tanda"])
        print(f"  {cat:14} acumulado {res['por_categoria'][cat]['pct_si']}%  ({fila})")
    print("  peores ejercicios (pertinentes):", ", ".join(f"{e['tp']} Ej {e['ejercicio']} {e['pct_si']}%" for e in res["por_ejercicio"][:3]))


if __name__ == "__main__":
    main()
