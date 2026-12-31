"""mapa_kml.py: os lugares da família em um arquivo de mapa. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import faltam  # noqa: E402
import mapa_kml  # noqa: E402

HOJE = 2026


def gente(pos, nome, nasc=None, morte=None, **mais):
    def bloco(x):
        texto, lugar = x if isinstance(x, tuple) else (x, None)
        return {"texto": str(texto), "ano": int(str(texto)[-4:]), "lugar": lugar} if texto else None
    return {"pos": pos, "nome": nome, "nivel": "provado", "nasc": bloco(nasc), "morte": bloco(morte), **mais}


VIVOS = [gente(1, "Zelda Ximbica", vivo=True), gente(2, "Zeno Ximbica", 1960, vivo=True), gente(3, "Zilá Ximbica", 1962, vivo=True)]


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def grava(self, *pessoas, **familia):
        lugares = [{"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia", "lat": -12.97, "lon": -38.5}, {"slug": "cedro", "nome": "Cedro", "regiao": "Minas Gerais"}, {"slug": "porto", "nome": "Porto", "regiao": "Portugal"}]
        for nome, dados in (("pessoas", {"pessoas": [*VIVOS, *pessoas]}), ("documentos", {"documentos": []}), ("lugares", {"lugares": lugares}), ("familia", familia)):
            (self.pasta / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), "utf-8")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            mapa_kml.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Mapa(Base):
    NS = "{http://www.opengis.net/kml/2.2}"

    def test_guarda_o_mapa_que_a_pessoa_mexeu(self):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), (1950, "ipe")))
        destino = self.pasta / "lugares.kml"
        destino.write_text("pontos da Rita", "utf-8")
        self.assertIn("lugares-antes-1.kml", self.roda("--saida", str(destino)))
        self.assertEqual((self.pasta / "lugares-antes-1.kml").read_text("utf-8"), "pontos da Rita")
        self.roda("--saida", str(destino))
        self.assertFalse((self.pasta / "lugares-antes-2.kml").exists())

    def pontos(self, *args):
        """{nome do ponto: (coordenadas, descrição)}, lido como o Google Earth lê."""
        self.saiu = self.roda("--saida", str(self.pasta / "x.kml"), *args)
        xml = (self.pasta / "x.kml").read_text("utf-8")
        self.assertNotRegex(xml, "Zelda|Zeno|Zilá|Ximbica")
        return {p.findtext(f"{self.NS}name"): (p.findtext(f"{self.NS}Point/{self.NS}coordinates"), p.findtext(f"{self.NS}description")) for p in ElementTree.fromstring(xml).iter(f"{self.NS}Placemark")}

    def test_um_ponto_por_lugar_com_a_longitude_antes(self):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), (1950, "cedro")), gente(8, "Simão Jatobá", (1850, "ipe"), (1910, "ipe")))
        p = self.pontos()
        self.assertEqual(p["Vila do Ipê, Bahia"], ("-38.5,-12.97", "Simão Jatobá, nasceu em 1850\nBento Jatobá, nasceu em 1880\nSimão Jatobá, morreu em 1910"))
        self.assertEqual(list(p), ["Vila do Ipê, Bahia"])
        self.assertIn("Sem lat e lon em lugares.json, ficaram fora do mapa: Cedro.", self.saiu)

    def test_sem_nomes(self):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), (1950, "ipe")), titulo="Família Jatobá")
        self.assertEqual(self.pontos("--sem-nomes")["Vila do Ipê, Bahia"][1], "Nascimentos: 1. Mortes: 1.")
        self.assertNotIn("Jatobá", (self.pasta / "x.kml").read_text("utf-8"))

    def test_letra_que_quebra_o_xml(self):
        self.grava(gente(4, "Bento <Jatobá> & Cia\x0b", ("1880", "ipe"), 1950))
        self.assertIn("Bento <Jatobá> & Cia, nasceu", self.pontos()["Vila do Ipê, Bahia"][1])

    def test_ponto_estranho_fica_fora(self):
        for ruim in ({}, {"lat": None, "lon": 1}, {"lat": "x", "lon": "y"}, {"lat": 0, "lon": 0}, {"lat": 91, "lon": 1}, {"lat": True, "lon": None}):
            self.assertIsNone(mapa_kml.ponto(ruim), ruim)
        self.assertEqual(mapa_kml.ponto({"lat": "-12,5", "lon": "-38"}), (-12.5, -38))

    def test_so_grava_onde_pedem(self):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), 1950))
        for args in ((), ("--saida", str(self.pasta / "pessoas.json"))):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.roda(*args)
        self.assertIn("Bento", (self.pasta / "pessoas.json").read_text("utf-8"))
        self.grava(gente(4, "Bento Jatobá", (1880, "cedro"), 1950))
        self.assertIn("não gravei nada", self.roda("--saida", str(self.pasta / "y.kml")))
        self.assertFalse((self.pasta / "y.kml").exists())

if __name__ == "__main__":
    unittest.main()
