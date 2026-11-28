"""Importa un insumo externo (banco de preguntas) y lo cruza con los ejercicios de la plataforma.

Uso:
    python importar_insumo.py <archivo .txt/.md/.csv> --config <config/materia.json> [--salida <carpeta>]

Formatos aceptados
------------------
1. Banco por ejercicio y alumno (markdown), como el de "posibles Preguntas":
       ### Ejercicio 1: Saludo personalizado
       *Pedí el nombre de la persona y mostrá un saludo con su nombre.*
       1. **Sofía:**
           1. ¿Qué dato tengo que pedir…?
           2. …
2. Lista simple por ejercicio: un encabezado (#, ##, ### o "Ejercicio N: …") y debajo
   preguntas sueltas (renglones con "-", "*", "1." o que terminen en "?"). Quedan a nombre
   de un alumno genérico "Alumno".
3. CSV con columnas ejercicio;alumno;pregunta (separador ; o ,).

Salida (en --salida, por defecto la carpeta del archivo):
    insumo_<nombre>.json  ejercicios, alumnos y preguntas con un id estable (E01-Sofia-1)
    mapeo_<nombre>.md     tabla para revisar: ejercicio del insumo -> ejercicio de la plataforma
                          propuesto (por similitud de títulos), con su puntaje. Lo confirma una
                          persona antes de lanzar la corrida.
Solo usa la biblioteca estándar.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

RE_EJ = re.compile(r"^\s*#{1,4}\s*(?:Ejercicio\s+(\d+)\s*[:.\-–]\s*)?(.+?)\s*$", re.I)
RE_EJ_SIN_HASH = re.compile(r"^\s*Ejercicio\s+(\d+)\s*[:.\-–]\s*(.+?)\s*$", re.I)
RE_ALUMNO = re.compile(r"^\s{0,3}\d+[.)]\s*\*\*(.+?):?\*\*:?\s*$")
RE_PREG_NUM = re.compile(r"^\s+\d+[.)]\s+(.+?)\s*$")
RE_ITEM = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.+?)\s*$")
RE_CONSIGNA = re.compile(r"^\s*[*_](.+?)[*_]\s*$")
VACIAS = {"de", "del", "la", "el", "los", "las", "un", "una", "y", "o", "a", "en", "con", "por", "para", "al", "que", "se", "su", "sus", "mas", "más"}


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"\(\d{4}\)", " ", t)
    t = re.sub(r"[^a-z0-9% ]+", " ", t)
    return " ".join(w for w in t.split() if w not in VACIAS)


def similitud(a: str, b: str) -> float:
    na, nb = normalizar(a), normalizar(b)
    if not na or not nb:
        return 0.0
    ta, tb = set(na.split()), set(nb.split())
    jac = len(ta & tb) / len(ta | tb)
    seq = difflib.SequenceMatcher(None, na, nb).ratio()
    contiene = 0.85 if (na in nb or nb in na) else 0.0
    return round(max(jac, seq, contiene), 2)


def slug(nombre: str) -> str:
    s = unicodedata.normalize("NFKD", nombre)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]+", "", s)[:20] or "Alumno"


def leer_markdown(texto: str) -> list[dict]:
    ejercicios, ej, alumno = [], None, None
    for linea in texto.splitlines():
        if not linea.strip():
            continue
        m = RE_EJ.match(linea) or RE_EJ_SIN_HASH.match(linea)
        if m and (linea.lstrip().startswith("#") or RE_EJ_SIN_HASH.match(linea)):
            ej = {"n": int(m.group(1)) if m.group(1) else len(ejercicios) + 1, "titulo": m.group(2).strip(), "consigna": "", "alumnos": []}
            ejercicios.append(ej)
            alumno = None
            continue
        if ej is None:
            continue
        m = RE_ALUMNO.match(linea)
        if m:
            alumno = {"nombre": m.group(1).strip(), "preguntas": []}
            ej["alumnos"].append(alumno)
            continue
        m = RE_CONSIGNA.match(linea)
        if m and not ej["alumnos"] and not ej["consigna"]:
            ej["consigna"] = m.group(1).strip()
            continue
        m = RE_PREG_NUM.match(linea) if alumno else None
        m = m or RE_ITEM.match(linea)
        texto_preg = m.group(1).strip() if m else (linea.strip() if linea.strip().endswith("?") else "")
        if texto_preg:
            if alumno is None:
                alumno = {"nombre": "Alumno", "preguntas": []}
                ej["alumnos"].append(alumno)
            alumno["preguntas"].append(texto_preg)
    return ejercicios


def leer_csv(path: Path) -> list[dict]:
    texto = path.read_text(encoding="utf-8-sig", errors="replace")
    dialecto = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=";,")
    filas = list(csv.DictReader(texto.splitlines(), dialect=dialecto))
    ejercicios: dict[str, dict] = {}
    for f in filas:
        f = {k.strip().lower(): (v or "").strip() for k, v in f.items() if k}
        titulo = f.get("ejercicio") or "Sin ejercicio"
        ej = ejercicios.setdefault(titulo, {"n": len(ejercicios) + 1, "titulo": titulo, "consigna": f.get("consigna", ""), "alumnos": []})
        nombre = f.get("alumno") or "Alumno"
        al = next((a for a in ej["alumnos"] if a["nombre"] == nombre), None)
        if al is None:
            al = {"nombre": nombre, "preguntas": []}
            ej["alumnos"].append(al)
        if f.get("pregunta"):
            al["preguntas"].append(f["pregunta"])
    return list(ejercicios.values())


def asignar_ids(ejercicios: list[dict]) -> None:
    for ej in ejercicios:
        for al in ej["alumnos"]:
            al["id"] = f"E{ej['n']:02d}-{slug(al['nombre'])}"
            al["preguntas"] = [{"id": f"{al['id']}-{i}", "texto": p} for i, p in enumerate(al["preguntas"], 1)]


def mapear(ejercicios: list[dict], config: dict) -> None:
    candidatos = [(tp["codigo"], e["orden"], e["titulo"], e["ejercicio_id"], tp["tarea_id"]) for tp in config["tps"] for e in tp["ejercicios"]]
    def jaccard(a, b):
        ta, tb = set(normalizar(a).split()), set(normalizar(b).split())
        return len(ta & tb) / len(ta | tb) if ta and tb else 0.0

    for ej in ejercicios:
        # El título manda; la consigna solo suma si comparte palabras con el título de la plataforma.
        puntajes = sorted(((round(max(similitud(ej["titulo"], c[2]), jaccard(ej.get("consigna", ""), c[2])), 2), c) for c in candidatos), key=lambda x: -x[0])
        mejor, c = puntajes[0]
        ej["mapeo"] = {
            "estado": "propuesto" if mejor >= 0.6 else ("dudoso" if mejor >= 0.45 else "sin_par"),
            "puntaje": mejor,
            "tp": c[0], "orden": c[1], "titulo_plataforma": c[2], "ejercicio_id": c[3], "tarea_id": c[4],
            "alternativas": [{"tp": x[1][0], "orden": x[1][1], "titulo": x[1][2], "puntaje": x[0]} for x in puntajes[1:3]],
        }


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archivo", type=Path)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    salida = args.salida or args.archivo.parent
    salida.mkdir(parents=True, exist_ok=True)
    nombre = re.sub(r"[^A-Za-z0-9_-]+", "_", args.archivo.stem).strip("_")[:40] or "insumo"

    if args.archivo.suffix.lower() == ".csv":
        ejercicios = leer_csv(args.archivo)
    else:
        ejercicios = leer_markdown(args.archivo.read_text(encoding="utf-8-sig", errors="replace"))
    if not ejercicios:
        sys.exit("No reconocí ejercicios en el archivo. Revisá el formato (ver la ayuda del script) o pedile a Claude que lo normalice.")
    asignar_ids(ejercicios)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    mapear(ejercicios, config)

    total = sum(len(a["preguntas"]) for e in ejercicios for a in e["alumnos"])
    datos = {"fuente": args.archivo.name, "config": args.config.name, "ejercicios": len(ejercicios), "preguntas": total, "items": ejercicios}
    (salida / f"insumo_{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")

    filas = ["| # | Ejercicio del insumo | Alumnos / preguntas | Propuesta en la plataforma | Puntaje | Estado |", "|---|---|---|---|---|---|"]
    for e in ejercicios:
        m = e["mapeo"]
        prop = f"{m['tp']} Ej {m['orden']} · {m['titulo_plataforma']}" if m["estado"] != "sin_par" else f"(sin par; lo más parecido: {m['tp']} Ej {m['orden']} · {m['titulo_plataforma']})"
        n_preg = sum(len(a["preguntas"]) for a in e["alumnos"])
        filas.append(f"| {e['n']} | {e['titulo']} | {len(e['alumnos'])} / {n_preg} | {prop} | {m['puntaje']} | {m['estado']} |")
    md = [f"# Mapeo del insumo «{args.archivo.name}»", "",
          f"{len(ejercicios)} ejercicios, {total} preguntas. Config: `{args.config.name}`.", "",
          "**Revisar antes de usar:** confirmar o corregir cada fila. `propuesto` = parecido alto; `dudoso` = revisar;",
          "`sin_par` = el ejercicio no existe en la plataforma (se puede omitir, o usar sus preguntas en el ejercicio",
          "más parecido si el tema coincide).", ""] + filas
    (salida / f"mapeo_{nombre}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    estados = {s: sum(1 for e in ejercicios if e["mapeo"]["estado"] == s) for s in ("propuesto", "dudoso", "sin_par")}
    print(f"{len(ejercicios)} ejercicios, {total} preguntas -> {salida / f'insumo_{nombre}.json'}")
    print("Mapeo:", estados, "->", salida / f"mapeo_{nombre}.md")


if __name__ == "__main__":
    main()
