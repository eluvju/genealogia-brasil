"""caminhos.py: achar nos guias com as palavras de quem pergunta. Os guias daqui são inventados, menos no último teste."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import caminhos  # noqa: E402

CAMINHOS = """# O roteiro

## A. Antes
1. Ver até que ano vão os livros da cidade.
2. Padrinhos que se repetem costumam ser tios.
3. Procura um óbito sem data? Ache o casamento de um filho: o assento diz se o pai já era **falecido**. Veja [prova](02-prova.md).
4. A data do óbito saiu no jornal. Ler o jornal inteiro.

```bash
python3 ferramentas/segredo.py viúvo
```
"""
GUIA = """# Bahia

| Fonte | O que tem |
|---|---|
| Arquivo do Ipê | Livros de entrada de navio |
| Arquivo do Cedro | Livros de entrada de navio, com a idade |

## O viúvo que casou de novo
O segundo casamento diz de quem ele era viúvo.
"""


class Caminhos(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        for pasta, nome, texto in (("metodos", "01-caminhos.md", CAMINHOS), ("fontes", "bahia.md", GUIA)):
            (self.base / pasta).mkdir()
            (self.base / pasta / nome).write_text(texto, "utf-8")

    def titulos(self, pergunta, em=""):
        return [g.titulo for _, g in caminhos.procura(pergunta, caminhos.le_guias(self.base, em))[0]]

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            caminhos.main(list(args), self.base)
        return s.getvalue()

    def test_acha_com_outras_palavras(self):
        self.assertEqual(self.titulos("morte sem data")[0], "Caminho 3")
        self.assertEqual(self.titulos("a madrinha é tia?")[0], "Caminho 2")

    def test_a_expressao_inteira_vale_mais_que_a_palavra_solta(self):
        self.assertEqual(self.titulos("óbito sem data")[:2], ["Caminho 3", "Caminho 4"])

    def test_plural_genero_e_acento_nao_atrapalham(self):
        for pergunta in ("viúvas", "VIUVO", "viúva"):
            self.assertEqual(self.titulos(pergunta), ["O viúvo que casou de novo"])

    def test_uma_resposta_por_tabela(self):
        self.assertEqual(sum(t.startswith("Arquivo do") for t in self.titulos("livro de navio")), 1)

    def test_comando_e_cabecalho_de_tabela_nao_sao_resposta(self):
        self.assertEqual(self.titulos("segredo"), [])
        self.assertNotIn("Fonte", self.titulos("fonte"))

    def test_mostra_o_arquivo_e_a_linha_certos_sem_marca_de_link(self):
        texto = self.roda("óbito sem data")
        self.assertIn("metodos/01-caminhos.md:6", texto)
        self.assertEqual(CAMINHOS.split("\n")[5][:2], "3.")
        self.assertNotIn("](", texto)
        self.assertNotIn("**", texto)

    def test_so_em_um_guia(self):
        self.assertNotIn("Caminho 3", self.titulos("casamento", "bahia"))
        with self.assertRaises(SystemExit):
            self.roda("casamento", "--em", "marte")

    def test_nada_parecido_diz_que_pode_ser_novo(self):
        self.assertIn("Pode ser novo", self.roda("dirigível"))

    def test_diz_que_palavra_nao_esta_em_guia_nenhum(self):
        self.assertIn("Não está em guia nenhum: dirigivel", self.roda("óbito casamento filho falecido dirigível"))

    def test_so_palavra_vazia_pede_o_assunto(self):
        with self.assertRaises(SystemExit):
            self.roda("como é que eu")

    def test_os_guias_de_verdade_sao_lidos(self):
        guias = caminhos.le_guias()
        self.assertGreater(sum(g.titulo.startswith("Caminho ") for g in guias), 100)
        self.assertTrue(all((CASA / g.arquivo).is_file() for g in guias))


if __name__ == "__main__":
    unittest.main()
