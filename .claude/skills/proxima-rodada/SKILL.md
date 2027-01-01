---
name: proxima-rodada
description: Olha tudo o que já foi feito e diz o que vale fazer agora, o que a pessoa precisa abrir ou pedir, e o que esfriou. Use em "e agora?", "o que falta?", "continua", "onde paramos".
argument-hint: "[ramo, ou vazio para a árvore toda]"
---

# Próxima rodada

Escopo: $ARGUMENTS

Presuma que a pessoa já esgotou os recursos pessoais. Pesquise sem entrevista por padrão. Não peça documentos, fotos, buscas em casa ou contato com familiares. Aproveite o que vier espontaneamente. Só prepare pedidos de certidão, indique gastos ou sugira contato com cartórios se a pessoa solicitar. Registre essas alternativas internamente. Se houver outra ação permitida, execute-a sem perguntar. Se o objetivo estiver ausente ou todas as alternativas dependerem de uma informação, permissão ou acesso indispensável, faça uma pergunta por vez sobre o impedimento específico. Não repita o que já foi respondido. Se não houver intervenção útil, encerre com o limite e as evidências, sem pergunta.

Retome a última lacuna no dossiê. Aplique “Antes de concluir cada rodada” de CLAUDE.md. Uma pendência de escrita não bloqueia consultas independentes. Se não houve novidade, não reapresente os mesmos dados como descoberta.

Antes de mexer em qualquer coisa, `python3 ferramentas/copia.py guardar`. Se nada mudou, ele não faz outra.

1. Leia `DOSSIE.md`, as propostas, `CONFERIDOS.md`, `PENDENTE-DE-OK.md`, `LANCAMENTOS.md`, `FONTES-NOVAS.md` e `ACHADOS-DE-PASSAGEM.md` em `minha-familia/`. Rode `python3 ferramentas/arquivos.py ver`: há papel na entrada que ninguém leu? E `python3 ferramentas/buscas.py faltando`: que livro ficou pela metade?
2. Ache o **passo fraco com mais gente pendurada**. Há árvore montada? Comece por `python3 ferramentas/proximo.py`: em uma tela, o que se resolve com dados já disponíveis e as buscas que mais decidem. É uma conta simples; o que a família contou pode mudar a ordem. Para ver tudo, `python3 ferramentas/provas.py` diz o que os papéis de casa já provam, e `python3 ferramentas/faltam.py` põe na frente o papel que confirma cada um, diz o que o diário já tem dele e em que guia procurar. Um passo provável entre a avó e o bisavô vale mais que um trisavô novo. É dica de por onde ir, não trava: provável continua valendo, e o resto do ramo segue.
3. Reabra os descartados: algum dado novo muda a conta?
4. Passe os nomes novos pelos papéis antigos: `python3 ferramentas/nomes.py texto minha-familia --so "NOME"`. Achado de passagem que está em "ver" é trabalho quase pronto.
5. Veja que linhas de `metodos/01-caminhos.md` ainda não foram feitas em cada ramo. Com dez buscas ou mais no diário, `python3 ferramentas/buscas.py placar` mostra que caminho está rendendo nesta família. `python3 ferramentas/geracoes.py` mostra em quem cada linha parou.

Releia “Como combinamos” no dossiê e respeite as preferências registradas sem flexibilizar as cinco travas. Agrupe acessos bloqueados por site no registro privado. Só se todas as alternativas dependerem da pessoa, apresente o impedimento prioritário, uma pergunta por vez.

Execute a próxima verificação permitida. Resuma achados e fontes. Registre bloqueios parciais internamente e avance nos demais caminhos. Só prepare perguntas para terceiros a pedido explícito. Mantenha compras, edições e envios pendentes até aprovação. O que mudou depois de lançado vem primeiro.
Deixe contribuições para quando não houver pergunta de pesquisa pendente.
