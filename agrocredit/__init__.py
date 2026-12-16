"""AgroCredit AI - inteligência de crédito para o agronegócio.

Módulos:
    produtores  - ficha do produtor (dados) e carteira de demonstração
    mercado     - preços de referência (leite, soja, milho, boi), dólar e Selic
    financas    - receita, custos, fluxo de caixa, endividamento e capacidade de pagamento
    agroscore   - pontuação experimental de 0 a 1000 em 5 pilares
    riscos      - cenários de preço, seca e custos (gêmeo digital financeiro)
    simulador   - financiamento pela tabela Price ou SAC, com carência
    expansao    - viabilidade de investimentos (VPL, TIR, payback)
    dossie      - relatório em PDF para o comitê de crédito
    assistente  - chat de IA especializado em crédito rural
    whatsapp    - lógica do atendimento pelo WhatsApp

A IA apoia a análise. A decisão de crédito é sempre de uma pessoa (analista ou comitê).
"""

AVISO_DECISAO = ("Análise de apoio gerada pela AgroCredit AI. Não é aprovação de crédito: "
                 "a decisão final é do analista ou do comitê da instituição.")
