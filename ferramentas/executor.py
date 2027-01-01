"""Supervisor local de uma sessão T3 dedicada. Não coleta páginas nem altera o banco."""

import argparse
import fcntl
import json
import os
import secrets
import sqlite3
import subprocess
import time
from contextlib import closing
from pathlib import Path

if __package__:
    from . import motor
else:
    import motor


def estado(base):
    with closing(
        sqlite3.connect(
            (base / "investigacao.sqlite").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        tarefas = motor.fila(db) or motor.caminhos.triagem(db)
        saldo = motor.saldo(db)
        if not tarefas:
            return None, {}, saldo
        progresso = {}
        for t in db.execute("""SELECT t.id,t.estado,count(l.pagina) paginas FROM tarefas t
                   LEFT JOIN leituras l ON l.tarefa=t.id GROUP BY t.id"""):
            progresso[t["id"]] = (t["estado"], t["paginas"])
        return tarefas[0]["id"], progresso, saldo


def sessao(thread):
    r = subprocess.run(
        ["t3", "thread", "show", "--json", thread],
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )
    dados = json.loads(r.stdout)
    t = dados["thread"]
    if (
        t["threadId"] != thread
        or t["status"] != "completed"
        or t["activeRunId"]
        or t["pendingRequestCount"]
        or t["archived"]
        or t["settled"]
    ):
        raise RuntimeError("Sessão indisponível, ocupada ou aguardando interação.")
    return t["latestRunId"], dados["messages"][-1]["text"]


def executar(base, thread, limite, segundos, consultar=sessao, enviar=subprocess.run):
    fim = time.monotonic() + segundos

    def registrar(evento, **dados):
        with (base / "executor.jsonl").open("a", encoding="utf8") as f:
            linha = json.dumps(
                dict(instante=int(time.time()), evento=evento, **dados),
                ensure_ascii=False,
            )
            print(linha, file=f)
            print(linha, flush=True)
        return evento

    with (base / "executor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rodada, _ = consultar(thread)
        for i in range(limite):
            tarefa, antes, saldo = estado(base)
            if (base / "PAUSAR").exists():
                return registrar("pausa solicitada")
            if tarefa is None:
                return registrar(
                    "bloqueios" if saldo.get("bloqueada") else "fila vazia", saldo=saldo
                )
            if consultar(thread)[0] != rodada:
                return registrar("intervenção externa")
            if time.monotonic() >= fim:
                return registrar("limite de tempo")
            token = secrets.token_hex(8)
            marcador = base / "rodada.txt"
            marcador.write_text(token)
            mensagem = f"""Rodada automática {i + 1}. Primeiro confira se minha-familia/rodada.txt contém exatamente {token}. Se não corresponder, pare. Execute a tarefa {tarefa} do motor neste projeto conforme o escopo original. Confira a ação local, pesquise e registre no motor o resultado real ou o impedimento específico. Para listas paginadas leia uma página inteira por vez, registre a cobertura e mantenha a tarefa aberta enquanto incompleta. Se estiver em avaliação, justifique aplicabilidade ou descarte. Não pesquise vivos nem altere sites. Não inicie outro executor. Não peça documentos nem contato com parentes. Não faça entrevistas, sugira gastos ou prepare pedidos a terceiros. Não ative grupos restritos nem use --autorizado em rodadas automáticas. Um bloqueio parcial não interrompe a fila. Só termine com PAUSAR se não houver outra ação permitida e for indispensável uma decisão humana ou houver bloqueio geral. Se for possível seguir autonomamente, termine com CONTINUAR. Encerre após essa etapa."""
            restante = fim - time.monotonic()
            if restante <= 0:
                marcador.unlink(missing_ok=True)
                return registrar("limite de tempo")
            registrar("envio", tarefa=tarefa, numero=i + 1, saldo=saldo)
            try:
                r = enviar(
                    ["t3", "thread", "send", "--wait", "--json", thread, "-"],
                    input=mensagem,
                    capture_output=True,
                    text=True,
                    timeout=restante,
                )
            except subprocess.TimeoutExpired:
                return registrar("tempo excedido, rodada pode ainda estar ativa")
            finally:
                marcador.unlink(missing_ok=True)
            if r.returncode:
                return registrar(
                    "interação necessária" if r.returncode == 2 else "falha no envio",
                    codigo=r.returncode,
                )
            atual, resposta = consultar(thread)
            _, depois, saldo = estado(base)
            registrar("retorno", tarefa=tarefa, saldo=saldo)
            if atual == rodada or antes[tarefa] == depois.get(tarefa):
                return registrar("sem progresso")
            if resposta.strip().splitlines()[-1:] != ["CONTINUAR"]:
                return registrar("pausa do agente")
            rodada = atual
        return registrar("limite de rodadas", saldo=saldo)


if __name__ == "__main__":
    if __package__:
        from .saida import acentos
    else:
        from saida import acentos
    acentos()
    os.umask(0o077)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("thread")
    ap.add_argument("--rodadas", type=int, required=True)
    ap.add_argument("--segundos", type=int, default=900)
    a = ap.parse_args()
    if min(a.rodadas, a.segundos) < 1 or a.thread.startswith("-"):
        ap.error("Sessão e limites positivos obrigatórios.")
    executar(motor.BASE, a.thread, a.rodadas, a.segundos)
