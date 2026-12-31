"""circulo.py: quem se repete nos papéis e não está na árvore. As famílias são inventadas."""
import contextlib
import io
import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import arquivos  # noqa: E402
import circulo  # noqa: E402
import nomes  # noqa: E402
import provas  # noqa: E402

HOJE = 2026


def gente(pos, nome, anos="", **mais):
    return {"pos": pos, "nome": nome, "anos": anos, "nivel": "provado", **mais}


def papel(titulo, ano, papeis, tipo="batismo", **mais):
    citados = [{"papel": k, **({"pos": v} if isinstance(v, int) else {"nome": v})} for k, v in papeis.items()]
    return {"slug": titulo.lower().replace(" ", "-"), "titulo": titulo, "tipo": tipo, "ano": ano, "papeis": citados, "lido": "foto", "lugar": "ipe", **mais}


FAMILIA = [gente(1, "Clara Jatobá", vivo=True), gente(2, "Davi Jatobá", "1950", vivo=True), gente(4, "Bento Jatobá", "1880 a 1950", irmaos=[{"nome": "Olívia Jatobá", "anos": "1875 a 1940"}]),
           gente(5, "Rita Curió", "1885 a 1960"), gente(8, "Simão Jatobá", "1850 a 1910"), gente(9, "Joana Bem-te-vi", "1855 a 1915")]


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def grava(self, docs, pessoas=FAMILIA, **mais):
        for nome, dados in (("pessoas", {"pessoas": pessoas, **mais}), ("documentos", {"documentos": docs}), ("lugares", {"lugares": [{"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia"}]})):
            (self.pasta / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), "utf-8")

    def ve(self, docs, indice=(), lista=(), **mais):
        """{grupo: [nomes]}, com o número de papéis de cada um."""
        self.grava(docs, **mais)
        c = circulo.circulo(provas.Provas(self.pasta, HOJE), self.pasta, indice, lista)
        return {"da_casa": [(g[0]["nome"], len(g)) for g in c["da_casa"]], "repetem": [(g[0]["nome"], len(g)) for g in c["repetem"]],
                "sobrenomes": [[g[0]["nome"] for g in v] for v in c["sobrenomes"]], "vivos": c["vivos"]}

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            circulo.main(["--dados", str(self.pasta), *args], HOJE)
        return s.getvalue()


class NoTexto(unittest.TestCase):
    def test_le_padrinhos_e_testemunhas_da_transcricao(self):
        for texto, certo in {
            "Foram padrinhos o Alferes Honório Ipê e Thereza Gameleira.": ["Alferes Honório Ipê", "Thereza Gameleira"],
            "Forão padrinhos Ant.º Embuia e Maria Curió, moradores na Fazenda do Cedro, freguesia de Santa Rita. O Vigário João Peroba": ["Ant.º Embuia", "Maria Curió"],
            "sendo testemunhas presentes: João Curió, casado, natural de Ouro Preto, e Pedro Sabiá d'Almeida, solteiro, residentes em Vila do Ipê; e lavrei": ["João Curió", "Pedro Sabiá d'Almeida"],
            "Padrinhos: M.el de Souza Ipê e Nossa Senhora da Conceição.": ["M.el de Souza Ipê"],
            "Test.as: José Ipê\nMaria Angico": ["José Ipê", "Maria Angico"],
            "foram padrinhos os avós maternos": [], "padrinho": [], "Baptizei a Bento, filho de Simão Jatobá.": [],
        }.items():
            self.assertEqual([n for n, _, _ in circulo.do_texto(texto)], certo, texto)

    def test_o_parentesco_que_o_papel_diz(self):
        r = circulo.do_texto("Padrinhos Bento Cedro e sua tia Maria Curió. Testemunhas Raul Cedro, primo, e Olívia Imbuia")
        self.assertEqual([(n, d) for n, _, d in r], [("Bento Cedro", ""), ("Maria Curió", "tia"), ("Raul Cedro", "primo"), ("Olívia Imbuia", "")])


class Grupos(Base):
    def test_quem_se_repete_com_outra_grafia(self):
        r = self.ve([papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Honorio Embuia"}), papel("Batismo de Olívia", 1885, {"a batizada": "Olívia Jatobá", "padrinho": "Honório Imbuia"}),
                     papel("Casamento", 1890, {"o noivo": 8, "testemunha": "Tomé Angico"}, "casamento")])
        self.assertEqual((r["repetem"], r["da_casa"]), ([("Honorio Embuia", 2)], []))

    def test_sobrenome_da_familia_fora_da_arvore(self):
        r = self.ve([papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Gaspar Jatobá", "madrinha": "Olívia Jatobá"})])
        self.assertEqual(r["da_casa"], [("Gaspar Jatobá", 1)])  # a Olívia já está entre os irmãos

    def test_mesmo_sobrenome_com_nomes_diferentes(self):
        r = self.ve([papel("Batismo de Bento", 1880, {"o batizado": 4}, transcricao="Foram padrinhos Honório Peroba e Ana da Silva."), papel("Casamento", 1905, {"o noivo": 4, "testemunha": "Alípio Peroba", "outra testemunha": "Raul da Silva"}, "casamento")])
        self.assertEqual(r["sobrenomes"], [["Honório Peroba", "Alípio Peroba"]])  # Silva não aponta para ninguém

    def test_dois_no_mesmo_papel_nao_e_repeticao(self):
        r = self.ve([papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Honório Peroba", "madrinha": "Ana Peroba"})])
        self.assertEqual((r["sobrenomes"], r["repetem"]), ([], []))

    def test_o_papel_dizer_que_e_tio_basta(self):
        r = self.ve([papel("Batismo de Bento", 1880, {"o batizado": 4}, transcricao="Foi madrinha sua tia Maria Angico.")])
        self.assertEqual(r["repetem"], [("Maria Angico", 1)])

    def test_padre_e_escrivao_nao_contam(self):
        docs = [papel(f"Batismo {n}", 1880 + n, {"o batizado": 4 if n else 8, "vigário": "Tomé Peroba", "escrivão": "Raul Ipê"}, transcricao="Testemunha Tomé Peroba.") for n in range(2)]
        self.assertEqual(self.ve(docs)["repetem"], [])

    def test_neto_com_o_mesmo_nome_e_outra_pessoa(self):
        r = self.ve([papel("Batismo", 1810, {"padrinho": "Honório Peroba"}), papel("Casamento", 1905, {"o noivo": 4, "testemunha": "Honório Peroba"}, "casamento")])
        self.assertEqual((r["repetem"], r["sobrenomes"]), ([], [["Honório Peroba", "Honório Peroba"]]))

    def test_sobrenome_do_meio(self):
        def dois(nome):
            return self.ve([papel(f"Papel {n}", 1880 + n, {"o batizado": 4, "padrinho": x}) for n, x in enumerate(("Honório Peroba", nome))])["repetem"]
        self.assertEqual(dois("Honório da Costa Peroba"), [("Honório Peroba", 2)])
        r = self.ve([papel(f"Papel {n}", 1880 + n, {"o batizado": 4, "padrinho": x}) for n, x in enumerate(("Honório Cedro Peroba", "Honório Angico Peroba"))])
        self.assertEqual((r["repetem"], len(r["sobrenomes"][0])), ([], 2))

    def test_o_descartado_e_o_da_lista_nao_voltam(self):
        docs = [papel(f"Papel {n}", 1880 + n, {"o batizado": 4, "padrinho": "Raul Peroba", "madrinha": "Ana Cedro", "testemunha": "José Angico"}) for n in (0, 9)]
        lista = [nomes.linha("Ana Cedro", tipo="não é"), nomes.linha("José Angico", tipo="ligado")]
        self.assertEqual(self.ve(docs, lista=lista, descartados=[{"nome": "Raul Peroba"}])["repetem"], [("José Angico", 2)])

    def test_o_indice_conta_e_a_copia_nao(self):
        def linha(ano, tipo, pessoas):
            return {**dict.fromkeys(arquivos.COLUNAS, ""), "arquivo": f"{ano}_{tipo}.jpg", "ano": str(ano), "tipo": tipo, "pessoas": pessoas, "lugar": "Vila do Ipê"}
        docs = [papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Honório Peroba"})]
        self.assertEqual(self.ve(docs, [linha(1880, "batismo", "Bento Jatobá|Honório Peroba")])["repetem"], [])
        self.assertEqual(self.ve(docs, [linha(1905, "casamento", "Bento Jatobá|Rita Curió|Honório Peroba")])["repetem"], [("Honório Peroba", 2)])


class Vivos(Base):
    def test_so_papel_novo_fica_de_fora(self):
        docs = [papel(f"Casamento {n}", 1950 + n, {"o noivo": 4, "testemunha": "Zelda Ximbica"}, "casamento") for n in (0, 5)] + [papel("Sem ano", None, {"padrinho": "Zico Ximbica"})]
        self.assertEqual(self.ve(docs)["vivos"], 2)
        t = self.roda()
        self.assertNotIn("Ximbica", t)
        self.assertIn("2 nomes ficaram de fora", t)

    def test_papel_antigo_libera_o_novo_da_mesma_pessoa(self):
        self.assertEqual(self.ve([papel("Batismo", 1910, {"padrinho": "Honório Peroba"}), papel("Óbito", 1930, {"declarante": "Honório Peroba"}, "óbito")])["repetem"], [("Honório Peroba", 2)])


class Saida(Base):
    def test_o_comando_funciona_e_nao_leva_nada_escondido(self):
        self.grava([papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Gaspar Jatobá \"; rm -r x `y` $(z)"})])
        linha = next(x for x in self.roda().split("\n") if "Procure: python3" in x)
        p = shlex.split(linha.split("Procure: ")[1])
        self.assertEqual((p[:3], p[4:]), (["python3", "ferramentas/links.py", "--nome"], ["--nasceu", "1820-1866", "--lugar", "Vila do Ipê, Bahia"]))
        self.assertFalse(set(p[3]) & set("\"`$"))

    def test_so_uma_pessoa(self):
        self.grava([papel("Batismo de Bento", 1880, {"o batizado": 4, "padrinho": "Gaspar Jatobá"}), papel("Óbito de Joana", 1915, {"a falecida": 9, "declarante": "Tomé Jatobá"}, "óbito")])
        t = self.roda("--pessoa", "Joana Bem-te-vi")
        self.assertIn("Tomé Jatobá", t)
        self.assertNotIn("Gaspar", t)
        with self.assertRaises(SystemExit):
            self.roda("--pessoa", "Clara Jatobá")  # viva

    def test_sem_papel_ensina_a_anotar(self):
        self.grava([])
        self.assertIn("guarde a transcrição", self.roda())


if __name__ == "__main__":
    unittest.main()
