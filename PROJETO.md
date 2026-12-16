# 🥛 LactIA — Diário do Projeto

> Resumo de tudo o que foi decidido e feito na conversa com o Claude em 15/12/2026.

---

## ⏸️ Onde paramos (15/12/2026, 23h)

Tudo está salvo nesta pasta (`Documentos\LactIA`) e funcionando: **46 testes passando**.

**Para continuar amanhã:**
1. Abra o painel: dois cliques em `INICIAR.bat`. Na primeira vez ele instala a biblioteca de PDF (fpdf2).
2. **Site online (falta pouco):**
   - Terminar a conta do GitHub no Chrome: github.com/signup → *Continue with Google* (enricojunqueira50@gmail.com) → escolher nome de usuário → confirmar o código do e-mail.
   - Ligar o GitHub ao Claude: claude.ai/customize/connectors/integration-github → *Conectar* → *Authorize*.
   - Avisar o Claude: "pronto". Ele cria o repositório `lactia`, envia o código e publica no Streamlit Cloud.
3. Instalar o Git e guardar o código (seção 9).

---

## 1. Como chegamos nesta ideia

| Etapa | Proposta |
|---|---|
| Início | **Caderneta** — anotações da fazenda por frase ("vaca 32 deu 18 litros") |
| 1ª ideia | IAs para laticínio: saúde do rebanho, previsão de leite, financeiro por WhatsApp, identificação por foto |
| 2ª ideia | IAs para o agro em geral: caderno de campo por voz, custos, pragas por foto, plantio com clima, estoque |
| 3ª ideia | Juntar **empresa + fazenda + laticínio**: gestão entre produtores e laticínio |
| Final | Somar **importação**: comparar leite em pó importado com leite local, usando o câmbio |

**Nome escolhido:** **LactIA — Inteligência para Laticínios**
**Frase de apresentação:** *"LactIA ajuda o laticínio a pagar o produtor de forma justa e a decidir, com dados, quando importar e quando comprar local."*

---

## 2. O que o LactIA faz

### 🚜 Fazenda (produtor)
- Lança tudo em frases simples: "produzi 420 litros", "gastei 850 de ração".
- Calcula o **custo por litro** do mês.

### 🏭 Laticínio (empresa)
- Registra a coleta: "produtor Joao entregou 420 litros".
- Controla a qualidade: gordura, proteína, CCS e CBT.
- Calcula o **pagamento por qualidade** de cada produtor (bônus e descontos).

### 🌎 Importação
- Compara **leite em pó importado x leite local** por litro equivalente.
- Soma câmbio, frete, seguro, impostos (II, IPI, PIS, COFINS, ICMS) e despesas.
- Mostra o **dólar de empate**, a cotação a partir da qual importar passa a compensar.
- Simula cenários: "e se o dólar subir 10%?".
- **Alerta de oportunidade** quando importar começa a compensar.

### 💵 Câmbio
- Busca o dólar real na **API do Banco Central** (série SGS 1).
- Faz uma previsão simples de tendência (regressão linear, para estudo).

---

## 3. Frases que o sistema entende

| Frase | O que vira |
|---|---|
| `produtor Joao entregou 420 litros` | coleta |
| `Joao entregou 420 litros ontem` / `dia 10/12` | coleta com data |
| `Joao 420, Maria 310, Pedro 150 litros` | 3 coletas de uma vez |
| `Joao gordura 3,6 proteina 3,2 ccs 250 cbt 80` | análise de qualidade |
| `gastei 850 de racao` | despesa |
| `vendi 200 kg de queijo por 9.000` | venda |
| `dolar 5,40` / `peso argentino 0,0055` / `euro 6,10` | câmbio manual |

---

## 4. Estrutura dos arquivos

```
LactIA/
├── INICIAR.bat           dois cliques: instala, testa e abre o painel
├── app.py                painel web (Streamlit) com 8 abas
├── lactia/
│   ├── interpretador.py  entende as frases (a parte de IA)
│   ├── numeros.py        lê "3.000", "3,6", "1.250,50"
│   ├── formato.py        mostra R$ 2.291,00 no padrão brasileiro
│   ├── pagamento.py      pagamento por qualidade
│   ├── fazenda.py        custo por litro do mês
│   ├── validacao.py      avisa sobre valores absurdos antes de salvar
│   ├── producao.py       alerta de queda de produção
│   ├── fechamento.py     fechamento do mês (trava o período)
│   ├── relatorio.py      PDF de pagamento por produtor
│   ├── backup.py         backup automático do banco
│   ├── demo.py           dados de demonstração (demo.db)
│   └── tema.py           fundos de fazenda
│   ├── importacao.py     importar x comprar local
│   ├── cambio.py         API do Banco Central + previsão
│   └── banco.py          banco de dados SQLite (lactia.db)
├── tests/test_lactia.py  testes automáticos
├── TAREFAS.md            lista do que programar
└── PROJETO.md            este arquivo
```

---

## 5. Como rodar no computador

1. **Python 3.14** instalado em `C:\Users\User\AppData\Local\Programs\Python\Python314\python.exe`.
   ⚠️ Ele **não** está no PATH, então o comando `python` sozinho abre a Microsoft Store. Use o caminho completo, ou o `INICIAR.bat`.
2. **Jeito fácil:** dois cliques em `INICIAR.bat`.
3. **Pelo terminal do VS Code (PowerShell):**
   ```powershell
   $py = "C:\Users\User\AppData\Local\Programs\Python\Python314\python.exe"
   & $py -m pip install -r requirements.txt
   & $py -m pytest
   & $py -m streamlit run app.py
   ```
4. O painel abre em **http://localhost:8501**.
5. Para apagar os dados de exemplo e começar do zero: apague o arquivo `lactia.db`.

---

## 6. O que já foi feito ✅

| Quando | O quê | Quem |
|---|---|---|
| 20:26 | Estrutura do projeto, interpretador, pagamento, importação, câmbio, painel | Claude |
| 20:54 | Instalação do Python 3.14.11 (python.org) | Você |
| 21:41 | Tarefas 1, 2 e 3: datas, vários produtores, outras moedas | Claude |
| 21:45 | `INICIAR.bat` corrigido para achar o Python sem PATH | Claude |
| 22:03 | Tarefa 4: aba Fazenda com custo por litro (20 testes ok) | Copilot |
| 22:10 | Dólar real do Banco Central na importação, tarefa 10 (alerta de oportunidade), formato R$ brasileiro, mensagens claras (23 testes ok) | Claude |
| 22:16 | Novas tarefas 15 a 22 no `TAREFAS.md` | Claude |
| 22:19 | Tarefa 15: aba **Histórico** para editar e apagar lançamentos, com confirmação (30 testes ok) | Copilot |
| 22:28 | Tarefa 16: aba **Produtores** (cadastro) e sugestão de nome parecido ao lançar, ex.: "Joa" → "Joao" (34 testes ok) | Copilot |
| 22:30 | Tarefa 17: aviso de **valores absurdos** antes de salvar — zero a mais nos litros, gordura "36" em vez de "3,6", valores e câmbio fora do normal, data no futuro (40 testes ok) | Claude |
| 22:33 | Fundo de fazenda no painel (3 opções desenhadas; padrão: Pôr do sol) | Claude |
| 22:45 | Backup automático diário, tarefa 5 (alerta de queda), tarefas 18 e 19 (fechamento do mês + PDF), modo demonstração, roteiro de apresentação, `.gitignore` (46 testes ok) | Claude |
| 22:47 | Projeto preparado para o site online (abre em modo demonstração com `LACTIA_DEMO=1`) | Claude |

### Teste feito no painel (dados de exemplo)
| Produtor | Litros | Gordura | Proteína | CCS | CBT | R$/L | Total |
|---|---|---|---|---|---|---|---|
| Joao | 420 | 3,6 | 3,2 | 180 | 60 | 2,74 | 1.150,80 |
| Maria | 310 | 3,1 | 2,9 | 550 | 350 | 2,42 | 750,20 |
| Pedro | 150 | 3,4 | 3,0 | 300 | 120 | 2,60 | 390,00 |

**Importação (15/12/2026):** dólar do Banco Central R$ 5,7868. Leite em pó importado ≈ R$ 3,68/L contra R$ 2,50/L local, então **comprar local sai mais barato**. Importar só compensaria com o dólar a R$ 3,90.

---

## 7. Próximos passos

Veja o `TAREFAS.md`. Ordem sugerida:

1. **Git/GitHub:** guardar o histórico do código (ver seção 9)
2. **Tarefa 20:** histórico de preços
3. **Login** com acesso de produtor e de laticínio
4. **Testar com dados reais** de um laticínio da região

**Para pedir ao Copilot:** `Faça a tarefa 20 do TAREFAS.md e rode os testes no final.`
Os comandos seguros de aprovar são `pytest` e `pip install` **dentro da pasta LactIA**.

---

## 8. Avisos importantes

- Os **impostos de importação são simplificados** e os valores padrão são **exemplos**. Confirme alíquotas com despachante ou contador.
- A **previsão de câmbio** é didática, não uma garantia.
- As **regras de pagamento por qualidade** são exemplos. Ajuste `REGRAS_PADRAO` em `pagamento.py` à política do laticínio.
- **Nunca** escreva senhas ou chaves de API dentro do código. Use variáveis de ambiente.

---

## 9. Guardar o código no Git (fazer uma vez)

1. Instale o Git: https://git-scm.com/download/win (pode deixar tudo no padrão).
2. Feche e abra o VS Code.
3. Na barra da esquerda do VS Code, clique em **Controle do Código-Fonte** (ícone de ramos).
4. Clique em **Inicializar Repositório**.
5. Escreva uma mensagem, por exemplo "Primeira versão do LactIA", e clique em **Confirmar (Commit)**.
6. Para mandar ao GitHub, clique em **Publicar Branch** e entre com sua conta.

O arquivo `.gitignore` já impede que o banco de dados (`lactia.db`) e os backups vão para o GitHub.
