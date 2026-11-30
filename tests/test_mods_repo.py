# -*- coding: utf-8 -*-
"""[mod] Pruebas de todo el fork (no de un mod concreto): que los mods estén bien enganchados, que
el navegador no tenga código en línea y que cada línea tocada en un archivo del autor lleve [mod]."""
import os
import re
import subprocess
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_MODS = os.path.join(RAIZ, "app", "web", "mods")


class Estructura(unittest.TestCase):
    """Que la parte del navegador esté bien enganchada y que el código del autor siga limpio."""

    def test_mis_datos_esta_ignorado(self):
        with open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8") as f:
            self.assertIn("mis_datos/", f.read().splitlines())

    def test_index_carga_el_nucleo(self):
        with open(os.path.join(RAIZ, "app", "web", "index.html"), encoding="utf-8") as f:
            self.assertIn('"mods/mods.js"', f.read())

    def test_los_scripts_de_mods_js_existen(self):
        with open(os.path.join(WEB_MODS, "mods.js"), encoding="utf-8") as f:
            lista = re.search(r"const ARCHIVOS = \[(.*?)\];", f.read(), flags=re.S).group(1)
        archivos = re.findall(r'"([^"]+\.js)"', lista)
        self.assertTrue(archivos)
        for a in archivos:
            with self.subTest(archivo=a):
                self.assertTrue(os.path.exists(os.path.join(WEB_MODS, a)))

    def test_sin_codigo_en_linea_ni_eval(self):
        # Con la política de seguridad de la página (CSP) un onclick="..." no funcionaría.
        for carpeta, _, archivos in os.walk(WEB_MODS):
            for nombre in archivos:
                with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
                    texto = f.read()
                with self.subTest(archivo=nombre):
                    self.assertIsNone(re.search(r"\son[a-z]+=[\"']", texto))
                    self.assertNotIn("javascript:", texto)
                    self.assertNotIn("eval(", texto)

    def test_lo_tocado_del_autor_lleva_mod(self):
        """Cada línea añadida en un archivo del autor tiene que llevar [mod] (para encontrarla
        si choca al traer una actualización). Necesita git y el remoto «upstream»."""
        mios = ("app/mods/", "app/web/mods/", "tests/test_mods_", "MIS_CAMBIOS.md",
                "tests/datos/caudal_contrato_v1.json", "caudal.ejemplo.json",   # mod de Caudal (JSON: sin comentarios)
                "tests/datos/caudal_opciones_v1.json", "tests/datos/caudal_contrato_v1_asignacion.json")
        try:
            r = subprocess.run(["git", "diff", "-U0", "upstream/main", "--", "."], cwd=RAIZ,
                               capture_output=True, text=True, encoding="utf-8", timeout=30)
        except (OSError, subprocess.SubprocessError):
            self.skipTest("git no disponible")
        if r.returncode != 0:
            self.skipTest("sin el remoto upstream")
        archivo = None
        for linea in r.stdout.splitlines():
            if linea.startswith("+++ "):
                archivo = linea[6:] if linea.startswith("+++ b/") else None
            elif linea.startswith("+") and archivo and not archivo.startswith(mios) and linea[1:].strip():
                with self.subTest(archivo=archivo, linea=linea[:80]):
                    self.assertIn("[mod]", linea)


if __name__ == "__main__":
    unittest.main()
