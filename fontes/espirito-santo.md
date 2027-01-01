# Espírito Santo

Quem testou e quando: [maissaber-dev](https://github.com/maissaber-dev), em 29/12/2026. Guia curto: por enquanto, os donos de terra de 1920, o registro civil no FamilySearch e o catálogo dos livros de cartório do Arquivo Público.

## Pela internet

| Fonte | O que tem e que anos cobre | Como usar | Controle |
|---|---|---|---|
| [Recenseamento de 1920, donos de terra](https://ape.es.gov.br/recenseamento), no Arquivo Público do Espírito Santo | Nome do dono e da propriedade ou do lugar, no dia 01/09/1920. **São 31 PDFs, um por município**, cobrindo o estado inteiro: 20.941 propriedades nos 31 municípios de então | Grátis, sem login. **Os PDFs já trazem camada de texto**: não precisa de OCR. Veja o passo a passo abaixo | em 01/01/2027, texto tirado de oito PDFs com `pdftotext`, sem OCR; a leitura conferida com 71 sobrenomes italianos |
| [Projeto Imigrantes](https://imigrantes.es.gov.br/) | Famílias de imigrantes | Veja o [passo a passo](../metodos/11-imigrantes.md#espírito-santo-a-ficha-diz-a-comuna-e-o-zero-pode-ser-falso) | está no guia de imigrantes |
| FamilySearch, coleção "Brazil, Espirito Santo, Civil Registration, 1850-2020" | Registros de cartório com busca por nome. O site dizia ter mais de 5,2 milhões | Pede login. Na [busca de registros](https://www.familysearch.org/pt/search/record/results), ponha o nome e o lugar "Espírito Santo, Brasil", e confira o nome da coleção no resultado | em 29/12/2026 a busca pelo estado trouxe registros; uma busca de casamento de 1959 a 1964 deu zero. Dica de [armand1m](https://github.com/armand1m). |
| [Catálogo de Registros Civis do Arquivo Público](https://ape.es.gov.br/media/PDF/Acervo/Fundos_Publicos/catalogo_registros-civis.pdf), na página de [fundos públicos](https://ape.es.gov.br/fundos-documentais-publicos) | Lista das caixas de nascimento, casamento e óbito guardadas lá, por cidade e distrito. Nas três cidades testadas, os anos vão de 1929 a 1975, com buracos | Grátis, sem login. PDF de 22 páginas com texto pesquisável. Lista livros, não pessoas: veja o [passo a passo](#livro-de-cartório-com-cadeado-ache-a-caixa-e-peça-ao-arquivo-público) | em 31/12/2026 busquei São Mateus, Linhares e Colatina; numa caixa de São Mateus, cidade, anos e número batem com o FamilySearch. Dica de [armand1m](https://github.com/armand1m). |
| [Biblioteca do Arquivo Público](https://ape.es.gov.br/acervo-biblioteca-maria-stella-de-novaes), catálogo em PDF, e a [biblioteca digital](https://biblioteca.ape.es.gov.br/) | Livros sobre famílias, lugares e a imigração do século 19 em diante, que não aparecem na busca de registro civil. Na digital há obras para ler na tela | Grátis, sem código. Procure o sobrenome no PDF, na parte dos livros, e depois o nome do córrego, do bairro ou do distrito. Repita na digital. Livro só em papel se lê na sala, em Vitória: escreva antes para `faleconosco@ape.es.gov.br`. Exemplo inventado: "Curió" dá zero, e o nome do córrego onde a família morou traz um livro sobre o lugar | testado em 31/12/2026: um sobrenome trouxe vários livros no PDF e zero na digital. *Engana:* ao copiar o texto do PDF, autor e título podem sair desalinhados. Dica de [pedropuppim](https://github.com/pedropuppim), na issue [1124](https://github.com/jotage0410/genealogia-brasil/issues/1124) |
| [Dicionário Histórico Fotográfico Capixaba](https://dicionariofotograficocapixaba.blogspot.com/), blog | Fotógrafos do estado, dos séculos 19 e 20. Serve se um antepassado foi retratista | Grátis. Procure o sobrenome na busca do blog | testado em 31/12/2026: uma página trazia nascimento, morte e casamento. *Engana:* usa também depoimento de família; confira as datas em documento |

## Donos de terra de 1920: passo a passo
Serve para saber em que lugar a família tinha terra e para achar possíveis irmãos, vizinhos na lista.

**São 31 arquivos, não um.** A página [Recenseamento 1920](https://ape.es.gov.br/recenseamento) lista um PDF por município, de Afonso Cláudio a Vitória. O endereço segue o padrão `https://ape.es.gov.br/media/PDF/Recenseamento/Recenseamento_1920_NOME.pdf`, com `NOME` sem acento e com underline: `Sao_Pedro_Itabapoana`, `Cach_Itapemirim`, `Sao_Jose_Calcado`, `Ponte_Itabapoana`, `Afonso_Claudio`, `Victoria`.

1. Baixe os PDFs dos municípios que interessam.
2. Tire o texto, em qualquer sistema: `pdftotext ARQUIVO.pdf saida.txt`. **Não precisa de OCR**: os arquivos já têm camada de texto. (Se o seu leitor de PDF faz Ctrl+F, também serve.)
3. Procure o sobrenome com várias grafias: letra dobrada, letra simples, final trocado.
4. **Teste o zero antes de acreditar nele.** Procure no mesmo texto dois ou três sobrenomes da mesma origem que você sabe que existiam na região. Se eles aparecem, a leitura está funcionando.
5. Abra a página na imagem e confira o nome e o lugar. O sinal » quer dizer "o mesmo lugar da linha de cima".
6. Compare os prenomes com os filhos da ficha do Projeto Imigrantes.

Exemplo inventado: a ficha do imigrante traz Pietro Curiolli, com os filhos Carlo e Dante. Na lista de 1920, procure também "Curioli". Se os três nomes aparecem no mesmo município, é uma boa pista de que a família ficou ali. Deu zero nos três? Antes de concluir, procure no mesmo arquivo `Bini`, `Rigoni` e `Sabatini`: se esses aparecem, a leitura funciona, e o zero pesa mais. Ainda não prova: a máquina pode ter errado justo aquele nome.

Testado em 01/01/2027 em oito municípios (São Pedro do Itabapoana, Cachoeiro do Itapemirim, Itapemirim, Ponte do Itabapoana, São José do Calçado, São João de Muqui, Alegre e Rio Novo). O de São Pedro do Itabapoana tem 726 propriedades e 594 nomes legíveis; o de Cachoeiro, 1.476 propriedades. No teste da leitura vieram 71 sobrenomes italianos, entre eles Capisconi, Bini, Rigoni, Bernardi, Sabatini, Capettini, Mascini, Pelicioni e Macini.

## Livro de cartório com cadeado: ache a caixa e peça ao Arquivo Público
Serve quando o FamilySearch mostra que o livro existe, mas a imagem está restrita, ou para saber se o livro está no Arquivo antes de escrever.

1. No FamilySearch, abra o livro e veja o campo **Volume**. Ele pode trazer o fundo e a caixa, como `Fundo RC.SMAT.38 - Caixa 863`.
2. Abra o [catálogo](https://ape.es.gov.br/media/PDF/Acervo/Fundos_Publicos/catalogo_registros-civis.pdf) e busque a cidade. Procure também o distrito e a cidade da qual ele fazia parte.
3. Anote o código de referência, a caixa e os anos.
4. Peça pelo [Fale Conosco](https://ape.es.gov.br/fale-conosco) ou por `faleconosco@ape.es.gov.br`. Diga nome, data aproximada, código e caixa. Pergunte o preço antes de qualquer cópia.

O site diz que responde às mensagens em cinco dias úteis e que avalia cada pedido pelas regras de proteção de dados. Na [tabela de 2026](https://ape.es.gov.br/Media/PDF/Servi%C3%A7os/TABELA_DE_PRAZOS_E_VALORES_DOS_SERVI%C3%87OS_REALIZADOS_PELO_ARQUIVO_P%C3%9ABLICO_DO_ESTADO_DO_ESP%C3%8DRITO_SANTO_2026-1.pdf), lida em 31/12/2026, a imagem digital de documento de texto custa R$ 2,72 e a transcrição de inteiro teor, R$ 59,23.

Exemplo inventado: Bento Jatobá casou em São Mateus por volta de 1958. O catálogo traz "CASAMENTOS - São Mateus 1953 - 1963", código `BR ESAPEES RC.SMAT.38`, caixa 863. É isso que vai no pedido.

Não testado: a resposta do Arquivo ao pedido.

## Cuidados daqui
- **Só aparece quem era dono de terra.** Empregado, meeiro e gente da cidade ficam de fora. A lista não traz pais nem idade: nome igual é pista, não prova.
- **A leitura automática separa as colunas.** O nome sai longe do lugar. Junte os dois só olhando a imagem.
- **A camada de texto é OCR antigo.** Ela erra nas maiúsculas do cabeçalho ("REOENSEAMENTO", "ESTA 1)0 DO ESPII~ITO SANTO") e sai bem melhor nos nomes próprios. Ainda assim, teste o zero como no passo 4.
- **Dois nomes de arquivo enganam.** `Recenseamento_1920_Espirito_Santo.pdf` e `Recenseamento_1920_Esp_Santo_Rio_Pardo.pdf` são municípios que existiam em 1920, não o estado inteiro. E `Itapemirim` e `Cach_Itapemirim` são dois municípios diferentes.

- **Do fim dos anos 1950 em diante, o zero no FamilySearch vale pouco.** O nome da coleção vai até 2020, mas isso não quer dizer que todo ano está no índice. Numa busca de casamento de 1959 a 1964 não veio nada. Exemplo inventado: Bento Jatobá casou em 1961 e não aparece. Antes de concluir que casou em outro estado, pergunte ao cartório da cidade. Testado com um casal só, em 29/12/2026.
- **O catálogo do Arquivo Público não tem nome de pessoa.** Buscar um parente ali, ou no [AtoM do Arquivo](http://atom.ape.es.gov.br), e não achar não quer dizer nada: os livros de cartório não estão descritos por nome.
- **No texto copiado do catálogo, algumas linhas se soltam do número da caixa.** Confira na página do PDF antes de anotar.

## Falta escrever
- Os outros municípios, os livros de igreja e os cartórios. É do Espírito Santo? Uma linha já ajuda.

---
Não ponha nome de família, código de ficha nem imagem de documento.
