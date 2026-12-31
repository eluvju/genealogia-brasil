"""abreviaturas.py: a abreviatura do escrivão por extenso."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import abreviaturas  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        abreviaturas.main([str(a) for a in args], **mais)
    return s.getvalue()


class Abreviaturas(unittest.TestCase):
    PAPEL = "Aos 3 de 7bro bap.ei a M.el f.o leg.mo de Fran.co Per.a"

    def test_o_completado_fica_entre_colchetes(self):
        s = roda("texto", self.PAPEL)
        self.assertIn("Aos 3 de [setembro] [batizei] a M[anu]el f[ilh]o leg[íti]mo de Fran[cis]co Per[eir]a", s)

    def test_limpo_e_letrinha_do_alto(self):
        self.assertIn("Aos 3 de setembro batizei a Manuel filho legítimo de Francisco Pereira", roda("texto", self.PAPEL, "--limpo"))
        self.assertIn("Manuel", roda("texto", "Mᵉˡ", "--limpo"))
        self.assertIn("filho", roda("texto", "f.º", "--limpo"))

    def test_uma_palavra(self):
        s = roda("uma", "Roiz", "Glz", "xyz")
        self.assertIn("Roiz: Rodrigues", s)
        self.assertIn("Glz: Gonçalves", s)
        self.assertIn("xyz: não conheço", s)

    def test_fim_de_frase_nao_e_abreviatura(self):
        self.assertIn("morava no Ipê. Era tropeiro.", roda("texto", "Bento morava no Ipê. Era tropeiro."))

    def test_grava_em_arquivo_novo_e_nunca_por_cima(self):
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "batismo.txt", Path(t) / "extenso.txt"
            a.write_text(self.PAPEL, "utf-8")
            roda("texto", a, "--saida", b)
            self.assertIn("M[anu]el", b.read_text("utf-8"))
            self.assertEqual(a.read_text("utf-8"), self.PAPEL)
            with self.assertRaises(SystemExit):
                roda("texto", a, "--saida", b)

    def test_nossa_senhora(self):
        for escrito in ("N. S. da Conceição", "N. S.ª da Conceição", "N. Sr.ª da Conceição", "N.S. da Conceição", "Nossa S.ª da Conceição"):
            with self.subTest(escrito):
                self.assertIn("freguezia de Nossa Senhora da Conceição", roda("texto", f"freguezia de {escrito}", "--limpo"))
        s = roda("texto", "na matriz de N. S. do Rosario")
        self.assertIn("N[ossa] S[enhora] do Rosario", s)
        self.assertNotIn("S[ão]", s)

    def test_nosso_senhor(self):
        self.assertIn("anno de N[osso] S[enhor] Jesus Christo", roda("texto", "anno de N. S. Jesus Christo"))
        self.assertIn("N. S.: Nosso Senhor ou Nossa Senhora", roda("texto", "capella de N. S. do Bonfim"))

    def test_inicial_de_nome_fica_como_esta(self):
        self.assertIn("Bento N. Sabiá", roda("texto", "Bento N. Sabiá"))

    def test_s_com_a_pode_ser_senhora_e_rmo_e_reverendissimo(self):
        self.assertIn("Senhora", roda("uma", "S.ª"))
        self.assertIn("R[everendíssi]mo P[adr]e", roda("texto", "o R.mo P.e vigario"))


if __name__ == "__main__":
    unittest.main()
