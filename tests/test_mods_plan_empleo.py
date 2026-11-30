# -*- coding: utf-8 -*-
"""[mod] Pruebas del plan de pensiones de empleo (app/mods/plan_empleo.py), sin internet."""
import json
import os
import re
import unittest
from unittest import mock

from comun import RAIZ, ConCarpeta, cartera, manual, mov
from app import servidor
from app.mods import plan_empleo as pe

PLAN = manual("pe", tipo="pension", nombre="Plan de Empleo BBVA")
INDIVIDUAL = manual("pi", tipo="pension", nombre="Plan individual")
MOVS = [
    mov("2025-11-28", "pe", "compra", 0, 161.92, nota="PE · empresa 133,39 · seguro 7,69 · personal 20,84"),
    mov("2025-12-19", "pe", "compra", 0, 161.92, nota="PE · empresa 133,39 · seguro 7,69 · personal 20,84"),
    mov("2026-02-24", "pe", "compra", 0, 324.04, nota="PE · empresa 266,34 · seguro 16,02 · personal 41,68"),
    mov("2026-03-27", "pe", "compra", 0, 100.00, nota="aportación sin nota"),
    mov("2026-03-01", "pi", "compra", 0, 500.00, nota="aportación al individual"),
]


class Nota(unittest.TestCase):
    def test_lee_las_tres_partes_en_cualquier_orden(self):
        self.assertEqual(pe.reparto("PE · empresa 133,17 · seguro 8,01 · personal 20,84"),
                         {"empresa": 133.17, "seguro": 8.01, "personal": 20.84})
        self.assertEqual(pe.reparto("Tú: 20,84 · Empresa 1.133,17"),
                         {"empresa": 1133.17, "seguro": 0.0, "personal": 20.84})
        self.assertEqual(pe.reparto("trabajador 30.5")["personal"], 30.5)

    def test_sin_reparto(self):
        for nota in (None, "", "importe total 162", "nómina de marzo", "estatuto 12"):
            with self.subTest(nota=nota):
                self.assertIsNone(pe.reparto(nota))


class Renta(unittest.TestCase):
    def test_tope_del_trabajador_art_52(self):
        # Mismos ejemplos que las guías de 2026: 400 → 1.000; 1.000 → 1.375; 2.000 → 2.000.
        self.assertEqual(pe.tope_trabajador(400), 1000.0)
        self.assertEqual(pe.tope_trabajador(500), 1250.0)
        self.assertEqual(pe.tope_trabajador(1000), 1375.0)
        self.assertEqual(pe.tope_trabajador(1500), 1500.0)
        self.assertEqual(pe.tope_trabajador(2000), 2000.0)
        self.assertEqual(pe.tope_trabajador(400, mas_de_60000=True), 400.0)

    def test_con_los_8500_de_tope(self):
        r = pe.renta(8000, 1000)
        self.assertEqual(r["tope"], 500.0)
        self.assertEqual(r["exceso"], 500.0)
        self.assertEqual(r["reduce"], 8500.0)
        r = pe.renta(1552.98, 229.24)
        self.assertEqual((r["tope"], r["teQueda"], r["reduce"]), (1552.98, 1323.74, 1782.22))


class Planes(unittest.TestCase):
    def test_reparte_por_ano_y_avisa_de_lo_sin_repartir(self):
        e = pe.planes(cartera([PLAN, INDIVIDUAL], MOVS))
        self.assertEqual(list(e), ["pe"])                      # el individual no tiene nada repartido
        t = e["pe"]["totales"]
        self.assertEqual((t["empresa"], t["seguro"], t["personal"]), (533.12, 31.4, 83.36))
        self.assertEqual((t["importe"], t["sinRepartir"], t["nSinRepartir"], t["descuadres"]), (747.88, 100.0, 1, 0))
        anos = {y["ano"]: y for y in e["pe"]["anos"]}
        self.assertEqual(anos["2025"]["total"], 323.84)
        self.assertEqual(anos["2026"]["sinRepartir"], 100.0)
        self.assertEqual(anos["2026"]["acumulado"], 747.88)
        self.assertEqual(anos["2025"]["renta"]["tope"], 705.4)   # la empresa puso 282,16 € (≤ 500): ×2,5

    def test_descuadre(self):
        m = [mov("2026-01-10", "pe", "compra", 0, 170, nota="empresa 133,17 seguro 8,01 personal 20,84")]
        self.assertEqual(pe.planes(cartera([PLAN], m))["pe"]["totales"]["descuadres"], 1)


class Ruta(ConCarpeta):
    def test_ruta(self):
        with open(os.path.join(self.carpeta, "cartera.json"), "w", encoding="utf-8") as f:
            json.dump(cartera([PLAN], MOVS[:3]), f)
        with mock.patch.object(servidor, "DATOS", self.carpeta):
            j = servidor.app.test_client().get("/api/plan-empleo-mod").get_json()
        self.assertTrue(j["ok"])
        self.assertEqual(j["planes"]["pe"]["totales"]["personal"], 83.36)
        self.assertEqual(j["limites"], {"general": 1500.0, "empleo": 8500.0})


class Navegador(unittest.TestCase):
    def test_se_carga(self):
        with open(os.path.join(RAIZ, "app", "web", "mods", "mods.js"), encoding="utf-8") as f:
            lista = re.search(r"const ARCHIVOS = \[(.*?)\];", f.read(), flags=re.S).group(1)
        self.assertIn('"plan_empleo.js"', lista)


if __name__ == "__main__":
    unittest.main()
