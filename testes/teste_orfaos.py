"""orfaos.py: quem morreu com filho menor. As famílias são inventadas."""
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
import orfaos  # noqa: E402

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
            orfaos.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Orfaos(Base):
    def acha(self):
        return [(x["pos"], [(q, idade) for q, idade, _ in x["filhos"]]) for x in orfaos.orfaos(faltam.Arvore(self.pasta, HOJE))]

    def test_pai_que_morreu_com_filho_menor(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(8, "Simão Jatobá", 1850, (1889, "ipe")), gente(9, "Ana Ipê", 1855, 1901))
        self.assertEqual(self.acha(), [(8, [(4, 9)])], "a mãe morreu quando ele já tinha 21")
        s = self.roda()
        self.assertIn("Simão Jatobá, morte em 1889, Vila do Ipê", s)
        self.assertIn("Bento Jatobá tinha 9 anos", s)
        self.assertIn("de 1889 em diante", s)
        self.assertNotIn("1831 a lei", s)

    def test_nasceu_depois_da_morte_do_pai_e_quem_morreu_antes_nao_herda(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(8, "Simão Jatobá", 1850, 1879), gente(5, "Rita Curió", 1885, 1888), gente(10, "Tomé Curió", 1850, 1890))
        self.assertEqual(self.acha(), [(8, [(4, 0)])])
        self.assertIn("tinha menos de 1 ano", self.roda())

    def test_data_em_duvida_e_papel_que_ja_esta_em_casa(self):
        self.grava(gente(4, "Bento Jatobá", None, 1950, anos="cerca de 1820, morreu em 1890"), gente(8, "Simão Jatobá", None, 1828))
        (self.pasta / "documentos.json").write_text(json.dumps({"documentos": [{"slug": "i", "titulo": "Inventário de 1828", "tipo": "inventário", "papeis": [{"pos": 8, "papel": "o inventariado"}]}]}), "utf-8")
        s = self.roda()
        self.assertIn("mais ou menos 8 anos", s)
        self.assertIn("já na árvore: Inventário de 1828", s)
        self.assertIn("Antes de 31/10/1831 a lei era outra", s)

    def test_filho_vivo_nao_aparece(self):
        self.grava(gente(4, "Bento Jatobá", 1930, 1965))  # o filho, vivo, tinha 5 anos
        self.assertEqual(self.acha(), [])
        self.assertIn("ninguém perdeu", self.roda())

    def test_a_mesma_pessoa_em_dois_ramos_conta_uma_vez(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(8, "Simão Jatobá", 1850, 1889), gente(6, "Tomé Jatobá", 1885, 1940), gente(12, "Simão Jatobá", 1850, 1889, mesmo_que=8))
        self.assertEqual(self.acha(), [(8, [(6, 4), (4, 9)])])

if __name__ == "__main__":
    unittest.main()
