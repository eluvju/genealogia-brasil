"""Testes do campo "retrato" do monta.py. Rode: python3 ferramentas/arvore/teste_retratos.py"""
import base64, json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import monta as m  # noqa: E402

JPG = base64.b64decode('/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AKp//2Q==')
RUI = {'nome': 'Rui Curió', 'anos': '1880 a 1930', 'nivel': 'provado'}


def retratos(d):
    """{endereço: retrato}. "2" é a posição, "2:1" um irmão, "2:p0" outro par, "2:1/0" o filho do irmão."""
    r = {}

    def olha(k, x):
        if x.get('retrato'):
            r[k] = x['retrato']
        for campo, letra in (('irmaos', '' if k.isdigit() else 'i'), ('pares', 'p'), ('filhos', 'f' if k.isdigit() else '')):
            for i, y in enumerate(x.get(campo) or []):
                olha(f'{k}{":" if k.isdigit() else "/"}{letra}{i}', y)
    for p in d['pessoas']:
        olha(str(p['pos']), p)
    for x in d['parentes']:
        olha(x['id'], x)
    return r


class Retratos(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.p = pathlib.Path(self.t.name)
        (self.p / 'dados').mkdir()
        (self.p / 'fotos').mkdir()
        for n in ('casal.jpg', 'retrato-bento.jpg', 'grupo-com-clara.jpg'):
            self.foto(n, n)

    def tearDown(self):
        self.t.cleanup()

    def foto(self, nome, marca):  # o que vem depois do fim da imagem não entra na página, e faz cada arquivo ser diferente
        (self.p / 'fotos' / nome).write_bytes(JPG + marca.encode())

    def grava(self, nome, x):
        (self.p / 'dados' / f'{nome}.json').write_text(json.dumps(x), 'utf-8')

    def faz(self, pai=None, eu=None, doc=None, sem_vivos=False, com_vivos=False, mais=(), parentes=()):
        self.grava('pessoas', {'pessoas': [{'pos': 1, 'nome': 'Clara Sabiá', 'sexo': 'F', 'vivo': True, **(eu or {})},
                                           {'pos': 2, 'nome': 'Bento Sabiá', 'sexo': 'M', 'morte': {'texto': '1950', 'ano': 1950}, 'nivel': 'provado', **(pai or {})}, *mais]})
        self.grava('documentos', {'documentos': [{'slug': 'casal', 'titulo': 'Retrato do casal', 'tipo': 'foto', 'ano': 1930, 'transcricao': 'Embaixo está escrito: os noivos.', 'foto': 'casal.jpg', 'papeis': [{'pos': 2, 'papel': 'na foto'}], **(doc or {})}]})
        self.grava('parentes', {'parentes': list(parentes)})
        h, avisos, _ = m.monta(self.p / 'dados', self.p / 'fotos', sem_vivos, hoje=2026, com_vivos=com_vivos)
        d = json.loads(h.split('id="dados">', 1)[1].split('</script>', 1)[0])
        return d, retratos(d), avisos

    def test_recorte_de_documento_nao_repete_a_foto(self):
        d, r, _ = self.faz({'retrato': {'foto': 'casal.jpg', 'corte': [.1, .1, .4], 'por': 'A legenda diz.'}})
        self.assertEqual(r, {'2': {'docs': ['casal'], 'corte': [.1, .1, .4], 'por': 'A legenda diz.'}})
        self.assertEqual(list(d['fotos']), ['casal.jpg'])

    def test_foto_propria_entra_sem_o_nome_do_arquivo(self):
        d, r, _ = self.faz({'retrato': 'retrato-bento.jpg'})
        self.assertEqual(r, {'2': {'foto': 'retrato-1'}})
        self.assertEqual(sorted(d['fotos']), ['casal.jpg', 'retrato-1'])

    def test_corte_em_foto_que_nao_esta_na_pagina_nao_leva_o_grupo_junto(self):
        d, r, avisos = self.faz({'retrato': {'foto': 'grupo-com-clara.jpg', 'corte': [0, 0, .5]}})
        self.assertEqual((r, list(d['fotos'])), ({}, ['casal.jpg']))
        self.assertTrue(any('recorte antes' in a for a in avisos))

    def test_retratos_de_vivos_so_entram_com_com_vivos(self):
        gente = [{'nome': 'Davi Sabiá', 'sexo': 'M', 'vivo': True, 'retrato': 'retrato-bento.jpg'}, {'nome': 'Ivo Sabiá', 'sexo': 'M', 'anos': 'nasceu em 1950', 'retrato': 'retrato-bento.jpg'}]
        eu = {'retrato': 'retrato-bento.jpg', 'irmaos': gente}
        for sem_vivos in (False, True):
            with self.subTest(sem_vivos=sem_vivos):
                d, r, avisos = self.faz(eu=eu, sem_vivos=sem_vivos)
                self.assertEqual(r, {})
                self.assertFalse(any(k.startswith('retrato-') for k in d['fotos']))
                self.assertEqual(sum('o retrato não entrou' in a for a in avisos), 3)
        d, r, avisos = self.faz(eu=eu, com_vivos=True)
        self.assertEqual(r, dict.fromkeys(['1', '1:0', '1:1'], {'foto': 'retrato-1'}))
        self.assertTrue(d['fotos']['retrato-1'].startswith('data:image/jpeg;base64,'))
        self.assertFalse(any('o retrato não entrou' in a for a in avisos))

    def test_todo_parente_que_ja_morreu_pode_ter(self):
        x = {'anos': '1890 a 1940', 'retrato': 'retrato-bento.jpg'}
        d, r, avisos = self.faz({'irmaos': [{'nome': 'Rui Sabiá', 'anos': '1888 a 1930', 'filhos': [{'nome': 'Ivo Sabiá', **x}]}, {'nome': 'Alípio Sabiá', **x}], 'pares': [{'nome': 'Joana Imbuia', **x}]}, parentes=[{'slug': 'zeca', 'nome': 'Zeca Sabiá', 'filho_de': ['p2', '?'], **x}])
        self.assertEqual(r, dict.fromkeys(['2:0/0', '2:1', '2:p0', 's:zeca'], {'foto': 'retrato-1'}))
        self.assertEqual([a for a in avisos if 'retrato' in a], [])

    def test_linha_solta_nao_mostra_retrato(self):
        d, r, avisos = self.faz({'irmaos_e_filhos': [{'nome': 'Ana Sabiá', 'relacao': 'irmã', 'anos': '1890 a 1940', 'retrato': 'retrato-bento.jpg'}]})
        self.assertNotIn('retrato-', json.dumps(d))
        self.assertTrue(any('parentes.json' in a for a in avisos))

    def test_mesma_pessoa_em_mais_de_um_lugar(self):
        """A página usa a ficha da posição que vale. O retrato vai para ela, esteja escrito onde estiver."""
        for dona in (4, 6, 14):
            with self.subTest(dona=dona):
                mais = [{'pos': 3, 'nome': 'Ana Curió', 'anos': '1910 a 1960', 'nivel': 'provado'}, {'pos': 7, 'nome': 'Eva Curió', 'anos': '1890 a 1960', 'nivel': 'provado'},
                        *({'pos': q, **RUI, **({'mesmo_que': 4} if q != 4 else {}), **({'retrato': 'retrato-bento.jpg'} if q == dona else {})} for q in (4, 6, 14))]
                self.assertEqual(self.faz(mais=mais)[1]['4'], {'foto': 'retrato-1'})

    def test_mesma_pessoa_com_a_ficha_da_foto_fora_da_arvore(self):
        self.grava('familia', {'fora': [4]})
        mais = [{'pos': 3, 'nome': 'Ana Curió', 'anos': '1910 a 1960', 'nivel': 'provado'}, {'pos': 7, 'nome': 'Eva Curió', 'anos': '1890 a 1960', 'nivel': 'provado'},
                {'pos': 4, **RUI, 'retrato': 'retrato-bento.jpg'}, {'pos': 6, **RUI, 'mesmo_que': 4}, {'pos': 14, **RUI, 'mesmo_que': 4}]
        d, r, _ = self.faz(mais=mais)
        self.assertEqual((r['6'], 4 in [p['pos'] for p in d['pessoas']]), ({'foto': 'retrato-1'}, False))

    def test_o_que_nao_vale_e_avisado(self):
        for x in ({'foto': 'nao-existe.jpg'}, {'foto': 'casal.jpg', 'corte': [.8, 0, .4]}, {'foto': 'casal.jpg', 'corte': 'meio'}, {'foto': 'casal.jpg', 'corte': [0, 0, 0]}, 7, {}):
            with self.subTest(x=x):
                _, r, avisos = self.faz({'retrato': x})
                self.assertEqual(r, {})
                self.assertTrue(not x or any('o retrato não entrou' in a for a in avisos))

    def test_sem_vivos_troca_o_nome_do_arquivo_e_o_texto(self):
        d, r, _ = self.faz({'retrato': {'foto': 'retrato-bento.jpg', 'por': 'Clara Sabiá disse quem é.'}}, sem_vivos=True)
        self.assertEqual(r['2'], {'foto': 'retrato-1', 'por': 'Pessoa viva disse quem é.'})
        self.assertIn('retrato-1', d['fotos'])
        d, r, _ = self.faz({'retrato': {'foto': 'casal.jpg', 'corte': [0, 0, .5]}}, sem_vivos=True)
        self.assertEqual((r['2'], list(d['fotos'])), ({'docs': ['papel-1'], 'corte': [0, 0, .5]}, ['foto-1']))

    def test_sem_vivos_avisa_quando_a_legenda_tem_primeiro_nome_de_viva_e_de_falecida(self):
        outra = [{'pos': 3, 'nome': 'Clara Curió', 'sexo': 'F', 'anos': '1910 a 1960', 'nivel': 'provado'}]
        for por, avisa in (('Clara reconheceu quem é.', True), ('A legenda diz quem é.', False)):
            with self.subTest(por=por):
                avisos = self.faz({'retrato': {'foto': 'retrato-bento.jpg', 'por': por}}, mais=outra, sem_vivos=True)[2]
                self.assertEqual(any('confira quem é' in a for a in avisos), avisa)

    def test_a_foto_que_pode_mostrar_gente_viva_leva_o_recorte_junto(self):
        """O papel cita quem vive, ou é recente e ninguém transcreveu. A mesma foto com outro nome continua presa a ele."""
        self.foto('copia.jpg', 'casal.jpg')
        for doc in ({'papeis': [{'pos': 2, 'papel': 'na foto'}, {'pos': 1, 'papel': 'na foto'}]}, {'transcricao': None}, {'transcricao': 'Clara Sabiá guardou.'}):
            for x in ('casal.jpg', './casal.jpg', 'copia.jpg', {'foto': 'copia.jpg', 'corte': [0, 0, .5]}):
                with self.subTest(doc=doc, x=x):
                    d, r, _ = self.faz({'retrato': x}, doc=doc, sem_vivos=True)
                    self.assertEqual((r, d['fotos']), ({}, {}))
                    d, r, _ = self.faz({'retrato': x}, doc=doc)
                    self.assertEqual((r['2']['docs'], list(d['fotos'])), (['casal'], ['casal.jpg']))

    def test_o_registro_de_quem_vive_nao_volta_como_retrato(self):
        """A foto do registro de nascimento de quem está vivo sai da página, e não pode voltar pelo retrato do pai."""
        d, r, avisos = self.faz({'retrato': 'casal.jpg'}, doc={'titulo': 'Nascimento de Clara Sabiá', 'papeis': [{'pos': 1, 'papel': 'registrada'}, {'pos': 2, 'papel': 'pai'}]})
        self.assertEqual((r, d['fotos']), ({}, {}))
        self.assertTrue(any('papel que não entrou' in a for a in avisos))


if __name__ == '__main__':
    unittest.main()
