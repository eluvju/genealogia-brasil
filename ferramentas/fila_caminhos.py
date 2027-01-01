"""Catálogo do roteiro original e controle local de leitura por consulta."""

import re
from pathlib import Path

ROTEIRO = Path(__file__).resolve().parents[1] / "metodos/01-caminhos.md"
OFFSET = 1000  # preserva as sete tarefas e os IDs usados nas referências de parentes
GRUPOS = {
    "base": (
        1,
        2,
        3,
        5,
        6,
        19,
        21,
        23,
        26,
        29,
        31,
        32,
        39,
        48,
        54,
        59,
        61,
        71,
        83,
        101,
    ),
    "entrevista": (4,),
    "pedidos": (69, 79),
    "casamento": (7, 36, 56, 113, 141, 143, 149, 155, 160, 165, 173),
    "parentes": (8, 10, 11, 12, 13, 14, 42, 43, 45, 60, 84, 86, 88, 131, 139, 140, 147, 154, 169),
    "mulher": (9,),
    "filme": (
        15,
        16,
        17,
        74,
        81,
        82,
        111,
        119,
        122,
        126,
        128,
        129,
        130,
        133,
        144,
        150,
        153, 157, 161, 163, 166, 170, 171,
    ),
    "localidade": (18, 80, 100, 107, 132, 136, 142, 176),
    "documento": (20, 30, 34, 35, 38, 40, 41, 58, 85, 91, 104, 114, 115, 118, 146, 148),
    "arquivo": (22, 24, 25, 33, 37, 55, 65, 90, 99, 138, 174),
    "clero": (
        27,
        73,
    ),
    "assinatura": (28,),
    "obito": (46, 47, 57, 76, 93, 112, 120),
    "jornais": (49, 50, 110, 127),
    "historico": (51, 52, 68, 89, 94, 102, 108, 109, 125, 145),
    "imigracao": (53, 116, 117, 137, 152, 162, 175),
    "livro": (62, 63, 64, 66, 67, 135),
    "arvore": (70, 77, 78, 134),
    "impasse": (
        44,
        72,
        75,
        87,
    ),
    "opcional": (92, 124),
    "sao-paulo": (95, 103, 172),
    "portugal": (96, 97, 98, 105),
    "espanha": (106, 123),
    "italia": (121, 151, 164, 168),
    "europa-central": (156, 158, 159, 167),
}
RESTRITOS = frozenset({"opcional", "revisar", "entrevista", "pedidos"})
GRUPO = {n: g for g, nums in GRUPOS.items() for n in nums}


def catalogo():
    linhas = re.findall(r"^(\d+)\. (.+)$", ROTEIRO.read_text(encoding="utf8"), re.M)
    ids = [int(n) for n, _ in linhas]
    novos = [n for n in ids if n not in GRUPO]
    if novos:
        GRUPOS["revisar"] = tuple(novos)
        GRUPO.update(dict.fromkeys(novos, "revisar"))
    if (
        ids != list(range(1, len(ids) + 1))
        or set(ids) != GRUPO.keys()
        or sum(map(len, GRUPOS.values())) != len(ids)
    ):
        raise ValueError("Confira a numeração e os grupos de metodos/01-caminhos.md.")
    return {int(n): texto for n, texto in linhas}


CAMINHOS = catalogo()


def expandir(db, pid):
    db.executemany(
        """INSERT OR IGNORE INTO tarefas(pessoa,ordem,acao,estado)
        VALUES (?,?,?,?)""",
        [
            (
                pid,
                OFFSET + n,
                f"C{n:03} [{GRUPO[n]}] {texto}",
                "pendente" if GRUPO[n] == "base" else "avaliar",
            )
            for n, texto in CAMINHOS.items()
        ],
    )


def instalar(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS leituras(
      tarefa INTEGER REFERENCES tarefas(id), fonte TEXT NOT NULL,
      pagina INTEGER NOT NULL, lidos INTEGER NOT NULL, total INTEGER,
      tamanho INTEGER, ultima INTEGER NOT NULL, nota TEXT NOT NULL,
      momento TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(tarefa,fonte,pagina));
    CREATE TABLE IF NOT EXISTS revisoes(
      tarefa INTEGER REFERENCES tarefas(id), fonte TEXT, total INTEGER,
      PRIMARY KEY(tarefa,fonte));
    CREATE TABLE IF NOT EXISTS versoes(nome TEXT PRIMARY KEY);
    """)
    with db:
        # Filas anteriores ofereciam contato familiar sem solicitação do aluno.
        if db.execute("INSERT OR IGNORE INTO versoes VALUES('entrevista-guiada')").rowcount:
            db.execute("""UPDATE tarefas SET acao=?, estado='avaliar'
                          WHERE ordem=? AND estado IN ('avaliar','pendente')""",
                       (f"C004 [entrevista] {CAMINHOS[4]}", OFFSET + 4))
        # Filas antigas guardam o texto anterior, inclusive ao reabrir uma tarefa.
        if db.execute("INSERT OR IGNORE INTO versoes VALUES('autonomia-176')").rowcount:
            for n in (33, 69, 79, 90, 94, 99, 103, 106, 152, 158, 164, 167, 168):
                db.execute("UPDATE tarefas SET acao=? WHERE ordem=?",
                           (f"C{n:03} [{GRUPO[n]}] {CAMINHOS[n]}", OFFSET + n))
            db.executemany("UPDATE tarefas SET estado='avaliar' WHERE ordem=? AND estado='pendente'",
                           [(OFFSET + n,) for n in GRUPOS["pedidos"]])
        # A primeira versão de autonomia-176 já circulou sem estes três textos.
        if db.execute("INSERT OR IGNORE INTO versoes VALUES('leitura-176')").rowcount:
            for n in (4, 93, 174):
                db.execute("UPDATE tarefas SET acao=? WHERE ordem=?",
                           (f"C{n:03} [{GRUPO[n]}] {CAMINHOS[n]}", OFFSET + n))
        versao = f"roteiro{len(CAMINHOS)}"
        if not db.execute(
            "INSERT OR IGNORE INTO versoes VALUES(?)", (versao,)
        ).rowcount:
            return
        for p in db.execute("SELECT id FROM pessoas WHERE obito!=''").fetchall():
            expandir(db, p[0])
        # A revisão de buscas sem paginação só se aplica a bases sem roteiro anterior.
        if db.execute("SELECT 1 FROM versoes WHERE nome GLOB 'roteiro[0-9]*' AND nome != ?", (versao,)).fetchone():
            return
        # O legado não guardava contadores estruturados nem uma página final.
        for r in db.execute(
            "SELECT id FROM tarefas WHERE estado='sem_resultado'"
        ).fetchall():
            for fonte, nota in db.execute(
                "SELECT fonte,nota FROM diario WHERE tarefa=? AND estado='sem_resultado'",
                (r[0],),
            ):
                m = re.search(r"(?i)primeira página de ([0-9.]+) resultados", nota)
                if m:
                    db.execute(
                        "INSERT OR IGNORE INTO revisoes VALUES(?,?,?)",
                        (r[0], fonte, int(m[1].replace(".", ""))),
                    )
            db.execute("UPDATE tarefas SET estado='pendente' WHERE id=?", (r[0],))
            db.execute(
                """INSERT INTO diario(tarefa,estado,fonte,nota)
                VALUES(?,'pendente','revisão de cobertura','Rever busca antiga sem paginação comprovada')""",
                (r[0],),
            )


def ativar(db, chave, grupo, motivo, autorizado=False):
    if grupo not in GRUPOS or not motivo.strip():
        raise ValueError("Grupo e justificativa são obrigatórios.")
    if grupo in RESTRITOS:
        if not autorizado:
            raise ValueError("Caminhos opcionais exigem autorização.")
        banco = db.execute("PRAGMA database_list").fetchone()[2]
        if banco and Path(banco).with_name("rodada.txt").exists():
            raise ValueError("Rodadas automáticas não podem ativar grupos restritos.")
    p = db.execute(
        "SELECT id FROM pessoas WHERE chave=? AND obito!=''", (chave,)
    ).fetchone()
    if not p:
        raise ValueError("Ficha inexistente ou suspensa.")
    for n in GRUPOS[grupo]:
        r = db.execute(
            """UPDATE tarefas SET estado='pendente'
            WHERE pessoa=? AND ordem=? AND estado='avaliar' RETURNING id""",
            (p[0], OFFSET + n),
        ).fetchone()
        if r:
            db.execute(
                "INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(?,'pendente',?,?)",
                (r[0], grupo, motivo),
            )


def pagina(
    db, tarefa, fonte, numero, lidos, nota, total=None, tamanho=None, ultima=False
):
    fonte = fonte.strip()
    if not fonte or not nota.strip() or numero < 1 or lidos < 0:
        raise ValueError("Preencha consulta, página, quantidade lida e nota.")
    if not db.execute(
        "SELECT 1 FROM tarefas WHERE id=? AND estado='pendente'", (tarefa,)
    ).fetchone():
        raise ValueError("Ative ou reabra a tarefa antes de registrar páginas.")
    legado = db.execute(
        "SELECT total FROM revisoes WHERE tarefa=? AND fonte=?", (tarefa, fonte)
    ).fetchone()
    if numero == 1 and legado and total != legado[0]:
        raise ValueError(
            "Confirme o total original. Caso tenha mudado, registre outra consulta e sinalize o bloqueio da anterior."
        )
    anterior = db.execute(
        """SELECT * FROM leituras WHERE tarefa=? AND fonte=?
        ORDER BY pagina DESC LIMIT 1""",
        (tarefa, fonte),
    ).fetchone()
    if anterior:
        if anterior["ultima"] or numero != anterior["pagina"] + 1:
            raise ValueError("Consulta encerrada ou página fora de sequência.")
        if total is None and tamanho is None:
            total, tamanho = anterior["total"], anterior["tamanho"]
        if (total, tamanho) != (anterior["total"], anterior["tamanho"]):
            raise ValueError(
                "Mudou a consulta. Use uma nova referência para os novos filtros."
            )
    elif numero != 1:
        raise ValueError("A primeira página precisa ser registrada.")
    if total is not None or tamanho is not None:
        if total is None or total < 0 or not tamanho or tamanho < 1:
            raise ValueError("Informe total e tamanho da página juntos.")
        restantes = total - (numero - 1) * tamanho
        if lidos != min(tamanho, restantes) or (ultima and restantes > tamanho):
            raise ValueError("Página incompleta ou fim incompatível com o total.")
        ultima = restantes <= tamanho
    elif lidos == 0 and not ultima:
        raise ValueError("Falha de carregamento não é página lida.")
    db.execute(
        """INSERT INTO leituras(tarefa,fonte,pagina,lidos,total,tamanho,ultima,nota)
                  VALUES(?,?,?,?,?,?,?,?)""",
        (tarefa, fonte, numero, lidos, total, tamanho, int(ultima), nota),
    )


def retomadas(db):
    return db.execute("""SELECT tarefa,fonte,1 AS proxima,0 AS lidos,total FROM revisoes r
        WHERE NOT EXISTS(SELECT 1 FROM leituras l WHERE l.tarefa=r.tarefa AND l.fonte=r.fonte)
        UNION ALL SELECT tarefa,fonte,max(pagina)+1 AS proxima,sum(lidos) AS lidos,total
        FROM leituras GROUP BY tarefa,fonte HAVING max(ultima)=0 ORDER BY tarefa,fonte""").fetchall()


def verificar(db, tarefa, estado, unica, nota):
    r = db.execute("SELECT estado,ordem FROM tarefas WHERE id=?", (tarefa,)).fetchone()
    if not r or r["estado"] not in ("pendente", "avaliar"):
        raise ValueError("Tarefa inexistente ou já encerrada.")
    if r["estado"] == "avaliar" and estado != "descartada":
        raise ValueError("Ative o grupo antes de pesquisar.")
    abertas = [x for x in retomadas(db) if x["tarefa"] == tarefa]
    if abertas and estado != "bloqueada":
        raise ValueError(
            f"Leitura incompleta. Retome na página {abertas[0]['proxima']}."
        )
    if r["ordem"] == -3 and estado not in ("bloqueada", "descartada"):
        if not db.execute("SELECT 1 FROM leituras WHERE tarefa=?", (tarefa,)).fetchone():
            raise ValueError("Registre a cobertura do catálogo por entrada antes de concluir.")
    if estado == "sem_resultado":
        if re.search(r"(?i)\b(primeira|1[ªa]?)\s+página\s+de\s+\d+", nota):
            raise ValueError("A nota indica leitura parcial. Registre as páginas.")
        if (
            unica
            and db.execute(
                """SELECT 1 FROM diario WHERE tarefa=? AND
               (lower(nota) LIKE '%primeira página de %' OR lower(nota) LIKE '%página 1 de %')""",
                (tarefa,),
            ).fetchone()
        ):
            raise ValueError(
                "O histórico contém uma busca paginada. Registre as páginas."
            )
        existe = db.execute(
            "SELECT 1 FROM leituras WHERE tarefa=?", (tarefa,)
        ).fetchone()
        if not existe and not unica:
            raise ValueError("Registre as páginas ou declare uma fonte sem paginação.")


def comandos(sub):
    p = sub.add_parser("pagina")
    p.add_argument("id", type=int)
    p.add_argument("fonte")
    p.add_argument("numero", type=int)
    p.add_argument("lidos", type=int)
    p.add_argument("nota")
    p.add_argument("--total", type=int)
    p.add_argument("--tamanho", type=int)
    p.add_argument("--ultima", action="store_true")
    p = sub.add_parser("ativar")
    p.add_argument("chave")
    p.add_argument("grupo", choices=GRUPOS)
    p.add_argument("motivo")
    p.add_argument("--autorizado", action="store_true")
    p = sub.add_parser("caminhos")
    p.add_argument("chave")
    p.add_argument("--grupo", choices=GRUPOS)


def listar(db, chave, grupo):
    for r in db.execute(
        """SELECT t.id,t.ordem,t.estado,t.acao FROM tarefas t
            JOIN pessoas p ON t.pessoa=p.id WHERE p.chave=? AND t.ordem>? ORDER BY t.ordem""",
        (chave, OFFSET),
    ):
        if not grupo or GRUPO[r["ordem"] - OFFSET] == grupo:
            print(r["id"], r["estado"], r["acao"], sep=" | ")


def cobertura(db):
    for r in db.execute("""SELECT tarefa,fonte,max(pagina),sum(lidos),total,max(ultima)
                           FROM leituras GROUP BY tarefa,fonte"""):
        t, f, pag, lidos, total, fim = r
        yield f"{t} · {f} · {lidos}/{total if total is not None else '?'} · " + (
            "fim" if fim else f"retomar página {pag + 1}"
        )


def triagem(db):
    return db.execute("""SELECT t.id,p.chave,t.acao FROM tarefas t JOIN pessoas p ON p.id=t.pessoa
        WHERE estado='avaliar' AND p.obito!='' ORDER BY t.ordem=1004,t.ordem,t.id""").fetchall()


def reabrir(db, tarefa, motivo):
    r = db.execute("SELECT ordem,estado FROM tarefas WHERE id=?", (tarefa,)).fetchone()
    if not motivo.strip() or not r or r["estado"] in ("pendente", "avaliar"):
        raise ValueError("Informe tarefa encerrada e motivo.")
    estado = "avaliar" if GRUPO.get(r["ordem"] - OFFSET) in RESTRITOS else "pendente"
    db.execute("UPDATE tarefas SET estado=? WHERE id=?", (estado, tarefa))
    db.execute(
        "INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(?,?,'reabertura',?)",
        (tarefa, estado, motivo),
    )
