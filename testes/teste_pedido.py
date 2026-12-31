"""pedido.py: o e-mail para o cartório e para a igreja, com o que falta na árvore. A família é inventada."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import pedido  # noqa: E402

HOJE = 2026


def gente(pos, nome, anos="", nivel="provado", **mais):
    return {"pos": pos, "nome": nome, "anos": anos, "nivel": nivel, **mais}


LUGARES = [{"slug": "cedro", "nome": "Cedro", "regiao": "Minas Gerais"}, {"slug": "porto", "nome": "Porto", "regiao": "Portugal"}]
FAMILIA = [gente(1, "Clara Jatobá", vivo=True), gente(2, "Davi Jatobá", "1950", vivo=True),
           gente(4, "Bento Jatobá Filho", "1900 a 1960", sexo="M", outros_nomes=["Bento Jatubá"], nasc={"ano": 1900, "lugar": "cedro"}, morte={"ano": 1960, "lugar": "cedro"}),
           gente(5, "Rita Curió", "1905 a 1970", sexo="F", nasc={"ano": 1905, "lugar": "cedro"}, morte={"ano": 1970, "lugar": "cedro"}, fatos=[{"ano": 1925, "texto": "Casa com Bento Jatobá.", "lugar": "cedro"}]),
           gente(8, "Bento Jatobá", "1860 a 1930", sexo="M", nasc={"ano": 1860, "lugar": "cedro"}, morte={"ano": 1930, "lugar": "cedro"}), gente(9, "Joana Bem-te-vi", "1865 a 1940", sexo="F", nasc={"ano": 1865, "lugar": "porto"}, morte={"ano": 1940})]


class Pedido(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def roda(self, *args, pessoas=FAMILIA, docs=()):
        for nome, dados in (("pessoas", pessoas), ("documentos", list(docs)), ("lugares", LUGARES)):
            (self.pasta / f"{nome}.json").write_text(json.dumps({nome: dados}, ensure_ascii=False), "utf-8")
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            pedido.main(["--dados", str(self.pasta), *args], HOJE)
        return s.getvalue()

    def cartas(self, *args, **mais):
        """{"cartório": texto, "igreja": texto}"""
        r = {}
        for bloco in self.roda(*args, **mais).split("===== ")[1:]:
            cabeca, corpo = bloco.split(" =====", 1)
            r[cabeca.split(", ")[1]] = corpo
        return r

    def test_o_grau_de_parentesco(self):
        self.assertEqual([pedido.grau(p) for p in (2, 5, 8, 15, 16, 63)], ["filho(a)", "neto(a)", "bisneto(a)", "bisneto(a)", "trineto(a)", "tetraneto(a)"])
        self.assertIn("Sou neto(a) de Bento Jatobá Filho", self.cartas("--pessoa", "Bento Jatobá Filho")["cartório"])

    def test_antes_de_1889_vai_para_a_igreja(self):
        c = self.cartas("--lugar", "cedro", "--quantos", "9")
        self.assertIn("Batismo de Bento Jatobá, em 1860", c["igreja"])
        self.assertNotIn("1860", c["cartório"].split("ANTES DE MANDAR")[0])
        self.assertIn("Nascimento de Bento Jatobá Filho, filho de Bento Jatobá e Joana Bem-te-vi, em 1900", c["cartório"])

    def test_intervalo_que_cruza_1889_se_divide(self):
        c = self.cartas("--pessoa", "Joana Bem-te-vi", pessoas=[{**x, "nasc": {"ano": 1893, "lugar": "cedro"}, "anos": "1893 a 1960"} if x["pos"] == 4 else {**x, "anos": x["anos"].replace("1860", "1855")} if x["pos"] == 8 else x for x in FAMILIA])
        self.assertIn("entre 1879 e 1888", c["igreja"])
        self.assertIn("entre 1889 e 1894", c["cartório"])

    def test_palpite_de_fora_do_brasil_nao_vira_pedido_daqui(self):
        t = self.roda("--pessoa", "Joana Bem-te-vi")  # a noiva é do Porto e o filho nasceu em Cedro
        self.assertIn("===== Cedro", t)
        self.assertNotIn("===== Porto", t)

    def test_outra_grafia_entra(self):
        self.assertIn("O nome também aparece como Bento Jatubá", self.cartas("--lugar", "cedro")["cartório"])

    def test_filho_nao_e_nome_de_familia(self):
        self.assertIn("registros da família Jatobá", self.cartas("--lugar", "cedro", "--pessoa", "Bento Jatobá Filho")["cartório"])

    def test_gente_viva_nao_entra(self):
        for args in ((), ("--lugar", "cedro", "--quantos", "9")):
            t = self.roda(*args)
            self.assertNotIn("Clara", t)
            self.assertNotIn("Davi", t)

    def test_papel_que_ja_esta_em_casa_nao_e_pedido(self):
        doc = {"slug": "n", "titulo": "Óbito de Bento", "tipo": "óbito", "ano": 1960, "lido": "foto", "papeis": [{"pos": 4, "papel": "o falecido"}]}
        self.assertIn("Óbito de Bento Jatobá Filho", self.cartas("--lugar", "cedro", "--quantos", "9")["cartório"])
        self.assertNotIn("Óbito de Bento Jatobá Filho", self.cartas("--lugar", "cedro", "--quantos", "9", docs=[doc])["cartório"])

    def test_quantos_e_pular(self):
        todos = self.cartas("--lugar", "cedro", "--quantos", "9")["cartório"].count(".\n")
        c = self.cartas("--lugar", "cedro", "--quantos", "2")["cartório"]
        self.assertIn("\n2. ", c)
        self.assertNotIn("\n3. ", c)
        self.assertIn("Mande em outro e-mail", c)
        self.assertNotEqual(c, self.cartas("--lugar", "cedro", "--quantos", "2", "--pular", "2")["cartório"])
        self.assertGreater(todos, 2)

    def test_o_que_nao_da_para_pedir_diz_por_que(self):
        t = self.roda()
        self.assertIn("Nascimento ou batismo de Joana Bem-te-vi: fora do Brasil", t)
        self.assertIn("Óbito de Joana Bem-te-vi: falta o lugar", t)

    def test_nao_poe_dado_de_quem_pede(self):
        self.assertIn("[seu nome]", self.cartas("--lugar", "cedro")["cartório"])

    def test_lugar_ou_pessoa_que_nao_ha(self):
        for args in (("--lugar", "Marte"), ("--pessoa", "Pedro Ipê"), ("--pessoa", "Davi Jatobá")):
            with self.assertRaises(SystemExit):
                self.roda(*args)


if __name__ == "__main__":
    unittest.main()
