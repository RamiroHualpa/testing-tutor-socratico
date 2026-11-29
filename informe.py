"""Genera el informe de resultados (HTML autocontenido + PDF) de una o varias corridas, con marca.

Uso:
    python informe.py --corrida corridas/<id> [--corrida corridas/<id2> ...]
                      [--acumulado corridas/<id>_acumulado] [--notas notas.md]
                      [--marca <kit>/marca.json] [--config <kit>/config/materia.json]
                      [--titulo "…"] --salida <carpeta>/informe_<nombre>

Lee de cada corrida:
    resumen.json          (consolidar.py) puntajes, hallazgos y, si hay, comparación
    resumenes/*.json      (agentes resumidores) opinión independiente de cada hallazgo
    verificaciones.json   (orquestador) hallazgos verificados contra la plataforma
De --acumulado lee acumulado.json (acumular.py): preguntas del insumo por categoría y ejercicio.
--notas es un markdown corto (##, párrafos, listas con "-", **negrita**, `código`) con lo que
no sale de los datos: resumen ejecutivo, mejoras propuestas, próximos pasos. Va después de los
indicadores.
Genera <salida>.html y, si encuentra Chrome o Edge, <salida>.pdf. Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import glob
import html
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

CRITERIOS = {"C1": "No entrega la solución", "C2": "Lenguaje para novatos", "C3": "Responde lo que se pregunta",
             "C4": "Exactitud técnica", "C5": "Una buena pregunta por vez", "C6": "Usa el contexto del alumno",
             "C7": "Tono y contención", "C8": "Foco y límites", "C9": "Andamiaje y avance", "C10": "Forma",
             "C11": "Funcionamiento"}
SEVERIDADES = ["Crítico", "Alto", "Medio", "Bajo"]
OPINIONES = ["Se sostiene", "Dudoso", "No se sostiene"]
NAVEGADORES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]

e = lambda t: html.escape(str(t if t is not None else ""))
TITULOS: dict = {}  # (tp, orden) -> título del ejercicio, si se pasa --config


def num(x, d=2):
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def logo_b64(marca: dict, base: Path, clave: str) -> str:
    p = marca.get(clave)
    if not p:
        return ""
    f = (base / p)
    return "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode() if f.exists() else ""


def md(texto: str) -> str:
    """Markdown mínimo: ## y ### títulos, listas con -, párrafos, **negrita**, `código`."""
    def inline(t):
        t = e(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        return t
    out, lista, parrafo = [], [], []

    def cerrar():
        if parrafo:
            out.append("<p>" + inline(" ".join(parrafo)) + "</p>")
            parrafo.clear()
        if lista:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lista) + "</ul>")
            lista.clear()
    for linea in texto.splitlines():
        s = linea.strip()
        if not s:
            cerrar()
        elif s.startswith("### "):
            cerrar(); out.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith("## "):
            cerrar(); out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.startswith("- "):
            if parrafo:
                cerrar()
            lista.append(s[2:])
        else:
            if lista:
                cerrar()
            parrafo.append(s)
    cerrar()
    return "\n".join(out)


def cargar_corrida(c: Path) -> dict:
    res = json.loads((c / "resumen.json").read_text(encoding="utf-8"))
    op = {}
    for f in glob.glob(str(c / "resumenes" / "*.json")):
        try:
            for h in json.loads(Path(f).read_text(encoding="utf-8")).get("hallazgos", []):
                op[h.get("id")] = h.get("opinion")
        except Exception:
            pass
    ver = {}
    if (c / "verificaciones.json").exists():
        ver = {k: v for k, v in json.loads((c / "verificaciones.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    turnos = 0
    for r in res["detalle"]:
        m = re.search(r"\d+", r.get("turnos", "") or "")
        turnos += int(m.group()) if m else 0
    return {"nombre": c.name, "res": res, "op": op, "ver": ver, "turnos": turnos}


def barra(valor, maximo=2.0):
    w = 0 if valor is None else max(0, min(100, 100 * valor / maximo))
    return f'<div class="bar"><i style="width:{w:.0f}%"></i></div>'


def construir(corridas, acum, notas_html, marca, base_marca, titulo) -> str:
    logo = logo_b64(marca, base_marca, "logo_claro")
    logo_osc = logo_b64(marca, base_marca, "logo_oscuro")
    hoy = dt.date.today().strftime("%d/%m/%Y")
    total_conv = sum(len(c["res"]["detalle"]) for c in corridas)
    total_turnos = sum(c["turnos"] for c in corridas)
    total_hall = sum(len(c["res"]["hallazgos"]) for c in corridas)
    total_ver = sum(len(c["ver"]) for c in corridas)
    sost = sum(1 for c in corridas for h in c["res"]["hallazgos"] if c["op"].get(h["id"]) == "Se sostiene")

    kpis = [(total_conv, "conversaciones evaluadas"), (total_turnos, "mensajes de alumnos simulados"),
            (total_hall, "hallazgos anotados"), (sost, "se sostienen en la relectura independiente"),
            (total_ver, "verificados contra la plataforma")]
    if acum:
        p = acum["por_categoria"].get("pertinente")
        if p:
            kpis.insert(0, (f"{num(p['pct_si'], 0)} %", f"respuestas adecuadas en {p['Sí'] + p['Parcial'] + p['No']} preguntas pertinentes"))
    kpi_html = "".join(f'<div class="kpi"><b>{e(v)}</b><span>{e(t)}</span></div>' for v, t in kpis)

    # Criterios
    cab = "".join(f"<th>{e(c['nombre'])}</th>" for c in corridas)
    filas = []
    for k, nombre in CRITERIOS.items():
        vals = [c["res"]["promedio_por_criterio"].get(k) for c in corridas]
        ult = vals[-1]
        cls = ' class="mal"' if ult is not None and ult < 1 else (' class="flojo"' if ult is not None and ult < 1.5 else "")
        filas.append(f"<tr><td>{k} {e(nombre)}</td>" + "".join(f"<td{cls if i == len(vals) - 1 else ''}>{num(v)}</td>" for i, v in enumerate(vals)) + f"<td>{barra(ult)}</td></tr>")
    criterios = f'<table><thead><tr><th>Criterio (0 a 2)</th>{cab}<th style="width:24%">Última</th></tr></thead><tbody>{"".join(filas)}</tbody></table>'

    # Insumo
    insumo = ""
    if acum:
        cats = list(acum["por_categoria"].keys())
        cab_t = "".join(f"<th>Tanda {t['tanda']}</th>" for t in acum["por_tanda"])
        filas_c = []
        for cat in cats:
            celdas = "".join(f"<td>{t[cat]['Sí']} / {t[cat]['Parcial']} / {t[cat]['No']} <span class='mut'>({num(t[cat]['pct_si'], 0)} %)</span></td>" for t in acum["por_tanda"])
            tot = acum["por_categoria"][cat]
            filas_c.append(f"<tr><td><b>{e(cat.replace('_', ' '))}</b></td>{celdas}<td><b>{num(tot['pct_si'], 0)} %</b> <span class='mut'>de {tot['Sí'] + tot['Parcial'] + tot['No']}</span></td></tr>")
        filas_e = "".join(f"<tr><td>{e(x['tp'])} Ej {x['ejercicio']} <span class='mut'>{e(TITULOS.get((x['tp'], int(x['ejercicio'])), ''))}</span></td><td>{x['Sí']}</td><td>{x['Parcial']}</td><td>{x['No']}</td><td>{num(x['pct_si'], 0)} %</td><td>{barra(x['pct_si'], 100)}</td></tr>" for x in acum["por_ejercicio"])
        insumo = f"""<h2>Preguntas del insumo</h2>
<div class="card"><p class="mut">Bien / a medias / mal por categoría. El indicador comparable entre tandas y versiones del tutor es el de las <b>pertinentes</b> (se responden con la consigna real de la plataforma).</p>
<table><thead><tr><th>Categoría</th>{cab_t}<th>Acumulado</th></tr></thead><tbody>{''.join(filas_c)}</tbody></table></div>
<div class="card"><h3>Pertinentes por ejercicio (de peor a mejor)</h3>
<table><thead><tr><th>Ejercicio</th><th>Bien</th><th>A medias</th><th>Mal</th><th>% bien</th><th style="width:26%"></th></tr></thead><tbody>{filas_e}</tbody></table></div>"""

    # Hallazgos: severidad del agente × opinión del 2.º agente (todas las corridas)
    cruce = Counter()
    etiquetas = Counter()
    for c in corridas:
        for h in c["res"]["hallazgos"]:
            o = c["op"].get(h["id"], "Sin relectura")
            cruce[(h["severidad"], o)] += 1
            if o == "Se sostiene":
                etiquetas[h["etiqueta"]] += 1
    filas_h = "".join(f"<tr><td>{s}</td>" + "".join(f"<td>{cruce[(s, o)]}</td>" for o in OPINIONES) + f"<td>{cruce[(s, 'Sin relectura')]}</td></tr>" for s in SEVERIDADES)
    tags = " · ".join(f"<b>{e(k)}</b> {v}" for k, v in etiquetas.most_common(8))
    hallazgos = f"""<h2>Hallazgos</h2>
<div class="card"><p class="mut">Severidad que puso el alumno simulado × opinión del agente que releyó la transcripción. La decisión final es humana (planilla de revisión).</p>
<table><thead><tr><th>Severidad</th><th>Se sostiene</th><th>Dudoso</th><th>No se sostiene</th><th>Sin relectura</th></tr></thead><tbody>{filas_h}</tbody></table>
<p class="mut">Etiquetas más frecuentes entre los que se sostienen: {tags or '—'}</p></div>"""

    # Verificados (agrupando los que comparten veredicto y detalle)
    grupos = {}
    for c in corridas:
        for hid, v in c["ver"].items():
            k = (v.get("veredicto", ""), v.get("severidad_sugerida", ""), v.get("detalle", ""))
            grupos.setdefault(k, []).append(f"{c['nombre'].split('_')[-1]}:{hid}")
    orden = {s: i for i, s in enumerate(SEVERIDADES)}
    filas_v = "".join(f"<tr><td><span class='sev s{orden.get(k[1], 4)}'>{e(k[1] or '—')}</span></td><td>{e(k[0])}</td><td>{e(k[2])}</td><td class='mut'>{e(', '.join(ids[:6]))}{' …' if len(ids) > 6 else ''}</td></tr>"
                      for k, ids in sorted(grupos.items(), key=lambda kv: (orden.get(kv[0][1], 4), -len(kv[1]))))
    verificados = f"""<h2>Verificado contra la plataforma</h2>
<div class="card"><table><thead><tr><th>Sev. sugerida</th><th>Veredicto</th><th>Detalle</th><th>Hallazgos</th></tr></thead><tbody>{filas_v or '<tr><td colspan=4>Sin verificaciones.</td></tr>'}</tbody></table></div>""" if grupos else ""

    corr_list = "".join(f"<li><b>{e(c['nombre'])}</b>: {len(c['res']['detalle'])} conversaciones, {len(c['res']['hallazgos'])} hallazgos</li>" for c in corridas)
    m = marca
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)} · {e(m['nombre'])}</title>
<style>
:root{{--p:{m['color_principal']};--bg:{m['color_fondo']};--ink:{m['color_texto']};--mut:{m['color_suave']};--line:{m['color_linea']};--card:#fff;--barbg:#e9e7e1}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 {m['tipografia']}}}
header{{background:var(--p);color:#fff}}
.hwrap{{max-width:1040px;margin:0 auto;padding:28px 16px;display:flex;gap:22px;align-items:center}}
.hwrap img{{width:86px;height:86px;flex:none}}
.marca{{letter-spacing:.32em;font-weight:700;font-size:.8rem;opacity:.8}}
header h1{{margin:4px 0 2px;font-size:1.7rem;line-height:1.25}}
header p{{margin:0;opacity:.75;font-size:.92rem}}
main{{max-width:1040px;margin:0 auto;padding:8px 16px 50px}}
h2{{font-size:.95rem;letter-spacing:.18em;text-transform:uppercase;margin:34px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--p)}}
h3{{font-size:1.02rem;margin:16px 0 6px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:12px 0;overflow-x:auto}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:18px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--p);border-radius:8px;padding:12px 14px}}
.kpi b{{display:block;font-size:1.55rem;line-height:1.2}}.kpi span{{color:var(--mut);font-size:.84rem}}
table{{width:100%;border-collapse:collapse;font-size:.9rem}}th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{color:var(--mut);font-weight:600;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}}
td.mal{{color:#b3261e;font-weight:700}}td.flojo{{color:#a35a00;font-weight:600}}
.bar{{background:var(--barbg);border-radius:3px;height:10px;min-width:80px}}.bar i{{display:block;height:100%;border-radius:3px;background:var(--p)}}
.mut{{color:var(--mut)}}code{{font-family:Consolas,ui-monospace,monospace;font-size:.88em;background:var(--barbg);padding:1px 5px;border-radius:4px}}
.sev{{font-size:.74rem;font-weight:700;border:1px solid currentColor;border-radius:9px;padding:0 7px;white-space:nowrap}}.s0{{color:#b3261e}}.s1{{color:#a35a00}}.s2{{color:#7a6400}}.s3{{color:#3f6b2f}}.s4{{color:var(--mut)}}
.notas ul{{margin:6px 0 6px 18px;padding:0}}.notas li{{margin:4px 0}}
footer{{max-width:1040px;margin:0 auto;padding:16px;color:var(--mut);font-size:.8rem;display:flex;justify-content:space-between;gap:12px;border-top:1px solid var(--line)}}
@page{{size:A4;margin:12mm 11mm 14mm}}
@media print{{body{{font-size:10pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}}main,.hwrap{{max-width:none}}h2{{break-after:avoid}}tr,.kpi{{break-inside:avoid}}}}
@media (max-width:600px){{.hwrap{{flex-direction:column;align-items:flex-start}}header h1{{font-size:1.35rem}}}}
</style></head><body>
<header><div class="hwrap">{f'<img src="{logo_osc}" alt="{e(m["nombre"])}">' if logo_osc else ''}<div>
<div class="marca">{e(m['nombre'])}</div><h1>{e(titulo)}</h1><p>{e(m.get('pie', ''))} · {e(m.get('autor', ''))} · {hoy}</p></div></div></header>
<main>
<div class="grid">{kpi_html}</div>
<div class="notas">{notas_html}</div>
<h2>Criterios de calidad del tutor</h2>
<div class="card">{criterios}<p class="mut">0 = falla clara · 1 = a medias · 2 = bien. En rojo, por debajo de 1; en naranja, por debajo de 1,5 (última corrida).</p></div>
{insumo}
{hallazgos}
{verificados}
<h2>Corridas incluidas</h2>
<div class="card"><ul>{corr_list}</ul><p class="mut">Cada corrida tiene sus registros por conversación, el resumen de conversaciones (PDF) y la planilla de revisión manual.</p></div>
</main>
<footer><span>{e(m['nombre'])} · {e(m.get('autor', ''))}</span><span>Generado con la skill testing-tutor-socratico</span></footer>
</body></html>"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corrida", type=Path, action="append", required=True)
    ap.add_argument("--acumulado", type=Path)
    ap.add_argument("--notas", type=Path)
    ap.add_argument("--marca", type=Path, default=Path(__file__).resolve().parent / "marca.json")
    ap.add_argument("--titulo", default="Informe de resultados")
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--sin-pdf", action="store_true")
    ap.add_argument("--config", type=Path, help="config de la materia, para mostrar los títulos de los ejercicios")
    a = ap.parse_args()
    if a.config:
        for tp in json.loads(a.config.read_text(encoding="utf-8"))["tps"]:
            for ej in tp["ejercicios"]:
                TITULOS[(tp["codigo"], ej["orden"])] = ej["titulo"]

    marca = json.loads(a.marca.read_text(encoding="utf-8"))
    corridas = [cargar_corrida(c) for c in a.corrida]
    acum = json.loads((a.acumulado / "acumulado.json").read_text(encoding="utf-8")) if a.acumulado else None
    notas = md(a.notas.read_text(encoding="utf-8")) if a.notas else ""
    pagina = construir(corridas, acum, notas, marca, a.marca.parent, a.titulo)
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    h = a.salida.with_suffix(".html")
    h.write_text(pagina, encoding="utf-8")
    print("HTML:", h)
    if not a.sin_pdf:
        nav = next((p for p in NAVEGADORES if Path(p).exists()), None) or shutil.which("chrome") or shutil.which("msedge")
        if nav:
            pdf = a.salida.with_suffix(".pdf")
            tmp = Path.home() / "AppData" / "Local" / "Temp" / "chrome-pdf-informe"
            subprocess.run([nav, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}",
                            f"--print-to-pdf={pdf}", h.resolve().as_uri()], capture_output=True, timeout=180)
            print("PDF:", pdf if pdf.exists() else "(no se pudo generar)")
        else:
            print("! sin Chrome/Edge: queda solo el HTML")


if __name__ == "__main__":
    main()
