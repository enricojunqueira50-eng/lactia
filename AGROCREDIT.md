# AgroCredit AI — plano da empresa e metodologia

**Slogan:** Inteligência financeira para quem produz.
**Missão:** conectar o agronegócio ao mercado financeiro por meio da inteligência artificial.
**Posicionamento:** uma *AgFinTech*. Não é um banco: é a tecnologia que bancos, cooperativas e
fintechs usam para analisar crédito rural melhor e mais rápido.

## 1. O problema

- Analistas de banco nem sempre entendem a sazonalidade do campo: o leite entra todo mês, a soja
  entra na colheita, e a seca muda tudo.
- O produtor perde tempo juntando documentos e não sabe quanto consegue pagar.
- Modelos genéricos de crédito não enxergam produtividade, clima e preço das commodities.

## 2. A solução (o que já está no protótipo)

1. **Cadastro do produtor:** atividade, área, rebanho, produção de 3 anos, custos, dívidas,
   patrimônio, histórico de pagamentos e proteções (seguro, irrigação, risco climático).
2. **Análise financeira:** receita, geração de caixa, margem e fluxo de caixa mês a mês.
3. **Capacidade de pagamento:** maior parcela que mantém a cobertura da dívida (DSCR) em 1,3x.
4. **AgroScore experimental:** de 0 a 1000, em 5 pilares (abaixo).
5. **Testes de estresse e gêmeo digital:** preço −15%, seca forte, custos +10% e cenário combinado,
   e controles livres de preço, produção e custo.
6. **Simulador de financiamento:** Price e SAC, com carência.
7. **Expansão:** VPL, TIR e payback de vacas, trator, pivô e galpão.
8. **Mercado:** leite, soja, milho e boi (Cepea) + dólar e Selic (Banco Central).
9. **Assistente de IA** com os números do produtor.
10. **WhatsApp:** consulta de score, simulação, preços, dívidas e lançamento de despesas.
11. **Dossiê em PDF** para o comitê, com parecer e decisão humana.

## 3. AgroScore — como a nota é feita

| Pilar | Peso | O que olha |
|---|---|---|
| Saúde financeira | 30% | margem e DSCR já com o crédito pedido |
| Capacidade produtiva | 20% | crescimento da produção em 3 anos e diversificação |
| Histórico de pagamentos | 20% | atrasos em 12 meses, maior atraso e restrições |
| Segurança patrimonial | 15% | dívida (com o pedido) sobre patrimônio |
| Resistência a riscos | 15% | DSCR médio nos cenários de estresse, seguro, irrigação e clima |

Faixas: **A** ≥ 800 (baixo risco) · **B** ≥ 650 · **C** ≥ 500 · **D** ≥ 350 · **E** abaixo de 350.

Regras de ética do modelo:
- **Não usa** idade, sexo, cor, religião, estado civil, saúde ou qualquer dado pessoal sensível.
- Cada ponto tem um **motivo escrito**, para o analista explicar ao produtor e contestar se precisar.
- A IA **sugere**; o analista ou o comitê **decide**, e o dossiê registra quem decidiu.
- Antes de vender: validar com histórico real de inadimplência (de preferência com uma cooperativa
  parceira), medir acerto e revisar com advogado (LGPD e regras do Banco Central para crédito).

## 4. Modelo de negócio

| Cliente | Como paga |
|---|---|
| Bancos, cooperativas e fintechs | assinatura mensal por usuário/analista + valor por análise acima da franquia |
| Laticínios e agroindústrias | assinatura para acompanhar a saúde financeira dos fornecedores |
| Produtores | WhatsApp grátis (atrai a base); plano pago com dossiê bancário pronto |

Produtos: **AgroCredit Score** (análise), **AgroCredit Chat** (WhatsApp), **AgroCredit Market**
(mercado) e **AgroCredit Bank** (painel para instituições).

O que torna difícil copiar: base de dados agropecuários própria, modelo de crédito validado com
dados reais e histórico financeiro e produtivo integrado de cada fazenda.

## 5. Como começar (validação)

1. Começar pelo **leite**, usando o contato com o Laticínio Primo para entender as dores dos
   produtores e, **com autorização por escrito**, testar a plataforma com dados reais.
2. Apresentar o protótipo a 2 ou 3 cooperativas de crédito da região e pedir um piloto de 60 dias.
3. Medir: tempo de análise antes × depois, e se o AgroScore separa bons e maus pagadores.
4. Depois: pecuária de corte, soja, milho, café e outros.

## 6. Tecnologia

Hoje: Python + Streamlit + Claude (IA) + fpdf2 (PDF) + API do Banco Central.
Próximos passos técnicos (veja TAREFAS.md): login por instituição, banco de dados (Supabase ou
Postgres), hospedagem paga, leitura automática de documentos, transcrição de áudio no WhatsApp,
dados de clima e preços automáticos, e um modelo estatístico treinado com dados reais.

## 7. Cuidados legais (não é aconselhamento jurídico)

- **LGPD:** só cadastrar com autorização do produtor; guardar o consentimento; permitir apagar.
- **Segurança:** chaves e tokens só em variáveis de ambiente/Secrets, nunca no código.
- **Crédito:** a instituição financeira é quem concede o crédito e responde às regras do Banco Central.
- **Marca:** pesquisar "AgroCredit AI" no INPI antes de registrar ou divulgar.
