"""traduz.py: o nome de batismo em outra língua."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import traduz  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        traduz.main([str(a) for a in args], **mais)
    return s.getvalue()


class Traduz(unittest.TestCase):
    def test_do_portugues_para_as_sete(self):
        s = roda("João")
        for forma in ("Giovanni", "Johann", "Jan", "Ivan", "Juan", "Jean", "Joannes (Joannis)"):
            self.assertIn(forma, s)

    def test_de_la_para_ca_com_a_lingua(self):
        s = roda("Giuseppe", "Wojciech")
        self.assertIn("Giuseppe: italiano", s)
        self.assertRegex(s, "português +José")
        self.assertRegex(s, "português +Adalberto")
        self.assertIn("não é tradução", s)

    def test_grafia_antiga_e_sem_acento(self):
        for escrito in ("Joam", "Joao", "JOÃO"):
            with self.subTest(escrito):
                self.assertIn("Giovanni", roda(escrito))
        self.assertIn("Therese", roda("Thereza", "--para", "alemão"))

    def test_letra_dobrada_gn_e_chr_da_grafia_antiga(self):
        for antigo, novo in (("Affonso", "Afonso"), ("Felippe", "Felipe"), ("Ignez", "Inês"), ("Ignacio", "Inácio"), ("Christovão", "Cristóvão"), ("Christovam", "Cristóvão")):
            with self.subTest(antigo):
                primeira, *formas = roda(antigo).splitlines()
                self.assertEqual(primeira, antigo)
                self.assertEqual(formas, roda(novo).splitlines()[1:])
        self.assertIn('"Giovanni Alfonso Jatobá"', roda("João Affonso Jatobá", "--para", "italiano", "--busca"))

    def test_so_uma_lingua_e_busca_com_sobrenome(self):
        s = roda("José Jatobá", "--para", "polonês", "--busca")
        self.assertIn('"Józef Jatobá"', s)
        self.assertNotIn("italiano", s)

    def test_lingua_sem_forma_conhecida_nao_repete_o_nome(self):
        self.assertNotIn("ucraniano  Wojciech", roda("Wojciech"))

    def test_nome_composto_no_latim(self):
        self.assertIn("(Joannis ", roda("João Batista", "--para", "latim"))

    def test_fora_da_lista_e_lingua_que_nao_ha(self):
        self.assertIn("não está na lista", roda("Xisto"))
        with self.assertRaises(SystemExit):
            roda("João", "--para", "klingon")

    def test_tabela_inteira(self):
        for linha in traduz.TABELA:
            with self.subTest(linha[0]):
                self.assertEqual(len(linha), 8)
                self.assertTrue(linha[0] and linha[7])


if __name__ == "__main__":
    unittest.main()
