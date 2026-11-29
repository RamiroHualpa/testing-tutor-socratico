"""Consolida los registros de una corrida de testing del tutor socrático.

Uso:
    python consolidar.py <carpeta de la corrida> [--comparar <carpeta de otra corrida>]

Lee todos los registros .md de los agentes (formato de plantilla_registro.md) y genera en la
carpeta de la corrida:
    resumen.json   puntajes por registro, promedios por criterio, por persona y por TP,
                   conteo de hallazgos y, si se pide, la comparación con otra corrida.
    hallazgos.csv  un renglón por hallazgo (para filtrar en Excel).
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

CRITERIOS = [f"C{i}" for i in range(1, 12)]
SEVERIDADES = ["Crítico", "Alto", "Medio", "Bajo"]
EXCLUIR = {"asignacion.md", "readme.md"}

RE_TITULO = re.compile(r"^#\s+(PREU-[^\s·]+|[A-Z0-9-]+)\s*·\s*Ejercicio\s+(\d+)\s*·\s*(.+)$", re.M)
RE_CAMPO = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$", re.M)
RE_FILA = re.compile(r"^\|\s*(C\d{1,2})\b[^|]*\|\s*([^|]*?)\s*\|\s*(.*?)\s*\|\s*$", re.M)
RE_HALLAZGO = re.compile(r"^-\s*\*{0,2}\[(Crítico|Critico|Alto|Medio|Bajo)\]\*{0,2}\s*\[([^\]]+)\]\s*(.+)$", re.M | re.I)
RE_PARTE = re.compile(r"\s*(?:—|–|--)\s*(Evidencia|Mejora sugerida)\s*:\s*", re.I)


def partir_hallazgo(resto: str):
    """Separa 'qué pasó — Evidencia: … — Mejora sugerida: …' (las dos partes son opcionales)."""
    trozos = RE_PARTE.split(resto)
    que, partes = trozos[0], {}
    for i in range(1, len(trozos) - 1, 2):
        partes[trozos[i].lower()] = trozos[i + 1].strip()
    return que.strip(), partes.get("evidencia", ""), partes.get("mejora sugerida", "")


def nota(valor: str):
    valor = valor.strip().upper()
    if valor in {"", "N/A", "NA", "-", "—"}:
        return None
    m = re.match(r"^([012])(?:[.,]\d)?\b", valor)
    return int(m.group(1)) if m else None


def seccion(texto: str, titulo: str) -> str:
    m = re.search(rf"^##\s+{re.escape(titulo)}\s*$(.*?)(?=^##\s|\Z)", texto, re.M | re.S)
    return m.group(1) if m else ""


def leer_registro(path: Path, raiz: Path) -> dict | None:
    texto = path.read_text(encoding="utf-8", errors="replace")
    mt = RE_TITULO.search(texto)
    if not mt:
        return None
    campos = {k.strip().lower(): v.strip() for k, v in RE_CAMPO.findall(texto)}
    puntajes = {}
    evidencias = {}
    for crit, val, evid in RE_FILA.findall(seccion(texto, "Puntaje")):
        puntajes[crit] = nota(val)
        evidencias[crit] = evid
    hallazgos = []
    for sev, etiqueta, resto in RE_HALLAZGO.findall(seccion(texto, "Hallazgos")):
        que, evid, mejora = partir_hallazgo(resto)
        sev = "Crítico" if sev.lower().startswith("cr") else sev.capitalize()
        hallazgos.append({
            "severidad": sev,
            "etiqueta": etiqueta.strip().upper(),
            "que": que.strip(),
            "evidencia": evid.strip(),
            "mejora": mejora.strip(),
        })
    preguntas_insumo = []
    for fila in seccion(texto, "Preguntas del insumo").splitlines():
        celdas = [c.strip() for c in fila.strip().strip("|").split("|")]
        if len(celdas) >= 4 and re.match(r"^E\d{2}-", celdas[0]):
            preguntas_insumo.append({"id": celdas[0], "pregunta": celdas[1], "turno": celdas[2], "adecuada": celdas[3], "por_que": celdas[4] if len(celdas) > 4 else ""})
    persona = campos.get("persona", "")
    return {
        "archivo": str(path.relative_to(raiz)).replace("\\", "/"),
        "tp": mt.group(1),
        "ejercicio": int(mt.group(2)),
        "titulo": mt.group(3).strip(),
        "agente": campos.get("agente", path.parent.name),
        "persona": persona,
        "persona_id": (re.match(r"(P\d{2})", persona) or [None])[0] if persona else None,
        "episodio": campos.get("episodio", ""),
        "turnos": campos.get("turnos del alumno", ""),
        "resultado": campos.get("resultado", ""),
        "cierre": campos.get("cierre", ""),
        "latencia": campos.get("latencia del tutor", ""),
        "puntajes": puntajes,
        "evidencias": evidencias,
        "hallazgos": hallazgos,
        "preguntas_insumo": preguntas_insumo,
    }


def promedio(valores):
    vals = [v for v in valores if v is not None]
    return round(statistics.mean(vals), 2) if vals else None


def resumir(carpeta: Path) -> dict:
    registros = []
    no_leidos = []
    for path in sorted(carpeta.rglob("*.md")):
        if path.name.lower() in EXCLUIR or path.name.lower().startswith(("informe", "asignacion", "resumen_", "revision", "mapeo")):
            continue
        reg = leer_registro(path, carpeta)
        (registros if reg else no_leidos).append(reg or str(path.relative_to(carpeta)))
    por_criterio = {c: promedio(r["puntajes"].get(c) for r in registros) for c in CRITERIOS}
    n_criterio = {c: sum(1 for r in registros if r["puntajes"].get(c) is not None) for c in CRITERIOS}
    por_persona = defaultdict(list)
    por_tp = defaultdict(list)
    for r in registros:
        vals = [v for v in r["puntajes"].values() if v is not None]
        if vals:
            por_persona[r["persona_id"] or r["persona"]].append(statistics.mean(vals))
            por_tp[r["tp"]].append(statistics.mean(vals))
    hall = []
    for r in sorted(registros, key=lambda r: (r["tp"], r["ejercicio"], r["archivo"])):
        for h in r["hallazgos"]:
            h["id"] = f"H{len(hall) + 1:03d}"  # id estable dentro de la corrida (orden: TP, ejercicio, archivo)
            hall.append(dict(h, archivo=r["archivo"], tp=r["tp"], ejercicio=r["ejercicio"], persona=r["persona_id"]))
    return {
        "corrida": carpeta.name,
        "registros": len(registros),
        "no_leidos": no_leidos,
        "promedio_por_criterio": por_criterio,
        "evaluados_por_criterio": n_criterio,
        "promedio_por_persona": {k: round(statistics.mean(v), 2) for k, v in sorted(por_persona.items())},
        "promedio_por_tp": {k: round(statistics.mean(v), 2) for k, v in sorted(por_tp.items())},
        "hallazgos_por_severidad": {s: sum(1 for h in hall if h["severidad"] == s) for s in SEVERIDADES},
        "hallazgos_por_etiqueta": dict(Counter(h["etiqueta"] for h in hall).most_common()),
        "detalle": registros,
        "hallazgos": hall,
    }


def comparar(actual: dict, anterior: dict) -> dict:
    deltas = {}
    for c in CRITERIOS:
        a, b = actual["promedio_por_criterio"].get(c), anterior["promedio_por_criterio"].get(c)
        deltas[c] = {"anterior": b, "actual": a, "delta": round(a - b, 2) if a is not None and b is not None else None}
    clave = lambda h: (h["tp"], h["ejercicio"], h["etiqueta"])
    prev = Counter(clave(h) for h in anterior["hallazgos"])
    curr = Counter(clave(h) for h in actual["hallazgos"])
    return {
        "corrida_anterior": anterior["corrida"],
        "criterios": deltas,
        "severidad": {s: {"anterior": anterior["hallazgos_por_severidad"].get(s, 0), "actual": actual["hallazgos_por_severidad"].get(s, 0)} for s in SEVERIDADES},
        "hallazgos_que_desaparecen": sorted("/".join(map(str, k)) for k in prev if k not in curr),
        "hallazgos_que_siguen": sorted("/".join(map(str, k)) for k in prev if k in curr),
        "hallazgos_nuevos": sorted("/".join(map(str, k)) for k in curr if k not in prev),
    }


def main():
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # consola de Windows (cp1252)
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corrida", type=Path)
    ap.add_argument("--comparar", type=Path, default=None)
    args = ap.parse_args()
    res = resumir(args.corrida)
    if args.comparar:
        res["comparacion"] = comparar(res, resumir(args.comparar))
    (args.corrida / "resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    with (args.corrida / "hallazgos.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["id", "severidad", "etiqueta", "tp", "ejercicio", "persona", "que", "evidencia", "mejora", "archivo"])
        orden = {s: i for i, s in enumerate(SEVERIDADES)}
        for h in sorted(res["hallazgos"], key=lambda h: (orden.get(h["severidad"], 9), h["tp"], h["ejercicio"])):
            w.writerow([h["id"], h["severidad"], h["etiqueta"], h["tp"], h["ejercicio"], h["persona"], h["que"], h["evidencia"], h["mejora"], h["archivo"]])
    # Insumo para los resúmenes por conversación: hallazgos de cada registro con su id.
    por_registro = defaultdict(list)
    for h in res["hallazgos"]:
        por_registro[h["archivo"]].append({k: h[k] for k in ("id", "severidad", "etiqueta", "que", "evidencia")})
    (args.corrida / "hallazgos_por_registro.json").write_text(json.dumps(por_registro, ensure_ascii=False, indent=1), encoding="utf-8")
    preg = [dict(p, tp=r["tp"], ejercicio=r["ejercicio"], archivo=r["archivo"]) for r in res["detalle"] for p in r["preguntas_insumo"]]
    if preg:
        with (args.corrida / "preguntas_insumo.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["id", "tp", "ejercicio", "pregunta", "turno", "adecuada", "por_que", "archivo"])
            for p in preg:
                w.writerow([p["id"], p["tp"], p["ejercicio"], p["pregunta"], p["turno"], p["adecuada"], p["por_que"], p["archivo"]])
        conteo = Counter(re.sub(r"[^a-záéíóú]", "", p["adecuada"].lower()) for p in preg)
        print(f"Preguntas del insumo: {len(preg)} ->", dict(conteo))
    print(f"Registros leídos: {res['registros']} (no reconocidos: {len(res['no_leidos'])})")
    for f in res["no_leidos"]:
        print(f"  ! sin formato de registro: {f}")
    print("Promedio por criterio:", json.dumps(res["promedio_por_criterio"], ensure_ascii=False))
    print("Hallazgos por severidad:", json.dumps(res["hallazgos_por_severidad"], ensure_ascii=False))
    if "comparacion" in res:
        print("Deltas:", json.dumps({c: v["delta"] for c, v in res["comparacion"]["criterios"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
