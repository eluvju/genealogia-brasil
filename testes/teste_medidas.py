"""medidas.py: alqueire, légua e contos de réis."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import medidas  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        medidas.main([str(a) for a in args], **mais)
    return s.getvalue()


class Medidas(unittest.TestCase):
    def test_o_alqueire_muda_de_estado(self):
        self.assertIn("alqueire mineiro de 100 por 100 braças: 4,84 hectares", roda("1 alqueire", "--uf", "MG"))
        self.assertIn("2,42 hectares", roda("1 alqueire", "--uf", "SP"))

    def test_comprimento(self):
        self.assertIn("330 metros", roda("150 braças"))
        self.assertIn("3.000 metros", roda("meia légua"))

    def test_dinheiro_como_se_le(self):
        self.assertIn("2 contos e 450 mil réis", roda("2:450$000"))
        self.assertIn("960 réis", roda("3 patacas"))

    def test_soma_e_confere_o_total(self):
        self.assertIn("Bate com o total", roda("soma", "1:200$000", "350$500", "80$", "--total", "1:630$500"))
        s = roda("soma", "1:200$000", "350$500", "--total", "1:600$500")
        self.assertIn("1:550$500", s)
        self.assertIn("faltam 50$000", s)

    def test_medida_no_meio_da_frase(self):
        s = roda("uma sorte de terras com 40 braças de frente e meia legua de fundo")
        self.assertIn("88 metros", s)
        self.assertIn("3.000 metros", s)

    def test_a_legua_de_sesmaria_e_maior(self):
        s = roda("meia légua", "--uf", "BA")
        self.assertIn("3.000 metros (tabela de 1946)", s)
        self.assertIn("3.300 metros (légua de sesmaria, de 3.000 braças", s)
        self.assertNotIn("6.000", roda("uma legua de sesmaria"))
        self.assertIn("4.356 hectares", roda("1 legua quadrada", "--uf", "BA"))
        self.assertEqual(roda("1 legua", "--uf", "RS").count("6.600 metros"), 1)

    def test_o_erro_ensina_aspas_simples(self):
        with self.assertRaises(SystemExit) as erro:
            roda("soma", "1:200$000")
        self.assertIn("'1:200$000' '350$500'", str(erro.exception))


if __name__ == "__main__":
    unittest.main()
