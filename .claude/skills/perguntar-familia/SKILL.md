---
name: perguntar-familia
description: Analisa relatos recebidos. Só prepare perguntas para terceiros a pedido explícito da pessoa.
argument-hint: "[quem vai responder e de que lado da família]"
---

# Perguntar à família

Para quem: $ARGUMENTS

Aplique “Entrevista guiada” de CLAUDE.md. Se recebeu relato ou áudio, vá direto às etapas 3 e 4. Sem pedido de roteiro, continue a pesquisa sem sugerir tarefas familiares.

## 1. Confirme o destinatário apenas se necessário

Se a pessoa pediu ajuda para conversar com alguém, use o que ela já informou. Se faltar algo essencial, faça uma pergunta por vez.

## 2. Monte as perguntas

Leia o dossiê e veja que nome destravaria mais gente. Entregue uma pergunta aberta, ou uma lista somente se solicitada (`modelos/PERGUNTAS.md`). `python3 ferramentas/perguntas.py --lado mae` já dá um rascunho, tirado do que falta na árvore.

- **Aberta primeiro, sem dar a resposta.** "Como se chamavam os pais da sua mãe?" e não "o pai dela era o José?".
- Irmãos e irmãs dos avós, e os filhos deles.
- Primo por parte de quem? Filho de quem, irmão de quem?
- Como vocês chamavam essa pessoa em casa? O apelido guarda o parentesco.
- Quem teve cargo, farda ou profissão conhecida? Isso leva a jornal e diário oficial.
- Quem mudou de cidade, morreu cedo, casou duas vezes?
- Quem guarda certidão, foto, santinho de missa?

Sugira mostrar a árvore ou uma foto e perguntar quem falta. Um nome puxa outro.

## 3. Trate a resposta

1. Escreva como foi dito, com o "acho", quem disse e o dia. Áudio: `/ler-documento`.
2. É pista forte, não prova. Sem papel, entra como "memória da família".
3. A segunda lembrança contradiz a primeira? Guarde as duas e desenhe cada hipótese.
4. Duas pessoas disseram o mesmo sem combinar? Fica mais forte.
5. Parente vivo citado não vira alvo de busca.

## 4. Cruze no mesmo dia

1. Cada morto citado entra na lista: `python3 ferramentas/nomes.py anotar "NOME"`.
2. Passe os nomes novos pelos papéis já lidos: `python3 ferramentas/nomes.py texto minha-familia --so "NOME"`. O parente pode estar ali há semanas, como testemunha.
3. Para cada lembrança, escolha o papel na tabela de `metodos/16-parente-mais-velho.md` e procure.
4. Anote o resultado ao lado da frase: **confirmado**, **não bate** ou **sem papel ainda**.

## 5. Volte com novidade

Conte à pessoa o que foi possível conferir. Quem escreve é a pessoa, ou você com o sim dela para o texto.
