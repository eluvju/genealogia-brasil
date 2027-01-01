from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[1]


class Entrevista(unittest.TestCase):
    def test_entrada_e_retomada(self):
        for arquivo in ["README.md", "CLAUDE.md", "AGENTS.md", "modelos/INSTRUCOES-DE-PROJETO.md",
                        *[f".claude/skills/{nome}/SKILL.md" for nome in
                          ("comecar", "proxima-rodada", "times", "perguntar-familia")]]:
            with self.subTest(arquivo=arquivo):
                texto = (RAIZ / arquivo).read_text(encoding="utf8").lower()
                self.assertIn("uma pergunta por vez", texto)
                self.assertNotRegex(texto, r"quatro perguntas|ofereça as perguntas prontas|entregue já as três|você pergunta\*\*|perguntas para as tias|chame o parente mais velho")

    def test_autonomia(self):
        arquivos = ["CLAUDE.md", "README.md", "modelos/INSTRUCOES-DE-PROJETO.md",
                    "mcp-local/server.py", *[f".claude/skills/{nome}/SKILL.md" for nome in
                    ("comecar", "pesquisar-ramo", "proxima-rodada")]]
        for arquivo in arquivos:
            with self.subTest(arquivo=arquivo):
                texto = (RAIZ / arquivo).read_text(encoding="utf8").lower()
                self.assertIn("sem entrevista por padrão", texto)
                self.assertNotRegex(texto, "prepare o texto de pedido|apresente na conversa o documento prioritário")

    def test_sem_delegar_pesquisa(self):
        for arquivo in [*RAIZ.glob(".claude/skills/*/SKILL.md"), *RAIZ.glob("metodos/*.md"),
                        *(RAIZ / "fontes").rglob("*.md"), RAIZ / "ferramentas/arvore/README.md",
                        RAIZ / "ferramentas/faltam.py", RAIZ / "ferramentas/arvore/js/6-paginas.js",
                        RAIZ / "exemplo/arvore/dados/pesquisa.json", RAIZ / "ferramentas/arvore/js/6e-pesquisa.js"]:
            with self.subTest(arquivo=arquivo):
                texto = arquivo.read_text(encoding="utf8").lower()
                self.assertNotRegex(texto, r"peça (à família|ao parente|foto)|pergunte (na|à) família|procure em casa\b|"
                                    r"perguntar a um parente|pode ser foto de celular|pergunte antes da primeira busca|"
                                    r"só a família consegue|uma foto de celular serve|perguntar na família|peça para exportar|"
                                    r"peça à pessoa que digite|chame a pessoa uma vez|"
                                    r"que papéis há em casa|a primeira resposta já é pergunta|"
                                    r"deixar pronto o pedido ao arquivo|pedir a certidão literal")

    def test_destino_do_aluno(self):
        texto = (RAIZ / "README.md").read_text(encoding="utf8")
        fork = "https://github.com/eluvju/genealogia-brasil"
        self.assertEqual(texto.split("```")[1].strip().splitlines()[0], fork)
        self.assertIn(fork + "/archive/refs/heads/main.zip", texto)
