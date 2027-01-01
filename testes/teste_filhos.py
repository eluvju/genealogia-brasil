"""filhos.py: os buracos entre os irmãos. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import filhos  # noqa: E402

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
            filhos.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


def irmao(nome, ano, morte=1960):
    return {"nome": nome, "nasc": {"texto": str(ano), "ano": ano}, "morte": {"texto": str(morte), "ano": morte}}


class Filhos(Base):
    def casal(self, *irmaos, mae=None, **mais):
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), 1950, irmaos=list(irmaos)), gente(8, "Simão Jatobá", 1850, 1920), mae or gente(9, "Rita Curió", 1856, 1925), **mais)

    def test_o_buraco_entre_dois_irmaos(self):
        self.casal(irmao("Luzia Jatobá", 1878), irmao("Anna Jatobá", 1888))
        s = self.roda()
        self.assertIn("Simão Jatobá e Rita Curió", s)
        self.assertRegex(s, r"procure de 1881 a 1887, entre Bento Jatobá e Anna Jatobá")
        self.assertIn("É conta, e não prova", s)

    def test_para_quando_a_mae_morre(self):
        self.casal(irmao("Luzia Jatobá", 1878), irmao("Anna Jatobá", 1882), mae=gente(9, "Rita Curió", 1856, 1883))
        self.assertNotIn("depois de Anna", self.roda("--pessoa", "Rita Curió"))

    def test_morte_com_limite_de_data(self):
        irmaos = irmao("Luzia Jatobá", 1878), irmao("Anna Jatobá", 1882)
        for morte, quer in (("depois de 1883", "procure de 1883 a 1894, depois de Anna"), ("depois de 1887", "procure de 1883 a 1894, depois de Anna"), ("entre 1883 e 1890", "procure de 1883 a 1890, depois de Anna")):
            with self.subTest(morte=morte):
                self.casal(*irmaos, mae=gente(9, "Rita Curió", 1856, morte))
                self.assertIn(quer, self.roda("--pessoa", "Rita Curió"))
        self.casal(*irmaos, mae=gente(9, "Rita Curió", 1856, "antes de 1884"))
        self.assertNotIn("depois de Anna", self.roda("--pessoa", "Rita Curió"))
        # sem outra data, vai até o ano em que os dois ainda viviam
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), 1950, irmaos=list(irmaos)), gente(8, "Simão Jatobá", 1850, "depois de 1889"), gente(9, "Rita Curió", None, "depois de 1887"))
        self.assertIn("procure de 1883 a 1887, depois de Anna", self.roda("--pessoa", "Rita Curió"))

    def test_buraco_menor_so_quando_se_pede(self):
        self.casal(irmao("Luzia Jatobá", 1877), irmao("Anna Jatobá", 1882), mae=gente(9, "Rita Curió", 1856, 1883))
        self.assertNotIn("entre Luzia", self.roda("--pessoa", "Rita Curió"))
        self.assertRegex(self.roda("--pessoa", "Rita Curió", "--buraco", "3"), "entre Luzia Jatobá e Bento Jatobá")

    def test_irmao_vivo_nao_aparece(self):
        self.casal(irmao("Anna Jatobá", 1888), {"nome": "Zilá Ximbica", "vivo": True})
        self.roda()


if __name__ == "__main__":
    unittest.main()
