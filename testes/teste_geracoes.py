"""geracoes.py: o placar e onde cada linha para. As famílias são inventadas."""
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
import geracoes  # noqa: E402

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
            geracoes.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Geracoes(Base):
    def placar(self):
        return [(x["nomes"], x["firmes"], x["total"]) for x in geracoes.placar(faltam.Arvore(self.pasta, HOJE))]

    def paradas(self):
        return dict(geracoes.paradas(faltam.Arvore(self.pasta, HOJE)))

    def test_conta_por_geracao(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(5, "Rita Curió", 1885, 1960, nivel="pista"), gente(8, "Simão Jatobá", 1850, 1910))
        self.assertEqual(self.placar(), [(2, 2, 2), (2, 1, 4), (1, 1, 8)])
        self.assertEqual(self.paradas(), {3: ["o pai", "a mãe"], 4: ["a mãe"], 5: ["o pai", "a mãe"], 8: ["o pai", "a mãe"]})

    def test_viva_entra_sem_nome(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950))
        self.assertIn("a mãe de uma pessoa viva", self.roda())

    def test_quem_a_familia_pediu_para_nao_pesquisar_nao_falta(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(5, "Rita Curió", 1885, 1960), gente(9, "Joana Sabiá", 1855, 1915), fora=[8])
        self.assertEqual(self.placar()[2], (1, 1, 7))
        self.assertNotIn(4, self.paradas())
        self.assertIn("e 1 que a família pediu para não pesquisar", self.roda())

    def test_a_mesma_pessoa_em_dois_ramos_preenche_os_dois(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(6, "Tomé Jatobá", 1882, 1940), gente(8, "Simão Jatobá", 1850, 1910), gente(16, "Gaspar Jatobá", 1820, 1880), gente(12, "Simão Jatobá", 1850, 1910, mesmo_que=8))
        self.assertEqual([x[0] for x in self.placar()], [2, 2, 2, 2])
        self.assertNotIn(12, self.paradas())  # a linha para na posição principal

    def test_completa_ate(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(5, "Rita Curió", 1885, 1960), gente(6, "Tomé Ipê", 1880, 1950), gente(7, "Clara Angico", 1885, 1960), gente(8, "Simão Jatobá", 1850, 1910))
        self.assertIn("Completa até os avós.", self.roda())
        self.assertIn("e mais", self.roda("--quantos", "2"))

    def test_so_a_primeira_pessoa(self):
        (self.pasta / "pessoas.json").write_text(json.dumps({"pessoas": VIVOS[:1]}), "utf-8")
        self.assertIn("Comece pelos pais", self.roda())

if __name__ == "__main__":
    unittest.main()
