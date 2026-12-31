# Como contribuir

Toda ajuda vale: arquivo, livro, jornal ou índice que você usou, método novo, guia de um estado, erro num texto, script.

**Descobriu algo que não está na [lista](fontes/lista.md) nem nos [caminhos](metodos/01-caminhos.md)? É para entrar.** Pode ser curto, mas explique: quem lê não viu a sua pesquisa.

Para saber se já está, escreva a ideia com as suas palavras: `python3 ferramentas/caminhos.py "óbito sem data"`.

## A regra de ouro
**Nenhum dado de família.** Nem da sua, nem de outra, nem de gente que morreu há 200 anos. Sem nome, código de ficha, link de registro, foto de documento, matrícula de certidão. Exemplo é sempre inventado, e tem que parecer inventado: por aqui usamos árvores e passarinhos (Bento Jatobá, Rita Curió).

Isso vale também para issue, comentário e imagem. O que entra no GitHub fica no histórico.

## O que mais falta
1. **Guia do seu estado.** Copie [fontes/MODELO-ESTADO.md](fontes/MODELO-ESTADO.md), ou complete os guias já abertos com buscas de controle. Dois arquivos testados valem mais que vinte links copiados.
2. **Testes práticos em [povos indígenas](metodos/20-povos-indigenas.md)** (aldeamentos, missões e acervo do antigo SPI).
3. **Testes práticos em [imigrantes](metodos/11-imigrantes.md)** da Itália, Alemanha, Japão, Líbano, Síria, Polônia e Ucrânia.
4. **Índices de outros arquivos** no formato de `ferramentas/indice_apeb.py`.

## Explique a sua sugestão
Só o título não dá para usar. Conte, em poucas frases:
- **o que é** e **para que serve**;
- **como fazer**, passo a passo, com o endereço e o nome do botão;
- **um exemplo** inventado;
- **o que você testou** e o que voltou, ou "não testei";
- **quando engana** ou não funciona.

## Fez um fork?
Não esqueça da volta. O que você melhorou e serve para qualquer família vem para cá em pull request, mesmo que seja pequeno: uma fonte, um link consertado, uma linha num guia. Se ficar só no seu fork, ninguém mais acha.

- Um assunto por pull request, num ramo tirado da `main` daqui. Assim o que é só seu não vem junto.
- O que é gosto seu pode ficar no fork.
- Fork de repositório público é público. Não suba `minha-familia/`.
- Use "Sync fork" de vez em quando para receber o que os outros mandaram.

## Onde cada coisa entra

| Novidade | Lugar |
|---|---|
| Arquivo ou base de um estado | o guia do estado, em `fontes/` |
| Livro, tese, almanaque, jornal, índice | [fontes/lista.md](fontes/lista.md) |
| Fonte do país todo | [fontes/nacional.md](fontes/nacional.md) |
| Jeito de procurar | [metodos/01-caminhos.md](metodos/01-caminhos.md), com o próximo número |
| Jeito de ler, provar ou organizar | o guia do assunto, em `metodos/` |

## Como mandar

Pelo Claude, que é o mais fácil: ele percebe o que é novo durante a conversa e pergunta se pode mandar. Quer adiantar? Diga "manda o que a gente descobriu para o repositório". Ele tira o que é da família, mostra o texto e abre o pull request com o seu sim.

Sem saber git:
1. Abra uma [issue](https://github.com/jotage0410/genealogia-brasil/issues/new/choose) e preencha o formulário. Já ajuda.
2. Ou abra o arquivo aqui no site, clique no lápis e proponha a mudança. O GitHub cria a cópia e o pull request.

Com git:
1. Faça um fork e um ramo.
2. Mude uma coisa por pull request.
3. Rode a conferência e os testes:

```bash
python3 ferramentas/confere.py
```

```bash
python3 -m unittest discover -s testes -p "teste_*.py"
```

4. Abra o pull request **para `jotage0410/genealogia-brasil`**, não para o seu fork, e preencha a lista.

## Como é aprovado
Ninguém escreve direto na `main`. Cada pull request passa pela conferência automática e precisa da aprovação de quem mantém o projeto. Pode demorar uns dias.

O que ajuda a aprovar:
- **Diga o que testou e quando.** "Procurei um nome que sei que está lá e voltou" vale ouro.
- **Marque o que só leu.** "Está na página oficial, não testei" é ótimo.
- Fato com fonte. Lei e regra com link e data.
- Texto em português simples, curto, para quem nunca usou um arquivo.

O que não entra:
- jeito de furar bloqueio, código de verificação ou limite de site;
- raspagem ou download em massa;
- pesquisa de gente viva;
- propaganda de serviço pago.

## Licença
Ao contribuir, você concorda que o texto e o código fiquem sob a licença [MIT](LICENSE).

## Obrigado
Este projeto cresceu porque muita gente parou a própria pesquisa para contar o que aprendeu. Até 30/12/2026 foram **458 pull requests aceitos, de 110 pessoas**, fora as dicas que chegaram por issue. A todo mundo: obrigado.

E obrigado a [jotage0410](https://github.com/jotage0410), que criou o projeto e transforma as issues em guia.

### Quem mais mandou
Os dez com mais pull requests aceitos até 30/12/2026, sem contar quem mantém o projeto. O número abre a lista de cada um.

| | Quem | Aceitos | O que trouxe |
|---|---|---|---|
| 1º | [viniciusdsandrade](https://github.com/viniciusdsandrade) | [57](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Aviniciusdsandrade) | Proteção de gente viva na árvore e no GEDCOM, grafias antigas, leis do registro civil e a lista oficial de todo distrito do Brasil |
| 2º | [henriquedpl](https://github.com/henriquedpl) | [31](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Ahenriquedpl) | Rio Grande do Sul, França, Alemanha e Portugal, e o que fazer quando o livro está fechado ou o índice falha |
| 3º | [bruschu](https://github.com/bruschu) | [25](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Abruschu) | Imigração alemã no Rio Grande do Sul, Holanda, a aba Recordações e o botão de copiar a história para o WhatsApp |
| 4º | [t1zzo](https://github.com/t1zzo) | [21](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3At1zzo) | Scripts como `lugar.py`, `faltam.py`, `links.py` e `provas.py`, e guias do Norte e do Centro-Oeste |
| 5º | [carloshbcabral](https://github.com/carloshbcabral) | [20](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Acarloshbcabral) | Polônia, Ucrânia, Alemanha, Japão, Guianas e africanos livres, e scripts mais rápidos |
| 6º | [virgiliojr94](https://github.com/virgiliojr94) | [14](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Avirgiliojr94) | O método da pessoa que travou, Piauí, registro de imóveis e como comparar a sua árvore com a coletiva |
| 7º | [davimaciel1](https://github.com/davimaciel1) | [11](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Adavimaciel1) | Casamento entre parentes desenhado na árvore, Ceará e livros difíceis do FamilySearch |
| 7º | [Avila237](https://github.com/Avila237) | [11](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3AAvila237) | Rio Grande do Sul, Itália, Argentina, navios e certidões registradas tarde |
| 7º | [araujogbs](https://github.com/araujogbs) | [11](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Aaraujogbs) | CNF Brasil, zero falso na busca e como medir o que vale uma ficha pronta |
| 7º | [rodrigoleonessa](https://github.com/rodrigoleonessa) | [11](https://github.com/jotage0410/genealogia-brasil/pulls?q=is%3Apr+is%3Amerged+author%3Arodrigoleonessa) | Rio de Janeiro, passaportes de Portugal, Antenati e o processo de casamento inteiro |

A conta mede quantidade, não valor. Uma dica só, no lugar certo, pode ser a que acha o avô de alguém.

### Contribuições que marcaram o projeto
Uma escolha, em ordem de chegada. Entraram as que abriram um assunto novo, viraram base para outras ou protegeram a família de quem usa.

- [#7](https://github.com/jotage0410/genealogia-brasil/pull/7), de [brunodalarosa](https://github.com/brunodalarosa): o primeiro guia de estado mandado por alguém de fora, o do Paraná.
- [#23](https://github.com/jotage0410/genealogia-brasil/pull/23), de [cassianoliveira](https://github.com/cassianoliveira): os processos da Inquisição, que às vezes são o único papel de uma família do Nordeste.
- [#27](https://github.com/jotage0410/genealogia-brasil/pull/27), de [brunomartinsmv](https://github.com/brunomartinsmv): GEDCOM, auditoria da árvore, impressão em PDF, cinco estados e dois guias de método.
- [#110](https://github.com/jotage0410/genealogia-brasil/pull/110), de [virgiliojr94](https://github.com/virgiliojr94): quando a pessoa trava, andar para os lados, pelos irmãos, tios e cunhados.
- [#115](https://github.com/jotage0410/genealogia-brasil/pull/115), de [araujogbs](https://github.com/araujogbs): como medir o que vale uma ficha pronta da árvore coletiva, antes de copiar.
- [#278](https://github.com/jotage0410/genealogia-brasil/pull/278), de [t1zzo](https://github.com/t1zzo): de que município era um lugar em cada ano, para procurar no cartório certo.
- [#285](https://github.com/jotage0410/genealogia-brasil/pull/285), de [viniciusdsandrade](https://github.com/viniciusdsandrade): quem nasceu "entre 1900 e 1950" pode estar vivo, e não sai mais na página.
- [#465](https://github.com/jotage0410/genealogia-brasil/pull/465), de [knorrium](https://github.com/knorrium): a árvore de um lado só, ou a família de um meio-irmão.
- [#658](https://github.com/jotage0410/genealogia-brasil/pull/658), de [davimaciel1](https://github.com/davimaciel1): o casamento entre primos, que antes repetia galhos inteiros da árvore.

### Todo mundo
<details>
<summary>Mais 148 pessoas que mandaram pull request, abriram issue ou deram dica que está nos guias</summary>

[alanutt](https://github.com/alanutt), [almeidafb](https://github.com/almeidafb), [anagrecco](https://github.com/anagrecco), [Anamolia](https://github.com/Anamolia), [AndreeBurlamaqui](https://github.com/AndreeBurlamaqui), [antoniogomes94](https://github.com/antoniogomes94), [ApoloGrecco](https://github.com/ApoloGrecco), [armand1m](https://github.com/armand1m), [arthuraltino](https://github.com/arthuraltino), [barbararezzo](https://github.com/barbararezzo), [benjenheiro](https://github.com/benjenheiro), [BrenosmMaia](https://github.com/BrenosmMaia), [brunodalarosa](https://github.com/brunodalarosa), [brunomartinsmv](https://github.com/brunomartinsmv), [brunommon](https://github.com/brunommon), [brunoomf1](https://github.com/brunoomf1), [brurissi](https://github.com/brurissi), [BWismek](https://github.com/BWismek), [bzangi](https://github.com/bzangi), [canedoga](https://github.com/canedoga), [carcaralivre](https://github.com/carcaralivre), [cassianoliveira](https://github.com/cassianoliveira), [crisovza](https://github.com/crisovza), [danielaraujoadv](https://github.com/danielaraujoadv), [dantba](https://github.com/dantba), [daviramon-1](https://github.com/daviramon-1), [deivdthonni-sudo](https://github.com/deivdthonni-sudo), [douglaszickuhr](https://github.com/douglaszickuhr), [Dreimond01](https://github.com/Dreimond01), [drjucie-debug](https://github.com/drjucie-debug), [dyauss](https://github.com/dyauss), [ednancosta](https://github.com/ednancosta), [eloynunes](https://github.com/eloynunes), [er1carruda](https://github.com/er1carruda), [erickbretas](https://github.com/erickbretas), [erickfs17-spec](https://github.com/erickfs17-spec), [erickrusty](https://github.com/erickrusty), [fabfagundes10](https://github.com/fabfagundes10), [FCoimbra90](https://github.com/FCoimbra90), [felipecunha11-rgb](https://github.com/felipecunha11-rgb), [felipedavila](https://github.com/felipedavila), [felipefjo](https://github.com/felipefjo), [felipera11](https://github.com/felipera11), [feliperfranca](https://github.com/feliperfranca), [felipewilliam2](https://github.com/felipewilliam2), [FellipeMAF](https://github.com/FellipeMAF), [flaviohlm](https://github.com/flaviohlm), [gabiliberato](https://github.com/gabiliberato), [gabriel-arnon](https://github.com/gabriel-arnon), [gabrielfirminus-cmd](https://github.com/gabrielfirminus-cmd), [gabriellorencetti](https://github.com/gabriellorencetti), [gabrielmarrocos](https://github.com/gabrielmarrocos), [gabrielts0](https://github.com/gabrielts0), [gfbengel](https://github.com/gfbengel), [glongatti](https://github.com/glongatti), [guiqui-24](https://github.com/guiqui-24), [gustafonciuu](https://github.com/gustafonciuu), [gustoleao](https://github.com/gustoleao), [heitordelima](https://github.com/heitordelima), [helommr](https://github.com/helommr), [IgorCifer](https://github.com/IgorCifer), [imptrck](https://github.com/imptrck), [israelkitz](https://github.com/israelkitz), [jadsonalmeidac2-netizen](https://github.com/jadsonalmeidac2-netizen), [jaopanes](https://github.com/jaopanes), [jefterxavier](https://github.com/jefterxavier), [joaoaab](https://github.com/joaoaab), [joaoschlickmann](https://github.com/joaoschlickmann), [johnnytaira](https://github.com/johnnytaira), [josegpl](https://github.com/josegpl), [ju-bi0207](https://github.com/ju-bi0207), [JvChaveiro](https://github.com/JvChaveiro), [Keenshin1](https://github.com/Keenshin1), [knorrium](https://github.com/knorrium), [lchenri](https://github.com/lchenri), [leandrorsampaio](https://github.com/leandrorsampaio), [leeloy84](https://github.com/leeloy84), [leonardocapraranetwork](https://github.com/leonardocapraranetwork), [liviahpalma](https://github.com/liviahpalma), [luancavalcanti11](https://github.com/luancavalcanti11), [lucasguerras](https://github.com/lucasguerras), [Lucasilva999](https://github.com/Lucasilva999), [LucasMachadoAF](https://github.com/LucasMachadoAF), [lucassoaresol](https://github.com/lucassoaresol), [lucianolbasso-svg](https://github.com/lucianolbasso-svg), [luis-braghin](https://github.com/luis-braghin), [lulibrbs-lgtm](https://github.com/lulibrbs-lgtm), [Lzocatelli](https://github.com/Lzocatelli), [MagnusIIIBR](https://github.com/MagnusIIIBR), [maissaber-dev](https://github.com/maissaber-dev), [mandradegonzaga-glitch](https://github.com/mandradegonzaga-glitch), [marcosteixeira](https://github.com/marcosteixeira), [marcosveras](https://github.com/marcosveras), [mariliarls](https://github.com/mariliarls), [maronpsi-coder](https://github.com/maronpsi-coder), [marproducoes](https://github.com/marproducoes), [math251](https://github.com/math251), [mauricioblum](https://github.com/mauricioblum), [mellki1](https://github.com/mellki1), [mikaeldmts](https://github.com/mikaeldmts), [moreiralud](https://github.com/moreiralud), [mrslemos](https://github.com/mrslemos), [mvpsaraiva](https://github.com/mvpsaraiva), [nicksauro](https://github.com/nicksauro), [nicolasbicalho](https://github.com/nicolasbicalho), [nonaime](https://github.com/nonaime), [olucasfarias](https://github.com/olucasfarias), [oprprfbio](https://github.com/oprprfbio), [otavioxfran](https://github.com/otavioxfran), [paraguassuu](https://github.com/paraguassuu), [patrickbatista42](https://github.com/patrickbatista42), [pauli-cc](https://github.com/pauli-cc), [pedro-pn](https://github.com/pedro-pn), [pedroapsm](https://github.com/pedroapsm), [pedronalis](https://github.com/pedronalis), [pedrooliveirajg](https://github.com/pedrooliveirajg), [pedrovulcanis](https://github.com/pedrovulcanis), [pjfpl-prog](https://github.com/pjfpl-prog), [prenansantana](https://github.com/prenansantana), [rafaaevangelista](https://github.com/rafaaevangelista), [rafael1717y](https://github.com/rafael1717y), [rafaelfranca](https://github.com/rafaelfranca), [rafaelperoco](https://github.com/rafaelperoco), [rafaelrogel](https://github.com/rafaelrogel), [rafaelss95](https://github.com/rafaelss95), [RaphaelSR](https://github.com/RaphaelSR), [rarf](https://github.com/rarf), [rckmath](https://github.com/rckmath), [renatoppinheiro](https://github.com/renatoppinheiro), [reuterfrancadesigner-create](https://github.com/reuterfrancadesigner-create), [rhacius](https://github.com/rhacius), [RicardoNakano](https://github.com/RicardoNakano), [ricardonasx](https://github.com/ricardonasx), [roquerodrigo](https://github.com/roquerodrigo), [rugged97](https://github.com/rugged97), [saidph32](https://github.com/saidph32), [saiintbrisson](https://github.com/saiintbrisson), [Slayther13](https://github.com/Slayther13), [stormofsteel](https://github.com/stormofsteel), [sushidedratini](https://github.com/sushidedratini), [Takasss](https://github.com/Takasss), [teodorosobezak-netizen](https://github.com/teodorosobezak-netizen), [tmoreiradev](https://github.com/tmoreiradev), [tsirlucas](https://github.com/tsirlucas), [uaijoaopaulo](https://github.com/uaijoaopaulo), [ummatias](https://github.com/ummatias), [viniciusfoscaches](https://github.com/viniciusfoscaches), [yan-provenzano](https://github.com/yan-provenzano).

</details>

Faltou o seu nome? Foi descuido: abra uma issue ou acrescente aqui.
