"""viagem.py: a folha do que procurar em cada cidade. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import viagem  # noqa: E402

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
            viagem.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Viagem(Base):
    def setUp(self):
        super().setUp()
        self.grava(gente(4, "Bento Jatobá", (1895, "cedro"), (1950, "cedro")), gente(5, "Rita Curió", (1897, "ipe"), (1960, "cedro")), gente(8, "Simão Jatobá", (1850, "cedro"), (1910, "ipe")), gente(16, "Gaspar Jatobá", (1820, "porto"), (1880, "porto")))

    def parte(self, texto, titulo):
        return texto.split(titulo)[1].split("\n\n")[0]

    def test_as_cidades(self):
        r = self.roda()
        self.assertIn("Cedro (Minas Gerais): 4 papéis para procurar", r)
        self.assertIn("2 pessoas morreram lá", r)

    def test_cartorio_e_igreja_pela_data(self):
        r = self.roda("cedro")
        cartorio, igreja = self.parte(r, "REGISTRO CIVIL"), self.parte(r, "NA IGREJA")
        self.assertIn("Registro de nascimento de Bento Jatobá (1895)", cartorio)
        self.assertIn("Batismo de Simão Jatobá (1850)", igreja)
        self.assertNotIn("Simão Jatobá (1850)", cartorio)

    def test_cemiterio(self):
        r = self.parte(self.roda("Cedro"), "NO CEMITÉRIO")
        self.assertLess(r.index("Bento Jatobá, 1950"), r.index("Rita Curió, 1960"))
        self.assertNotIn("Simão", r)

    def test_lugar_que_e_palpite_vem_dito(self):
        casamentos = [x for c in ("cedro", "ipe") for x in self.roda(c).splitlines() if "Casamento de Bento" in x]
        self.assertTrue(casamentos)
        self.assertTrue(all("O lugar é palpite" in x for x in casamentos))

    def test_fora_do_brasil_nao_fala_de_1889(self):
        r = self.roda("Porto")
        self.assertIn("NO ARQUIVO, NO CARTÓRIO OU NA IGREJA", r)
        self.assertNotIn("1889", r)

    def test_cidade_que_nao_esta(self):
        with self.assertRaises(SystemExit) as e:
            self.roda("Atlântida")
        self.assertIn("Cedro", str(e.exception))

    def test_pedaco_do_nome(self):
        self.assertIn("Vila do Ipê, Bahia", self.roda("ipê"))

if __name__ == "__main__":
    unittest.main()
