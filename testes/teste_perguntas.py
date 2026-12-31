"""perguntas.py: a mensagem para o parente mais velho. As famílias são inventadas."""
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
import perguntas  # noqa: E402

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
            perguntas.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Perguntas(Base):
    def setUp(self):
        super().setUp()
        self.grava(gente(4, "Bento Jatobá", (1880, "ipe"), (1950, "ipe"), sexo="M"), gente(5, "Rita Curió", 1885, 1960, sexo="F"), gente(8, "Simão Jatobá", 1850, 1910, sexo="M", nivel="familia"),
                   gente(6, "Tomé Ipê", 1880, 1950, sexo="M"), gente(12, "Gaspar Ipê", 1850, 1910, sexo="M"), gente(13, "Joana Sabiá", 1855, 1915, sexo="F"))

    def mensagem(self, *args):
        return self.roda(*args).split("-" * 40)

    def test_nao_entrega_o_palpite(self):
        carta, para_voce = self.mensagem()
        self.assertIn("Como se chamavam os pais de Bento Jatobá?", carta)
        self.assertNotRegex(carta, "o pai de Bento Jatobá está como")
        self.assertIn("o pai de Bento Jatobá está como Simão Jatobá, sem papel", para_voce)

    def test_nao_pergunta_o_que_ja_esta_provado(self):
        self.assertNotIn("pais de Tomé Ipê", self.roda("--quantas", "99"))

    def test_um_lado_so(self):
        self.assertNotRegex(self.roda("--lado", "mae", "--quantas", "99"), "Bento|Rita|Simão")
        self.assertNotRegex(self.roda("--lado", "pai", "--quantas", "99"), "Tomé|Gaspar|Joana")

    def test_mistura_os_assuntos_e_nao_repete(self):
        todas = [t for t, _ in perguntas.perguntas(faltam.Arvore(self.pasta, HOJE))]
        self.assertEqual(len(todas), len(set(todas)))
        self.assertEqual(sum("Como se cham" in t for t in todas[:5]), 3)
        self.assertIn("registrado depois de grande", todas[4])

    def test_pular_continua_de_onde_parou(self):
        def lista(*a):
            return [x.split(". ", 1)[1] for x in self.mensagem(*a)[0].splitlines() if x[:1].isdigit()]
        self.assertEqual(lista("--quantas", "6"), lista("--quantas", "3") + lista("--quantas", "3", "--pular", "3"))
        with self.assertRaises(SystemExit):
            self.roda("--pular", "999")

    def test_o_nome_de_quem_recebe(self):
        self.assertTrue(self.roda("--para", "tia Olívia").startswith("Oi, tia Olívia!"))

    def test_longe_demais_ninguem_lembra(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(64, "Caio Jatobá", 1700, 1760))
        self.assertNotIn("Caio", self.roda("--quantas", "99"))

    def test_so_gente_viva_faz_as_perguntas_gerais(self):
        self.grava()
        self.assertIn("Quem guarda as certidões", self.roda())

if __name__ == "__main__":
    unittest.main()
