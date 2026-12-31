"""sobrenomes.py: os sobrenomes e o mais antigo de cada um. As famílias são inventadas."""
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
import sobrenomes  # noqa: E402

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
            sobrenomes.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Sobrenomes(Base):
    def test_junta_grafias_e_acha_o_mais_antigo(self):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), 1950), gente(5, "Rita Curió", 1885, 1960), gente(8, "Simão Jathobá", (1850, "cedro"), 1910), gente(16, "Gaspar Jatobá", None, 1870))
        r = {x["nome"]: x for x in sobrenomes.sobrenomes(faltam.Arvore(self.pasta, HOJE))}
        self.assertEqual((r["Jatobá"]["pessoas"], r["Jatobá"]["formas"], r["Jatobá"]["antigo"]), ([4, 8, 16], ["Jathobá"], 8))
        s = self.roda()
        self.assertIn("Jatobá: 3 pessoas, do lado do pai. Também Jathobá", s)
        self.assertIn("mais antigo: Simão Jathobá, nasceu em 1850, Cedro.", s)
        self.assertIn("só: Rita Curió, nasceu em 1885.", s)
        self.assertLess(s.index("Jatobá:"), s.index("Curió:"))

    def test_sem_data_vale_quem_esta_mais_acima(self):
        self.grava(gente(4, "Bento Jatobá", None, None, anos="falecido"), gente(8, "Simão Jatobá", 1850, 1910), gente(9, "Ana Ipê", 1855, 1915), gente(18, "Tomé Ipê", None, None), gente(36, "Davi Ipê", 1790, None))
        r = {x["nome"]: x["antigo"] for x in sobrenomes.sobrenomes(faltam.Arvore(self.pasta, HOJE))}
        self.assertEqual((r["Jatobá"], r["Ipê"]), (8, 36))

    def test_dos_dois_lados_uma_vez_cada_pessoa_e_sobrenome_comum(self):
        self.grava(gente(4, "Bento da Silva", 1880, 1950), gente(6, "Tomé Silva Filho", 1882, 1940), gente(8, "Simão Silva", 1850, 1910), gente(12, "Simão Silva", 1850, 1910, mesmo_que=8))
        s = self.roda()
        self.assertIn("Silva: 3 pessoas, dos dois lados", s)
        self.assertIn("muito comum", s)

    def test_sem_ninguem_e_com_limite(self):
        self.grava()
        self.assertIn("ainda não há antepassado", self.roda())
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(5, "Rita Curió", 1885, 1960))
        self.assertIn("e mais 1. Para ver: --quantos 2", self.roda("--quantos", "1"))

if __name__ == "__main__":
    unittest.main()
