"""familias.py: os batismos juntos por casal. As famílias são inventadas."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import familias  # noqa: E402


class Familias(unittest.TestCase):
    def roda(self, *linhas, args=(), colunas="criança;pai;mãe;data;lugar"):
        with tempfile.TemporaryDirectory() as t:
            tabela = Path(t) / "batismos.csv"
            tabela.write_text("\n".join((colunas, *linhas)), "utf-8")
            self.saida = Path(t) / "saida.csv"
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                familias.main([str(tabela), *[str(self.saida) if a == "SAIDA" else a for a in args]], hoje=2026)
            self.gravado = self.saida.read_text("utf-8-sig") if self.saida.exists() else ""
        return s.getvalue()

    def test_grafia_diferente_e_mae_sem_sobrenome(self):
        s = self.roda("Bento;Simão Jatobá;Rita Curió;03/05/1870;Ipê", "Luzia;Simam Jatobá;Rita Curió;10/08/1872;Ipê", "Gaspar;Simão Jatobá da Silva;Rita;01/02/1875;Ipê")
        self.assertIn("Rita Curió: 3 filhos", s)
        self.assertIn("o nome do pai aparece como Simão Jatobá, Simam Jatobá", s)

    def test_mesmo_prenome_com_outro_sobrenome_e_outro_casal(self):
        s = self.roda("Bento;Simão Jatobá;Rita Curió;1870;", "Luzia;Simão Jatobá;Rita Curió;1872;", "Anna;Simão Umbu;Rita Curió;1874;")
        self.assertIn("Rita Curió: 2 filhos", s)
        self.assertIn("Mais 1 casal com um filho só", s)

    def test_pereira_nao_e_ferreira(self):
        jeito = lambda n: [familias.nomes.som(x) if hasattr(familias.nomes, "som") else x for x in familias.nomes.palavras(n)]
        self.assertFalse(familias.parecidos("pereira", "ferreira"))
        self.assertFalse(familias.parecidos("pirira", "firira"))
        self.assertEqual(familias.mesmo(jeito("José Pereira"), jeito("José Ferreira")), 0)

    def test_contas_que_nao_fecham(self):
        s = self.roda("Clara;Inácio Sousa;Maria Peroba;02/03/1860;", "Joaquim;Inácio Sousa;Maria Peroba;02/07/1860;", "Rosa;Inácio Sousa;Maria Peroba;02/07/1899;")
        self.assertIn("menos de nove meses", s)
        self.assertIn("filhos por 39 anos", s)

    def test_batismo_recente_fica_de_fora(self):
        s = self.roda("Zelda;Zeno Ximbica;Zilá Ximbica;02/07/1990;", "Zózimo;Zeno Ximbica;Zilá Ximbica;02/07/1992;", args=["--todos"])
        self.assertNotRegex(s, "Zelda|Zózimo|Zeno|Zilá|Ximbica")
        self.assertIn("2 batismos de menos de 110 anos ficaram de fora", s)

    def test_filtro_e_tabela_nova(self):
        linhas = ("Bento;Simão Jatobá;Rita Curió;1870;", "Luzia;Simão Jatobá;Rita Curió;1872;", "Clara;Inácio Sousa;Maria Peroba;1860;")
        self.assertNotIn("Peroba", self.roda(*linhas, args=["--nome", "Jatobá"]))
        self.assertIn("2 casais e 3 filhos", self.roda(*linhas, args=["--saida", "SAIDA"]))
        self.assertIn("Luzia", self.gravado)

    def test_outros_nomes_de_coluna(self):
        s = self.roda("1870;Bento;Rita Curió;Simão Jatobá", "1872;Luzia;Rita Curió;Simão Jatobá", colunas="ano;nome da criança;nome da mae;nome do pai")
        self.assertIn("Simão Jatobá e Rita Curió: 2 filhos", s)


if __name__ == "__main__":
    unittest.main()
