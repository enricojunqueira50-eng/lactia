# 🎤 Roteiro de apresentação do LactIA (3 minutos)

> Antes de começar: abra o painel, ligue **🎬 Usar dados de demonstração** na barra lateral
> e escolha o fundo **Pôr do sol na fazenda**.

---

## 0:00 – O problema (20 s)
"Em muitos laticínios, o pagamento do produtor ainda é feito em planilha, e decidir entre
comprar leite local ou importar leite em pó é feito no 'achismo'. O **LactIA** resolve as duas coisas."

## 0:20 – Lançar falando do jeito normal (40 s)
Aba **💬 Lançar**, digite:
1. `Joao 420, Maria 310, Pedro 150 litros` → **3 coletas de uma vez.**
2. `Joao gordura 36 proteina 3,2` → o sistema percebe o erro: **"Você quis dizer 3,6%?"** Clique em *Cancelar*.

"A IA entende a frase e ainda protege contra erro de digitação."

## 1:00 – Alerta de produção (20 s)
Aba **🚜 Fazenda** → *Alertas de queda de produção*.
"O Carlos entregou bem menos que a média da semana. O laticínio fica sabendo na hora e pode
ligar para ele: pode ser doença no rebanho ou problema no tanque."

## 1:20 – Pagamento justo por qualidade (40 s)
Aba **📅 Fechamento** → escolha **outubro**, que já está fechado.
"Cada produtor recebe pela qualidade do leite: mais gordura e proteína dão bônus,
CCS e CBT altas dão desconto."
Clique em **Baixar PDF de todos os produtores** e mostre uma página.
"Com um clique, cada produtor recebe o demonstrativo dele."

## 2:00 – Importar ou comprar local (40 s)
Aba **🌎 Importar ou comprar local**.
"O LactIA pega o **dólar de hoje no Banco Central**, soma frete e impostos e compara com o leite local.
Ele também mostra o **dólar de empate**: a partir de qual cotação importar começa a compensar."
Mude o dólar para um valor abaixo do empate e mostre o **alerta de oportunidade**.

## 2:40 – Fechamento (20 s)
"O LactIA liga **fazenda, laticínio e mercado internacional** numa só ferramenta:
paga o produtor de forma justa e ajuda a decidir, com dados, quando importar e quando comprar local."

---

### Perguntas que podem aparecer
- **"Os impostos estão certos?"** São simplificados e editáveis na tela. Numa empresa real,
  as alíquotas seriam confirmadas com um despachante ou contador.
- **"Onde ficam os dados?"** Num banco SQLite local, com backup automático diário na pasta `backups/`.
- **"Dá para errar um lançamento?"** Dá, e o sistema avisa antes de salvar valores estranhos.
  Também dá para corrigir na aba Histórico, até o mês ser fechado.
- **"E se o produtor tiver o nome digitado errado?"** O cadastro sugere o nome certo ("Joa" → "Joao").
