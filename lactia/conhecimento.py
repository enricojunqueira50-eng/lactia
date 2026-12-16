"""Base de conhecimento da fazenda para o assistente no MODO SEM IA.

Cada tema tem palavras-chave e uma resposta curta e prática. Para
acrescentar um tema, copie um bloco do dicionário TEMAS e edite.

As respostas são orientações gerais. Doses, remédios, defensivos e
regras oficiais mudam conforme a região e o ano: sempre confirmar com
o agrônomo, o veterinário ou o órgão oficial.
"""

from __future__ import annotations

import re
import unicodedata

TEMAS = {
    "Correção do solo (calagem)": {
        "chaves": ["calagem", "calcario", "ph do solo", "acidez", "corrigir o solo", "correcao do solo", "gessagem", "gesso"],
        "resposta": (
            "**Correção do solo** é o primeiro passo para produzir bem.\n\n"
            "1. Faça a **análise de solo** (0–20 cm e 20–40 cm) a cada 1–2 anos.\n"
            "2. O **calcário** corrige a acidez (pH) e fornece cálcio e magnésio. A dose sai do laudo, "
            "pelo método de saturação por bases da sua região.\n"
            "3. Aplique de **2 a 3 meses antes do plantio**, com o solo úmido, para dar tempo de reagir.\n"
            "4. O **gesso agrícola** melhora o ambiente das camadas mais fundas, mas não substitui o calcário.\n\n"
            "Leve o laudo a um agrônomo para calcular a dose certa."),
    },
    "Adubação": {
        "chaves": ["adubacao", "adubo", "npk", "fertilizante", "nitrogenio", "fosforo", "potassio", "ureia", "cobertura"],
        "resposta": (
            "**Adubação** deve seguir a **análise de solo** e a **produtividade que você espera**.\n\n"
            "- **Fósforo (P)**: geralmente no plantio, perto da semente.\n"
            "- **Potássio (K)**: no plantio ou a lanço, parcelado em solos arenosos.\n"
            "- **Nitrogênio (N)**: o milho e o capim precisam de cobertura. A soja quase não precisa, "
            "porque faz fixação biológica com **inoculante**.\n"
            "- Ureia a lanço perde nitrogênio no sol. Prefira aplicar antes de chuva ou incorporar.\n\n"
            "A recomendação exata vem do agrônomo, com base no laudo."),
    },
    "Soja": {
        "chaves": ["soja", "plantio de soja", "plantar soja", "semear soja"],
        "resposta": (
            "**Soja: pontos-chave**\n\n"
            "- Plante dentro da **janela do zoneamento agrícola (ZARC)** do seu município. Isso também "
            "é exigido para seguro e crédito.\n"
            "- Respeite o **vazio sanitário** contra a ferrugem asiática, com as datas do órgão de defesa do seu estado.\n"
            "- Use semente de qualidade, **tratamento de sementes** e **inoculante**.\n"
            "- Faça o **Manejo Integrado de Pragas (MIP)**: monitore com pano de batida e só aplique quando atingir o nível de controle.\n"
            "- Colha com a umidade certa, para não perder grão nem pagar secagem."),
    },
    "Milho e safrinha": {
        "chaves": ["milho", "safrinha", "segunda safra", "plantar milho"],
        "resposta": (
            "**Milho**\n\n"
            "- Na **safrinha**, plante o quanto antes depois da soja: o atraso aumenta o risco de seca e geada.\n"
            "- O milho pede **nitrogênio em cobertura**, normalmente entre V4 e V6.\n"
            "- Fique de olho na **cigarrinha** e na **lagarta-do-cartucho** desde o começo.\n"
            "- Para **silagem**, colha quando a planta estiver com cerca de **30–35% de matéria seca** (grão farináceo, "
            "linha do leite entre 1/2 e 2/3)."),
    },
    "Silagem": {
        "chaves": ["silagem", "silo", "ensilar", "ensilagem", "volumoso para o inverno"],
        "resposta": (
            "**Silagem bem feita**\n\n"
            "1. **Ponto de colheita**: milho com ~30–35% de matéria seca.\n"
            "2. **Tamanho da partícula**: 1 a 2 cm, com os grãos quebrados.\n"
            "3. **Compactação** em camadas finas, com trator pesado: quanto menos ar, melhor.\n"
            "4. **Vedação** no mesmo dia, com lona boa e peso por cima.\n"
            "5. Espere **pelo menos 30 dias** antes de abrir e retire uma fatia por dia, para não esquentar."),
    },
    "Pastagem": {
        "chaves": ["pasto", "pastagem", "capim", "braquiaria", "mombaca", "piquete", "rotacionado", "degradada", "reformar pasto"],
        "resposta": (
            "**Manejo de pastagem**\n\n"
            "- O **pastejo rotacionado** em piquetes aumenta muito a lotação.\n"
            "- Respeite a **altura de entrada e de saída** de cada capim. Nunca rape o pasto até o chão.\n"
            "- Pasto **degradado** pede análise de solo, correção, adubação e, às vezes, reforma ou integração com lavoura (ILP).\n"
            "- No período seco, planeje **silagem, feno ou suplementação** com antecedência."),
    },
    "Nutrição da vaca de leite": {
        "chaves": ["racao", "dieta", "nutricao", "alimentacao", "concentrado", "volumoso", "agua para as vacas", "produzir mais leite", "aumentar a producao de leite"],
        "resposta": (
            "**Alimentação da vaca leiteira**\n\n"
            "- A base é **volumoso de qualidade** (pasto bem manejado, silagem). Ele define o resto da dieta.\n"
            "- O **concentrado** é ajustado pela produção de cada lote. Um parâmetro comum é ~1 kg para cada 2,5–3 L "
            "acima do que o volumoso sustenta, mas quem fecha a dieta é o nutricionista.\n"
            "- **Água limpa e à vontade**: a vaca pode beber mais de 80 litros por dia.\n"
            "- Sal mineral sempre disponível e mudanças de dieta feitas aos poucos."),
    },
    "Mastite e qualidade do leite": {
        "chaves": ["mastite", "ccs", "cbt", "qualidade do leite", "pre dipping", "pos dipping", "cmt", "teta", "ordenha"],
        "resposta": (
            "**Mastite e qualidade do leite**\n\n"
            "- **CCS alta** indica mastite, e **CBT alta** indica higiene ruim na ordenha ou no resfriamento.\n"
            "- Rotina de ordenha: teste da caneca de fundo escuro, **pré-dipping**, secagem com papel, ordenha, "
            "**pós-dipping** e vaca em pé depois (cocho com comida).\n"
            "- Faça o **CMT** periodicamente para achar as vacas problema.\n"
            "- Mantenha a ordenhadeira revisada e o leite resfriado rápido no tanque.\n"
            "- Tratamento com antibiótico só com o **veterinário**, respeitando a carência do leite."),
    },
    "Vacinação e sanidade": {
        "chaves": ["vacina", "vacinacao", "brucelose", "aftosa", "raiva", "clostridiose", "calendario sanitario", "sanidade"],
        "resposta": (
            "**Sanidade do rebanho**\n\n"
            "- Siga o **calendário oficial do seu estado**, do órgão de defesa agropecuária, e o do seu veterinário.\n"
            "- A **brucelose** (bezerras de 3 a 8 meses) é obrigatória e aplicada por veterinário cadastrado.\n"
            "- Clostridioses, raiva (em regiões de risco) e doenças reprodutivas costumam entrar no calendário.\n"
            "- Guarde as **notas e comprovantes**: eles são exigidos para emitir a GTA e vender animais."),
    },
    "Carrapato e vermes": {
        "chaves": ["carrapato", "verme", "vermifugo", "verminose", "mosca", "berne", "parasita"],
        "resposta": (
            "**Carrapato e verminose**\n\n"
            "- Use **controle estratégico** (nas épocas certas), não só quando a infestação aparece.\n"
            "- **Alterne os princípios ativos** e use a dose certa pelo peso. Subdose cria resistência.\n"
            "- Peça ao veterinário o **teste de eficácia (biocarrapaticidograma)** para saber o que funciona na sua fazenda.\n"
            "- Em vacas em lactação, respeite a **carência do leite** de cada produto."),
    },
    "Reprodução": {
        "chaves": ["iatf", "inseminacao", "cio", "prenhez", "reproducao", "intervalo entre partos", "touro", "emprenhar"],
        "resposta": (
            "**Reprodução**\n\n"
            "- A meta comum no leite é **uma cria por vaca por ano**: intervalo entre partos perto de 12–13 meses.\n"
            "- A **IATF** (inseminação em tempo fixo) dispensa a observação de cio e organiza a estação de monta.\n"
            "- Fazer o **diagnóstico de gestação** cedo ajuda a não perder tempo com vaca vazia.\n"
            "- A condição corporal no parto pesa muito: vaca magra demora a emprenhar."),
    },
    "Bezerros": {
        "chaves": ["bezerro", "bezerra", "colostro", "cria", "desmama", "aleitamento"],
        "resposta": (
            "**Criação de bezerros**\n\n"
            "- **Colostro**: cerca de **10% do peso vivo nas primeiras 6 horas** (a primeira mamada o quanto antes).\n"
            "- Cure o **umbigo** com iodo logo após o nascimento.\n"
            "- Ofereça água, concentrado inicial e feno desde a primeira semana: isso desenvolve o rúmen.\n"
            "- Diarreia e pneumonia são as maiores causas de perda. Higiene e abrigo seco fazem diferença."),
    },
    "Gado de corte": {
        "chaves": ["gado de corte", "engorda", "confinamento", "arroba", "boi", "ganho de peso", "recria", "abate", "suplementacao"],
        "resposta": (
            "**Gado de corte**\n\n"
            "- Divida em **cria, recria e engorda** e faça as contas de cada fase separadamente.\n"
            "- **Suplementação** no período seco evita perder o peso ganho nas águas.\n"
            "- O **confinamento** compensa quando a diferença entre o preço da arroba e o custo da diária fecha a conta. "
            "Simule antes.\n"
            "- Pese os animais com frequência: **ganho médio diário** é o principal indicador."),
    },
    "Pragas e defensivos": {
        "chaves": ["praga", "lagarta", "percevejo", "ferrugem", "fungicida", "inseticida", "herbicida", "defensivo", "agrotoxico", "mip", "doenca da lavoura"],
        "resposta": (
            "**Pragas e doenças da lavoura**\n\n"
            "- Use o **MIP**: monitorar, identificar e só aplicar quando atingir o nível de controle.\n"
            "- **Alterne os modos de ação** para evitar resistência.\n"
            "- Defensivo só com **receituário agronômico**, respeitando dose, intervalo de segurança e EPI.\n"
            "- Regule o pulverizador (pontas, pressão, volume) e evite vento forte e calor."),
    },
    "Máquinas": {
        "chaves": ["trator", "maquina", "colheitadeira", "plantadeira", "pulverizador", "manutencao", "oleo do motor"],
        "resposta": (
            "**Máquinas**\n\n"
            "- Siga o **plano de manutenção** do fabricante (horímetro): óleo, filtros, graxa.\n"
            "- **Regule a plantadeira** antes de cada safra: a distribuição de sementes define o estande.\n"
            "- Calcule o **custo por hora** de cada máquina (combustível, manutenção, depreciação) para decidir entre ter, alugar ou terceirizar."),
    },
    "Crédito rural": {
        "chaves": ["credito", "financiamento", "pronaf", "pronamp", "plano safra", "emprestimo", "banco"],
        "resposta": (
            "**Crédito rural**\n\n"
            "- As linhas principais vêm do **Plano Safra**: **Pronaf** (agricultura familiar), **Pronamp** (médio produtor) "
            "e as demais para os outros produtores.\n"
            "- Juros, limites e regras **mudam todo ano**: confirme no seu banco ou cooperativa.\n"
            "- Normalmente pedem projeto técnico, **CAR**, documentos da terra e, para custeio, plantio dentro do **ZARC**.\n"
            "- Só financie o que o fluxo de caixa da fazenda consegue pagar."),
    },
    "Seguro rural": {
        "chaves": ["seguro", "proagro", "psr", "geada", "seca", "granizo", "perda de safra"],
        "resposta": (
            "**Seguro rural**\n\n"
            "- O **Proagro** é ligado ao crédito de custeio, e o **seguro rural com subvenção (PSR)** é contratado com seguradoras.\n"
            "- Plantar dentro do **ZARC** costuma ser exigido.\n"
            "- Registre tudo (notas, fotos, laudos) para facilitar o pedido de indenização."),
    },
    "Meio ambiente e CAR": {
        "chaves": ["car", "cadastro ambiental", "reserva legal", "app", "area de preservacao", "ambiental", "licenca ambiental", "nascente"],
        "resposta": (
            "**Regularização ambiental**\n\n"
            "- O **CAR (Cadastro Ambiental Rural)** é obrigatório e pedido em crédito e venda.\n"
            "- **APP** (beira de rio, nascente, encosta) e **reserva legal** têm regras do Código Florestal, "
            "que variam conforme o bioma e o tamanho do imóvel.\n"
            "- Se houver passivo, o **PRA** (Programa de Regularização Ambiental) do seu estado ajuda a regularizar.\n"
            "- Para casos específicos, procure o órgão ambiental do estado ou um técnico."),
    },
    "Custos e gestão financeira": {
        "chaves": ["custo de producao", "lucro", "margem", "fluxo de caixa", "gestao financeira", "planilha", "custo por hectare", "rentabilidade", "despesa"],
        "resposta": (
            "**Gestão financeira da fazenda**\n\n"
            "- Separe as **contas da fazenda** das contas da família.\n"
            "- Controle o **custo por unidade**: por litro, por arroba, por saca ou por hectare.\n"
            "- Diferencie **custo operacional** (o que sai do bolso) de **custo total** (com depreciação e remuneração da terra e do capital).\n"
            "- Faça o **fluxo de caixa** mês a mês para não faltar dinheiro na entressafra.\n\n"
            "No Agro Mind Dairy, a aba **Fazenda** já calcula o custo por litro do mês."),
    },
    "Armazenagem de grãos": {
        "chaves": ["armazenar", "armazenagem", "secagem", "umidade do grao", "silo bolsa", "graos", "armazem"],
        "resposta": (
            "**Armazenagem de grãos**\n\n"
            "- Seque até a umidade de armazenagem, em geral **13–14% para soja e milho**.\n"
            "- Limpe o armazém antes da safra e faça o **expurgo** contra insetos, com responsável técnico.\n"
            "- O **silo-bolsa** é uma opção barata para guardar e esperar um preço melhor."),
    },
    "Clima e irrigação": {
        "chaves": ["chuva", "clima", "irrigacao", "irrigar", "pivo", "estiagem", "previsao do tempo", "calor", "estresse termico"],
        "resposta": (
            "**Clima e irrigação**\n\n"
            "- Acompanhe a previsão do **INMET** e as recomendações do **ZARC** para o plantio.\n"
            "- A irrigação deve seguir a **necessidade da cultura**, não o calendário. Sensores de umidade do solo ajudam.\n"
            "- No gado, o **estresse térmico** derruba a produção de leite e a fertilidade: sombra, água e ventilação fazem diferença."),
    },
}


def _normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def buscar(pergunta: str) -> tuple[str, str] | None:
    """Devolve (tema, resposta) do tema com mais palavras-chave na pergunta, ou None."""
    q = " " + re.sub(r"[^a-z0-9 ]", " ", _normalizar(pergunta)) + " "
    melhor, pontos = None, 0
    for tema, dados in TEMAS.items():
        p = 0
        for ch in dados["chaves"]:
            # palavras curtas (car, app, mip) só valem inteiras; as longas valem como começo de palavra
            padrao = rf"\b{re.escape(ch)}\b" if len(ch) <= 4 else rf"\b{re.escape(ch)}"
            if re.search(padrao, q):
                p += len(ch)
        if p > pontos:
            melhor, pontos = tema, p
    return (melhor, TEMAS[melhor]["resposta"]) if melhor else None
