# 🌾 AgroCredit AI — Inteligência financeira para quem produz

Plataforma de **inteligência de crédito rural** para bancos, cooperativas de crédito, fintechs e
empresas do agronegócio. A IA transforma produção, preços, custos, dívidas e clima em um
**parecer claro para o analista**. A decisão final é sempre humana.

**Site (demonstração):** https://agrocredit-ai.streamlit.app

## O que tem no sistema

| Módulo | O que faz |
|---|---|
| 🏠 Início | Carteira de produtores, AgroScore médio, alertas e atalhos |
| 📊 Análise de crédito | AgroScore (0–1000, 5 pilares), fluxo de caixa de 12 meses, endividamento, testes de estresse, **gêmeo digital** e **dossiê em PDF** |
| 🧮 Simulador | Price ou SAC, carência, gráfico de juros × amortização e se a parcela cabe no caixa |
| 🚜 Expansão | Vacas, trator, pivô, galpão: VPL, TIR, payback e cobertura da dívida antes/depois |
| 📈 Mercado | Leite, soja, milho e boi (Cepea), dólar e Selic (Banco Central) e o efeito na carteira |
| 🤖 Assistente IA | Chat em português com os números do produtor ("essa fazenda suporta R$ 2 milhões?") |
| 💬 WhatsApp | Simulador do bot + servidor pronto para a API oficial do WhatsApp |
| 🗂️ Carteira e cadastro | Cadastro de produtores com autorização LGPD |

## Como rodar (Windows)

Dê dois cliques em `INICIAR.bat`, ou no terminal:

```powershell
python -m pip install -r requirements.txt
python -m pytest            # testes
streamlit run app.py        # abre o painel no navegador
```

## Estrutura

```
app.py                  painel web (Streamlit)
agrocredit/             motor da AgroCredit AI
  produtores.py         ficha do produtor e carteira de demonstração (fictícia)
  mercado.py            preços de referência, dólar e Selic
  financas.py           receita, custos, fluxo de caixa, DSCR, capacidade de pagamento
  agroscore.py          AgroScore experimental (regras transparentes)
  riscos.py             cenários de preço/seca/custos e gêmeo digital
  simulador.py          tabela Price e SAC com carência
  expansao.py           VPL, TIR e payback de investimentos
  dossie.py             dossiê de crédito em PDF
  assistente.py         chat de IA (Claude) com modo sem IA
  whatsapp.py           "cabeça" do bot de WhatsApp
  visual.py             cores, fontes e o fundo desenhado em código
whatsapp_bot/           servidor do WhatsApp (FastAPI) — veja WHATSAPP.md
lactia/                 módulos do projeto anterior (laticínio), mantidos como biblioteca
tests/                  testes automáticos
```

Documentos: **AGROCREDIT.md** (plano da empresa e metodologia), **WHATSAPP.md** (bot),
**ASSISTENTE.md** (chave da IA), **TAREFAS.md** (próximos passos), **PROJETO.md** (histórico).

> Todos os produtores e instituições da demonstração são fictícios. O AgroScore é experimental e
> precisa de validação com dados reais e revisão jurídica antes de uso comercial.
