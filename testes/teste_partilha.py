"""partilha.py: quantos herdeiros havia. Os valores são inventados."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import partilha  # noqa: E402


def roda(*args, **mais):
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        partilha.main([str(a) for a in args], **mais)
    return s.getvalue()


class Partilha(unittest.TestCase):
    def test_metade_da_viuva_e_o_resto_por_igual(self):
        s = roda("--monte", "4:800$000", "--parte", "300$000", "--filhos", 7)
        self.assertIn("Eram 8 herdeiros", s)
        self.assertIn("falta 1", s)

    def test_divida_sai_antes_e_sem_viuva_nao_ha_metade(self):
        self.assertIn("Eram 8 herdeiros", roda("--monte", "5:000$000", "--parte", "300$000", "--dividas", "200$000"))
        self.assertIn("Eram perto de 16 herdeiros", roda("--monte", "4:800$000", "--parte", "300$000", "--sem-meacao"))

    def test_o_pedaco_do_testamento_muda_em_1907(self):
        self.assertIn("Eram 4 herdeiros", roda("--monte", "2:400$000", "--parte", "200$000", "--terca", "--ano", 1862))
        self.assertIn("Eram 3 herdeiros", roda("--monte", "2:400$000", "--parte", "200$000", "--terca", "--ano", 1912))

    def test_conta_que_nao_fecha(self):
        self.assertIn("A conta não fecha", roda("--monte", "4:800$000", "--parte", "1:700$000"))

    def test_metade_da_parte_e_neto(self):
        s = roda("--partes", "300$000", "300$000", "150$000", "150$000")
        self.assertIn("são netos", s)
        self.assertRegex(s, "já tinham morrido: 3")

    def test_sem_os_numeros(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            roda("--monte", "4:800$000")

    def test_um_filho_vivo_e_tres_netos(self):
        s = roda("--partes", "300$000", "100$000", "100$000", "100$000")
        self.assertIn("Parte inteira: 300$000, para 1 herdeiro\n", s)
        self.assertIn("um terço", s)
        self.assertRegex(s, "já tinham morrido: 2")
        self.assertIn("Se o testamento deu a mais para ele", s)
        self.assertRegex(roda("--partes", "300$000", "150$000", "150$000", "100$000", "100$000", "100$000"), "já tinham morrido: 3")

    def test_maior_que_nao_e_a_parte_inteira(self):
        s = roda("--partes", "350$000", "300$000", "300$000", "150$000", "150$000")
        self.assertIn("Parte inteira: 300$000", s)
        self.assertIn("350$000 não é fração", s)

    def test_os_reis_sao_os_de_medidas(self):
        import medidas
        self.assertIs(partilha.le_reis, medidas.le_reis)
        self.assertIs(partilha.em_reis, medidas.em_reis)


if __name__ == "__main__":
    unittest.main()
