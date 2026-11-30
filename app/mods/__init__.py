# -*- coding: utf-8 -*-
"""
app/mods  ·  [mod] Todo lo que he añadido yo a Rumbo (la parte del servidor)
===========================================================================
Nada de esta carpeta es del autor original. El código del autor solo tiene unas pocas
líneas marcadas con [mod] que la enganchan (en servidor.py: registra() y la capa de
Caudal; la lista completa está en MIS_CAMBIOS.md). Al traer sus actualizaciones, como
mucho chocan esas líneas.

    mods/
      __init__.py        este archivo: engancha todos los mods al servidor
      comun.py           utilidades compartidas (num, servidor)
      cache.py           guardar en mis_datos/cache lo que se baja de internet
      empresa/           datos de empresas (Yahoo): dividendos, cifras, analistas
      pestana_dividendos.py  pestaña «Ingr. Pasivos»: todos los cobros uno a uno
      fiscal_dividendos.py   retenciones de cada dividendo (lo llama almacen.py)
      irpf.py                pestaña «IRPF»: las ventas de todos los años
      plan_empleo.py         plan de pensiones de empleo: lo de la empresa y lo tuyo (de la nota)
      caudal/                Caudal → Rumbo: lo que anotas en Caudal sale aquí (capa al leer la
                             cartera, con sus propias dos líneas [mod] en servidor.py)

La parte del navegador está en app/web/mods/ (misma idea, mismo orden).

Para añadir un mod nuevo: crea su módulo o carpeta aquí, con una función
registra(app, cartera, carpeta_cache), y añádelo a MODS.
"""

from . import caudal, empresa, irpf, pestana_dividendos, plan_empleo

MODS = [empresa, pestana_dividendos, irpf, plan_empleo, caudal]


def registra(app, cartera, carpeta_cache):
    """Añade al servidor las rutas de todos los mods.
    cartera() devuelve la cartera activa y carpeta_cache() la carpeta de la cache."""
    for mod in MODS:
        mod.registra(app, cartera, carpeta_cache)
