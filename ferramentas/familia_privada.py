"""Primeiras gerações privadas, separadas do índice de falecidos."""

ACOES = (
    "Conferir apenas material já disponível, sem pedir documentos. Separar residência de naturalidade.",
    "Conferir fichas do ramo autorizado na árvore privada, fontes e lista de pessoas.",
    "Examinar histórico de vínculos, notas e recordações acessíveis desse ramo.",
    "Comparar a árvore com os relatos. Preparar vínculos ausentes sem editar o site.",
    "Localizar catálogos e cobertura por cidade e período, sem nomes nem datas pessoais nas consultas públicas.",
    "Registrar lacunas internamente e conferir alternativas gratuitas sem solicitar documentos.",
    "Revisar indícios de falecimento. Sem prova, manter a busca nominal suspensa e registrar a lacuna.",
)


def instalar(db):
    db.execute("""CREATE TABLE IF NOT EXISTS candidatos(
        pessoa INTEGER REFERENCES pessoas(id), codigo TEXT, fonte TEXT, evento TEXT,
        confronto TEXT, nota TEXT, PRIMARY KEY(pessoa,codigo,fonte))""")
    db.execute("""CREATE TABLE IF NOT EXISTS familiares(
        raiz INTEGER REFERENCES pessoas(id), pos INTEGER, nome TEXT, fonte TEXT, detalhe TEXT,
        historico INTEGER REFERENCES pessoas(id), PRIMARY KEY(raiz,pos))""")


    if "prioridade" not in {r[1] for r in db.execute("PRAGMA table_info(familiares)")}:
        db.execute("ALTER TABLE familiares ADD COLUMN prioridade INTEGER")


    # Atualiza instruções antigas sem reabrir tarefas ou alterar o diário.
    with db:
        if db.execute("INSERT OR IGNORE INTO versoes VALUES('pesquisa-autonoma')").rowcount:
            for ordem in (-7, -2):
                db.execute("""UPDATE tarefas SET acao=substr(acao,1,instr(acao,' · ')+2) || ?
                              WHERE ordem=? AND instr(acao,' · ')>0 AND estado='pendente'""",
                           (ACOES[ordem], ordem))


def comandos(sub):
    sub.add_parser("painel").add_argument("chave")
    c = sub.add_parser("candidato")
    for campo in ("chave", "codigo", "fonte", "evento", "confronto", "nota"):
        c.add_argument(campo)
    sub.add_parser("comparar")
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
        """INSERT INTO familiares(raiz,pos,nome,fonte,detalhe,historico) VALUES(?,?,?,?,?,?)
        ON CONFLICT(raiz,pos) DO UPDATE SET nome=excluded.nome,fonte=excluded.fonte,
        detalhe=excluded.detalhe,historico=excluded.historico""",
        (raiz, a.pos, a.nome, a.fonte, a.detalhe, historico),
    )
    db.executemany(
        "INSERT OR IGNORE INTO tarefas(pessoa,ordem,acao) VALUES(?,?,?)",
        [(raiz, i - len(ACOES), f"{a.chave} · {acao}") for i, acao in enumerate(ACOES)],
    )
    if not anterior or tuple(anterior)[2:6] != (a.nome, a.fonte, a.detalhe, historico):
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


def candidato(db, chave, codigo, fonte, evento, confronto, nota):
    pessoa = db.execute(
        "SELECT id FROM pessoas WHERE chave=? AND obito!=''", (chave,)
    ).fetchone()
    if not pessoa or not all(x.strip() for x in (codigo, fonte, evento, nota)):
        raise ValueError(
            "Exige falecido identificado, código, fonte, evento e justificativa."
        )
    if confronto not in ("nome", "contexto", "vinculo", "contradicao"):
        raise ValueError("Tipo de confronto inválido.")
    db.execute(
        """INSERT INTO candidatos VALUES(?,?,?,?,?,?)
        ON CONFLICT(pessoa,codigo,fonte) DO UPDATE SET evento=excluded.evento,
        confronto=excluded.confronto,nota=excluded.nota""",
        (pessoa[0], codigo.strip(), fonte.strip(), evento, confronto, nota),
    )


def comparar(db):
    linhas = db.execute("""SELECT p.chave,c.codigo,c.fonte,c.evento,c.confronto,c.nota
        FROM candidatos c JOIN pessoas p ON p.id=c.pessoa ORDER BY p.id,c.codigo,c.fonte""")
    from itertools import groupby

    for (chave, codigo), grupo in groupby(linhas, lambda r: (r[0], r[1])):
        dados = list(grupo)
        tipos = {r[4] for r in dados}
        if "contradicao" in tipos:
            estado = "conflito a resolver"
        elif "vinculo" in tipos:
            estado = "vínculo a conferir no original"
        else:
            estado = "sem vínculo familiar demonstrado"
        yield f"{chave} · {codigo} · {estado}"
        for r in dados:
            yield f"  {r[3]} · {r[4]} · {r[5]} · {r[2]}"


def painel(db, base, chave):
    """Gera uma cópia local por ramo, sem sobrescrever a árvore editada pela família."""
    import json
    import subprocess
    import sys
    from pathlib import Path

    registros = db.execute("""
        SELECT f.* FROM familiares f JOIN pessoas p ON p.id=f.raiz
        WHERE p.chave=? ORDER BY f.pos
    """, ("privado/" + chave,)).fetchall()
    if not registros:
        raise ValueError("Ramo inexistente. Registre a família primeiro.")
    pasta = base / f"ramo-{registros[0]['raiz']}"
    dados = pasta / "dados"
    dados.mkdir(parents=True, exist_ok=True)
    pessoas = []
    for r in registros:
        pos = r["pos"]
        pessoa = {"pos": pos, "nome": r["nome"] if r["historico"] else "Pessoa viva",
                  "vivo": not r["historico"]}
        if r["historico"]:
            pessoa["morte"] = {"texto": "Já morreu"}
        if pos > 1:
            pessoa.update(sexo="F" if pos % 2 else "M", nivel="familia",
                          passo={"filho_pos": pos // 2, "por_que": "Relato a conferir."})
        pessoas.append(pessoa)
    (dados / "pessoas.json").write_text(json.dumps({"pessoas": pessoas}), encoding="utf8")
    scripts = Path(__file__).resolve().parent
    pagina = pasta / "arvore.html"
    subprocess.run([sys.executable, scripts / "arvore/monta.py", dados,
                    pasta / "fotos", pagina, "--sem-vivos"], check=True)
    resultado = subprocess.check_output([sys.executable, scripts / "proximo.py",
                                         "--dados", dados, "--json", "--posicoes"])
    prioridades = {}
    for sugestao in json.loads(resultado):
        print("Prioridade interna do agente, sem delegar ao usuário", sugestao["faca"], sugestao["porque"], sep=" — ")
        for pos in sugestao["posicoes"]:
            prioridades.setdefault(pos, len(prioridades) + 1)
    db.executemany("UPDATE familiares SET prioridade=? WHERE raiz=? AND pos=?",
                   [(prioridades.get(r["pos"]), r["raiz"], r["pos"]) for r in registros])
    return pagina
