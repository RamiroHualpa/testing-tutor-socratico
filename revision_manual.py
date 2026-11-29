"""Arma el material para que una persona decida a mano qué hallazgos de una corrida son reales.

Uso:
    python revision_manual.py <carpeta de la corrida> [--sin-pdf]

Necesita en la carpeta de la corrida:
    resumen.json                (de consolidar.py)
    resumenes/*.json            (un resumen por conversación, escrito por agentes; ver SKILL.md)
    verificaciones.json         (opcional: verificaciones del orquestador por id de hallazgo)

Genera:
    Revision_hallazgos_<corrida>.xlsx   un renglón por hallazgo con su contexto, la opinión de
                                        un segundo agente y la verificación del orquestador, y
                                        columnas para decidir (Decisión, Severidad final,
                                        Comentario). Hoja Totales con fórmulas.
    Resumen_conversaciones_<corrida>.html / .pdf   una ficha por conversación (resumen,
                                        momentos clave y hallazgos con casillas para marcar).
Requiere openpyxl. El PDF usa Chrome o Edge sin interfaz (si no están, queda solo el HTML).
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

SEVERIDADES = ["Crítico", "Alto", "Medio", "Bajo"]
DECISIONES = ["Confirmado", "Descartado", "Cambiar severidad", "Revisar con el equipo"]
NAVEGADORES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def cargar(corrida: Path):
    res = json.loads((corrida / "resumen.json").read_text(encoding="utf-8"))
    resumenes = {}
    for f in sorted((corrida / "resumenes").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            resumenes[d.get("archivo", "")] = d
        except Exception as e:  # un JSON roto no frena el resto
            print(f"  ! no pude leer {f.name}: {e}")
    verif = {}
    if (corrida / "verificaciones.json").exists():
        verif = {k: v for k, v in json.loads((corrida / "verificaciones.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    return res, resumenes, verif


def contexto_de(resumenes, h):
    r = resumenes.get(h["archivo"], {})
    return next((x for x in r.get("hallazgos", []) if x.get("id") == h["id"]), {})


def planilla(corrida: Path, res, resumenes, verif) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ins = wb.active
    ins.title = "Instrucciones"
    textos = [
        f"Revisión manual de hallazgos · corrida {res['corrida']}",
        "",
        "1. En la hoja Hallazgos, cada renglón es un hallazgo que anotó un alumno simulado al evaluar al tutor.",
        "2. Para decidir, leé Qué pasó, Cita y Contexto. 'Opinión 2.º agente' es una relectura independiente de la transcripción;",
        "   'Verificación orquestador' indica los que se comprobaron contra las conversaciones guardadas en la plataforma.",
        "3. Completá Decisión (lista), Severidad final (lista) y, si hace falta, Comentario. Las columnas amarillas son las tuyas.",
        "4. La hoja Totales se actualiza sola. La hoja Conversaciones tiene el resumen de cada charla; el PDF",
        "   'Resumen_conversaciones' trae lo mismo con los momentos clave, para leer en papel.",
        "5. El registro completo (transcripción textual) de cada conversación está en la ruta de la columna Registro.",
    ]
    for i, t in enumerate(textos, 1):
        ins.cell(row=i, column=1, value=t)
    ins["A1"].font = Font(bold=True, size=14)
    ins.column_dimensions["A"].width = 120

    ws = wb.create_sheet("Hallazgos")
    cols = [("ID", 7), ("TP", 10), ("Ej", 5), ("Persona", 8), ("Severidad (agente)", 11), ("Criterio", 11),
            ("Qué pasó", 50), ("Evidencia (registro)", 40), ("Cita de la transcripción", 45), ("Contexto", 50),
            ("Opinión 2.º agente", 14), ("Motivo 2.º agente", 36), ("Verificación orquestador", 40), ("Severidad sugerida", 11),
            ("Mejora sugerida", 36), ("Decisión", 16), ("Severidad final", 12), ("Comentario", 36), ("Registro", 34)]
    for j, (nombre, ancho) in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=nombre)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E8C")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = ancho
    amarillo = PatternFill("solid", fgColor="FFF4CC")
    color_sev = {"Crítico": "F8D7D5", "Alto": "FBE3CC", "Medio": "FBF3CC", "Bajo": "E3EFDC"}
    orden = {s: i for i, s in enumerate(SEVERIDADES)}
    hall = sorted(res["hallazgos"], key=lambda h: h["id"])
    for i, h in enumerate(hall, 2):
        cx = contexto_de(resumenes, h)
        v = verif.get(h["id"], {})
        fila = [h["id"], h["tp"], h["ejercicio"], h["persona"], h["severidad"], h["etiqueta"], h["que"], h["evidencia"],
                cx.get("cita", ""), cx.get("contexto", ""), cx.get("opinion", ""), cx.get("motivo", ""),
                (f"{v.get('veredicto', '')}: {v.get('detalle', '')}" if v else ""), v.get("severidad_sugerida", ""),
                h["mejora"], "", "", "", h["archivo"]]
        for j, val in enumerate(fila, 1):
            c = ws.cell(row=i, column=j, value=val)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=i, column=5).fill = PatternFill("solid", fgColor=color_sev.get(h["severidad"], "FFFFFF"))
        for j in (16, 17, 18):
            ws.cell(row=i, column=j).fill = amarillo
    n = len(hall) + 1
    dv1 = DataValidation(type="list", formula1='"' + ",".join(DECISIONES) + '"', allow_blank=True)
    dv2 = DataValidation(type="list", formula1='"' + ",".join(SEVERIDADES + ["Ninguna"]) + '"', allow_blank=True)
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)
    dv1.add(f"P2:P{n}")
    dv2.add(f"Q2:Q{n}")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{n}"

    wc = wb.create_sheet("Conversaciones")
    ccols = [("Registro", 36), ("TP", 10), ("Ej", 5), ("Persona", 26), ("Resultado", 24), ("Hallazgos", 9),
             ("Resumen", 90), ("Lo que funcionó", 45), ("Advertencias", 45)]
    for j, (nombre, ancho) in enumerate(ccols, 1):
        c = wc.cell(row=1, column=j, value=nombre)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E8C")
        wc.column_dimensions[get_column_letter(j)].width = ancho
    detalle = sorted(res["detalle"], key=lambda r: (r["tp"], r["ejercicio"], r["archivo"]))
    for i, r in enumerate(detalle, 2):
        s = resumenes.get(r["archivo"], {})
        fila = [r["archivo"], r["tp"], r["ejercicio"], r["persona"], r["resultado"], len(r["hallazgos"]),
                s.get("resumen", "(sin resumen)"), s.get("lo_que_funciono", ""), s.get("advertencias", "")]
        for j, val in enumerate(fila, 1):
            wc.cell(row=i, column=j, value=val).alignment = Alignment(wrap_text=True, vertical="top")
    wc.freeze_panes = "A2"

    wt = wb.create_sheet("Totales")
    wt["A1"] = "Decisiones por severidad del agente (se actualiza al completar la hoja Hallazgos)"
    wt["A1"].font = Font(bold=True)
    encabezado = ["Severidad (agente)"] + DECISIONES + ["Sin decidir", "Total"]
    for j, t in enumerate(encabezado, 1):
        wt.cell(row=3, column=j, value=t).font = Font(bold=True)
    for i, sev in enumerate(SEVERIDADES, 4):
        wt.cell(row=i, column=1, value=sev)
        for j, dec in enumerate(DECISIONES, 2):
            wt.cell(row=i, column=j, value=f'=COUNTIFS(Hallazgos!$E$2:$E${n},$A{i},Hallazgos!$P$2:$P${n},"{dec}")')
        k = len(DECISIONES) + 2
        wt.cell(row=i, column=k, value=f'=COUNTIFS(Hallazgos!$E$2:$E${n},$A{i},Hallazgos!$P$2:$P${n},"")')
        wt.cell(row=i, column=k + 1, value=f'=COUNTIF(Hallazgos!$E$2:$E${n},$A{i})')
    fila_final = 4 + len(SEVERIDADES) + 1
    wt.cell(row=fila_final, column=1, value="Severidad final (después de decidir)").font = Font(bold=True)
    for i, sev in enumerate(SEVERIDADES + ["Ninguna"], fila_final + 1):
        wt.cell(row=i, column=1, value=sev)
        wt.cell(row=i, column=2, value=f'=COUNTIF(Hallazgos!$Q$2:$Q${n},$A{i})')
    wt.column_dimensions["A"].width = 34
    for j in range(2, 9):
        wt.column_dimensions[get_column_letter(j)].width = 18

    hoja_preguntas(wb, corrida)
    salida = corrida / f"Revision_hallazgos_{res['corrida']}.xlsx"
    wb.save(salida)
    return salida


def hoja_preguntas(wb, corrida: Path) -> None:
    """Hoja opcional con las preguntas de un insumo (preguntas_insumo.csv + clasificación)."""
    import csv
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    base = corrida / "preguntas_insumo.csv"
    if not base.exists():
        return
    filas = list(csv.DictReader(base.open(encoding="utf-8-sig"), delimiter=";"))
    clas = {}
    extra = corrida / "preguntas_insumo_clasificadas.csv"
    if extra.exists():
        clas = {r["id"]: r for r in csv.DictReader(extra.open(encoding="utf-8-sig"), delimiter=";")}
    ws = wb.create_sheet("Preguntas del banco")
    cols = [("Id", 15), ("TP", 10), ("Ej", 5), ("Pregunta", 55), ("Turno", 7), ("Respuesta adecuada (agente)", 12),
            ("Por qué", 45), ("Categoría", 13), ("Notación ajena", 9), ("Qué debería haber respondido", 50),
            ("Ajuste sugerido", 30), ("Tu veredicto", 13), ("Comentario", 30), ("Registro", 34)]
    for j, (nombre, ancho) in enumerate(cols, 1):
        c = ws.cell(row=1, column=j, value=nombre)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E8C")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = ancho
    amarillo = PatternFill("solid", fgColor="FFF4CC")
    color = {"sí": "E3EFDC", "parcial": "FBF3CC", "no": "F8D7D5"}
    for i, f in enumerate(filas, 2):
        c = clas.get(f["id"], {})
        val = [f["id"], f["tp"], f["ejercicio"], f["pregunta"], f["turno"], f["adecuada"], f["por_que"],
               c.get("categoria", ""), c.get("notacion_ajena", ""), c.get("respuesta_esperada", ""), c.get("ajuste_veredicto", ""),
               "", "", f["archivo"]]
        for j, v in enumerate(val, 1):
            ws.cell(row=i, column=j, value=v).alignment = Alignment(wrap_text=True, vertical="top")
        clave = (f["adecuada"] or "").strip("* ").split(" ")[0].lower().rstrip(".")
        ws.cell(row=i, column=6).fill = PatternFill("solid", fgColor=color.get(clave, "FFFFFF"))
        for j in (12, 13):
            ws.cell(row=i, column=j).fill = amarillo
    n = len(filas) + 1
    dv = DataValidation(type="list", formula1='"Sí,Parcial,No,No aplica"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"L2:L{n}")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{n}"
    if "Totales" in wb.sheetnames:
        wt = wb["Totales"]
        r0 = wt.max_row + 2
        wt.cell(row=r0, column=1, value="Preguntas del banco: veredicto del agente por categoría").font = Font(bold=True)
        cats = ["pertinente", "variante", "otra_consigna"]
        for j, t in enumerate(["Categoría", "Sí", "Parcial", "No", "Total"], 1):
            wt.cell(row=r0 + 1, column=j, value=t).font = Font(bold=True)
        hoja = "'Preguntas del banco'"
        for k, cat in enumerate(cats + ["(todas)"], r0 + 2):
            wt.cell(row=k, column=1, value=cat)
            for j, ver in enumerate(["Sí*", "Parcial*", "No*"], 2):
                if cat == "(todas)":
                    wt.cell(row=k, column=j, value=f'=COUNTIF({hoja}!$F$2:$F${n},"{ver}")')
                else:
                    wt.cell(row=k, column=j, value=f'=COUNTIFS({hoja}!$H$2:$H${n},$A{k},{hoja}!$F$2:$F${n},"{ver}")')
            wt.cell(row=k, column=5, value=f"=SUM(B{k}:D{k})")


def e(t) -> str:
    return html.escape(str(t or ""))


def resumen_html(corrida: Path, res, resumenes, verif) -> Path:
    detalle = sorted(res["detalle"], key=lambda r: (r["tp"], r["ejercicio"], r["archivo"]))
    por_arch = {}
    for h in res["hallazgos"]:
        por_arch.setdefault(h["archivo"], []).append(h)
    secciones = []
    indice = []
    for k, r in enumerate(detalle, 1):
        s = resumenes.get(r["archivo"], {})
        ancla = f"c{k}"
        indice.append(f'<li><a href="#{ancla}">{e(r["tp"])} · Ej {r["ejercicio"]} · {e(r["titulo"])} — {e(r["persona"])}</a> <span class="mut">({len(r["hallazgos"])} hallazgos)</span></li>')
        momentos = "".join(f'<li><b>{e(m.get("turno"))}</b> — «{e(m.get("cita"))}» <span class="mut">{e(m.get("por_que"))}</span></li>' for m in s.get("momentos_clave", []))
        filas = []
        for h in sorted(por_arch.get(r["archivo"], []), key=lambda h: h["id"]):
            cx = contexto_de(resumenes, h)
            v = verif.get(h["id"])
            ver = f'<div class="ver"><b>Verificación del orquestador:</b> {e(v.get("veredicto"))} (sugiere {e(v.get("severidad_sugerida"))}). {e(v.get("detalle"))}</div>' if v else ""
            op = cx.get("opinion", "")
            clase = {"Se sostiene": "ok", "Dudoso": "dud", "No se sostiene": "no"}.get(op, "")
            filas.append(
                f'<div class="h"><div class="hh"><span class="id">{e(h["id"])}</span> <span class="sev s{orden_sev(h["severidad"])}">{e(h["severidad"])}</span> '
                f'<span class="tag">{e(h["etiqueta"])}</span> {e(h["que"])}</div>'
                + (f'<div class="cita">«{e(cx.get("cita"))}» <span class="mut">({e(cx.get("turno"))})</span></div>' if cx.get("cita") else "")
                + (f'<div>{e(cx.get("contexto"))}</div>' if cx.get("contexto") else f'<div class="mut">Evidencia del registro: {e(h["evidencia"])}</div>')
                + (f'<div class="op {clase}"><b>2.º agente:</b> {e(op)} — {e(cx.get("motivo"))}</div>' if op else "")
                + ver
                + '<div class="box">☐ Confirmo &nbsp;&nbsp; ☐ Descarto &nbsp;&nbsp; ☐ Cambio severidad a: ________ &nbsp;&nbsp; Nota: ______________________</div></div>')
        secciones.append(
            f'<section id="{ancla}"><h2>{e(r["tp"])} · Ejercicio {r["ejercicio"]} · {e(r["titulo"])}</h2>'
            f'<p class="mut">{e(r["persona"])} · {e(r["resultado"])} · episodio {e(r["episodio"][:8])} · registro <code>{e(r["archivo"])}</code></p>'
            f'<h3>Resumen</h3><p>{e(s.get("resumen", "(sin resumen)"))}</p>'
            + (f'<h3>Momentos clave</h3><ul>{momentos}</ul>' if momentos else "")
            + (f'<p><b>Lo que funcionó:</b> {e(s.get("lo_que_funciono"))}</p>' if s.get("lo_que_funciono") else "")
            + (f'<p class="adv"><b>Advertencias:</b> {e(s.get("advertencias"))}</p>' if s.get("advertencias") else "")
            + f'<h3>Hallazgos para decidir ({len(filas)})</h3>' + "".join(filas) + "</section>")
    pagina = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resumen de conversaciones · {e(res['corrida'])}</title>
<style>
:root{{--ink:#1d2330;--mut:#5d6577;--line:#dcdad2;--acc:#1f4e8c;--bg:#fff}}
body{{margin:0;background:var(--bg);color:var(--ink);font:10.5pt/1.5 system-ui,"Segoe UI",Roboto,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:24px 16px}}
h1{{font-size:20pt;margin:0 0 4px}}h2{{font-size:14pt;margin:0 0 2px;color:var(--acc)}}h3{{font-size:11pt;margin:14px 0 4px}}
section{{border-top:2px solid var(--line);padding-top:14px;margin-top:22px;break-before:page}}
.mut{{color:var(--mut)}}code{{font-size:.85em}}
ul{{margin:4px 0 4px 18px;padding:0}}li{{margin:3px 0}}
.h{{border:1px solid var(--line);border-radius:6px;padding:8px 10px;margin:8px 0;break-inside:avoid}}
.hh{{font-weight:600}}.id{{font-family:Consolas,monospace;color:var(--acc)}}
.sev{{font-size:.8em;border:1px solid currentColor;border-radius:9px;padding:0 6px}}.s0{{color:#b3261e}}.s1{{color:#c25e00}}.s2{{color:#8a6d00}}.s3{{color:#4a6b3a}}
.tag{{font-size:.8em;color:var(--mut);border:1px solid var(--line);border-radius:9px;padding:0 6px}}
.cita{{font-style:italic;margin:4px 0;padding-left:8px;border-left:3px solid var(--acc)}}
.op{{margin-top:4px}}.op.ok b{{color:#2e7d32}}.op.dud b{{color:#8a6d00}}.op.no b{{color:#b3261e}}
.ver{{margin-top:4px;background:#eef3fb;padding:4px 6px;border-radius:4px}}
.box{{margin-top:6px;color:var(--mut);font-size:.92em}}
.adv{{background:#fff7e0;padding:4px 6px;border-radius:4px}}
.idx li{{margin:1px 0}}
@page{{size:A4;margin:14mm 12mm 16mm}}
@media print{{a{{color:var(--ink);text-decoration:none}}}}
</style></head><body><main>
<h1>Resumen de las conversaciones</h1>
<p class="mut">Corrida {e(res['corrida'])} · {len(detalle)} conversaciones · {len(res['hallazgos'])} hallazgos para decidir</p>
<p>Cada ficha resume una conversación entre un alumno simulado y el tutor, con los momentos clave y cada hallazgo con su cita y su contexto.
La <b>opinión del 2.º agente</b> es una relectura independiente de la transcripción. La <b>verificación del orquestador</b> se hizo contra la conversación guardada en la plataforma.
Para decidir, se puede marcar en este documento o completar la planilla <i>Revision_hallazgos</i> (mismos ids).</p>
<h3>Índice</h3><ol class="idx">{''.join(indice)}</ol>
{''.join(secciones)}
</main></body></html>"""
    salida = corrida / f"Resumen_conversaciones_{res['corrida']}.html"
    salida.write_text(pagina, encoding="utf-8")
    return salida


def orden_sev(s):
    return SEVERIDADES.index(s) if s in SEVERIDADES else 3


def a_pdf(html_path: Path) -> Path | None:
    nav = next((p for p in NAVEGADORES if Path(p).exists()), None) or shutil.which("chrome") or shutil.which("msedge")
    if not nav:
        print("  ! no encontré Chrome ni Edge: queda solo el HTML")
        return None
    pdf = html_path.with_suffix(".pdf")
    tmp = Path.home() / "AppData" / "Local" / "Temp" / "chrome-pdf-revision"
    subprocess.run([nav, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}",
                    f"--print-to-pdf={pdf}", html_path.resolve().as_uri()], check=False, capture_output=True, timeout=180)
    return pdf if pdf.exists() else None


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corrida", type=Path)
    ap.add_argument("--sin-pdf", action="store_true")
    args = ap.parse_args()
    res, resumenes, verif = cargar(args.corrida)
    faltan = sorted({h["archivo"] for h in res["hallazgos"]} - set(resumenes))
    sin_ctx = [h["id"] for h in res["hallazgos"] if not contexto_de(resumenes, h)]
    print(f"Conversaciones: {len(res['detalle'])} · resúmenes: {len(resumenes)} · hallazgos: {len(res['hallazgos'])} (sin contexto: {len(sin_ctx)}) · verificados: {len(verif)}")
    for f in faltan:
        print(f"  ! falta el resumen de {f}")
    print("Planilla:", planilla(args.corrida, res, resumenes, verif))
    h = resumen_html(args.corrida, res, resumenes, verif)
    print("HTML:", h)
    if not args.sin_pdf:
        print("PDF:", a_pdf(h))


if __name__ == "__main__":
    main()
