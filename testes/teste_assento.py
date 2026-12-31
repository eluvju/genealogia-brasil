"""assento.py: quem é quem no assento. As famílias são inventadas."""
import contextlib
import io
import csv
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import assento  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        assento.main([str(a) for a in args], **mais)
    return s.getvalue()


BATISMO = """Aos tres de maio de mil oitocentos e setenta nesta freguezia de Nossa Senhora do Ipê baptizei e puz os santos oleos a Bento, nascido a dez de abril, filho legitimo de Simão Jatobá e de sua mulher Rita Curió, naturaes desta freguezia, neto paterno de Gaspar Jatobá e de Anna Sabiá, e materno de Pedro Curió e de Luzia Bem-te-vi. Forão padrinhos José Aroeira e Maria Umbu, casados. Do que para constar fiz este assento."""
CASAMENTO = """Aos cinco de fevereiro de mil oitocentos e oitenta e dous, nesta matriz de Santo Antonio do Cedro, em minha presença e das testemunhas Joaquim Peroba e Luiz Angico, se receberam em matrimonio Bento Jatobá, de vinte e seis annos, filho legitimo de Simão Jatobá e Rita Curió, natural desta freguezia, com Clara Sabiá, de vinte annos, filha legitima de Lucas Sabiá e de Rosa Peroba."""
OBITO = """Aos oito de março de mil oitocentos e noventa falleceo de febre Simão Jatobá, de idade de setenta annos, casado com Rita Curió, natural desta freguezia, filho de Gaspar Jatobá e Anna Sabiá. Foi sepultado no cemiterio desta villa."""


class Assento(unittest.TestCase):
    def tem(self, texto, *linhas):
        for x in linhas:
            self.assertIn(x, texto)

    def test_batismo_com_os_quatro_avos(self):
        self.tem(roda(BATISMO), "Tipo: batismo", "Data: 03/05/1870", "Nascimento: 10/04/1870", "Pessoa: Bento\n", "Pai: Simão Jatobá\n", "Mãe: Rita Curió\n",
                 "Avô paterno: Gaspar Jatobá", "Avó paterna: Anna Sabiá", "Avô materno: Pedro Curió", "Avó materna: Luzia Bem-te-vi\n", "Padrinhos: José Aroeira, Maria Umbu\n")

    def test_casamento(self):
        self.tem(roda(CASAMENTO), "Tipo: casamento", "Pessoa: Bento Jatobá", "Cônjuge: Clara Sabiá", "Pai do cônjuge: Lucas Sabiá", "Mãe do cônjuge: Rosa Peroba", "Testemunhas: Joaquim Peroba, Luiz Angico")

    def test_obito(self):
        self.tem(roda(OBITO), "Tipo: óbito", "Data: 08/03/1890", "Pessoa: Simão Jatobá", "Cônjuge: Rita Curió", "Pai: Gaspar Jatobá")

    def test_o_que_nao_acha_ele_diz(self):
        s = roda("Aos vinte de Setembro de mil oitocentos e sessenta e oito, baptizei a Manuel, filho legitimo de Ignacio Jequitibá e de [rasgado].")
        self.tem(s, "Mãe: [rasgado]", "Não achei: padrinhos")

    def test_mae_escravizada_sem_sobrenome(self):
        s = roda("Aos 12 de junho de 1851 bap.ei a innocente Maria, f.a natural de Joaquina, escrava de Bento Jatobá, pae incognito. Padrinhos: Antonio e Benedicta, escravos do mesmo.")
        self.tem(s, "Mãe: Joaquina\n", "Padrinhos: Antonio, Benedicta", "escravizada")
        self.assertNotIn("Pai: Bento", s)

    def test_batismo_recente_nao_mostra_ninguem(self):
        s = roda("Aos tres de maio de mil novecentos e noventa baptizei a Zelda, filha legitima de Zeno Ximbica e de Zilá Ximbica. Foram padrinhos Zózimo Ximbica e Zenaide Ximbica.")
        self.assertNotRegex(s, "Zelda|Zeno|Zilá|Zózimo|Zenaide|Ximbica")

    def test_varios_em_uma_tabela(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "livro.txt", Path(t) / "livro.csv"
            a.write_text("\n\n".join((BATISMO, CASAMENTO, OBITO)), "utf-8")
            roda(a, "--csv", b)
            texto = b.read_text("utf-8-sig")
            linhas = list(csv.reader(io.StringIO(texto), delimiter=";" if ";" in texto.splitlines()[0] else ","))
        self.assertEqual(len(linhas), 4)
        self.assertIn("Luzia Bem-te-vi", linhas[1])

    XIMBICA = "Zelda|Zeno|Zilá|Zózimo|Simão|Ximbica"

    def test_obito_recente_nao_mostra_nem_o_morto(self):
        s = roda("Aos oito de março de 1990 compareceu Zeno Ximbica e declarou que falleceu em casa de Zózimo Ximbica, seu pae Simão Ximbica, de setenta annos.")
        self.assertNotRegex(s, self.XIMBICA)
        self.assertIn("Óbito de 1990", s)

    def test_ano_sem_o_dia_tambem_protege(self):
        for quando in ("Em maio de 1990", "No anno de mil novecentos e noventa", "Aos 3 de maio de 1870, com nota de 1990,"):
            with self.subTest(quando):
                s = roda(f"{quando} baptizei a Zelda, filha legitima de Zeno Ximbica e de Zilá Ximbica.")
                self.assertNotRegex(s, self.XIMBICA)
                self.assertIn("Batismo de 1990", s)

    def test_sem_ano_nao_mostra_e_pede_o_ano(self):
        papel = "Aos tres de maio do dito anno baptizei a Bento, filho legitimo de Simão Jatobá e de Rita Curió."
        s = roda(papel)
        self.assertNotRegex(s, "Bento|Jatobá|Curió")
        self.assertIn("--ano 1870", s)
        self.assertIn("Pai: Simão Jatobá", roda(papel, "--ano", 1870))
        self.assertNotIn("Jatobá", roda(papel, "--ano", 1990))
        self.assertNotRegex(roda("Em maio de 1990 baptizei a Zelda, filha legitima de Zeno Ximbica e de Zilá Ximbica.", "--ano", 1870), self.XIMBICA)

    def test_a_tabela_tambem_protege(self):
        recente = "Em maio de 1990 baptizei a Zelda, filha legitima de Zeno Ximbica e de Zilá Ximbica, moradores nesta villa."
        sem_ano = "Aos tres de maio do dito anno baptizei a Zelda, filha legitima de Zeno Ximbica e de Zilá Ximbica."
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "livro.txt", Path(t) / "livro.csv"
            a.write_text("\n\n".join((BATISMO, recente, sem_ano)), "utf-8")
            s = roda(a, "--csv", b)
            tabela = b.read_text("utf-8-sig")
        self.assertIn("Simão Jatobá", tabela)
        self.assertNotRegex(tabela, "Zelda|Zeno|Zilá|Ximbica")
        self.assertIn("Sem o ano: 1", s)


if __name__ == "__main__":
    unittest.main()
