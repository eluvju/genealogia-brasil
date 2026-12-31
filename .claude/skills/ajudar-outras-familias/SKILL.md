---
name: ajudar-outras-familias
description: Leva para o FamilySearch o que já está provado e pode ajudar parentes que não usam este kit, depois de passar por três conferências e pelo sim da pessoa. Use em "quero ajudar outras famílias", "compartilha o que achamos", "sobe o que já está certo".
argument-hint: "[um ramo, um nome, ou vazio para a família toda]"
---

# Ajudar outras famílias

O que levar: $ARGUMENTS

A árvore do FamilySearch é uma só. A ficha do trisavô com o batismo lido poupa anos a um primo que você nunca viu. Ficha errada faz o contrário, e outros copiam. Por isso nada sobe direto: passa por três portas, e depois pelo sim da pessoa.

## 1. A conta

`python3 ferramentas/verificar.py` separa quem está pronto, quem falta conferir e quem não vai por enquanto, com o motivo. Barrou? Não force: o motivo diz o que pesquisar. Gente viva e pista não entram.

## 2. A releitura às cegas

`verificar.py reler "NOME"` dá o pedido. Passe **só o pedido e a imagem** a quem não viu a pesquisa: outro agente, ou alguém da família. Não conte o nome esperado. Quem já sabe a resposta lê a resposta.

O papel está num site que pede conta? Quem lê usa o navegador da pessoa, uma página por vez.

Anote com `verificar.py leu` o que ele respondeu, sem corrigir. Não bateu? Abra a imagem e resolva. Nunca repita a releitura até dar certo, nem anote uma leitura que não houve.

## 3. A procura

Veja se outro parente já fez a ficha (`/ja-existe`) e anote com `verificar.py procurei`. Já existe? Leve só o que falta nela.

## 4. O sim

As três portas pegam erro de leitura e de conta. Homônimo pode passar: compare lugar, cônjuge e idade.

Mostre até cinco pessoas por vez. Uma linha para cada: quem é, o que entra, o papel que prova, quem releu e o que ainda preocupa. Pergunte se pode. **Sem o sim, nada sobe.**

## 5. Lance

Siga `/lancar`, uma mudança por vez. Aqui, além do que ele diz:

- Só acrescente. Dado que outro parente pôs e discorda do seu não se troca. Prepare uma mensagem a ele, com o papel, e mostre o texto exato. Só mande pelo site com o sim, e espere a resposta.
- Toda informação leva a fonte e o motivo. É por eles que quem não conhece vocês consegue conferir.
- História de família e foto só com um sim próprio: qualquer um vê.

Reabriu e salvou? Anote no diário. Só depois passe à próxima pessoa.

## 6. No fim

Conte quantas fichas ficaram melhores, o que ficou de fora e por quê, e como desfazer. Alguém contestou depois? Releia o papel antes de responder. Se o erro é nosso, mostre a correção e a resposta, e só faça com o sim.
