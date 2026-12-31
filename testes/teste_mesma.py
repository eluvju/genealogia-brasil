"""mesma.py: dois registros lado a lado. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import comparar  # noqa: E402
import mesma  # noqa: E402

HOJE = 2026


def gente(pos, nome, anos="", **mais):
    return {"pos": pos, "nome": nome, "anos": anos, "nivel": "provado", **mais}


def ve(a, b):
    return mesma.compara(mesma.digitado(a), mesma.digitado(b))


def contra(c):
    return " | ".join(t for _, t in c["nao"])


class Digitado(unittest.TestCase):
    def test_le_o_que_o_papel_diz(self):
        r = mesma.digitado("Bento Jatobá; nasceu 12/05/1850 em Vila do Ipê; pai: Simão Jatobá; mãe Rita Curió; casou em 1875 com Joana Sabiá; filho Tomé Jatobá 03/04/1880; viúvo em 1890; morreu antes de 1910; ofício lavrador")
        self.assertEqual((r["nasc"]["dia"], r["lugares"], r["pai"], r["mae"]), ("12/05/1850", ["Vila do Ipê"], ["Simão Jatobá"], ["Rita Curió"]))
        self.assertEqual([(c["nomes"], c["ano"]) for c in r["conjuges"]], [(["Joana Sabiá"], 1875)])
        self.assertEqual([(f["nomes"], f["ano"]) for f in r["filhos"]], [(["Tomé Jatobá"], 1880)])
        self.assertEqual((r["estado"], r["morte"]["de"], r["morte"]["ate"], r["oficio"]), ([(1890, "viúvo")], None, 1910, "lavrador"))

    def test_idade_vira_nascimento_aproximado(self):
        n = mesma.digitado("Bento Jatobá; idade 30 em 1880")["nasc"]
        self.assertEqual((n["de"], n["ate"]), (1845, 1855))

    def test_viuvo_de_alguem(self):
        r = mesma.digitado("Rita Curió; viúva de Bento Jatobá em 1890")
        self.assertEqual((r["sexo"], r["conjuges"][0]["nomes"], r["conjuges"][0]["ano"], r["estado"]), ("F", ["Bento Jatobá"], None, [(1890, "viúvo")]))

    def test_o_que_nao_entende_ele_diz(self):
        for texto in ("Bento Jatobá; xis 1850", "; nasceu 1850", "Bento Jatobá; nasceu ontem"):
            with self.assertRaises(SystemExit, msg=texto):
                mesma.digitado(texto)


class Veredito(unittest.TestCase):
    def test_nome_e_ano_nao_juntam(self):
        self.assertEqual(ve("Manoel da Silva; nasceu 1850", "Manuel da Silva; nasceu 1851")["veredito"], "nome")
        self.assertEqual(ve("Bento Jatobá; nasceu 1850", "Bento Jathobá; nasceu 1851")["veredito"], "nome")

    def test_dois_dados_raros_indicam(self):
        self.assertEqual(ve("Bento Jatobá; casou 1875 com Joana Sabiá", "Bento Jathobá; viúvo de Joanna Sabiá em 1890")["veredito"], "indica")
        self.assertEqual(ve("Manoel da Silva; nasceu 1850; casou 1875 com Joana Sabiá; pai João Curió; mãe Ana Ipê", "Manuel da Silva; nasceu 1852; casado com Joana Sabiá em 1880; pai João Curió; mãe Ana Ipê")["veredito"], "indica")

    def test_nome_comum_e_um_dado_raro_ainda_e_pouco(self):
        self.assertEqual(ve("Manoel da Silva; casou 1875 com Joana Sabiá", "Manuel da Silva; viúvo de Joana Sabiá em 1890")["veredito"], "pode")

    def test_a_vida_de_um_nao_cabe_na_do_outro(self):
        for a, b, diz in (
            ("Bento Jatobá; morreu 1890", "Bento Jatobá; nasceu 1895", "antes de B nascer"),
            ("Bento Jatobá; morreu 1890", "Bento Jatobá; casou 1895 com Rita Curió", "B casou com Rita Curió em 1895"),
            ("Bento Jatobá; casou 1870 com Rita Curió", "Bento Jatobá; solteiro em 1878", "ainda era solteiro em 1878"),
            ("Bento Jatobá; viúvo em 1870", "Bento Jatobá; solteiro em 1878", "A era viúvo em 1870"),
            ("Bento Jatobá; nasceu 1870", "Bento Jatobá; casou 1878 com Rita Curió", "no máximo 8 anos"),
            ("Rita Curió; sexo F; nasceu 1800", "Rita Curió; filho Tomé Ipê 1870", "pelo menos 70 anos"),
        ):
            for c in (ve(a, b), ve(b, a)):
                self.assertEqual(c["veredito"], "nao", a)
            self.assertIn(diz, contra(ve(a, b)))

    def test_data_aproximada_nao_derruba(self):
        self.assertNotEqual(ve("Bento Jatobá; nasceu cerca de 1865", "Bento Jatobá; casou 1874 com Rita Curió")["veredito"], "nao")
        self.assertNotEqual(ve("Bento Jatobá; morreu depois de 1890", "Bento Jatobá; casou 1895 com Rita Curió")["veredito"], "nao")

    def test_pai_pode_morrer_antes_do_filho_nascer(self):
        self.assertNotEqual(ve("Bento Jatobá; morreu 1890", "Bento Jatobá; filho Tomé Jatobá 1891")["veredito"], "nao")

    def test_dezesseis_anos_e_alerta_e_nao_prova(self):  # o caso de metodos/02-prova.md
        c = ve("Rosa Curió; nasceu 1840; casou 1860 com Bento Jatobá", "Rosa Curió; nasceu 1856; viúva de Bento Jatobá em 1901")
        self.assertEqual(c["veredito"], "briga")
        self.assertIn("16 anos entre os nascimentos", contra(c))

    def test_irmaos_com_o_mesmo_nome(self):
        c = ve("Bento Jatobá; nasceu 1850; pai Simão Jatobá; mãe Rita Curió", "Bento Jatobá; nasceu 1853; pai Simão Jatobá; mãe Rita Curió")
        self.assertEqual(c["veredito"], "briga")
        self.assertIn("dois irmãos", contra(c))

    def test_irmaos_com_idade_aproximada(self):
        c = ve("Bento Jatobá; idade 30 em 1880; pai Simão Jatobá; mãe Rita Curió", "Bento Jatobá; nasceu 1853; pai Simão Jatobá; mãe Rita Curió")
        self.assertNotEqual(c["veredito"], "indica")
        self.assertIn("dois irmãos", contra(c))

    def test_depois_de_nao_conta_como_falecido(self):
        self.assertTrue(mesma.pode_viver(mesma.digitado("Bento Jatobá; nasceu depois de 1900"), 2026))
        self.assertFalse(mesma.pode_viver(mesma.digitado("Bento Jatobá; nasceu 1850"), 2026))

    def test_outro_pai_e_outra_mae(self):
        self.assertEqual(ve("Bento Jatobá; pai Simão Jatobá", "Bento Jatobá; pai Gaspar Jatobá")["veredito"], "outra")
        self.assertIn("mesmo primeiro nome", contra(ve("Bento Jatobá; pai Simão Jatobá", "Bento Jatobá; pai Simão da Cruz")))

    def test_o_nome_da_mulher_muda(self):
        c = ve("Tomé Jatobá; mãe Rita Curió", "Tomé Jatobá; mãe Rita Maria de Jesus")
        self.assertFalse(c["nao"])
        self.assertTrue(ve("Rita Curió; casou 1870 com Bento Jatobá", "Rita Jatobá; viúva de Bento Jatobá em 1890")["sim"])

    def test_sobrenome_do_meio_diferente_pesa_contra(self):
        self.assertIn("sobrenome que o outro não tem", contra(ve("Bento Ipê Jatobá", "Bento Cedro Jatobá")))
        self.assertFalse(ve("Bento Ipê Jatobá", "Bento Jatobá")["nao"])

    def test_filho_no_nome(self):
        self.assertIn("\"Filho\"", contra(ve("Bento Jatobá", "Bento Jatobá Filho")))


class Papeis(unittest.TestCase):
    def resolve(self, a, b):
        a, b = mesma.digitado(a), mesma.digitado(b)
        return " | ".join(mesma.papeis(a, b, mesma.compara(a, b)))

    def test_o_segundo_casamento_diz_de_quem_era_viuvo(self):
        r = self.resolve("Bento Jatobá; casou 1892 com Clara Ipê", "Bento Jatobá; casou 1875 com Joana Sabiá")
        self.assertIn("O casamento com Clara Ipê, de 1892. Se diz \"viúvo de Joana Sabiá\"", r)

    def test_o_obito_do_irmao_mais_velho(self):
        r = self.resolve("Rita Curió; nasceu 1853; pai Gaspar Curió; mãe Ana Ipê", "Rita Curió; nasceu 1850; pai Gaspar Curió; mãe Ana Ipê")
        self.assertIn("O óbito de criança de Rita Curió (B), de 1850 a 1853", r)

    def test_sempre_ha_um_papel(self):
        self.assertTrue(self.resolve("Bento Jatobá; pai Simão Jatobá; mãe Rita Curió", "Bento Jatobá; pai Simão Jatobá; mãe Rita Curió"))


class NaArvore(unittest.TestCase):
    PESSOAS = [gente(1, "Zelda Ximbica", vivo=True), gente(2, "Zeno Ximbica", "1960", vivo=True), gente(3, "Zilá Ximbica", "1962", vivo=True),
               gente(4, "Bento Jatobá", "1880 a 1950", irmaos=[{"nome": "Bento Jatobá", "anos": "1877 a 1878"}]), gente(5, "Rita Curió", "1885 a 1960"),
               gente(8, "Simão Jatobá", "1850 a 1910", morte={"texto": "03/04/1910", "ano": 1910}), gente(9, "Joana Sabiá", "1855 a 1915"), gente(6, "Tomé Ipê", "1882 a 1940"), gente(7, "Clara Angico", "1890 a 1970"),
               gente(12, "Simão Jatobá", "1853 a 1910", morte={"texto": "03/04/1910", "ano": 1910}), gente(13, "Olívia Cedro", "1855 a 1915")]

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        for nome, dados in (("pessoas", self.PESSOAS), ("documentos", []), ("lugares", [])):
            (self.pasta / f"{nome}.json").write_text(json.dumps({nome: dados}, ensure_ascii=False), "utf-8")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            mesma.main([*args, "--dados", str(self.pasta)], HOJE)
        return s.getvalue()

    def test_acha_a_mesma_pessoa_em_dois_ramos(self):
        r = self.roda()
        self.assertIn("Simão Jatobá (1850 a 03/04/1910) [8]\n  Simão Jatobá (1853 a 03/04/1910) [12]\n     MUITA COISA BATE", r)
        self.assertIn("Mais 1 par tem o nome parecido", r)  # o irmão que morreu antes de o outro nascer
        self.assertIn("mesma.py 8 12 --dados", r)

    def test_o_par_que_a_familia_ja_separou_sai_da_lista(self):
        (self.pasta / "familia.json").write_text(json.dumps({"pessoas_distintas": [[8, 12]]}), "utf-8")
        self.assertIn("Ninguém que possa ser", self.roda())

    def test_nunca_mostra_gente_viva(self):
        for args in ([], ["Bento Jatobá"], ["8", "12"], ["4", "Bento Jatobá; casou 1905 com Rita Curió"]):
            self.assertNotRegex(self.roda(*args), "Zelda|Zeno|Zilá|Ximbica|Pessoa viva")
        for args in (["Zeno Ximbica"], ["2", "8"], ["8", "Zeno Ximbica; nasceu 1960"], ["8", "Zeno Ximbica; casou 1985 com Rita Curió"], ["8", "Zeno Ximbica; pai Simão Jatobá"]):
            with self.assertRaises(SystemExit, msg=str(args)):
                self.roda(*args)

    def test_nome_repetido_pede_para_escolher(self):
        with self.assertRaises(SystemExit) as e:
            self.roda("Simão Jatobá", "Bento Jatobá; nasceu 1880")
        self.assertIn("[12]", str(e.exception))
        self.assertIn("A VIDA DOS DOIS", self.roda("Simão Jatobá", "Simão Jatobá"))  # só há dois: são esses
        self.assertIn("[8]", self.roda("Simão Jatobá 1850", "Simão Jatobá; morreu 1910"))

    def test_pai_e_filho_na_arvore_sao_dois(self):
        a = comparar.Arvore(self.pasta, HOJE)
        c = mesma.compara(mesma.da_arvore(a, "@I4@"), mesma.da_arvore(a, "@I8@"), a)
        self.assertIn("na árvore, B é pai de A", contra(c))

    def test_nao_muda_arquivo(self):
        antes = {f.name: f.read_bytes() for f in self.pasta.iterdir()}
        self.roda()
        self.roda("8", "12")
        self.assertEqual({f.name: f.read_bytes() for f in self.pasta.iterdir()}, antes)


if __name__ == "__main__":
    unittest.main()
