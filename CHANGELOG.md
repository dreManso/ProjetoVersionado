# Histórico de versões

A versão aparece no menu do app, ao lado de "Cozinha".

## 2.14.0 — 19/12/2026
- Ficha técnica: dá para mudar a ordem dos componentes arrastando com o mouse. Segure a linha pela alça (⠿), à esquerda do nome, e solte onde quiser. A nova ordem fica gravada quando você clica em Salvar (Cancelar desfaz). Quantidades e custos não mudam, só a ordem.

## 2.13.0 — 19/12/2026
- Ficha técnica, escolha do componente: agora é só digitar parte do nome (ex.: "arroz" ou "arr") que a lista mostra apenas o que combina, sem acento e sem diferença de maiúscula. Setas sobem e descem, Enter escolhe e o cursor já vai para a quantidade. Esc fecha sem trocar.
- Nova separação "Embalagem" na lista de componentes, junto de Comprado, Produzido e Prato. Entra nela todo item comprado com a categoria "Embalagens" (ou com nome começando por "Embalagem"). Ao cadastrar uma embalagem nova, coloque a categoria "Embalagens".
- Dentro de cada separação, os itens aparecem sempre em ordem alfabética, inclusive os cadastrados depois.

## 2.12.1 — 18/12/2026
- Corrigido: ao arrastar itens na lista aparecia o erro "api.reorderItems is not a function". O navegador tinha guardado a tela nova junto com um arquivo antigo de antes da atualização. Agora cada tela pede os arquivos da versão instalada (o endereço muda a cada versão), então uma atualização nunca mais mistura arquivo novo com arquivo velho, e não é preciso apertar Ctrl+F5.

## 2.12.0 — 18/12/2026
- Duplicar: novo botão em cada item da lista (e "Duplicar" dentro do cadastro) para criar uma variação. A cópia vem com a ficha técnica, o preço, a categoria e o resto do cadastro iguais; é só trocar o nome e o que for diferente e salvar. O estoque não é copiado.
- Categorias: campo "Categoria" no cadastro (ex.: Massas, Pratos, Bebidas, Embalagens). A lista de cada aba aparece separada por categoria.
- Arrastar com o mouse: segure um item pela alça (⠿) e solte onde quiser para mudar a ordem. Soltar em outra categoria muda a categoria do item. Também dá para arrastar uma categoria inteira pelo título dela, e renomear a categoria pelo lápis ao lado do nome.
- O fechamento de vendas mostra os pratos na mesma ordem da lista.
- Corrigido: depois de uma atualização, o navegador podia continuar usando arquivos antigos da tela guardados em cache. Agora ele sempre confere se há versão nova.

## 2.11.0 — 18/12/2026
- Ficha técnica: cada componente tem um lápis para abrir o cadastro dele ali mesmo (ex.: abrir o Molho de Tomate de dentro do prato). Ao salvar ou cancelar, você volta para a ficha de onde saiu, do jeito que estava, mesmo sem ter salvo ainda.
- Botões "Novo insumo" e "Novo produzido" embaixo da ficha: cadastre o que falta sem sair do prato. Ao salvar, o item novo já entra na ficha; é só informar a quantidade.
- Dá para ir abrindo um dentro do outro (prato → molho → tomate); cada volta retorna um nível.

## 2.10.3 — 18/12/2026
- Ficha técnica: saiu a coluna Perda. A perda vem sempre do cadastro de cada item, e a coluna "Custo unit." já mostra o custo do item com essa perda (ex.: peito de frango a R$ 17,90/kg com 15% de perda aparece como R$ 21,06/kg). O mesmo vale no detalhe de custo.
- A perda não muda mais de uma receita para outra: para mudar, altere no cadastro do item.

## 2.10.2 — 18/12/2026
- Corrigido: o acerto de estoque (contagem) que encontra mais do que o sistema tinha agora dá custo a essa sobra, pelo custo médio ou, se o item ainda não tem médio, pelo custo da ficha. Antes, um item que só entrou por acerto ficava sem custo médio (aparecia "—"), e um acerto inicial seguido de produção puxava o médio para baixo, como se a sobra tivesse custado zero.

## 2.10.1 — 17/12/2026
- Produzidos: a coluna "Custo da receita" mostra quanto custa fazer UMA receita pela ficha (ex.: R$ 35,73 para 3.000 g de molho), e a coluna "Custo por kg" mostra o custo por kg (ou L). O custo real médio das produções aparece embaixo, como "real". Porções contadas em unidades mostram o custo por kg e por porção.
- Corrigido: trocar a unidade de um item (ex.: de porção para kg, ou de g para kg) agora converte o estoque, o custo médio, as fichas que usam o item e o histórico. Antes, só a etiqueta mudava e os números ficavam na unidade antiga (12 porções viravam "12 kg").
- Trocar de un para kg exige o peso de cada porção quando o item já tem estoque, custo, histórico ou está em fichas.

## 2.10.0 — 17/12/2026
- Prato dentro de prato: na ficha de um prato, dá para usar outro prato já cadastrado como componente (ex.: a porção de arroz ou a porção de feijão), além dos insumos e itens produzidos.
- O custo do prato usado entra inteiro, com tudo o que está na ficha dele, inclusive a embalagem. Se mudar o custo da porção de arroz, todos os pratos que a usam mudam junto.
- No custo detalhado, o prato usado mostra o que vem junto ("inclui: ...").
- A venda baixa do estoque os componentes do prato de dentro (a porção pronta, o pote), e a lista de compras desce por ele também.
- Item produzido continua não podendo usar prato na ficha.

## 2.9.0 — 10/11/2026
- Revenda sem cadastro duplo: no item comprado (refrigerante, água, cerveja...), marque "Também vendo direto ao cliente" e informe o preço. Não precisa criar um prato.
- O item aparece no fechamento de vendas e na aba "Pratos do cardápio" (marcado "venda direta"), com lucro, CMV e preço iFood.
- Cada venda tira do estoque do próprio item, e a média de vendas entra na lista de compras (arredondada para o fardo/caixa).
- Vale também para itens produzidos vendidos avulsos (ex.: porção de farofa).

## 2.8.0 — 10/11/2026
- Reposição calculada pelas VENDAS: a média de pratos vendidos por dia desce pelas fichas (prato → porções → insumos) e forma a lista de produção e a de compras.
- Produções, compras e contagens não entram mais na média (uma produção de teste não infla as compras).
- O que já está pronto em porções conta como estoque do insumo ("na cadeia"): feijão porcionado conta como feijão.
- Aviso quando não há vendas lançadas.

## 2.7.2 — 10/11/2026
- A perda (preparo ou defeito) agora aumenta só o CUSTO. A quantidade que sai do estoque, a da produção e a da lista de compras são as da ficha.
- Reposição: com menos de uma semana de lançamentos, a média de consumo é dividida por pelo menos 6 dias (antes, 1 dia de teste virava média de 1 dia e inflava as compras). A tela avisa quantos dias de histórico existem.
- Estoque sem sobras de arredondamento ("-0 g").

## 2.7.1 — 10/11/2026
- Abrir no celular: o Painel mostra o endereço e um QR code para abrir o app no celular (mesmo Wi-Fi). A janela preta também mostra o endereço ao iniciar.

## 2.7.0 — 10/11/2026
- Calculadora integrada em todos os campos de número:
  - dá para digitar a conta direto no campo (ex.: 4700+2000, 3*500, 21,60/24, 10%); o resultado aparece embaixo e entra no campo ao sair dele ou apertar Enter;
  - botão de calculadora ao lado do campo, com teclado (+ − × ÷, parênteses, %) e botão "Usar".

## 2.6.0 — 10/11/2026
- Pratos: "Lucro sobre o custo %" ligado ao "Preço venda direta". Digite um e o outro é calculado.
- Preço iFood calculado automaticamente: venda direta ÷ (1 − taxa do iFood).
- Taxa do iFood única para todos os pratos (padrão 30%), editável na aba "Pratos do cardápio".
- Fechamento de vendas com canal "Venda direta" ou "iFood", usando o preço de cada canal.
- Lista de pratos mostra lucro, venda direta, iFood e CMV.

## 2.5.1 — 10/11/2026
- Campo renomeado para "Perda (preparo ou defeito)": serve também para unidades com defeito ou faltando no pacote (ex.: embalagens).
- Exemplo da perda usa a embalagem de compra: "1 pacote (24 un) → 23,04 un aproveitáveis".
- Quantidade bruta de itens em unidades mostrada com 2 casas (1,04 un em vez de 1 un).

## 2.5.0 — 10/11/2026
- Perda no preparo (fator de correção): cada item pode ter uma perda padrão (ex.: cebola 10% de casca, peito congelado 20% no descongelamento).
- Na ficha técnica, a quantidade é a LIMPA; o app calcula o bruto que sai do estoque e o custo real. Cada receita pode ter uma perda diferente para o item.
- Venda, produção e lista de reposição passam a usar o peso bruto.
- Itens comprados mostram também o custo por kg aproveitável.

## 2.4.0 — 10/11/2026
- Itens produzidos em porções podem ter o peso de cada porção (ex.: 300 g).
- Rendimento da receita em porções ou em kg pronto: 3 kg de macarrão cozido = 10 porções de 300 g.
- Custo mostrado por porção e por kg pronto.
- Produção: "quanto rendeu" pode ser pesado em kg/g e o app converte em porções.
- Ficha de prato pode usar a porção em gramas (ex.: 150 g = meia porção).

## 2.3.1 — 10/11/2026
- Ficha técnica lembra a unidade digitada: 1500 g continua aparecendo como 1500 g ao reabrir.
- Itens controlados em g ou mL mostram o preço por kg ou L (R$ 11,31/kg em vez de R$ 0,01/g).
- Aviso na ficha quando uma linha passa de 100 kg ou 100 L (provável grama digitada como kg).
- Se o programa já estiver aberto em outra janela, ele não atualiza por cima: avisa para fechar as janelas e abrir de novo (evita misturar versões).

## 2.3.0 — 10/11/2026
- Preço por embalagem: informe o preço do pacote (ex.: R$ 5,90 o pacote de 500 g) e o app calcula o preço por kg sozinho.
- Embalagem pode ser cadastrada em g, kg, mL ou L (ex.: 500 g).
- Ficha técnica aceita g ou kg (mL ou L) em cada linha: 300 g de macarrão vira 0,3 kg automaticamente.
- Entrada de compra aceita quantidade em pacotes, g ou kg.

## 2.2.0 — 10/11/2026
- Atualização automática: ao abrir, o programa baixa e instala a versão nova, sem tocar nos seus dados.

## 2.1.1 — 10/11/2026
- Número da versão aparece no menu do app.
- Removido o botão "Colar lista de comprados" (descartado a pedido).

## 2.1.0 — 09/11/2026
- Importador dos cadastros da primeira versão (`importar_v1.py`).

## 2.0.1 — 09/11/2026
- Instalação corrigida para Python 3.15 no Windows.
- Atalho `Abrir Cozinha.bat`: abre o programa e o navegador com dois cliques.

## 2.0.0 — 09/11/2026
- Estoque em vários níveis: comprado → produzido (porções, subprodutos) → prato.
- Venda baixa só as porções e embalagens do prato.
- Produção com rendimento real, perdas/ganhos no custo e alerta de desvio.
- Compra com peso bruto e valor total (custo médio). Contagem de estoque.
- Lista de reposição: produzir e comprar, com média de 4 semanas (6 dias/semana).
- Fechamento de vendas do dia.

## 1.0.0 — 17/06/2026
- Primeira versão: ingredientes, preparações, custo, vendas e estoque.
