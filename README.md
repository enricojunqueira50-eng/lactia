# 🥛 LactIA — Inteligência para Laticínios

**Fazenda • Laticínio • Importação**, tudo numa ferramenta com IA.

O LactIA:

- **entende frases do dia a dia**, como "produtor Joao entregou 420 litros", e salva o registro sozinho;
- **calcula o custo médio por litro** pelas despesas e entregas de cada mês;
- **permite revisar e corrigir coletas, análises e despesas** no histórico;
- **mantém cadastro de produtores** e sugere nomes parecidos ao lançar coletas e análises;
- **calcula o pagamento de cada produtor** pela qualidade do leite (gordura, proteína, CCS e CBT);
- **compara leite em pó importado com leite local**, somando câmbio, frete e impostos;
- **busca o dólar no Banco Central**, mostra a tendência e calcula o **"dólar de empate"**, a cotação a partir da qual importar deixa de compensar.

## Como rodar (Windows)

```powershell
cd LactIA
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest            # testes: devem passar todos
streamlit run app.py        # abre o painel no navegador
```

## Estrutura

```
LactIA/
├── app.py                  painel web (Streamlit)
├── lactia/
│   ├── interpretador.py    entende as frases (a parte de IA)
│   ├── numeros.py          lê "3.000", "3,6", "1.250,50"
│   ├── pagamento.py        pagamento por qualidade
│   ├── fazenda.py          custos mensais da fazenda por litro
│   ├── importacao.py       importar x comprar local, cenários de câmbio
│   ├── cambio.py           API do Banco Central + previsão
│   └── banco.py            banco SQLite (arquivo lactia.db)
├── tests/test_lactia.py    testes automáticos
└── TAREFAS.md              o que você vai programar em seguida
```

## Avisos

- Os **impostos são simplificados** e os valores padrão são **exemplos**. As alíquotas dependem do produto (NCM), da origem (Mercosul ou não) e do estado. Confirme com um despachante ou contador.
- A previsão de câmbio é um **modelo simples, feito para estudo**. Ela não garante o preço futuro.
- As regras de pagamento por qualidade são exemplos. Ajuste `REGRAS_PADRAO` em `pagamento.py` à política do seu laticínio.
