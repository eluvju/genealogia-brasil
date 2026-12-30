"""Fila local de pesquisa. O agente consulta as fontes e registra evidências."""
import argparse
import html
import os
import sqlite3
from contextlib import closing
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / 'minha-familia'
ACOES = (
    'Buscar na web o nome completo entre aspas, com e sem cidade, em obituários e listas de falecimentos',
    'Conferir a ficha, parentes e fontes na árvore do FamilySearch',
    'Procurar registro civil de óbito e confrontar filiação, idade e local',
    'Procurar casamento e conferir cônjuge e filiação',
    'Procurar nascimento ou batismo e conferir os pais',
    'Consultar jornais locais e arquivos históricos com variantes de grafia',
    'Comparar homônimos, datas e vínculos com fonte independente',
)
ESTADOS = ('pista', 'sem_resultado', 'bloqueada', 'descartada', 'conferida')


def abrir(base):
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(base / 'investigacao.sqlite')
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""
    CREATE TABLE IF NOT EXISTS pessoas(
      id INTEGER PRIMARY KEY, chave TEXT UNIQUE NOT NULL, nome TEXT, lugar TEXT,
      obito TEXT, origem INTEGER REFERENCES tarefas(id), vinculo TEXT);
    CREATE TABLE IF NOT EXISTS tarefas(
      id INTEGER PRIMARY KEY, pessoa INTEGER REFERENCES pessoas(id), ordem INTEGER,
      acao TEXT, estado TEXT DEFAULT 'pendente', UNIQUE(pessoa,ordem));
    CREATE TABLE IF NOT EXISTS diario(
      id INTEGER PRIMARY KEY, tarefa INTEGER REFERENCES tarefas(id), estado TEXT,
      fonte TEXT, nota TEXT, momento TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    return db


def planejar(db, chave, nome, lugar, obito, origem=None, vinculo=''):
    antigo = db.execute('SELECT * FROM pessoas WHERE chave=?', (chave,)).fetchone()
    if antigo:
        if (antigo['nome'], antigo['lugar'], antigo['origem'], antigo['vinculo']) != (nome,lugar,origem,vinculo):
            raise ValueError('Chave já usada para outra ficha.')
        if antigo['obito'] or not obito:
            return antigo['id']
        pid = antigo['id']
        db.execute('UPDATE pessoas SET obito=? WHERE id=?', (obito,pid))
    else:
        pid = db.execute('INSERT INTO pessoas(chave,nome,lugar,obito,origem,vinculo) VALUES(?,?,?,?,?,?)',
                         (chave,nome,lugar,obito,origem,vinculo)).lastrowid
    if obito:
        db.executemany('INSERT INTO tarefas(pessoa,ordem,acao) VALUES(?,?,?)',
                       [(pid,i,a) for i,a in enumerate(ACOES)])
    return pid


def registrar(db, tarefa, estado, fonte, nota, parentes=()):
    if estado not in ESTADOS or not fonte.strip() or not nota.strip():
        raise ValueError('Indique estado, fonte ou tentativa, e conclusão ou motivo.')
    if parentes and estado not in ('pista','conferida'):
        raise ValueError('Parentes exigem uma pista ou fonte conferida.')
    if not db.execute("UPDATE tarefas SET estado=? WHERE id=? AND estado='pendente'",
                      (estado,tarefa)).rowcount:
        raise ValueError('Tarefa inexistente ou já encerrada.')
    db.execute('INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(?,?,?,?)',
               (tarefa,estado,fonte,nota))
    for chave,vinculo,nome in parentes:
        if vinculo not in ('pai','mãe') or not nome.strip() or not chave.strip():
            raise ValueError('Informe chave, pai ou mãe e nome.')
        planejar(db,chave,nome,'','',tarefa,vinculo)


def fila(db):
    return db.execute("""SELECT t.id,p.nome,p.lugar,t.acao FROM tarefas t
      JOIN pessoas p ON p.id=t.pessoa WHERE estado='pendente' AND p.obito!=''
      ORDER BY ordem,t.id""").fetchall()


def arvore(db, base):
    total = db.execute('SELECT COUNT(*) FROM tarefas').fetchone()[0]
    pendentes = fila(db)
    linhas = ['Árvore de investigação — vínculos candidatos, sem confirmação automática',
              f'{total} tarefas · {len(pendentes)} pendentes', '']
    def ramo(p, nivel):
        prefixo = '  '*nivel + ('└─ ' if nivel else '')
        linhas.append(prefixo + (p['vinculo']+'? ' if nivel else '') + p['nome'] +
                      (' · óbito informado' if p['obito'] else ' · busca suspensa até comprovar óbito'))
        if p['obito']:
            linhas.append('  '*(nivel+1) + 'Referência: ' + p['obito'])
        for filho in db.execute('''SELECT p.* FROM pessoas p JOIN tarefas t ON t.id=p.origem
                                   WHERE t.pessoa=? ORDER BY p.id''',(p['id'],)):
            ramo(filho,nivel+1)
    for p in db.execute('SELECT * FROM pessoas WHERE origem IS NULL'):
        ramo(p,0)
    if pendentes:
        linhas.append('\nPróximas verificações')
        for t in pendentes:
            linhas.append(f"{t['id']} · {t['nome']} · {t['acao']}")
    linhas.append('\nReferências e tentativas')
    for r in db.execute('SELECT tarefa,estado,fonte,nota FROM diario ORDER BY id'):
        linhas.append(' · '.join(map(str,r)))
    pagina = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Investigação</title><style>body{margin:5%;color:#163d32;background:#faf8ed}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.7 monospace}</style><pre>'
    temporario = base / f'.arvore-{os.getpid()}.tmp'
    temporario.write_text(pagina+html.escape('\n'.join(linhas))+'</pre>', encoding='utf8')
    temporario.replace(base/'arvore-investigacao.html')


def main():
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='op',required=True)
    p = sub.add_parser('iniciar')
    for campo in ['chave','nome','lugar','fonte_obito']:
        p.add_argument(campo)
    p = sub.add_parser('registrar')
    p.add_argument('id',type=int)
    p.add_argument('estado',choices=ESTADOS)
    p.add_argument('fonte')
    p.add_argument('nota')
    p.add_argument('--parente',nargs=3,action='append',default=[],metavar=('CHAVE','VINCULO','NOME'))
    for op in ['liberar','reabrir']:
        p=sub.add_parser(op)
        p.add_argument('id',type=int)
        p.add_argument('motivo')
    sub.add_parser('auditar')
    sub.add_parser('proxima')
    a=ap.parse_args()
    with closing(abrir(BASE)) as db:
        with db:
            if a.op=='iniciar':
                if not all(x.strip() for x in (a.chave,a.nome,a.fonte_obito)):
                    ap.error('Faltam identificação e referência de óbito.')
                planejar(db,a.chave,a.nome,a.lugar,a.fonte_obito)
            elif a.op=='registrar':
                registrar(db,a.id,a.estado,a.fonte,a.nota,a.parente)
            elif a.op=='liberar':
                p=db.execute("SELECT * FROM pessoas WHERE id=? AND obito=''",(a.id,)).fetchone()
                if not p or not a.motivo.strip():
                    ap.error('Informe ID de pessoa suspensa e referência do óbito.')
                planejar(db,p['chave'],p['nome'],p['lugar'],a.motivo,p['origem'],p['vinculo'])
            elif a.op=='reabrir':
                if not a.motivo.strip() or not db.execute("UPDATE tarefas SET estado='pendente' WHERE id=? AND estado!='pendente'",(a.id,)).rowcount:
                    ap.error('Informe tarefa encerrada e motivo.')
                db.execute("INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(?,'pendente','reabertura',?)",(a.id,a.motivo))
        arvore(db,BASE)
        tarefas=fila(db)
        print('Pendentes:',len(tarefas))
        for t in tarefas if a.op=='auditar' else tarefas[:1]:
            print(*t,sep=' | ')
        if a.op=='auditar':
            for r in db.execute("SELECT id,nome FROM pessoas WHERE obito=''"):
                print('Pessoa suspensa:',*r)
            for r in db.execute("SELECT tarefa,estado,fonte,nota FROM diario ORDER BY id"):
                print(*r,sep=' | ')
            if tarefas:
                raise SystemExit(2)


if __name__=='__main__':
    main()
