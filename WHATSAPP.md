# Bot de WhatsApp da AgroCredit AI

O bot usa a **API oficial do WhatsApp (WhatsApp Cloud API, da Meta)**. Nada de aplicativos
"piratas" que leem o WhatsApp Web: eles podem ter o número banido.

## O que o bot já sabe fazer

| O produtor manda | O bot responde |
|---|---|
| `oi` / `menu` | lista de opções |
| `score` | AgroScore e pontos de atenção |
| `quanto posso financiar?` | parcela máxima e crédito estimado |
| `simular 300 mil 5 anos 10%` | parcela, total pago e se cabe no caixa |
| `mercado` | preços de leite, soja, milho e boi |
| `dívidas` | parcelas da fazenda |
| `gastei 15 mil com ração` | pede confirmação e registra a despesa |
| `atendente` | encaminha para uma pessoa |
| áudio ou documento | confirma o recebimento (leitura automática é o próximo passo) |
| outra pergunta | responde com IA, se a chave estiver configurada |

Dá para testar tudo isso no site, na tela **💬 WhatsApp**, sem configurar nada.

## Colocar no ar (passo a passo)

1. **Conta na Meta:** entre em developers.facebook.com, crie um app do tipo *Business* e adicione
   o produto **WhatsApp**. A Meta fornece um número de teste para começar.
2. **Anote no painel do WhatsApp:** o *Phone number ID*, um *token de acesso* e, em
   Configurações do app, o *App secret*.
3. **Invente um verify token** (uma senha qualquer, ex.: `agrocredit-2026-xyz`).
4. **Hospede o servidor** (ex.: Render ou Railway, que leem o projeto do GitHub):
   - comando de instalação: `pip install -r whatsapp_bot/requirements.txt`
   - comando de início: `uvicorn whatsapp_bot.servidor:app --host 0.0.0.0 --port $PORT`
   - variáveis de ambiente: `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_VERIFY_TOKEN`,
     `WHATSAPP_APP_SECRET`, `WHATSAPP_API_VERSAO` (a versão que o painel da Meta mostrar),
     `AGROCREDIT_TELEFONES` (ex.: `{"5565999990000": "P001"}`), e opcional `ANTHROPIC_API_KEY`.
5. **Webhook:** no painel da Meta, em WhatsApp > Configuração, coloque a URL
   `https://SEU-SERVIDOR/webhook` e o mesmo verify token. Assine o campo **messages**.
6. **Teste:** mande `oi` do seu celular para o número de teste.

Para testar no próprio computador antes de hospedar:

```powershell
python -m pip install -r whatsapp_bot\requirements.txt
$env:WHATSAPP_VERIFY_TOKEN="agrocredit-2026-xyz"; $env:AGROCREDIT_DEMO="1"
uvicorn whatsapp_bot.servidor:app --port 8000
```

## Custos e regras

- A Meta cobra pelas mensagens conforme o tipo e o país. Confira a tabela atual no site da Meta antes de lançar.
- Só mande mensagens ativas (alertas) para quem **autorizou** receber (opt-in).
- Nunca coloque token ou App secret no código nem no GitHub.
- Em produção, guarde as conversas e despesas num banco de dados (hoje ficam na memória do servidor).

## Próximos passos do bot

- Transcrever áudios (serviço de voz para texto) e ler notas fiscais e extratos (IA de documentos).
- Alertas automáticos: vencimento de parcela, queda de preço, previsão de seca.
- Ligar o telefone ao cadastro com verificação de identidade.
