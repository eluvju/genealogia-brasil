---
name: comecar
description: Primeiro passo da pesquisa de família. Aproveita os dados recebidos, cria a pasta minha-familia, faz o retrato da árvore no FamilySearch e monta o plano. Use em "me ajuda a começar", "quero montar minha árvore", "pesquisa minha família", quando a pessoa só mandar o link deste repositório, ou sempre que a pasta minha-familia ainda não existir.
argument-hint: "[nomes que você já sabe, ou o link da sua árvore]"
---

# Começar

O que a pessoa já contou: $ARGUMENTS

Já existe `minha-familia/DOSSIE.md`? Leia e continue de onde parou. O resto deste texto é para a primeira vez.

## 1. Comece pelo objetivo

Presuma que a pessoa já esgotou os recursos pessoais. Pesquise sem entrevista por padrão. Não peça documentos, fotos, buscas em casa ou contato com familiares. Aproveite o que vier espontaneamente. Só prepare pedidos de certidão, indique gastos ou sugira contato com cartórios se a pessoa solicitar. Registre essas alternativas internamente. Se houver outra ação permitida, execute-a sem perguntar. Se o objetivo estiver ausente ou todas as alternativas dependerem de uma informação, permissão ou acesso indispensável, faça uma pergunta por vez sobre o impedimento específico. Não repita o que já foi respondido. Se não houver intervenção útil, encerre com o limite e as evidências, sem pergunta. Sem alvo, pergunte “Por qual parente você quer começar?”.

Se a pessoa disser que já entrou no FamilySearch, confira em modo leitura se a árvore abre no navegador disponível. Se aparecer “Entrar”, explique que a sessão precisa estar nesse navegador. Nunca peça senha. Sem acesso, continue pelas fontes públicas de falecidos. Só ofereça links para pesquisa manual se solicitado. Diga claramente o que conseguiu consultar.

## 2. Apenas se a pessoa pedir uma entrevista

Só o que faltou e muda a busca:

- Cidade e época de cada um. "Interior de Minas, uns 1920" já serve.
- Quem está vivo.
- Quem da família já mexe com árvore, e se ela tem conta no FamilySearch.
- Alguém de quem a família **não** quer mexer. Vai para o dossiê como "fora por escolha da família" e ninguém pesquisa.

## 3. Aproveite relatos disponíveis

Se já recebeu uma lembrança, use apenas as etapas 3 e 4 de `/perguntar-familia`. Só prepare perguntas para terceiros a pedido explícito. Continue nas fontes permitidas.

## 4. Prepare a pasta

Você consegue gravar arquivo? Se está só com o link, baixe o repositório para uma pasta nova (`git clone`, ou o ZIP) e trabalhe de lá. Crie `minha-familia/` e copie para lá tudo de `modelos/`, menos o README. Crie também `entrada/`, `propostas/`, `evidencias/`, `dados/`, `livros/`, `fotos/` e `audios/` dentro dela.

Grave as respostas em `minha-familia/DOSSIE.md` **antes de responder**, e cada pessoa morta na lista: `python3 ferramentas/nomes.py anotar "NOME"`.

Depois, `python3 ferramentas/copia.py guardar`: o git não guarda `minha-familia/`, e sem cópia não há de onde trazer. A primeira vai para `Copias-da-familia`, na pasta do usuário. Conte isso em uma linha e, quando houver foto guardada, ofereça fazer outra em um pendrive (`--em`).

A conversa roda na nuvem? A máquina pode ser apagada, com a pasta dentro: veja o fim de `metodos/15-nomes-e-arquivos.md`.

Não consegue gravar? Trabalhe na conversa. No fim de cada parte, entregue o dossiê em um bloco para ela copiar, e diga que no Claude Code ele fica guardado no computador.

A pessoa tem fotos de documento, certidões ou áudios? Ela pode mandar na conversa ou soltar tudo em `minha-familia/entrada/`. Separar, dar nome e guardar é com você (roteiro `organizar`).

Ela já tem a árvore em outro site ou programa? Se ela enviar um GEDCOM (termina em `.ged`), guarde em `minha-familia/entrada/` e rode `python3 ferramentas/gedcom.py importar ARQUIVO --para-nomes minha-familia/nomes.csv`. Se ela quiser a árvore em HTML, acrescente `--para-arvore minha-familia/arvore/dados --raiz CODIGO`, com o código dela no arquivo. O que veio do GEDCOM é memória da família, não prova: falta achar o documento de cada passo. Já existe uma árvore aqui? Então não importe por cima: `python3 ferramentas/comparar.py ARQUIVO` mostra o que só a outra tem e onde as duas discordam.

Ela tem a família em uma planilha, ou prefere preencher uma? `python3 ferramentas/planilha.py modelo minha-familia/familia.xlsx` cria o modelo, `ver` confere e `montar` faz a árvore. Vale também a planilha que já existe.

## 5. Combine como vai ser no FamilySearch

Quando o acesso ajudar, confira os recursos disponíveis. Se a sessão estiver fechada, continue por outras fontes. Oriente o login apenas quando indispensável ou solicitado. Confirme o acesso antes de afirmar que entrou. Respeite o modo já escolhido. Explique apenas as opções viáveis, sem interromper buscas independentes.

- **Modo navegador.** Você usa o navegador dela, com a conta dela aberta, lê uma página por vez e trabalha sozinho. Foi assim que este kit nasceu. O aviso: os termos do FamilySearch proíbem usar programa para baixar em lote ou coletar conteúdo sem autorização, e o `robots.txt` do site pede que robôs não abram registros e fichas. Os termos não falam de assistente de IA. O risco, se houver, é da conta dela.
- **Modo links.** Se escolhido, ofereça um link por vez, só para dados de falecidos. `python3 ferramentas/links.py --nome "NOME" --nasceu ANO --lugar "CIDADE, ESTADO"` dá as buscas com o endereço já preenchido. Com a árvore montada, `--pagina` faz uma página com um botão para cada uma. Ela abre, salva a imagem em `minha-familia/evidencias/` e você lê.

Anote a escolha no dossiê. Não pergunte de novo.

Ela disse outra regra, como "não quero gastar com certidão" ou "primeiro o lado da minha mãe"? Vai para "Como combinamos", no dossiê, com as palavras dela e o dia, em até dez linhas. Mudou de ideia? Troque a linha velha. Preferência não derruba as cinco travas.

Nos dois modos: a pessoa faz o login, você nunca pede senha, nunca baixa em massa e nunca resolve código de verificação.

## 6. Tire o retrato da árvore

Se houver acesso, leia apenas o ramo autorizado e registre o alcance real da leitura: nome, datas, lugar, código da ficha, número de fontes e quem criou. Se não tem, monte com o que ela contou.

Depois procure o que está estranho:
- passo de filho para pai sem nenhuma fonte;
- conta impossível (pai nascido depois do filho, mãe com 10 anos);
- fonte de outro país ou de outra cidade;
- ficha que foi unida por um desconhecido;
- casal repetido.

**Faça a lista de nomes agora**, com `/nomes`: todos os mortos da árvore e da conversa, com cônjuge, pais, anos e apelido. É ela que vai avisar quando um parente aparecer num papel aberto por outro motivo.

## 7. Mostre o plano

Em uma tela, sem jargão:
- o que já está firme;
- a lacuna prioritária (avós e bisavós vêm antes de 1700);
- qual verificação você fez e como vai continuar.

Depois **comece**, sem esperar ordem: um ramo, com o roteiro `pesquisar-ramo`; vários com nome e lugar, com o `times`. Daí em diante, siga a tabela "O que fazer em cada situação" do CLAUDE.md.
