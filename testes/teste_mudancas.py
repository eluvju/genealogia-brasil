"""mudancas.py: por onde a família passou. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import mudancas  # noqa: E402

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
            mudancas.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Mudancas(Base):
    def test_o_nascimento_do_filho_aperta_a_mudanca(self):
        self.grava(gente(4, "Bento Jatobá", (1885, "cedro"), 1950), gente(9, "Rita Curió", (1860, "ipe"), (1920, "cedro")))
        s = self.roda("--pessoa", "Rita Curió")
        self.assertIn("mudou entre 1860 e 1885", s)
        self.assertIn("nasceu Bento Jatobá", s)

    def test_a_chegada_ao_brasil(self):
        self.grava(gente(4, "Bento Jatobá", (1885, "ipe"), 1950), gente(8, "Simão Jatobá", (1855, "porto"), (1910, "ipe")))
        s = self.roda()
        self.assertRegex(s, "(?s)Simão Jatobá.*1855.*(1885|1910)")
        self.assertRegex(s.lower(), "chegaram ao brasil: 1")

    def test_quem_nunca_mudou_nao_entra(self):
        self.grava(gente(4, "Bento Jatobá", (1885, "ipe"), (1950, "ipe")))
        self.assertNotIn("Bento", self.roda())

    def test_ninguem_muda_depois_de_morto(self):
        inventario = {"ano": 1903, "texto": "Inventário aberto.", "lugar": "cedro"}
        venda = {"ano": 1905, "texto": "O sítio é vendido.", "lugar": "cedro"}
        self.grava(gente(8, "Simão Jatobá", (1850, "ipe"), (1901, "ipe"), fatos=[inventario, venda]))
        self.assertNotIn("Simão", self.roda())
        self.assertNotIn("mudou", self.roda("--pessoa", "Simão Jatobá"))
        self.grava(gente(8, "Simão Jatobá", (1850, "ipe"), None, fatos=[inventario]))
        self.assertNotIn("Simão", self.roda(), "sem a data da morte, o inventário também não é parada")

    def test_filho_que_nasceu_depois_da_morte_do_pai(self):
        self.grava(gente(4, "Bento Jatobá", (1902, "cedro"), 1950), gente(8, "Simão Jatobá", (1850, "ipe"), ("05/11/1901", "ipe")), gente(9, "Rita Curió", (1870, "ipe"), (1940, "cedro")))
        s = self.roda()
        self.assertIn("Rita Curió", s)
        self.assertNotIn("Simão", s)

    def test_a_morte_em_outro_lugar_continua_valendo(self):
        casou = {"ano": 1901, "data": "10/02/1901", "texto": "Casa com Rita Curió.", "lugar": "ipe"}
        self.grava(gente(8, "Simão Jatobá", (1850, "ipe"), (1901, "cedro"), fatos=[casou]))
        s = self.roda("--pessoa", "Simão Jatobá")
        self.assertIn("mudou em 1901", s)
        self.assertLess(s.index("casa com"), s.index("morreu"))

    def test_o_papel_do_dia_seguinte_ainda_diz_onde_morreu(self):
        self.grava(gente(8, "Simão Jatobá", (1850, "ipe"), "31/12/1901"))
        papel = {"slug": "o", "titulo": "Óbito de Simão", "tipo": "óbito", "ano": 1902, "data": "01/01/1902", "lugar": "cedro", "papeis": [{"pos": 8, "papel": "o falecido"}]}
        (self.pasta / "documentos.json").write_text(json.dumps({"documentos": [papel]}), "utf-8")
        self.assertIn("mudou entre 1850 e 1901", self.roda("--pessoa", "Simão Jatobá"))


if __name__ == "__main__":
    unittest.main()
