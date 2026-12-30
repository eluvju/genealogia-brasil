"""Primeiras gerações privadas, separadas do índice de falecidos."""

ACOES = (
    "Conferir documentos locais, evidências e relatos. Separar residência de naturalidade.",
    "Conferir fichas do ramo autorizado na árvore privada, fontes e lista de pessoas.",
    "Examinar histórico de vínculos, notas e recordações acessíveis desse ramo.",
    "Comparar a árvore com os relatos. Preparar vínculos ausentes sem editar o site.",
    "Localizar catálogos e cobertura por cidade e período, sem nomes nem datas pessoais nas consultas públicas.",
    "Identificar o registro que resolve cada lacuna. Conferir o procedimento oficial e preparar pedido privado sem enviar.",
    "Revisar indícios de falecimento. Sem prova, manter a busca nominal suspensa e registrar a lacuna.",
)


def instalar(db):
    db.execute("""CREATE TABLE IF NOT EXISTS familiares(
        raiz INTEGER REFERENCES pessoas(id), pos INTEGER, nome TEXT, fonte TEXT, detalhe TEXT,
        historico INTEGER REFERENCES pessoas(id), PRIMARY KEY(raiz,pos))""")


def comandos(sub):
    p = sub.add_parser("familia")
    p.add_argument("chave")
    p.add_argument("pos", type=int)
    p.add_argument("nome")
    p.add_argument("fonte")
    p.add_argument("detalhe")
    p.add_argument("--obito")


def registrar(db, a, planejar):
    if (
        not all(x.strip() for x in (a.chave, a.nome, a.fonte, a.detalhe))
        or not 1 <= a.pos <= 1023
    ):
        raise ValueError("Informe chave, posição, nome ou ?, fonte e detalhe.")
    if a.obito is not None and (not a.obito.strip() or a.nome.strip() == "?"):
        raise ValueError("Exige pessoa identificada e fonte de falecimento.")
    chave = "privado/" + a.chave
    raiz = planejar(db, chave, "Família privada", "", "")
    if (
        a.pos > 1
        and not db.execute(
            "SELECT 1 FROM familiares WHERE raiz=? AND pos=?", (raiz, a.pos // 2)
        ).fetchone()
    ):
        raise ValueError("Registre primeiro o descendente.")
    anterior = db.execute(
        "SELECT * FROM familiares WHERE raiz=? AND pos=?", (raiz, a.pos)
    ).fetchone()
    if anterior and anterior["nome"] not in ("?", a.nome):
        raise ValueError("Conflito de nomes na mesma posição. Confira a fonte.")
    historico = anterior["historico"] if anterior else None
    if a.obito:
        historico = planejar(db, f"asc/{a.chave}/{a.pos}", a.nome, "", a.obito)
    db.execute(
        """INSERT INTO familiares VALUES(?,?,?,?,?,?)
        ON CONFLICT(raiz,pos) DO UPDATE SET nome=excluded.nome,fonte=excluded.fonte,
        detalhe=excluded.detalhe,historico=excluded.historico""",
        (raiz, a.pos, a.nome, a.fonte, a.detalhe, historico),
    )
    db.executemany(
        "INSERT OR IGNORE INTO tarefas(pessoa,ordem,acao) VALUES(?,?,?)",
        [(raiz, i - len(ACOES), f"{a.chave} · {acao}") for i, acao in enumerate(ACOES)],
    )
    if not anterior or tuple(anterior)[2:] != (a.nome, a.fonte, a.detalhe, historico):
        tarefa = db.execute(
            "SELECT id FROM tarefas WHERE pessoa=? AND ordem=-1", (raiz,)
        ).fetchone()[0]
        db.execute(
            "INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(?,?,?,?)",
            (tarefa, "relato privado", a.fonte, f"{a.pos} · {a.nome} · {a.detalhe}"),
        )
        db.execute(
            "UPDATE tarefas SET estado='pendente' WHERE pessoa=? AND ordem IN (-4,-2,-1)",
            (raiz,),
        )


def arvore(db):
    for chave, raiz in db.execute(
        "SELECT chave,id FROM pessoas WHERE id IN (SELECT raiz FROM familiares)"
    ):
        yield f"Ramo privado · {chave[8:]}"
        membros = {
            r["pos"]: r
            for r in db.execute("SELECT * FROM familiares WHERE raiz=?", (raiz,))
        }

        def ramo(pos, nivel):
            if pos not in membros:
                return
            r = membros[pos]
            label = "" if pos == 1 else ("mãe" if pos % 2 else "pai") + " · "
            nome = "a identificar" if r["nome"] == "?" else r["nome"]
            yield (
                "  " * nivel
                + label
                + nome
                + " · "
                + r["detalhe"]
                + " ["
                + r["fonte"]
                + "]"
            )
            for filho in (2 * pos, 2 * pos + 1):
                yield from ramo(filho, nivel + 1)

        yield from ramo(1, 0)
