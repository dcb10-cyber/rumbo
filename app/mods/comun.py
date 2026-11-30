# -*- coding: utf-8 -*-
"""
[mod] Pequeñas utilidades que comparten varios mods (servidor)
==============================================================
    num(v)        número o 0.0 (para importes y unidades que pueden venir vacíos o mal)
    servidor()    el módulo app.servidor, importado al usarlo (servidor.py importa los mods al
                  arrancar: si se importara arriba, habría un import circular)
"""


def num(v):
    """float(v), o 0.0 si está vacío o no es un número."""
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def servidor():
    from .. import servidor as s
    return s
