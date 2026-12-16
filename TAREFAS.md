# 📋 TAREFAS — o que programar no LactIA

Faça na ordem. Depois de cada tarefa, rode `python -m pytest` e crie um teste novo em `tests/test_lactia.py`.

## Nível 1 — Interpretador (aquecimento)

1. ✅ **Coleta com data.** Faça o interpretador entender "Joao entregou 420 litros ontem" e "... dia 10/12".
   *Dica:* adicione a chave `"data"` ao dicionário e use-a em `banco.salvar`.
2. ✅ **Vários produtores numa frase.** "Joao 420, Maria 310, Pedro 150 litros" deve gerar 3 coletas.
3. ✅ **Peso argentino.** Entender "peso argentino 0,0055". Ajuste o `tipo: cambio` com `moeda: ARS`.

## Nível 2 — Fazenda

4. ✅ **Custo por litro.** Some as despesas do mês e divida pelos litros entregues. Crie `lactia/fazenda.py`.
5. ✅ **Alerta de queda.** Avise quando um produtor entregar 20% menos que a média dele dos últimos 7 dias.

## Nível 3 — Laticínio

6. **Rendimento de queijo.** Calcule quantos kg de queijo saem do leite do dia. Use um parâmetro "litros por kg", por exemplo ~10 L/kg para muçarela, e ajuste.
7. **Ranking de produtores.** Crie uma aba no `app.py` com os 5 melhores em volume e em qualidade.
8. **Relatório de pagamento em Excel.** Use `df.to_excel()` (pede o pacote `openpyxl`).

## Nível 4 — Importação (o diferencial)

9. **Dados reais de importação.** Baixe do **Comex Stat** (comexstat.mdic.gov.br) as importações de leite em pó e mostre um gráfico por mês e por país.
   *Dica:* filtre pelo NCM do leite em pó e leia o CSV com pandas.
10. ✅ **Alerta de oportunidade.** Se o dólar atual estiver abaixo do "dólar de empate", mostre: "Atenção: importar está compensando".
11. **Mais produtos.** Compare também queijo e soro de leite importados, cada um com seus próprios parâmetros.

## Nível 5 — IA de verdade

12. **Previsão melhor.** Troque a regressão linear de `cambio.py` por um modelo do scikit-learn, como `LinearRegression` com médias móveis. Compare o erro dos dois.
13. **Previsão de produção.** Preveja os litros da semana seguinte de cada produtor com base no histórico.
14. **Interpretador com IA generativa.** Quando a frase vier `desconhecido`, mande-a para uma API de IA e peça de volta o JSON no mesmo formato.
    *Cuidado:* nunca deixe a chave da API escrita no código. Use variável de ambiente.

## Nível 6 — Essenciais para uso real

15. ✅ **Corrigir e apagar lançamentos.** Crie uma aba "Histórico" que lista coletas, análises e despesas, com botões para editar e apagar.
    *Dica:* use `st.data_editor` e funções `atualizar()` e `apagar()` em `banco.py`.
16. ✅ **Cadastro de produtores.** Tabela `produtores` com nome, telefone, fazenda e rota de coleta. Ao lançar um nome desconhecido (ex.: "Joa"), sugira o mais parecido (`difflib.get_close_matches`).
17. ✅ **Validação de valores absurdos.** Avise antes de salvar quando os litros fugirem muito da média do produtor (ex.: 5.000 L para quem entrega 400) ou quando a gordura/proteína estiver fora de 2% a 6%.

## Nível 7 — Lado empresarial

18. ✅ **Fechamento do mês.** Botão que gera o pagamento de todos os produtores do mês e trava os lançamentos daquele período.
19. ✅ **Relatório em PDF por produtor.** Litros, qualidade, bônus, descontos e valor a receber. *Dica:* biblioteca `fpdf2`.
20. **Histórico de preços.** Guarde o preço pago por litro em cada mês e mostre num gráfico.

## Nível 8 — Para impressionar na apresentação

21. **Lançar por voz.** O usuário fala "Joao entregou 420 litros" e o sistema registra. *Dica:* `st.audio_input` + reconhecimento de voz.
22. **Bot de WhatsApp.** O produtor manda a mensagem e o lançamento entra sozinho no LactIA.
    *Cuidado:* use a API oficial do WhatsApp Business e guarde as chaves em variável de ambiente.

---
💡 **Ideia de apresentação:** "LactIA ajuda o laticínio a pagar o produtor de forma justa e a decidir, com dados, quando importar e quando comprar local."
