"""pagina.py: que imagem do livro abrir."""
import contextlib
import io
import datetime
import sys
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import pagina  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        pagina.main([str(a) for a in args], **mais)
    return s.getvalue()


class Pagina(unittest.TestCase):
    def test_a_conta_pelo_meio(self):
        s = roda("12/11/1899", "--imagens", 312, "5=03/02/1895", "290=20/07/1903")
        self.assertIn("abra a imagem 166", s)
        self.assertIn("entre a 5 e a 290", s)
        self.assertIn("166=DATA", s)

    def test_acha_o_dia_em_poucas_imagens(self):
        # um livro inventado: 300 imagens, uma por semana, com um ano em que quase não houve batismo
        livro = {n: datetime.date(1890, 1, 1) + datetime.timedelta(7 * n + (300 if n > 120 else 0)) for n in range(1, 301)}
        alvo, lidas = livro[173], {1: livro[1], 300: livro[300]}
        for vez in range(8):
            s = roda(f"{alvo:%d/%m/%Y}", "--imagens", 300, *[f"{n}={d:%d/%m/%Y}" for n, d in lidas.items()])
            n = int(pagina.re.search(r"imagem (\d+)", s)[1])
            if abs(n - 173) <= 1:
                break
            self.assertNotIn(n, lidas, "mandou abrir a mesma imagem de novo")
            lidas[n] = livro[n]
        self.assertLessEqual(vez, 6)

    def test_data_por_extenso_mes_e_ano(self):
        self.assertIn("abra a imagem", roda("12/11/1899", "5=1895", "150=dezoito de setembro de 1899", "290=07/1903"))

    def test_livro_fora_de_ordem_e_dia_fora_do_livro(self):
        self.assertIn("é mais antiga que a 100", roda("12/11/1899", "5=03/02/1895", "150=18/09/1899", "100=20/07/1903"))
        self.assertIn("antes da primeira imagem", roda("12/11/1890", "5=03/02/1895", "150=18/09/1899"))

    def test_pedido_que_nao_da_para_ler(self):
        for ruim in (["ontem", "5=1895"], ["12/11/1899", "5"], ["12/11/1899", "cinco=1895"]):
            with self.subTest(ruim), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                roda(*ruim)

    def test_ano_inteiro_e_um_trecho_e_nao_duas_imagens(self):
        s = roda("1899", "140=01/07/1899", "141=08/07/1899")
        self.assertIn("da imagem 114 à 166", s)
        self.assertIn("começo, abra a imagem 114", s)
        self.assertNotIn("Leia as duas", s)

    def test_mes_e_ano_com_as_pontas_achadas(self):
        lidas = ["10=28/12/1898", "11=04/01/1899", "60=28/12/1899", "61=05/01/1900"]
        self.assertIn("vai da imagem 10 à 61. Leia todas", roda("1899", *lidas))
        self.assertIn("Para acertar o fim, abra a imagem", roda("1899", *lidas[:3]))
        self.assertIn("da imagem 10 à", roda("01/1899", *lidas))

    def test_ano_que_comeca_antes_do_livro_ou_fica_fora_dele(self):
        self.assertIn("vai da imagem 1 à 30", roda("1899", "1=10/05/1899", "29=28/12/1899", "30=04/01/1900"))
        self.assertIn("vai da imagem 20 à 40", roda("1899", "--imagens", 40, "20=28/12/1898", "21=03/01/1899", "40=10/08/1899"))
        self.assertIn("depois da última imagem", roda("1950", "--imagens", 40, "1=28/12/1898", "40=10/08/1899"))


if __name__ == "__main__":
    unittest.main()
