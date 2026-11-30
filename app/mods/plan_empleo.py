# -*- coding: utf-8 -*-
"""
[mod] Plan de pensiones de empleo: lo que pone la empresa y lo que pones tú
==========================================================================
Rumbo lleva el plan como un producto «Plan de pensiones» con «Valor anotado a mano»: cada
aportación es una compra y su valor se anota en «Saldos y valores». Para Rumbo todo es
«aportado»; este mod separa, como la hoja BD_PE del Excel, cuánto ha puesto la empresa y
cuánto tú, leyendo la NOTA de cada aportación:

    PE · empresa 133,17 · seguro 8,01 · personal 20,84

(el orden no importa, ni las mayúsculas; «tú» o «trabajador» valen como «personal»; lo que
no se diga es 0). Si la nota no trae nada de eso, la aportación cuenta «sin repartir».

    GET /api/plan-empleo-mod  →  {"ok": true, "planes": {id: {nombre, aportaciones, totales, anos}}}

Solo salen los planes de pensiones con al menos una aportación repartida (si no, es un plan
individual y no hay nada que separar). Lo de la Renta (topes del art. 52 de la Ley del IRPF)
se calcula aquí para poder probarlo; el navegador (web/mods/plan_empleo.js) solo lo pinta.
No baja nada de internet ni escribe nada.
"""
import re

from ..motor import num_es

# Art. 52.1 LIRPF (vigente en 2026): 1.500 € para todo + hasta 8.500 € más por el plan de empleo,
# si vienen de la empresa o de ti con el tope que marca lo que pone la empresa.
LIMITE_GENERAL = 1500.0
LIMITE_EMPLEO = 8500.0

_NUM = r"(-?\d[\d.]*(?:,\d+)?)"
_PARTES = {
    "empresa": re.compile(r"\b(?:empresa|promotor)\s*:?\s*" + _NUM, re.I),
    "seguro": re.compile(r"\bseguro\s*:?\s*" + _NUM, re.I),
    "personal": re.compile(r"\b(?:personal|trabajador|t[uú]|part[ií]cipe)\s*:?\s*" + _NUM, re.I),
}


def reparto(nota):
    """{"empresa", "seguro", "personal"} de la nota, o None si no dice nada de eso."""
    texto = str(nota or "")
    partes, alguno = {}, False
    for k, rx in _PARTES.items():
        m = rx.search(texto)
        partes[k] = round(num_es(m.group(1)), 2) if m else 0.0
        alguno = alguno or bool(m)
    return partes if alguno else None


def tope_trabajador(empresa, mas_de_60000=False):
    """Lo máximo que puedes aportar tú al plan de empleo y que entre en los 8.500 € (art. 52.1.1.º
    LIRPF), según lo que pone la empresa en el año. Con más de 60.000 € brutos de esa empresa, coef. 1."""
    c = max(float(empresa or 0), 0.0)
    if mas_de_60000 or c > 1500:
        return round(c, 2)
    if c <= 500:
        return round(c * 2.5, 2)
    return round(1250 + (c - 500) * 0.25, 2)


def renta(empresa, personal, mas_de_60000=False):
    """Cuentas de un año: tope para ti, lo que te queda por aportar y lo que entra en los 8.500 €.
    empresa = contribución de la empresa (con el seguro). No mira el 30 % de los rendimientos del
    trabajo ni los 1.500 € de planes individuales: eso depende de cosas que Rumbo no sabe."""
    tope = min(tope_trabajador(empresa, mas_de_60000), max(LIMITE_EMPLEO - empresa, 0.0))
    return {"tope": round(tope, 2),
            "teQueda": round(max(tope - personal, 0.0), 2),
            "exceso": round(max(personal - tope, 0.0), 2),
            "empresaExcede": round(max(empresa - LIMITE_EMPLEO, 0.0), 2),
            "reduce": round(min(empresa, LIMITE_EMPLEO) + min(personal, tope), 2)}


def planes(cfg):
    """Por cada plan de pensiones con aportaciones repartidas: aportaciones, totales y años."""
    prods = {p.get("id"): p for p in (cfg or {}).get("productos", [])
             if p.get("id") and p.get("tipo") == "pension"}
    salida = {}
    for pid, p in prods.items():
        aps = []
        for m in (cfg or {}).get("movimientos", []):
            if m.get("producto") != pid or m.get("tipo") != "compra" or not m.get("fecha"):
                continue
            imp = round(float(m.get("importe") or 0), 2)
            r = reparto(m.get("nota"))
            ap = {"id": m.get("id"), "fecha": str(m["fecha"])[:10], "importe": imp,
                  "repartida": r is not None, "nota": str(m.get("nota") or "")}
            if r:
                ap.update(r)
                ap["descuadre"] = round(imp - (r["empresa"] + r["seguro"] + r["personal"]), 2)
            else:
                ap.update(empresa=0.0, seguro=0.0, personal=0.0, descuadre=0.0)
            aps.append(ap)
        if not any(a["repartida"] for a in aps):
            continue
        aps.sort(key=lambda a: (a["fecha"], str(a["id"])))

        anos, acum = {}, {"empresa": 0.0, "seguro": 0.0, "personal": 0.0, "total": 0.0}
        for a in aps:
            y = anos.setdefault(a["fecha"][:4], {"ano": a["fecha"][:4], "empresa": 0.0, "seguro": 0.0,
                                                 "personal": 0.0, "sinRepartir": 0.0, "total": 0.0, "n": 0})
            y["n"] += 1
            y["total"] += a["importe"]
            if a["repartida"]:
                for k in ("empresa", "seguro", "personal"):
                    y[k] += a[k]
            else:
                y["sinRepartir"] += a["importe"]
        filas = []
        for k in sorted(anos):
            y = {kk: (round(v, 2) if isinstance(v, float) else v) for kk, v in anos[k].items()}
            for kk in ("empresa", "seguro", "personal", "total"):
                acum[kk] += y[kk]
            y["acumulado"] = round(acum["total"], 2)
            y["renta"] = renta(y["empresa"] + y["seguro"], y["personal"])
            filas.append(y)

        tot = {k: round(sum(a[k] for a in aps), 2) for k in ("empresa", "seguro", "personal", "importe")}
        tot["sinRepartir"] = round(sum(a["importe"] for a in aps if not a["repartida"]), 2)
        tot["nSinRepartir"] = sum(1 for a in aps if not a["repartida"])
        tot["descuadres"] = sum(1 for a in aps if a["repartida"] and abs(a["descuadre"]) >= 0.01)
        salida[pid] = {"nombre": p.get("corto") or p.get("nombre") or pid, "aportaciones": aps,
                       "totales": tot, "anos": filas}
    return salida


def registra(app, cartera, carpeta_cache):
    """Añade la ruta al servidor. cartera() es la del perfil activo (o «Todos juntos»)."""
    from flask import jsonify

    def responde():
        try:
            return jsonify(ok=True, planes=planes(cartera()),
                           limites={"general": LIMITE_GENERAL, "empleo": LIMITE_EMPLEO})
        except Exception as e:
            return jsonify(ok=False, planes={}, error=str(e)), 200

    app.add_url_rule("/api/plan-empleo-mod", endpoint="api_plan_empleo_mod", view_func=responde, methods=["GET"])
