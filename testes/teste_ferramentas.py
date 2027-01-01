import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "ferramentas"), str(RAIZ / "ferramentas" / "lugares")]
import buscar_texto  # noqa: E402
import confere  # noqa: E402
import grafias  # noqa: E402
import indice_apeb  # noqa: E402
import matricula  # noqa: E402
import monta_tabela  # noqa: E402
import processo  # noqa: E402


class Grafias(unittest.TestCase):
    def test_final_com_til_escrito_com_n(self):
        for hoje, antiga in (("Guimarães", "guimaraens"), ("Magalhães", "magalhaens"), ("Simões", "simoens"), ("Simoens", "simoes")):
            self.assertIn(antiga, grafias.variantes(hoje)[:8], hoje)  # nomes.py formas mostra só oito
            self.assertTrue(re.fullmatch(grafias.expressao(hoje), antiga), hoje)

    def test_assumpcao(self):
        for hoje, antiga in (("Assunção", "assumpcao"), ("Assumpção", "assuncao"), ("Redenção", "redempcao")):
            self.assertIn(antiga, grafias.variantes(hoje), hoje)
            self.assertTrue(re.fullmatch(grafias.expressao(hoje), antiga), hoje)
        self.assertTrue(re.fullmatch(grafias.expressao("Assunção"), "assumpcam"))
        self.assertFalse([v for v in grafias.variantes("Lourenço") if "mp" in v], "só antes de ção")

    def test_trocas_conhecidas(self):
        for nome, espera in [("Menezes", "meneses"), ("Moraes", "morais"), ("Sylva", "silva"), ("Philippe", "filippe"), ("Assunção", "asuncao")]:
            self.assertIn(espera, grafias.variantes(nome), nome)

    def test_consoante_que_nao_se_le(self):
        for nome, espera in [("Batista", "baptista"), ("Baptista", "batista"),
                             ("Damasceno", "damaceno"), ("Damaceno", "damasceno"),
                             ("Crescêncio", "crecencio"), ("Priscila", "prisila"),
                             ("Guimarães", "gimaraes"), ("Nogueira", "nogeira")]:
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)

    def test_regex_pega_o_nome_e_as_variantes(self):
        for nome in ("Menezes", "Baptista", "Jatobá", "Araújo", "Conceição"):
            rx = re.compile(grafias.expressao(nome))
            self.assertTrue(rx.fullmatch(buscar_texto.limpar(nome)), nome)
            for v in grafias.variantes(nome, duas=True):
                self.assertTrue(rx.fullmatch(v), f"{nome}: {v}")

    def test_correia_e_correa(self):
        for nome, espera in (("Correia", "correa"), ("Corrêa", "correia"), ("Gouveia", "gouvea"), ("Areias", "areas")):
            self.assertIn(espera, grafias.variantes(nome)[:8], nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)

    def test_mal_lido_troca_pelo_desenho_da_letra(self):
        for nome, espera in (("Curió", "cuno"), ("Sabiá", "labia"), ("Bessa", "berra"), ("Nunes", "nnnes"), ("Jatobá", "jaloba"), ("Conceição", "conceicoo")):
            self.assertIn(espera, grafias.mal_lidas(nome), nome)
        self.assertIn("vaz euno", grafias.mal_lidas("Vaz Cuno"), "a maiúscula do segundo nome também")

    def test_mal_lido_nao_repete_nem_devolve_o_nome(self):
        for nome in ("Curió", "Bessa", "Annes", "Ó", "", "Vaz Curió", "D'Anta"):
            l = grafias.mal_lidas(nome)
            self.assertEqual(len(l), len(set(l)), nome)
            self.assertNotIn(grafias.limpo(nome), l)

    def test_mal_lido_na_linha_pronta(self):
        s = grafias.linha_ou("Curió", com="Rita", quantas=4, lido=True)
        self.assertTrue(s.startswith('"Rita Curió" OR "Rita '), s)
        self.assertEqual(s.count(" OR "), 3)
        self.assertNotEqual(s, grafias.linha_ou("Curió", com="Rita", quantas=4))

    def test_ou_vira_o_e_oi(self):
        for nome, espera in (("Lourenço", "lorenco"), ("Couto", "coito"), ("Sousa", "sosa"), ("Goulart", "gulart")):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)
        self.assertTrue(re.fullmatch(grafias.expressao("Sousa"), "soza"))

    def test_ei_e_ai_que_a_fala_encurta(self):
        for nome, espera in (("Ribeiro", "ribero"), ("Peixoto", "pexoto"), ("Paixão", "paxao"), ("Queirós", "queros"), ("Meireles", "meyreles")):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)
        self.assertFalse(re.fullmatch(grafias.expressao("Leitão"), "letao"), "só antes de j, r e x")

    def test_nao_dobra_a_primeira_letra(self):
        self.assertFalse([v for v in grafias.variantes("Menezes") if v.startswith("mm")])

    def test_h_do_comeco_cai(self):
        for nome, espera in (("Horta", "orta"), ("Henriques", "enriques"), ("Honório", "onorio")):
            self.assertIn(espera, grafias.variantes(nome), nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)

    def test_h_a_mais_no_comeco_vai_no_fim_da_lista(self):
        for nome, espera in (("Ermida", "hermida"), ("Orta", "horta"), ("Alencar", "halencar")):
            self.assertEqual(espera, grafias.variantes(nome)[-1], nome)
            self.assertTrue(re.fullmatch(grafias.expressao(nome), espera), nome)
        self.assertFalse(re.fullmatch(grafias.expressao("Curió"), "hcurio"))

    def test_curinga_tem_um_sinal_por_letra(self):
        for nome, espera in (("Gomes", "gom??"), ("Simão", "sim??"), ("Marques", "mar??es"), ("Menezes", "menez??")):
            self.assertIn(espera, grafias.curingas(nome), nome)
        # "?" vale uma letra: a busca só acha o próprio nome se tiver o mesmo número de letras
        for nome in ("Gomes", "Simão", "Marques", "Henriques", "Conceição", "Jatobá"):
            for busca in grafias.curingas(nome):
                if "*" not in busca:
                    self.assertEqual(len(busca), len(buscar_texto.limpar(nome)), f"{nome}: {busca}")

    def test_linha_com_ou(self):
        linha = grafias.linha_ou("Menezes", "Bento")
        self.assertTrue(linha.startswith('"Bento Menezes" OR "Bento '), linha)
        self.assertIn('"Bento Meneses"', linha)
        self.assertEqual(linha.count(" OR "), 7)
        self.assertEqual(grafias.linha_ou("Jatobá", quantas=1), '"Jatobá"')
        formas = grafias.linha_ou("Moraes", duas=True, quantas=30).split(" OR ")
        self.assertEqual(len(formas), len(set(formas)))

    def test_ou_imprime_so_a_linha(self):
        saida, velho = io.StringIO(), sys.argv
        sys.argv = ["grafias.py", "Menezes", "--ou", "--max", "3"]
        try:
            with contextlib.redirect_stdout(saida):
                grafias.main()
        finally:
            sys.argv = velho
        self.assertEqual((saida.getvalue().count("\n"), saida.getvalue().count('"')), (1, 6))


class Busca(unittest.TestCase):
    def procura(self, texto, nome, com_grafias=False):
        p = grafias.expressao(nome) if com_grafias else re.escape(buscar_texto.limpar(nome))
        return buscar_texto.procurar(texto, {nome: re.compile(r"(?<!\w)" + p + r"(?!\w)")})[nome]

    def test_acento_pagina_e_quebra(self):
        texto = "nada aqui\fo tenente Bento JATOBÁ casou\fe Bento Jato-\nba morreu"
        self.assertEqual([n for n, _ in self.procura(texto, "Jatobá")], [2, 3])

    def test_letras_separadas(self):
        self.assertEqual(len(self.procura("J O R N A L  D E  C U R I O", "Curió")), 1)

    def test_grafia_antiga(self):
        self.assertFalse(self.procura("Rita de Menezes", "Meneses"))
        self.assertTrue(self.procura("Rita de Menezes", "Meneses", True))

    def test_paginas_marcadas(self):
        self.assertEqual(buscar_texto.paginas("=== p7\nabc\n=== p8\ndef")[1][0], 8)
        self.assertEqual(buscar_texto.paginas("=== p7\r\nabc\r\n=== p8\r\ndef")[1][0], 8)

    def test_limpar_regex_preserva_escape_e_tira_acento(self):
        rx = re.compile(buscar_texto.limpar_regex(r"curi[oó]\s+jatob[aá]"), re.I)
        self.assertTrue(rx.search(buscar_texto.limpar("Rita Curió   Jatobá")))

    def test_le_arquivo_salvo_no_windows(self):
        texto = "Bento Jatobá\nRita Curió\n"
        do_windows = texto.replace("\n", "\r\n")
        with tempfile.TemporaryDirectory() as t:
            arquivo = Path(t) / "livro.txt"
            for formato in ("utf-8", "utf-8-sig", "cp1252", "utf-16"):
                arquivo.write_bytes(do_windows.encode(formato))
                self.assertEqual(buscar_texto.ler_texto(arquivo), texto, formato)
            arquivo.write_bytes(texto.encode("utf-8") + b"\xff")
            self.assertIn("Rita Curió", buscar_texto.ler_texto(arquivo), "um pedaço estragado não muda o resto")
            com_falhas = "Rita Curió \ufffd \ufffd \ufffd"  # o PDF já veio com letra perdida
            arquivo.write_text(com_falhas, "utf-8")
            self.assertEqual(buscar_texto.ler_texto(arquivo), com_falhas)

    def test_lista_de_nomes_salva_no_windows(self):
        with tempfile.TemporaryDirectory() as t:
            livro, lista = Path(t) / "livro.txt", Path(t) / "sobrenomes.txt"
            livro.write_text("o tenente Bento Jatobá casou", "utf-8")
            for formato in ("utf-8-sig", "cp1252"):
                lista.write_bytes("Jatobá\r\nCurió\r\n".encode(formato))
                saida, velho = io.StringIO(), sys.argv
                sys.argv = ["buscar_texto.py", str(livro), "--lista", str(lista)]
                try:
                    with contextlib.redirect_stdout(saida):
                        buscar_texto.main()
                finally:
                    sys.argv = velho
                self.assertIn("Jatobá: 1", saida.getvalue(), formato)

    def test_arquivo_inexistente_com_extensao_da_erro(self):
        with tempfile.TemporaryDirectory() as t:
            ok = Path(t) / "ok.txt"
            ok.write_text("Bento Jatobá", "utf-8")
            falta = Path(t) / "livro-que-nao-existe.txt"
            velho = sys.argv
            sys.argv = ["buscar_texto.py", str(ok), str(falta), "Bento"]
            try:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                    buscar_texto.main()
                self.assertNotEqual(cm.exception.code, 0)
            finally:
                sys.argv = velho

    def roda(self, *args):
        saida, velho = io.StringIO(), sys.argv
        sys.argv = ["buscar_texto.py", *map(str, args)]
        try:
            with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
                buscar_texto.main()
        except SystemExit:
            pass
        finally:
            sys.argv = velho
        return saida.getvalue()

    def test_pasta_inteira(self):
        with tempfile.TemporaryDirectory() as t:
            livros = Path(t) / "livros"
            (livros / "antigos").mkdir(parents=True)
            for nome in ("a.txt", "antigos/b.TXT", "nomes.txt", "leia.md"):
                (livros / nome).write_text("o tenente Bento Jatobá", "utf-8")
            pasta = f"{livros.as_posix()}/"
            s = self.roda(pasta, "Jatobá")
            self.assertEqual((s.count("==="), s.count("Jatobá: 1"), "leia.md" in s), (3, 3, False))
            self.assertEqual(self.roda(pasta, livros / "a.txt", "Jatobá").count("==="), 3, "o mesmo livro não conta duas vezes")
            self.assertEqual(self.roda(pasta, "--lista", livros / "nomes.txt").count("==="), 2, "a lista de nomes não é livro")
            # o PowerShell e o cmd passam o asterisco sem abrir
            self.assertEqual(self.roda(f"{livros.as_posix()}/a*.txt", "Jatobá").count("==="), 1)

    def test_pasta_sem_texto_avisa(self):
        with tempfile.TemporaryDirectory() as t:
            for pedido in (f"{Path(t).as_posix()}/", f"{Path(t).as_posix()}/*.txt"):
                self.assertIn("não há texto em", self.roda(pedido, "Jatobá"))


class Certidao(unittest.TestCase):
    def test_le(self):
        r = matricula.ler("000000 01 55 1935 1 00012 034 0000567 17")
        self.assertEqual((r["ano do registro"], r["livro"], r["folha"], r["termo"]), ("1935", "12", "34", "567"))
        self.assertIn("certo", r["dígito verificador"])

    def test_ficha_do_cartorio(self):  # os seis primeiros números abrem a ficha pública do CNJ
        r = matricula.ler("000123 01 55" + " 1935 1 00012 034 0000567 00")
        self.assertEqual(r["ficha do cartório"], "https://justicaaberta.cnj.jus.br/produtividade-serventia-extrajudicial/000123")
        self.assertEqual(r["acervo"], "do próprio cartório")
        incorporado = matricula.ler("000123 02 55" + " 1935 1 00012 034 0000567 00")["acervo"]
        self.assertIn("incorporado", incorporado)
        self.assertIn("Acervos recolhidos", incorporado)

    def test_digito_verificador_cnj(self):
        # Casos conferidos contra o calculador oficial da Arpen-SP (incluindo resto 10 -> 1);
        # partidos em dois para o confere.py não apontar como matrícula real
        casos = [
            ("000000 01 55 1935 1 00012 034 0000567 17", True, "17"),
            ("123456 01 55" + " 1950 2 00105 088 0012345 58", True, "58"),
            ("098765 02 55" + " 1988 4 00003 199 0000001 91", True, "91"),
            ("010203 01 55" + " 2024 1 00001 001 0000001 04", True, "04"),
            ("000000 01 55 1935 1 00012 034 0000567 00", False, "17"),
        ]
        for num, ok, esperado in casos:
            self.assertEqual(matricula.conferir(num), (ok, esperado), num)

    def test_recusa(self):
        for ruim in ("123", "0" * 32, "000000 01 55 1935 9 00012 034 0000567 00"):
            with self.assertRaises(ValueError):
                matricula.ler(ruim)

    def test_monta_e_le_de_volta(self):
        pronta = matricula.montar("000000", 1935, "nascimento", 12, 34, 567)
        self.assertEqual(pronta, "000000 01 55 1935 1 00012 034 0000567 17")
        self.assertEqual(matricula.montar("000000", "1935", "1", "00012", "034", "0000567"), pronta)
        for tipo, livro in (("óbito", "C"), ("OBITO", "C"), ("casamento", "B")):
            outra = matricula.montar("000000", 1935, tipo, 1, 2, 3, "02")
            self.assertTrue(matricula.conferir(outra)[0])
            self.assertIn(f"(livro {livro})", matricula.ler(outra)["tipo"])
            self.assertIn("incorporado", matricula.ler(outra)["acervo"])

    def test_montar_recusa_campo_errado(self):
        certo = ["000000", "1935", "nascimento", "12", "34", "567"]
        for lugar, ruim in ((0, "123"), (1, "35"), (2, "batismo"), (3, "123456"), (4, "34v"), (5, ""), (5, "²")):
            with self.assertRaises(ValueError, msg=ruim):
                matricula.montar(*[ruim if i == lugar else x for i, x in enumerate(certo)])


class Processo(unittest.TestCase):
    def test_numero_publico_do_cnj(self):  # processo do próprio CNJ, citado em notícia
        self.assertEqual(processo.montar(3741, 2019, 2, 0, 0), "0003741-14.2019.2.00.0000")
        self.assertTrue(processo.conferir("0003741-14.2019.2.00.0000")[0])
        self.assertFalse(processo.conferir("0003741-15.2019.2.00.0000")[0])

    def test_recusa_campo_fora_da_faixa(self):
        for ruim in ((99999999, 2019, 2, 0, 0), (1, 2019, 10, 0, 0), (1, 2019, 8, 100, 0), (1, 2019, 8, 5, 10000)):
            with self.assertRaises(ValueError):
                processo.montar(*ruim)


class Indice(unittest.TestCase):
    PAGINA = "1 TRIBUNAL DA RELACAO INVENTARIO 5 10 20\n1850 BENTO JATOBA RITA CURIO\nVILA INVENTADA 30 1\n2 TRIBUNAL DA RELACAO INVENTARIO 5 11 21\n1860 SIMAO IMBUIA VILA INVENTADA 12 4"

    def test_uma_linha_por_processo(self):
        for texto in ("=== p1\n" + self.PAGINA, self.PAGINA):
            r = indice_apeb.montar(texto)
            self.assertEqual(len(r), 2)
            self.assertIn("RITA CURIO VILA INVENTADA", r[0][1])

    def roda(self, texto, *args):
        saida, velho = io.StringIO(), sys.argv
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "indice.txt").write_text(texto, "utf-8")
            sys.argv = ["indice_apeb.py", str(Path(t) / "indice.txt"), *args]
            try:
                with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
                    indice_apeb.main()
            finally:
                sys.argv = velho
        return saida.getvalue()

    def test_anos_filtra_e_separa_o_que_nao_tem_data(self):
        texto = self.PAGINA + "\n1855 TRIBUNAL DA RELACAO INVENTARIO 5 12 22\nGASPAR SABIA VILA INVENTADA 9 1"
        so_1850 = self.roda(texto, "--anos", "1845-1855")
        antes, _, depois = so_1850.partition("SEM ANO LEGÍVEL")
        self.assertIn("BENTO JATOBA", antes)
        self.assertNotIn("SIMAO IMBUIA", so_1850)
        self.assertIn("GASPAR SABIA", depois, "1855 é o número do processo, e não a data")
        self.assertIn("SIMAO IMBUIA", self.roda(texto, "--anos", "1860"))
        self.assertEqual(self.roda(texto, "--busca", "IMBUIA", "--anos", "1840-1850"), "")

    def test_sem_anos_continua_como_era(self):
        self.assertEqual(self.roda(self.PAGINA, "--busca", "VILA").count("\n"), 2)
        for ruim in ("50", "1870-1850", "antes"):
            with self.assertRaises(SystemExit):
                self.roda(self.PAGINA, "--anos", ruim)

    def test_busca_com_acento_ou_minuscula(self):
        for termo in ("JATOBA", "jatoba", "Jatobá", "JATOBÁ", r"jatob[áa]\b", r"\bbento\s+jatob."):
            saida = self.roda(self.PAGINA, "--busca", termo)
            self.assertIn("BENTO JATOBA", saida, termo)
            self.assertNotIn("SIMAO IMBUIA", saida, termo)
        saida = self.roda(self.PAGINA, "--busca", "vila", "--sem", "Curió")
        self.assertIn("SIMAO IMBUIA", saida)
        self.assertNotIn("BENTO JATOBA", saida, "o --sem também vale com acento e minúscula")


class TabelaDeMunicipios(unittest.TestCase):
    def test_fato_antes_do_primeiro_codigo_diz_qual_e(self):
        fato, codigo = "1890 a 1900   Vila Velha do Ipê", "2999999 Vila do Ipê"
        self.assertEqual(monta_tabela.genealogia(f"Código e ano\n{codigo}\n{fato}"), {"2999999": ("Vila do Ipê", [[1890, 1900, "Vila Velha do Ipê"]])})
        for linha in (fato, "desmembrado de Jatobá", "Vila Velha do Ipê"):
            with self.assertRaisesRegex(ValueError, "fato antes do primeiro código"):
                monta_tabela.genealogia(f"Código e ano\n{linha}\n{codigo}")


class Confere(unittest.TestCase):
    def test_acha_dado_pessoal(self):
        # partido em dois para o próprio teste não ser apontado
        casos = {
            "CPF": "meu cpf é 529.982." + "247-25",
            "telefone": "ligue (11) 91234" + "-5678",
            "e-mail": "fulano" + "@provedor.com.br",
            "matrícula de certidão": "123456 01 55" + " 1935 1 00012 034 0000567 00",
            "código de ficha do FamilySearch": "ficha " + "AB1C" + "-" + "2DE",
            "link de registro do FamilySearch": "ark:/61903/" + "1:1:" + "ABCD",
        }
        for tipo, linha in casos.items():
            self.assertIn(tipo, confere.dados_pessoais(linha), linha)
        # Celular com espaço depois do nove (ex.: (11) 9 NNNN-NNNN) também deve ser apontado
        self.assertIn("telefone", confere.dados_pessoais("ligue (11) 9 1234" + "-5678"))
        self.assertIn("telefone", confere.dados_pessoais("11 9 1234" + "-5678"))
        # E-mail pessoal em .edu.br, .org.br, em itálico ou precedido de pontuação também deve ser apontado
        self.assertIn("e-mail", confere.dados_pessoais("joao.silva" + "@universidade.edu.br"))
        self.assertIn("e-mail", confere.dados_pessoais("maria" + "@instituto.org.br"))
        self.assertIn("e-mail", confere.dados_pessoais("_joao.silva" + "@provedor.com_"))
        self.assertIn("e-mail", confere.dados_pessoais("__ana" + "@provedor.com__"))
        self.assertIn("e-mail", confere.dados_pessoais("-joao" + "@provedor.com"))
        self.assertIn("e-mail", confere.dados_pessoais("+joao" + "@provedor.com"))
        self.assertIn("e-mail", confere.dados_pessoais("E-mail:.joao" + "@provedor.com"))
        # Gente que trabalha em tribunal, câmara ou arquivo, e domínio de família
        for quem, onde in (("joao.silva", "tjsp.jus.br"), ("ana", "camara.leg.br"), ("rita", "arquivos.pt"), ("contato", "familiajatoba.org.br")):
            self.assertIn("e-mail", confere.dados_pessoais(f"{quem}@{onde}"), onde)

    def test_varios_alertas_na_mesma_linha(self):
        # inclusive com algarismo que não é o do teclado comum
        fone, email, codigo = "１２ ３４５６" + "-７８９０", "curio" + "@invalid.test", "ABC1" + "-DEF"
        linha = f"{codigo} {email} {fone}"
        self.assertEqual(confere.dados_pessoais(linha), ["telefone", "e-mail", "código de ficha do FamilySearch"])
        self.assertEqual(confere.dados_pessoais(linha, codigo=False), ["telefone", "e-mail"])
        self.assertEqual(confere.dados_pessoais("٥٢٩.٩٨٢." + "٢٤٧-٢٥"), ["CPF"])
        self.assertEqual(confere.dados_pessoais("55 - @ sem dados"), [])

    def test_nao_reclama_a_toa(self):
        for linha in (
            "de 1851 a 1891 e de 1897-1902",
            "0003741-14.2019.2.00.0000",
            "atendimento@arquivo.sp.gov.br",
            "acervo@universidade.edu.br",
            "_acervo@universidade.edu.br_",
            "contato@curia.org.br",
            "consulta@dglab.gov.pt",
            "playwright@1.61.1",
            "EAP703",
            "000000 01 55 1935 1 00012 034 0000567 00",
        ):
            self.assertEqual(confere.dados_pessoais(linha), [], linha)

    def test_pega_foto_link_e_ancora_quebrada(self):
        with tempfile.TemporaryDirectory() as t:
            raiz = Path(t)
            (raiz / "certidao.jpg").write_bytes(b"\xff\xd8\xff")
            fotos = raiz / "exemplo" / "arvore" / "fotos"
            fotos.mkdir(parents=True)
            (fotos / "certidao-de-verdade.png").write_bytes(b"\x89PNG")
            (fotos / "1868_batismo_manuel-jequitiba.png").write_bytes(b"\x89PNG")
            (raiz / "alvo.md").write_text("# Título Real\n\n## Seção Válida\n\n## Pasta minha_familia e _itálico_\n", "utf-8")
            (raiz / "a.md").write_text(
                "[b](nao-existe.md) [ok](alvo.md#seção-válida) [und](alvo.md#pasta-minha_familia-e-itálico) [ruim](alvo.md#nao-existe) `[falso](ignorar.md)`",
                "utf-8",
            )
            r = " ".join(confere.conferir(raiz))
            self.assertIn("certidao.jpg", r)
            self.assertIn("certidao-de-verdade.png", r)
            self.assertNotIn("1868_batismo", r)
            self.assertIn("nao-existe.md", r)
            self.assertIn("alvo.md#nao-existe", r)
            self.assertNotIn("alvo.md#seção-válida", r)
            self.assertNotIn("alvo.md#pasta-minha_familia-e-itálico", r)
            self.assertNotIn("ignorar.md", r)

    def test_pasta_da_familia_fica_fora_do_git(self):
        self.assertIn("minha-familia/", (RAIZ / ".gitignore").read_text("utf-8").split())


if __name__ == "__main__":
    unittest.main()
