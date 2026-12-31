"""naquele_ano.py: quem estava vivo em um ano. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import faltam  # noqa: E402
import naquele_ano  # noqa: E402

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
        lugares = [{"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia"}, {"slug": "cedro", "nome": "Cedro", "regiao": "Minas Gerais"}, {"slug": "porto", "nome": "Porto", "regiao": "Portugal"}]
        for nome, dados in (("pessoas", {"pessoas": [*VIVOS, *pessoas]}), ("documentos", {"documentos": []}), ("lugares", {"lugares": lugares}), ("familia", familia)):
            (self.pasta / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), "utf-8")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            naquele_ano.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class NaqueleAno(Base):
    def setUp(self):
        super().setUp()
        self.grava(gente(4, "Bento Jatobá", (1850, "ipe"), (1910, "cedro"), sexo="M", fatos=[{"ano": 1875, "data": None, "texto": "Casa com Rita Curió.", "lugar": "cedro"}],
                         irmaos=[{"nome": "Tomé Jatobá", "sexo": "M", "anos": "1855 a 1920"}, {"nome": "Zoraide Ximbica", "vivo": True}, {"nome": "Zulu Ximbica", "anos": "1950"}, {"nome": "Zeca Ximbica"}]),
                   gente(5, "Rita Curió", "cerca de 1856", None, sexo="F"), gente(8, "Simão Jatobá", None, 1860))

    def grupos(self, ano):
        return {c: [x["nome"] for x in naquele_ano.familia_em(faltam.Arvore(self.pasta, HOJE), ano) if x["certeza"] == c] for c in ("sim", "talvez")}

    def test_quem_estava_vivo(self):
        self.assertEqual(self.grupos(1876), {"sim": ["Bento Jatobá", "Tomé Jatobá"], "talvez": ["Rita Curió"]})
        self.assertEqual(self.grupos(1840)["sim"], [])
        self.assertEqual(self.grupos(1915), {"sim": ["Tomé Jatobá"], "talvez": ["Rita Curió"]})
        self.assertNotIn("Rita Curió", self.grupos(1970)["talvez"])  # teria mais de 100 anos

    def test_idade_estado_e_lugar(self):
        r = self.roda("1876")
        self.assertIn("Bento Jatobá: 25 ou 26 anos, já era casado, em Cedro (1875 e 1910)", r)
        self.assertIn("Rita Curió: uns 20 anos", r)
        self.assertIn("Tomé Jatobá: irmão de Bento Jatobá, 20 ou 21 anos", r)
        self.assertIn("entre Vila do Ipê (1850) e Cedro (1875)", self.roda("1870"))
        self.assertNotIn("casar", self.roda("1855"))  # criança

    def test_so_um_lugar(self):
        self.assertIn("Bento", self.roda("1870", "--lugar", "vila do ipe"))
        self.assertNotIn("Bento", self.roda("1890", "--lugar", "Bahia"))

    def test_a_data_tem_limites(self):
        faz = naquele_ano.vivo_em
        nada = (None, None, False)
        self.assertEqual(faz((1850, 1850, False), (None, 1907, True), 1900), "talvez")  # "antes de 1907"
        self.assertEqual(faz((1850, 1850, False), (None, 1907, True), 1908), "")
        self.assertEqual(faz((1845, 1855, True), (1900, 1900, False), 1850), "talvez")
        self.assertEqual(faz(nada, nada, 1880, [1870, 1890]), "sim")
        self.assertEqual(faz(nada, nada, 1880), "")

    def test_ano_impossivel(self):
        for ano in ("2050", "12"):
            with self.assertRaises(SystemExit):
                self.roda(ano)

    def test_ninguem(self):
        self.assertIn("Ninguém que se saiba", self.roda("1500"))


class Inventario(Base):
    def test_inventario_nao_e_sinal_de_vida(self):
        self.grava(gente(8, "Simão Jatobá", 1830, sexo="M", fatos=[{"ano": 1860, "data": None, "texto": "Nasce o filho."}, {"ano": 1890, "data": None, "texto": "Inventário aberto."}]))
        r = {x["nome"]: x["certeza"] for x in naquele_ano.familia_em(faltam.Arvore(self.pasta, HOJE), 1880)}
        self.assertNotEqual(r.get("Simão Jatobá"), "sim")


if __name__ == "__main__":
    unittest.main()
