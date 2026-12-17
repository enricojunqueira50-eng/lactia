"""Dúvidas da fazenda: base de conhecimento do campo, organizada por área.

Funciona sem IA (busca por palavras-chave) e serve de apoio quando a IA completa está ligada.
As respostas são orientações gerais e práticas. Doses de remédios, defensivos e regras oficiais
mudam conforme a região, o produto e o ano: sempre confirmar com agrônomo, veterinário ou o
órgão oficial do estado.

Para acrescentar um tema: copie um bloco de TEMAS_NOVOS, mude o título, a categoria, as
palavras-chave (sem acento, minúsculas), a resposta e as perguntas de exemplo.
"""

from __future__ import annotations

import re
import unicodedata

from lactia.conhecimento import TEMAS as _BASE_ANTIGA

CATEGORIAS = {
    "lavoura": ("🌱", "Lavouras"),
    "solo": ("🪨", "Solo e adubação"),
    "pragas": ("🐛", "Pragas, doenças e mato"),
    "leite": ("🥛", "Gado de leite"),
    "corte": ("🐂", "Gado de corte"),
    "sanidade": ("💉", "Saúde dos animais"),
    "animais": ("🐑", "Outras criações"),
    "pasto": ("🌾", "Pasto e comida do gado"),
    "agua": ("💧", "Água, irrigação e clima"),
    "maquinas": ("🚜", "Máquinas e tecnologia"),
    "gestao": ("📒", "Gestão e venda"),
    "credito": ("🏦", "Crédito, seguro e documentos"),
}

AVISO = ("Orientação geral. Doses de remédios e defensivos, e regras oficiais, confirme com o "
         "agrônomo, o veterinário ou o órgão do seu estado.")

# Temas que já existiam (base antiga): só ganham categoria e perguntas de exemplo.
_EXTRA_ANTIGOS = {
    "Correção do solo (calagem)": ("solo", ["Como fazer a calagem do solo?", "Quando aplicar calcário antes do plantio?"]),
    "Adubação": ("solo", ["Como adubar o milho?", "Ureia a lanço perde muito?"]),
    "Soja": ("lavoura", ["Quando plantar soja?", "Como aumentar a produtividade da soja?"]),
    "Milho e safrinha": ("lavoura", ["Vale a pena plantar milho safrinha?", "Qual a população ideal de milho?"]),
    "Silagem": ("pasto", ["Qual o ponto certo de cortar o milho para silagem?", "Como evitar perda na silagem?"]),
    "Pastagem": ("pasto", ["Qual o melhor capim para gado de leite?", "Quando colocar o gado no piquete?"]),
    "Nutrição da vaca de leite": ("leite", ["Como aumentar a produção de leite?", "Quanto de ração dar para a vaca?"]),
    "Mastite e qualidade do leite": ("leite", ["Como evitar mastite?", "Como baixar a CCS do leite?"]),
    "Vacinação e sanidade": ("sanidade", ["Quais vacinas o gado precisa?", "Como montar o calendário sanitário?"]),
    "Carrapato e vermes": ("sanidade", ["Como controlar carrapato?", "Quando vermifugar o gado?"]),
    "Reprodução": ("leite", ["Como funciona a IATF?", "Como saber se a vaca está no cio?"]),
    "Bezerros": ("leite", ["Quanto colostro dar ao bezerro?", "Bezerro com diarreia, o que fazer?"]),
    "Gado de corte": ("corte", ["Como começar na pecuária de corte?", "Recria e engorda: como planejar?"]),
    "Pragas e defensivos": ("pragas", ["Como controlar lagarta na lavoura?", "O que é manejo integrado de pragas?"]),
    "Máquinas": ("maquinas", ["Como fazer a manutenção do trator?", "De quanto em quanto tempo trocar o óleo?"]),
    "Crédito rural": ("credito", ["Como conseguir crédito rural?", "Qual a diferença entre Pronaf e Pronamp?"]),
    "Seguro rural": ("credito", ["Vale a pena fazer seguro da lavoura?", "O que é o Proagro?"]),
    "Meio ambiente e CAR": ("credito", ["Como fazer o CAR?", "O que é reserva legal?"]),
    "Custos e gestão financeira": ("gestao", ["Como calcular o custo de produção?", "Como saber se a fazenda dá lucro?"]),
    "Armazenagem de grãos": ("lavoura", ["Com quanto de umidade armazenar o milho?", "Silo bolsa vale a pena?"]),
    "Clima e irrigação": ("agua", ["Quando vale a pena irrigar?", "Como acompanhar a previsão do tempo?"]),
}

TEMAS_NOVOS = {
    # ------------------------------------------------------------------ Lavouras
    "Feijão": {"cat": "lavoura", "chaves": ["feijao", "feijoeiro", "carioca", "feijao preto", "caupi"],
        "perguntas": ["Quando plantar feijão?", "Quais os cuidados com o feijão?"],
        "resposta": ("**Feijão** é de ciclo curto (cerca de 80 a 100 dias) e sensível a falta e a excesso de água.\n\n"
            "- Plante na **época do zoneamento (ZARC)** da sua região: há safra das águas, da seca e de inverno irrigado.\n"
            "- Use **semente de qualidade** e trate a semente.\n"
            "- A **floração** é a fase mais crítica: falta de água ou calor forte derrubam vagens.\n"
            "- Fique de olho em **mosca-branca** (transmite o mosaico dourado), lagartas e doenças como antracnose e mofo-branco.\n"
            "- Colha logo que secar para não perder qualidade do grão.")},
    "Café": {"cat": "lavoura", "chaves": ["cafe", "cafeeiro", "cafezal", "arabica", "conilon", "robusta", "broca do cafe"],
        "perguntas": ["Como adubar o café?", "Como controlar a broca do café?"],
        "resposta": ("**Café** é cultura perene: o cuidado de hoje aparece na colheita do ano que vem.\n\n"
            "- **Análise de solo e folha** todo ano para acertar calagem e adubação (parcele o adubo nas chuvas).\n"
            "- **Pragas principais**: broca e bicho-mineiro. **Doenças**: ferrugem e cercosporiose. Monitore por amostragem.\n"
            "- **Colheita** com a maioria dos frutos maduros (cereja) dá bebida melhor; não deixe o café cair e ficar no chão.\n"
            "- **Secagem** bem feita (terreiro limpo ou secador, sem fermentar) vale muito no preço.\n"
            "- Poda (recepa, esqueletamento) renova lavouras cansadas.")},
    "Cana-de-açúcar": {"cat": "lavoura", "chaves": ["cana", "cana de acucar", "canavial", "soqueira", "usina"],
        "perguntas": ["Quantos cortes dá um canavial?", "Como plantar cana?"],
        "resposta": ("**Cana-de-açúcar** é semiperene: um plantio rende vários cortes (soqueiras), com produção caindo a cada ano.\n\n"
            "- Use **mudas sadias** de variedade indicada para o seu ambiente de produção.\n"
            "- **Adubação** da soca depois de cada corte; vinhaça e torta de filtro ajudam onde houver.\n"
            "- Controle **mato** no começo e pragas como **broca** e **cigarrinha**.\n"
            "- Reforme quando a produtividade ficar baixa, de preferência com rotação (soja, amendoim) antes de replantar.\n"
            "- Para o gado, cana picada com ureia é volumoso barato na seca (com orientação técnica).")},
    "Algodão": {"cat": "lavoura", "chaves": ["algodao", "algodoeiro", "bicudo", "pluma"],
        "perguntas": ["Como controlar o bicudo do algodão?"],
        "resposta": ("**Algodão** é cultura de alto custo e alta tecnologia.\n\n"
            "- O **bicudo** é a praga principal: faça a destruição de restos culturais e respeite o **vazio sanitário** do seu estado.\n"
            "- Monitore lagartas, pulgões e percevejos com frequência.\n"
            "- Regulador de crescimento e adubação equilibrada evitam planta alta demais.\n"
            "- Planeje a venda e a classificação da pluma (qualidade define o preço).")},
    "Trigo e culturas de inverno": {"cat": "lavoura", "chaves": ["trigo", "aveia", "cevada", "triticale", "cultura de inverno", "canola"],
        "perguntas": ["Vale a pena plantar trigo?", "Aveia serve para pasto e cobertura?"],
        "resposta": ("**Culturas de inverno** (trigo, aveia, cevada, canola) ocupam a terra fora da safra de verão.\n\n"
            "- **Trigo**: atenção a geada na floração e chuva na colheita (germina na espiga). Escolha cultivar indicada para a região.\n"
            "- **Aveia**: ótima para **pastejo de inverno** e para **palhada** no plantio direto.\n"
            "- Siga o **zoneamento (ZARC)** para ter seguro e crédito.\n"
            "- Faça conta: às vezes a cobertura do solo já paga pelo que melhora na soja seguinte.")},
    "Arroz": {"cat": "lavoura", "chaves": ["arroz", "arrozal", "arroz irrigado", "arroz de sequeiro"],
        "perguntas": ["Qual a diferença de arroz irrigado e sequeiro?"],
        "resposta": ("**Arroz** pode ser **irrigado** (várzea, lâmina de água) ou de **sequeiro** (só chuva).\n\n"
            "- Irrigado: nivelamento da área e manejo da lâmina de água fazem a produtividade; controle o arroz-vermelho.\n"
            "- Sequeiro: depende muito da chuva; plante na época do ZARC e use cultivares tolerantes.\n"
            "- Doença principal: **brusone**. Adubação nitrogenada em excesso aumenta o problema.")},
    "Mandioca": {"cat": "lavoura", "chaves": ["mandioca", "aipim", "macaxeira", "farinha de mandioca", "maniva"],
        "perguntas": ["Como plantar mandioca?", "Com quantos meses colher a mandioca?"],
        "resposta": ("**Mandioca** é rústica e aguenta solo fraco, mas responde bem a cuidado.\n\n"
            "- Use **manivas** (pedaços de rama) de 15 a 20 cm, de plantas sadias e maduras.\n"
            "- Plante no começo das chuvas, em solo solto (não encharca).\n"
            "- Mantenha **sem mato** nos primeiros 3 a 4 meses: é quando mais perde produção.\n"
            "- Colheita de mesa (aipim) costuma sair entre 8 e 12 meses; para indústria, de 12 a 24.\n"
            "- Variedades **bravas** têm mais ácido cianídrico: não servem cruas para consumo nem para animais.")},
    "Hortaliças": {"cat": "lavoura", "chaves": ["horta", "hortalica", "verdura", "tomate", "alface", "pimentao", "estufa", "olericultura"],
        "perguntas": ["Como começar uma horta comercial?", "Vale a pena estufa para tomate?"],
        "resposta": ("**Hortaliças** dão bom retorno em pouca área, mas exigem mão de obra e venda garantida.\n\n"
            "- Comece pelo **mercado**: quem vai comprar (feira, mercado, merenda escolar, restaurante)?\n"
            "- **Água** constante e de boa qualidade é obrigatória (gotejamento economiza).\n"
            "- Faça **rotação de famílias** (folhas, frutos, raízes) para quebrar doenças.\n"
            "- **Estufa** protege de chuva e diminui doença, mas custa caro: faça a conta antes.\n"
            "- Respeite a **carência** de qualquer defensivo: a hortaliça vai direto para a mesa.")},
    "Frutas": {"cat": "lavoura", "chaves": ["fruta", "fruticultura", "pomar", "banana", "laranja", "citros", "manga", "maracuja", "abacaxi", "uva"],
        "perguntas": ["Qual fruta dá mais retorno?", "Como cuidar de um pomar?"],
        "resposta": ("**Frutas** são investimento de médio prazo: a maioria só começa a produzir depois de 1 a 3 anos.\n\n"
            "- Escolha a fruta pelo **clima da região** e pelo **comprador** que você tem perto.\n"
            "- **Mudas certificadas** evitam doença que acompanha o pomar a vida toda (ex.: greening nos citros).\n"
            "- Poda, adubação parcelada e irrigação regulam a produção.\n"
            "- Pense na **pós-colheita**: fruta amassa e perde rápido; caixa, sombra e transporte contam.")},
    "Plantio direto e palhada": {"cat": "lavoura", "chaves": ["plantio direto", "palhada", "palha", "cobertura do solo", "planta de cobertura", "braquiaria ruziziensis", "crotalaria", "milheto"],
        "perguntas": ["O que é plantio direto?", "Qual a melhor planta de cobertura?"],
        "resposta": ("**Plantio direto** é plantar sem revolver o solo, em cima da **palha** da cultura anterior.\n\n"
            "- A palha **segura a umidade**, diminui erosão, esquenta menos o solo e abafa o mato.\n"
            "- Precisa de **rotação** e de **plantas de cobertura**: milheto, braquiária, crotalária, aveia, nabo.\n"
            "- Crotalária e outras leguminosas ainda ajudam a quebrar nematoides e a trazer nitrogênio.\n"
            "- Os resultados aparecem em alguns anos: matéria orgânica sobe e a lavoura aguenta melhor o veranico.")},
    "Época de plantio e zoneamento (ZARC)": {"cat": "lavoura", "chaves": ["zarc", "zoneamento", "epoca de plantio", "janela de plantio", "quando plantar", "calendario de plantio"],
        "perguntas": ["Quando é a época certa de plantar?", "O que é o ZARC?"],
        "resposta": ("O **ZARC (Zoneamento Agrícola de Risco Climático)** diz, para cada município, cultura e tipo de solo, "
            "as **datas de plantio com menor risco** de perda por clima.\n\n"
            "- Plantar dentro do ZARC é exigido para **seguro rural, Proagro** e boa parte do **crédito**.\n"
            "- A consulta é gratuita no **app Plantio Certo** e no site do Ministério da Agricultura.\n"
            "- Mesmo dentro da janela, plante com o **solo úmido** e de olho na previsão.")},
    "Sementes e população de plantas": {"cat": "lavoura", "chaves": ["semente", "sementes", "populacao de plantas", "estande", "espacamento", "germinacao", "vigor", "tratamento de semente"],
        "perguntas": ["Como escolher a semente?", "Como conferir o estande de plantas?"],
        "resposta": ("**Semente boa** é o insumo que mais paga de volta.\n\n"
            "- Compre semente **certificada**, de cultivar indicada para a sua região e época.\n"
            "- Olhe **germinação e vigor** no boletim do lote.\n"
            "- **Tratamento de semente** protege a planta no começo (pragas de solo, fungos).\n"
            "- Regule a plantadeira e **conte as plantas** depois que nascerem: em 10 metros de linha, "
            "compare com a população que o técnico recomendou.\n"
            "- Falhas no estande quase nunca se recuperam depois.")},
    "Inoculantes e bioinsumos": {"cat": "solo", "chaves": ["inoculante", "inoculacao", "bradyrhizobium", "azospirillum", "bioinsumo", "biologico", "controle biologico", "on farm"],
        "perguntas": ["Como usar inoculante na soja?", "Bioinsumo funciona?"],
        "resposta": ("**Inoculantes e bioinsumos** são microrganismos que ajudam a planta.\n\n"
            "- **Soja**: o inoculante (Bradyrhizobium) faz a planta pegar nitrogênio do ar. Inocule **todo ano**, na sombra, "
            "e plante logo depois.\n"
            "- **Azospirillum** ajuda milho, trigo, braquiária e pode ir junto na soja (coinoculação).\n"
            "- **Controle biológico** (fungos, bactérias, vespinhas) ajuda no manejo de pragas e doenças.\n"
            "- Produto biológico é vivo: guarde e misture conforme o rótulo (calor e alguns químicos matam).")},
    "Rotação de culturas": {"cat": "lavoura", "chaves": ["rotacao de culturas", "rotacao", "sucessao de culturas", "monocultura", "nematoide"],
        "perguntas": ["Por que fazer rotação de culturas?"],
        "resposta": ("**Rotação de culturas** é alternar plantas diferentes na mesma área ao longo dos anos.\n\n"
            "- Quebra o ciclo de **pragas, doenças e nematoides** que gostam sempre da mesma planta.\n"
            "- Gramíneas (milho, braquiária) deixam muita palha; leguminosas (soja, crotalária) ajudam no nitrogênio.\n"
            "- Diminui o risco: se uma cultura vai mal de preço ou clima, a outra segura.\n"
            "- Soja em cima de soja todo ano costuma aumentar nematoide e doença: planeje um sistema.")},
    "Colheita e perdas": {"cat": "lavoura", "chaves": ["colheita", "colher", "perda na colheita", "ponto de colheita", "dessecacao", "colheitadeira regulagem"],
        "perguntas": ["Como diminuir perda na colheita?", "Qual o ponto certo de colher?"],
        "resposta": ("**Perda na colheita** passa fácil de 1 saca por hectare sem ninguém perceber.\n\n"
            "- Colha no **ponto certo de umidade** do grão (cada cultura tem o seu).\n"
            "- **Regule a colheitadeira** (velocidade, molinete, peneiras, ventilador) e ajuste de novo ao mudar de talhão.\n"
            "- Meça a perda: jogue uma armação de 1 m² atrás da máquina e conte os grãos no chão.\n"
            "- Ande devagar: velocidade alta é a maior causa de perda.")},

    # ------------------------------------------------------------------ Solo
    "Análise de solo (como coletar)": {"cat": "solo", "chaves": ["analise de solo", "amostra de solo", "coletar solo", "laudo", "laboratorio de solo"],
        "perguntas": ["Como tirar amostra de solo?", "De quanto em quanto tempo fazer análise de solo?"],
        "resposta": ("A **análise de solo** é o exame de sangue da terra: sem ela, calcário e adubo são chute.\n\n"
            "1. Divida a fazenda em **áreas parecidas** (mesmo solo, cor, cultura, histórico).\n"
            "2. Em cada área, ande em **zigue-zague** e tire de **15 a 20 pontinhos**, na camada de 0 a 20 cm "
            "(e de 20 a 40 cm se for corrigir em profundidade).\n"
            "3. Misture tudo num balde limpo e mande **cerca de 300 g** para o laboratório, identificado.\n"
            "4. Não colete perto de cerca, formigueiro, curral ou onde jogaram adubo.\n"
            "5. Repita a cada **1 a 2 anos**, de preferência na mesma época.")},
    "Compactação do solo": {"cat": "solo", "chaves": ["compactacao", "solo compactado", "pe de grade", "subsolagem", "escarificacao", "trafego de maquinas"],
        "perguntas": ["Como saber se meu solo está compactado?", "Precisa subsolar?"],
        "resposta": ("**Solo compactado** não deixa a raiz descer nem a água entrar.\n\n"
            "- Sinais: água empoçando, raiz torta ou rasa (\"raiz em L\"), planta sofrendo cedo no veranico.\n"
            "- Confirme abrindo uma **trincheira** ou com penetrômetro.\n"
            "- Prevenção: evite máquina com solo muito molhado, mantenha **palhada** e **raízes** (braquiária é ótima nisso).\n"
            "- Escarificação/subsolagem resolvem por pouco tempo se a causa (tráfego, falta de palha) continuar.")},
    "Erosão e conservação do solo": {"cat": "solo", "chaves": ["erosao", "vocoroca", "terraco", "terraceamento", "curva de nivel", "enxurrada", "conservacao do solo"],
        "perguntas": ["Como evitar erosão na lavoura?", "Como fazer curva de nível?"],
        "resposta": ("**Erosão** leva embora a parte mais rica do solo (e o adubo que você pagou).\n\n"
            "- Mantenha o solo **sempre coberto** (palha, pasto, plantas de cobertura).\n"
            "- Plante em **curva de nível** e use **terraços** nas áreas inclinadas, com projeto técnico.\n"
            "- Cuide das **estradas e carreadores**: muita erosão começa ali. Faça bacias de contenção (barraginhas).\n"
            "- Voçoroca grande precisa de projeto: isole do gado e recomponha a vegetação.")},
    "Adubação orgânica e esterco": {"cat": "solo", "chaves": ["esterco", "adubo organico", "adubacao organica", "compostagem", "composto", "cama de frango", "dejeto", "biofertilizante", "chorume"],
        "perguntas": ["Esterco de gado serve de adubo?", "Como fazer compostagem?"],
        "resposta": ("**Esterco e composto** devolvem nutrientes e **matéria orgânica** ao solo.\n\n"
            "- Esterco **curtido** (ou compostado) é mais seguro: fresco pode queimar planta e trazer semente de mato.\n"
            "- **Compostagem**: pilhas de restos vegetais + esterco, úmidas como esponja espremida, revolvidas de tempos em tempos.\n"
            "- **Cama de frango** é forte em nutrientes: use a dose do técnico.\n"
            "- Faça análise do material quando der: a quantidade de nutriente varia muito.\n"
            "- Dejetos líquidos (suínos, leite) precisam de dose certa e distância de rios e nascentes.")},

    # ------------------------------------------------------------------ Pragas, doenças e mato
    "Plantas daninhas (mato)": {"cat": "pragas", "chaves": ["mato", "erva daninha", "planta daninha", "capim amargoso", "buva", "pe de galinha", "resistencia a herbicida", "capina"],
        "perguntas": ["Como controlar buva e capim-amargoso?", "Por que o herbicida parou de funcionar?"],
        "resposta": ("**Mato** compete por água, luz e adubo, principalmente no começo da lavoura.\n\n"
            "- Controle no **início** (antes de a daninha crescer) e mantenha a lavoura limpa nas primeiras semanas.\n"
            "- **Buva, capim-amargoso e pé-de-galinha** já têm resistência a vários herbicidas: alterne mecanismos de ação "
            "e use pré-emergentes, conforme o agrônomo.\n"
            "- **Palhada** grossa e plantas de cobertura abafam muito mato.\n"
            "- Não deixe o mato **sementear**: uma planta de buva solta milhares de sementes.")},
    "Doenças de lavoura (ferrugem e outras)": {"cat": "pragas", "chaves": ["ferrugem asiatica", "fungo", "doenca de planta", "mancha na folha", "mofo branco", "antracnose", "vazio sanitario", "fungicida"],
        "perguntas": ["Como controlar a ferrugem da soja?", "O que é vazio sanitário?"],
        "resposta": ("**Doenças** de lavoura (fungos, bactérias, vírus) atacam mais com calor e umidade.\n\n"
            "- **Ferrugem asiática da soja**: respeite o **vazio sanitário** (período sem soja viva) e a calendarização do estado; "
            "plante cedo e monitore.\n"
            "- Use **cultivares tolerantes** e semente sadia.\n"
            "- **Fungicida** funciona melhor preventivo ou no começo; alterne princípios ativos para não criar resistência.\n"
            "- Rotação de culturas e palhada diminuem o inóculo.\n"
            "- Na dúvida do que é, leve uma amostra a um técnico ou laboratório.")},
    "Aplicação de defensivos com segurança": {"cat": "pragas", "chaves": ["aplicacao", "tecnologia de aplicacao", "deriva", "bico", "calda", "epi", "carencia", "receituario", "embalagem vazia", "triplice lavagem"],
        "perguntas": ["Qual o melhor horário para pulverizar?", "O que fazer com as embalagens vazias?"],
        "resposta": ("**Aplicar certo** economiza produto e protege as pessoas.\n\n"
            "- Defensivo só com **receituário agronômico** e na dose do rótulo.\n"
            "- Use **EPI completo** (luva, máscara, avental, botas, viseira) e lave separado.\n"
            "- Evite **deriva**: não aplique com vento forte, calor alto e ar seco; prefira manhã cedo ou fim de tarde.\n"
            "- Regule o pulverizador e use o **bico certo** para o alvo.\n"
            "- Respeite a **carência** até colher.\n"
            "- **Embalagens vazias**: tríplice lavagem, furar o fundo e devolver no posto indicado na nota.")},
    "Formigas e cupins": {"cat": "pragas", "chaves": ["formiga", "sauva", "quenquem", "formigueiro", "cupim", "cupinzeiro"],
        "perguntas": ["Como acabar com formiga cortadeira?", "Cupim no pasto faz mal?"],
        "resposta": ("**Formigas cortadeiras** (saúva, quenquém) desfolham muda e lavoura nova.\n\n"
            "- Ache o formigueiro seguindo os carreiros; o controle mais comum é **isca formicida** perto dos olheiros ativos, "
            "em tempo seco.\n"
            "- Faça o combate **antes do plantio** e repasse depois.\n"
            "- **Cupinzeiro** no pasto atrapalha máquina e indica solo pobre/compactado; melhorar o pasto ajuda mais que só derrubar.")},

    # ------------------------------------------------------------------ Leite
    "Ordenha higiênica": {"cat": "leite", "chaves": ["ordenha", "ordenhadeira", "higiene da ordenha", "linha de ordenha", "tanque de resfriamento", "leite azedo"],
        "perguntas": ["Como fazer uma ordenha limpa?", "Como limpar a ordenhadeira?"],
        "resposta": ("**Ordenha limpa** = leite de qualidade = melhor preço.\n\n"
            "1. Rotina sempre igual, ambiente calmo e limpo.\n"
            "2. **Teste da caneca** (primeiros jatos) para ver mastite.\n"
            "3. **Pré-dipping**, espere agir e seque teta por teta com papel toalha.\n"
            "4. Coloque as teteiras logo e não deixe ordenhar no vazio.\n"
            "5. **Pós-dipping** e dê comida no cocho para a vaca ficar de pé.\n"
            "6. Linha de ordenha: lave com água morna, detergente alcalino e ácido conforme o fabricante.\n"
            "7. Leite no **tanque resfriado** rápido (até 4 °C).\n"
            "8. Ordenhe por último as vacas com mastite.")},
    "Produção de leite caiu": {"cat": "leite", "chaves": ["producao caiu", "leite caiu", "baixa producao", "queda na producao", "vaca secando", "pouco leite"],
        "perguntas": ["Por que a produção de leite caiu?", "Minhas vacas estão dando pouco leite, o que fazer?"],
        "resposta": ("Quando o **leite cai**, procure a causa nesta ordem:\n\n"
            "1. **Água**: falta, suja ou bebedouro pequeno derrubam o leite na hora.\n"
            "2. **Comida**: mudou a silagem, o pasto acabou, a ração mudou? Volumoso ruim = menos leite.\n"
            "3. **Calor**: vaca sem sombra come menos.\n"
            "4. **Doença**: mastite, casco (manqueira), febre, problemas pós-parto.\n"
            "5. **Fase da lactação**: vacas no fim da lactação naturalmente dão menos.\n"
            "6. **Estresse**: mudança de lote, manejo bruto, ordenha irregular.\n\n"
            "Anote a produção por vaca: fica fácil ver se é um animal ou o rebanho todo.")},
    "Conforto térmico (calor)": {"cat": "leite", "chaves": ["estresse por calor", "conforto termico", "sombra", "aspersor", "ventilador", "calor nas vacas", "free stall", "compost barn"],
        "perguntas": ["Como diminuir o calor das vacas?", "Compost barn vale a pena?"],
        "resposta": ("**Calor** faz a vaca comer menos, produzir menos e emprenhar pior.\n\n"
            "- **Sombra** no pasto (árvores ou sombrite) e perto da água.\n"
            "- **Água fresca** à vontade, com bebedouro grande e limpo.\n"
            "- Na sala de espera, **aspersão + ventilação** baixa bem a temperatura.\n"
            "- Galpões como **compost barn** e **free stall** dão conforto, mas exigem investimento e manejo da cama: faça a conta.\n"
            "- Trate nas horas mais frescas.")},
    "Novilhas (cria e recria)": {"cat": "leite", "chaves": ["novilha", "recria de novilhas", "primeira cria", "idade ao primeiro parto"],
        "perguntas": ["Com que idade a novilha deve parir?", "Como recriar novilhas mais rápido?"],
        "resposta": ("A **novilha** é a vaca do futuro: quanto antes ela parir (com peso certo), menos custa.\n\n"
            "- Meta comum: **primeiro parto perto de 24 meses**, com bom tamanho (peso de cobertura em torno de 55 a 60% do peso adulto).\n"
            "- Pese ou meça com fita a cada mês para ver se está ganhando o esperado.\n"
            "- Não deixe a recria só no pasto ruim: é a fase que mais fica esquecida.\n"
            "- Vacinas (brucelose nas bezerras na idade obrigatória) e controle de vermes e carrapato.")},
    "Vaca seca e transição": {"cat": "leite", "chaves": ["vaca seca", "vaca caida", "secagem", "secar a vaca", "periodo seco", "pre parto", "transicao", "febre do leite", "cetose", "retencao de placenta", "hipocalcemia"],
        "perguntas": ["Quando secar a vaca?", "Como evitar febre do leite?"],
        "resposta": ("O **período seco** (cerca de 60 dias antes do parto) prepara a próxima lactação.\n\n"
            "- Na **secagem**, o tratamento de vaca seca (antibiótico e/ou selante) segue a orientação do veterinário.\n"
            "- Vaca seca não deve **engordar demais** nem passar fome.\n"
            "- As **3 semanas antes e depois do parto** (transição) concentram os problemas: **febre do leite**, cetose, "
            "retenção de placenta, deslocamento de abomaso.\n"
            "- Dieta de pré-parto bem feita e lote separado, com conforto, previnem a maior parte.\n"
            "- Vaca caída depois do parto é **emergência**: chame o veterinário.")},

    "Raças de gado": {"cat": "leite", "chaves": ["raca", "racas", "girolando", "holandesa", "jersey", "gir leiteiro", "nelore", "angus", "cruzamento", "melhor vaca"],
        "perguntas": ["Qual a melhor raça de vaca de leite?", "Nelore ou cruzamento industrial?"],
        "resposta": ("Não existe **raça melhor**: existe a raça certa para o seu **clima, pasto e manejo**.\n\n"
            "- **Leite**: Holandesa produz muito, mas exige conforto, comida boa e clima mais ameno. **Girolando** e **Gir leiteiro** "
            "aguentam calor e pasto tropical. **Jersey** tem leite mais rico em gordura e sólidos.\n"
            "- **Corte**: **Nelore** é rústico e domina o Brasil tropical. **Cruzamento industrial** (ex.: Nelore × Angus) "
            "dá bezerros mais pesados e carne de melhor acabamento.\n"
            "- Genética boa só aparece com **comida e sanidade** em dia. Use touro ou sêmen com avaliação genética.")},

    # ------------------------------------------------------------------ Corte
    "Suplementação na seca": {"cat": "corte", "chaves": ["seca", "periodo seco", "sal proteinado", "proteinado", "mineral", "sal mineral", "suplemento", "perder peso na seca"],
        "perguntas": ["Que suplemento dar na seca?", "Sal mineral ou proteinado?"],
        "resposta": ("Na **seca** o pasto perde proteína e o gado para de ganhar (ou perde peso).\n\n"
            "- **Sal mineral** à vontade o ano todo: é o básico.\n"
            "- Na seca, o **proteinado** (consumo baixo, por cabeça/dia) ajuda o animal a aproveitar o pasto seco.\n"
            "- Para ganhar mais, existe o **proteico-energético** ou a ração de semiconfinamento.\n"
            "- Suplemento não faz milagre sem **pasto vedado** (reservado) ou volumoso.\n"
            "- Cocho com espaço para todos e controle do consumo.")},
    "Confinamento": {"cat": "corte", "chaves": ["confinamento", "confinar", "confinar o boi", "semiconfinamento", "terminacao intensiva", "tip", "dieta de alto grao"],
        "perguntas": ["Vale a pena confinar o boi?", "Quanto tempo de confinamento?"],
        "resposta": ("**Confinamento** termina o boi mais rápido, mas é uma conta apertada.\n\n"
            "- A conta principal: **preço do boi magro + custo da dieta + diárias** contra o **preço da arroba** na venda.\n"
            "- Período comum: 80 a 120 dias, conforme o peso de entrada e a meta.\n"
            "- **Adaptação** da dieta deve ser gradual para evitar acidose.\n"
            "- Cocho, água, sombra e lama controlada fazem diferença no ganho.\n"
            "- Travar o preço de venda (contrato a termo ou mercado futuro) diminui o risco.")},
    "Cria (vacas e bezerros de corte)": {"cat": "corte", "chaves": ["cria de corte", "vaca de cria", "estacao de monta", "taxa de prenhez", "bezerro de corte", "desmama de corte"],
        "perguntas": ["O que é estação de monta?", "Como aumentar a taxa de prenhez das vacas?"],
        "resposta": ("Na **cria**, o lucro vem de **um bezerro por vaca por ano**.\n\n"
            "- Use **estação de monta** (3 a 4 meses): os bezerros nascem juntos, o manejo fica mais fácil e a vaca vazia aparece.\n"
            "- Faça **diagnóstico de prenhez** e descarte vaca vazia sem motivo.\n"
            "- Vaca magra não emprenha: cuide da **condição corporal** ao parir.\n"
            "- **IATF** permite usar genética melhor e concentrar os partos.\n"
            "- Desmama bem feita e pesagem dos bezerros mostram quais vacas são boas.")},
    "Pesagem e ganho de peso": {"cat": "corte", "chaves": ["pesar o gado", "balanca", "pesagem", "gmd", "ganho de peso", "ganho medio diario", "quantas arrobas", "arroba", "rendimento de carcaca"],
        "perguntas": ["Como calcular o ganho de peso do boi?", "Quantas arrobas tem meu boi?"],
        "resposta": ("**Pesar o gado** é a única forma de saber se o manejo está dando certo.\n\n"
            "- **Ganho médio diário (GMD)** = (peso final − peso inicial) ÷ número de dias.\n"
            "- **Arrobas do boi vivo** ≈ peso vivo × rendimento de carcaça (cerca de 50 a 55%) ÷ 15. Ex.: 540 kg × 52% ÷ 15 ≈ 18,7 @.\n"
            "- Pese sempre no mesmo horário e com o gado em jejum parecido.\n"
            "- Sem balança, a **fita de pesagem** dá uma estimativa.")},

    # ------------------------------------------------------------------ Saúde dos animais
    "Problemas de casco (manqueira)": {"cat": "sanidade", "chaves": ["casco", "manqueira", "mancando", "podridao do casco", "pedilúvio", "pediluvio", "laminite"],
        "perguntas": ["Minha vaca está mancando, o que pode ser?", "Pedilúvio funciona?"],
        "resposta": ("**Manqueira** derruba leite, peso e reprodução, e muitas vezes passa despercebida.\n\n"
            "- Causas comuns: barro e esterco acumulado, pedra no caminho, dieta com muito concentrado (laminite).\n"
            "- **Casqueamento** preventivo e tratamento do animal mancando o quanto antes, com profissional.\n"
            "- **Pedilúvio** ajuda na prevenção quando bem manejado (troca da solução).\n"
            "- Corredores e áreas de espera secas e lisas evitam muito problema.")},
    "Doenças que passam para pessoas": {"cat": "sanidade", "chaves": ["brucelose", "tuberculose", "leptospirose", "zoonose", "aborto no rebanho", "tuberculinizacao"],
        "perguntas": ["Como prevenir brucelose?", "O que faz vaca abortar?"],
        "resposta": ("**Brucelose, tuberculose e leptospirose** causam prejuízo e podem passar para as pessoas.\n\n"
            "- **Brucelose**: vacinação das bezerras na idade obrigatória do programa oficial (PNCEBT), feita por vacinador cadastrado.\n"
            "- Faça os **exames** de brucelose e tuberculose exigidos (e antes de comprar animais).\n"
            "- **Abortos** no rebanho: chame o veterinário e não mexa no feto/placenta sem luva.\n"
            "- Ferva ou pasteurize o leite para consumo da família.\n"
            "- Controle de ratos e água limpa ajudam contra leptospirose.")},
    "Intoxicação por plantas": {"cat": "sanidade", "chaves": ["planta toxica", "intoxicacao", "envenenamento", "samambaia", "erva de rato", "cafezinho", "morte subita"],
        "perguntas": ["Quais plantas envenenam o gado?"],
        "resposta": ("Algumas plantas **matam o gado** de repente ou aos poucos.\n\n"
            "- Exemplos conhecidos: **erva-de-rato**, **cafezinho**, **samambaia** (sangue na urina, tumores), "
            "**tingui**, **oficial-de-sala**; varia muito por região.\n"
            "- Gado com **fome** (pasto ruim, seca, recém-chegado) come o que não comeria.\n"
            "- Ande pelos pastos, arranque e isole as áreas com planta tóxica.\n"
            "- Morte súbita de vários animais: chame o veterinário para investigar (pode ser planta, raiva, clostridiose).")},

    "Manejo no curral (sem estresse)": {"cat": "sanidade", "chaves": ["curral", "manejo no curral", "manejo racional", "bem estar animal", "bem-estar", "gado bravo", "tronco", "brete", "embarque"],
        "perguntas": ["Como fazer o manejo do gado no curral sem estresse?", "Como acalmar gado bravo no curral?"],
        "resposta": ("**Manejo calmo no curral** = menos acidente, menos hematoma na carcaça e mais produção.\n\n"
            "- **Sem grito, choque, pau ou cachorro**: use a bandeira e o posicionamento (o boi anda para frente quando você "
            "passa do **ponto de equilíbrio**, na altura da paleta).\n"
            "- Trabalhe com **lotes pequenos** e não force: o gado segue o primeiro animal.\n"
            "- Curral **sem sombras listradas, poças ou objetos soltos** no caminho (o boi para quando estranha).\n"
            "- Contenção firme e rápida no **tronco**; solte logo depois do manejo.\n"
            "- Faça manejos nas horas frescas e com água por perto.\n"
            "- Anote cada manejo (pesagem, vacina) para não repetir trabalho: use a página **Meu curral**.")},
    "Estrutura do curral": {"cat": "corte", "chaves": ["estrutura do curral", "construir curral", "fazer um curral", "seringa", "balanca no curral", "embarcadouro", "cerca do curral"],
        "perguntas": ["Como construir um curral funcional?"],
        "resposta": ("Um **curral bem desenhado** faz o serviço render e machuca menos gente e animal.\n\n"
            "- Partes principais: **currais de espera**, **seringa** (afunila o gado), **tronco coletivo**, **brete/tronco de "
            "contenção**, **balança**, **apartadores** e **embarcadouro**.\n"
            "- Seringa e tronco com **paredes fechadas** (o gado não vê o que assusta do lado de fora).\n"
            "- Corredores **curvos** funcionam melhor que retos (o gado acha que está voltando).\n"
            "- Piso firme e antiderrapante, com caimento para escoar a água; sombra e bebedouro nos currais de espera.\n"
            "- Tamanho conforme o rebanho: peça um projeto ao técnico (Emater, Senar ou empresa de currais).")},
    "Identificação, brinco e GTA": {"cat": "sanidade", "chaves": ["brinco", "identificacao", "rastreabilidade", "sisbov", "gta", "guia de transito", "marcacao", "transportar gado", "mover gado"],
        "perguntas": ["Preciso de GTA para levar o gado?", "Como identificar os animais?"],
        "resposta": ("**Identificar os animais** é a base de qualquer controle (peso, vacina, reprodução).\n\n"
            "- Use **brinco** numerado (visual e, se quiser, eletrônico); anote cada animal na página **Meu curral**.\n"
            "- Para **mover animais** (venda, leilão, abate, outra fazenda) é preciso a **GTA (Guia de Trânsito Animal)**, "
            "emitida pela defesa agropecuária do estado, com as vacinas obrigatórias em dia.\n"
            "- Mantenha o **cadastro do rebanho** atualizado no órgão de defesa do seu estado.\n"
            "- Rastreabilidade (como o Sisbov e programas estaduais) pode ser exigida para alguns mercados de exportação.")},

    # ------------------------------------------------------------------ Outras criações
    "Ovinos e caprinos": {"cat": "animais", "chaves": ["ovelha", "ovino", "carneiro", "cabra", "caprino", "bode", "cordeiro", "verminose de ovelha", "famacha"],
        "perguntas": ["Como começar criação de ovelhas?", "Como controlar verme em ovelha?"],
        "resposta": ("**Ovinos e caprinos** cabem em áreas pequenas e têm ciclo rápido.\n\n"
            "- O maior inimigo é a **verminose**: use o método **Famacha** (cor da mucosa do olho) para vermifugar só quem precisa.\n"
            "- Rotacione piquetes e evite pasto muito baixo.\n"
            "- Aprisco seco e ventilado; cuidado com casco.\n"
            "- Cerca precisa ser boa (tela) e atenção a cachorros.\n"
            "- Defina o produto: cordeiro para carne, leite de cabra, pele.")},
    "Suínos": {"cat": "animais", "chaves": ["porco", "suino", "suinocultura", "leitao", "matriz suina", "pocilga", "chiqueiro"],
        "perguntas": ["Vale a pena criar porco?", "Como cuidar de leitões?"],
        "resposta": ("**Suínos** convertem bem a ração, mas a ração é o maior custo.\n\n"
            "- Faça a conta do **custo da ração** (milho e farelo) contra o preço do quilo vivo.\n"
            "- Instalação limpa, seca e com água à vontade.\n"
            "- Leitões precisam de **calor** nos primeiros dias e ferro injetável conforme orientação.\n"
            "- Biosseguridade: limite visitas e não dê **restos de comida** aos porcos (risco de doenças).\n"
            "- Dejetos precisam de destino certo (esterqueira, biodigestor).")},
    "Galinhas e frango caipira": {"cat": "animais", "chaves": ["galinha", "frango caipira", "galinheiro", "ovo caipira", "poedeira", "avicultura", "pintinho"],
        "perguntas": ["Como criar galinha caipira para vender ovo?"],
        "resposta": ("**Galinha caipira** é boa renda extra em pouca área.\n\n"
            "- Galinheiro arejado, seco, protegido de predadores, com ninhos e poleiros.\n"
            "- Ração balanceada + piquete com verde; água limpa sempre.\n"
            "- **Pintinhos** precisam de aquecimento nas primeiras semanas.\n"
            "- Vacinação conforme orientação (Newcastle, Marek, bouba, conforme a região).\n"
            "- Para vender ovos fora da porteira, veja as regras de **inspeção sanitária** do município/estado.")},
    "Peixes (piscicultura)": {"cat": "animais", "chaves": ["peixe", "piscicultura", "tilapia", "tambaqui", "tanque de peixe", "acude", "alevino"],
        "perguntas": ["Como começar a criar tilápia?", "Quantos peixes por metro de tanque?"],
        "resposta": ("**Piscicultura** pode aproveitar tanques e açudes da fazenda.\n\n"
            "- **Água** é tudo: oxigênio, temperatura e renovação. Peixe boiando de manhã cedo = falta de oxigênio.\n"
            "- Compre **alevinos** de fornecedor confiável; tilápia e tambaqui são as espécies mais comuns.\n"
            "- A densidade (peixes por m²) depende de aeração e renovação de água: comece com pouco.\n"
            "- Ração é o maior custo: dê o que o peixe come em poucos minutos.\n"
            "- Verifique a **licença ambiental** e a outorga de água no seu estado.")},
    "Abelhas (apicultura)": {"cat": "animais", "chaves": ["abelha", "apicultura", "mel", "colmeia", "enxame", "polinizacao", "meliponicultura", "abelha sem ferrao"],
        "perguntas": ["Como começar com abelhas?", "Abelha ajuda na lavoura?"],
        "resposta": ("**Abelhas** dão mel e ainda aumentam a produção de lavouras e frutas pela **polinização**.\n\n"
            "- Coloque as colmeias longe de casa, estrada e curral, com água e florada por perto.\n"
            "- Use roupa de proteção e fumigador.\n"
            "- **Abelhas sem ferrão** (jataí, mandaçaia) são mais fáceis para começar.\n"
            "- Combine com o vizinho e o aplicador: **defensivo** mata abelha; aplique no fim do dia, fora da florada.")},

    # ------------------------------------------------------------------ Pasto e comida do gado
    "Formação de pasto": {"cat": "pasto", "chaves": ["formar pasto", "formacao de pastagem", "plantar capim", "semente de capim", "valor cultural", "pasto novo"],
        "perguntas": ["Como formar um pasto novo?", "Quanta semente de capim por hectare?"],
        "resposta": ("Um **pasto bem formado** dura muitos anos.\n\n"
            "1. **Análise de solo**, calcário e fósforo no plantio.\n"
            "2. Escolha o **capim** pelo solo, clima e animal (braquiárias, panicuns como mombaça, tifton, etc.).\n"
            "3. Semente com bom **valor cultural** (VC); a quantidade por hectare sai da conta do VC.\n"
            "4. Plante no **início das chuvas** com o solo bem preparado ou em plantio direto.\n"
            "5. Primeiro pastejo leve, quando o capim estiver bem enraizado.")},
    "Pasto degradado (recuperação)": {"cat": "pasto", "chaves": ["pasto degradado", "recuperar pasto", "reforma de pastagem", "pasto ralo", "pasto fraco", "cupim no pasto"],
        "perguntas": ["Como recuperar um pasto degradado?", "Reformar ou recuperar o pasto?"],
        "resposta": ("**Pasto degradado** tem pouca massa, falhas, mato, cupim e às vezes erosão.\n\n"
            "- Causa comum: **muito gado por muito tempo** e **sem adubação** por anos.\n"
            "- Se ainda tem capim bom em boa parte: **recuperação** (corrigir o solo, adubar e dar descanso).\n"
            "- Se o capim sumiu: **reforma** (novo plantio) ou **integração lavoura-pecuária**, em que a lavoura paga a reforma.\n"
            "- Depois, ajuste a **lotação** à capacidade do pasto.")},
    "Pastejo rotacionado": {"cat": "pasto", "chaves": ["rotacionado", "pastejo rotacionado", "piquetes", "altura de entrada", "altura de saida", "lotacao", "ua por hectare", "voisin"],
        "perguntas": ["Como montar pastejo rotacionado?", "Qual a altura certa de entrada e saída do pasto?"],
        "resposta": ("No **pastejo rotacionado** o pasto é dividido em piquetes e o gado roda entre eles.\n\n"
            "- O ponto certo é a **altura**: cada capim tem altura de entrada e de saída (ex.: mombaça entra por volta de 90 cm "
            "e sai com 30 a 50 cm; braquiárias, mais baixas).\n"
            "- Use **régua** e não só dias fixos: na chuva o capim cresce rápido, na seca devagar.\n"
            "- Água em todos os piquetes (ou corredor com bebedouro).\n"
            "- Com **adubação**, a lotação pode subir muito mais que no pasto contínuo.")},
    "Integração lavoura-pecuária (ILP/ILPF)": {"cat": "pasto", "chaves": ["ilp", "ilpf", "integracao lavoura pecuaria", "integracao", "sistema integrado", "lavoura e pecuaria", "silvipastoril"],
        "perguntas": ["O que é integração lavoura-pecuária?", "ILPF vale a pena?"],
        "resposta": ("Na **integração lavoura-pecuária (ILP)**, a mesma área tem lavoura e pasto em rotação "
            "(e na **ILPF**, também árvores).\n\n"
            "- A lavoura **paga a correção do solo** e o pasto que vem depois é muito melhor.\n"
            "- O pasto (braquiária) deixa **palhada e raízes** que melhoram a soja seguinte.\n"
            "- Diversifica a renda e diminui o risco.\n"
            "- Exige planejamento, máquinas (ou parceria) e conhecimento das duas atividades.")},
    "Volumoso para a seca": {"cat": "pasto", "chaves": ["volumoso", "feno", "capineira", "capim elefante", "cana para o gado", "pasto vedado", "diferimento", "pre secado"],
        "perguntas": ["O que dar para o gado comer na seca?", "Silagem, feno ou cana?"],
        "resposta": ("Planeje o **volumoso da seca** ainda na época das águas.\n\n"
            "- **Silagem** de milho ou sorgo: maior qualidade, mas custo e máquinas.\n"
            "- **Cana com ureia** e **capineira** (capim-elefante): baratas, exigem corte diário.\n"
            "- **Feno / pré-secado**: estocáveis, bons para bezerros e cavalos.\n"
            "- **Pasto vedado (diferido)**: tire o gado de alguns piquetes no fim das águas para guardar capim em pé.\n"
            "- Faça a conta: número de animais × consumo diário × dias de seca = quanto você precisa guardar.")},

    # ------------------------------------------------------------------ Água, irrigação e clima
    "Seca e veranico": {"cat": "agua", "chaves": ["veranico", "estiagem", "falta de chuva", "seca na lavoura", "deficit hidrico"],
        "perguntas": ["Como diminuir o prejuízo com veranico?"],
        "resposta": ("**Veranico** (semanas sem chuva no meio da safra) é um dos maiores riscos da lavoura.\n\n"
            "- Antes: **palhada**, solo corrigido em profundidade (raiz funda), cultivares tolerantes e plantio no ZARC.\n"
            "- Escalone o plantio (datas e ciclos diferentes) para não arriscar tudo na mesma janela.\n"
            "- Tenha **seguro rural / Proagro**.\n"
            "- No pasto: diminua a lotação cedo e use a reserva de volumoso.")},
    "Geada": {"cat": "agua", "chaves": ["geada", "frio", "queimou de frio", "proteger da geada"],
        "perguntas": ["Como proteger a lavoura da geada?"],
        "resposta": ("**Geada** queima folhas e flores, principalmente em baixadas (onde o ar frio se acumula).\n\n"
            "- Siga o **ZARC** para não florescer na época de risco.\n"
            "- Evite plantar culturas sensíveis nas **baixadas**.\n"
            "- No café e em frutas, há manejos específicos (irrigação na noite fria, cobertura de mudas).\n"
            "- Acompanhe os **alertas** de previsão (INMET e serviços estaduais) e tenha seguro.\n"
            "- No pasto, a geada queima o capim: tenha volumoso de reserva.")},
    "Água para o gado e outorga": {"cat": "agua", "chaves": ["bebedouro", "agua para o gado", "agua por dia", "vaca bebe", "poco artesiano", "outorga", "represa", "barraginha", "nascente", "cacimba"],
        "perguntas": ["Quanta água a vaca bebe por dia?", "Preciso de outorga para usar a água?"],
        "resposta": ("**Água** é o alimento mais barato e o mais esquecido.\n\n"
            "- Uma vaca em lactação pode beber **mais de 60 a 100 litros por dia** no calor; boi, dezenas de litros.\n"
            "- **Bebedouro** limpo, com vazão boa, a poucos metros do pasto (gado andando longe come e ganha menos).\n"
            "- Proteja **nascentes** com cerca (também é exigência ambiental).\n"
            "- Para captar de rio, poço ou represa acima de certos volumes, pode ser preciso **outorga** ou cadastro "
            "no órgão de recursos hídricos do estado.")},

    # ------------------------------------------------------------------ Máquinas e tecnologia
    "Regulagem do pulverizador": {"cat": "maquinas", "chaves": ["regular pulverizador", "calibrar pulverizador", "calibracao", "vazao do bico", "litros por hectare"],
        "perguntas": ["Como calibrar o pulverizador?"],
        "resposta": ("**Pulverizador calibrado** aplica a dose certa (nem falta, nem desperdício).\n\n"
            "1. Confira **bicos** (troque os gastos: vazão 10% acima do novo já é sinal) e filtros.\n"
            "2. Meça a **vazão** de cada bico com um copo graduado em 1 minuto.\n"
            "3. Marque 50 m no campo e meça o **tempo** que o trator leva na marcha de trabalho.\n"
            "4. Com vazão, velocidade e espaçamento de bicos, calcule os **litros por hectare**.\n"
            "5. Ajuste pressão/velocidade até chegar no volume recomendado.")},
    "Regulagem da plantadeira": {"cat": "maquinas", "chaves": ["regular plantadeira", "plantadeira", "disco de semente", "distribuicao de sementes", "profundidade de plantio"],
        "perguntas": ["Como regular a plantadeira?"],
        "resposta": ("Uma **plantadeira bem regulada** garante estande uniforme.\n\n"
            "- Escolha o **disco** certo para o tamanho da semente.\n"
            "- Regule a quantidade de **sementes por metro** e confira no campo (cave e conte).\n"
            "- **Profundidade** uniforme (em geral 3 a 5 cm, conforme a cultura e a umidade).\n"
            "- **Velocidade** alta piora a distribuição: muitas plantadeiras trabalham melhor perto de 5 a 6 km/h.\n"
            "- Confira o adubo saindo e a pressão das rodas compactadoras.")},
    "Agricultura de precisão e drones": {"cat": "maquinas", "chaves": ["agricultura de precisao", "drone", "gps", "piloto automatico", "taxa variavel", "mapa de produtividade", "satelite", "ndvi"],
        "perguntas": ["Drone de pulverização vale a pena?", "O que é taxa variável?"],
        "resposta": ("**Agricultura de precisão** trata cada parte do talhão de acordo com o que ela precisa.\n\n"
            "- **Amostragem de solo em grade** + **taxa variável** de calcário e adubo economiza onde não precisa.\n"
            "- **Piloto automático** evita sobreposição e falhas.\n"
            "- **Imagens de satélite/NDVI** mostram manchas de problema para você ir conferir.\n"
            "- **Drones** pulverizam áreas pequenas, molhadas ou de difícil acesso; exigem cadastro, registro e operador habilitado.\n"
            "- Comece pelo que dá retorno mais rápido na sua fazenda.")},

    # ------------------------------------------------------------------ Gestão e venda
    "Controle de despesas e anotações": {"cat": "gestao", "chaves": ["anotar gastos", "controle de gastos", "caderno de campo", "escrituracao", "livro caixa", "controlar despesas", "organizar as contas"],
        "perguntas": ["Como controlar os gastos da fazenda?", "Por onde começar a organizar as contas?"],
        "resposta": ("**Organizar as contas** é o primeiro passo para lucrar (e para conseguir crédito).\n\n"
            "1. **Separe** o dinheiro da casa do dinheiro da fazenda.\n"
            "2. Anote **toda entrada e saída**, com data e para qual atividade (leite, lavoura, gado).\n"
            "3. Guarde **notas fiscais** e recibos.\n"
            "4. No fim do mês, some por categoria (ração, adubo, mão de obra, combustível…).\n"
            "5. Compare com a produção: **custo por litro, por saca, por arroba**.\n\n"
            "Um caderno, uma planilha ou o WhatsApp da AgroCredit (\"gastei 15 mil com ração\") já resolvem.")},
    "Venda da produção e preço": {"cat": "gestao", "chaves": ["vender a producao", "venda antecipada", "contrato a termo", "hedge", "mercado futuro", "barter", "travar preco", "comercializacao", "cpr de venda"],
        "perguntas": ["Como travar o preço da soja?", "O que é barter?"],
        "resposta": ("**Vender bem** é tão importante quanto produzir bem.\n\n"
            "- Conheça seu **custo**: assim você sabe qual preço já dá lucro.\n"
            "- **Venda escalonada**: vender aos poucos (antes, durante e depois da colheita) diminui o risco de errar o momento.\n"
            "- **Contrato a termo / venda antecipada**: trava preço com a trading ou cooperativa.\n"
            "- **Mercado futuro (B3) e opções**: proteção de preço (hedge), exige acompanhamento.\n"
            "- **Barter**: troca de insumo por produto (ex.: adubo pago em sacas).\n"
            "- Leia o contrato: multa, qualidade, local de entrega e quem paga o frete.")},
    "Sucessão familiar": {"cat": "gestao", "chaves": ["sucessao", "heranca", "filhos na fazenda", "inventario", "holding rural", "passar a fazenda"],
        "perguntas": ["Como preparar a sucessão da fazenda?"],
        "resposta": ("**Sucessão** é planejar quem vai tocar a fazenda e como fica o patrimônio.\n\n"
            "- Converse **cedo** com a família: quem quer ficar no campo, quem não quer.\n"
            "- Dê **responsabilidade** aos sucessores aos poucos, com números abertos.\n"
            "- Documentos em dia (escritura, CAR, CCIR, ITR) facilitam tudo.\n"
            "- Instrumentos como **testamento, doação com reserva de usufruto** ou **holding** têm prós e contras tributários: "
            "procure contador e advogado.")},
    "Mão de obra e segurança no trabalho": {"cat": "gestao", "chaves": ["funcionario", "empregado rural", "mao de obra", "nr 31", "nr31", "carteira assinada", "seguranca do trabalho", "acidente de trabalho"],
        "perguntas": ["Quais as obrigações com o empregado rural?", "O que é a NR-31?"],
        "resposta": ("**Mão de obra** boa e segura vale ouro na fazenda.\n\n"
            "- Registre o empregado e cumpra as regras trabalhistas (salário, férias, 13º, eSocial).\n"
            "- A **NR-31** traz as regras de **segurança no trabalho rural**: EPI, treinamento para máquinas e defensivos, "
            "alojamento, água potável e instalações sanitárias.\n"
            "- Treine para operar máquinas e aplicar defensivos.\n"
            "- Na dúvida, procure o sindicato rural, o Senar ou um contador.")},
    "Cooperativas e associações": {"cat": "gestao", "chaves": ["cooperativa", "associacao", "cooperado", "cooperativismo", "compra coletiva"],
        "perguntas": ["Vale a pena entrar numa cooperativa?"],
        "resposta": ("**Cooperativas e associações** dão escala ao pequeno e médio produtor.\n\n"
            "- Compram insumos mais barato em conjunto e **vendem a produção** com mais força.\n"
            "- Muitas oferecem **assistência técnica**, armazém e crédito.\n"
            "- O cooperado é **dono**: participe das assembleias e acompanhe as contas.\n"
            "- Veja as regras de entrega, capital social e saída antes de entrar.")},

    # ------------------------------------------------------------------ Crédito, seguro e documentos
    "CPR (Cédula de Produto Rural)": {"cat": "credito", "chaves": ["cpr", "cedula de produto rural", "cpr financeira", "cpr fisica"],
        "perguntas": ["O que é CPR?", "Como funciona a CPR?"],
        "resposta": ("A **CPR (Cédula de Produto Rural)** é um título em que o produtor promete **entregar produto** "
            "(CPR física) ou **pagar em dinheiro** (CPR financeira) no futuro.\n\n"
            "- Serve para conseguir **dinheiro ou insumo antes da colheita**.\n"
            "- Pode ter garantias (penhor da safra, alienação, aval) e precisa de registro.\n"
            "- Cuidado: você se compromete com volume e prazo mesmo se a safra quebrar; combine com **seguro**.\n"
            "- Leia o preço, os juros embutidos e as multas antes de assinar.")},
    "Documentos da propriedade (ITR, CCIR, escritura)": {"cat": "credito", "chaves": ["itr", "ccir", "escritura", "matricula do imovel", "georreferenciamento", "documentos da fazenda", "incra", "nirf"],
        "perguntas": ["Quais documentos a fazenda precisa ter?", "O que é CCIR?"],
        "resposta": ("Os **documentos em dia** são exigidos no crédito, na venda e na sucessão.\n\n"
            "- **Matrícula/escritura** no cartório de registro de imóveis.\n"
            "- **CCIR**: certificado do imóvel no Incra (renovado/quitado periodicamente).\n"
            "- **ITR**: imposto territorial rural, declarado todo ano à Receita.\n"
            "- **CAR**: cadastro ambiental rural.\n"
            "- **Georreferenciamento** é exigido para certas operações conforme o tamanho do imóvel.\n"
            "- Inscrição estadual de produtor (para emitir nota).")},
    "Assistência técnica gratuita": {"cat": "credito", "chaves": ["assistencia tecnica", "ater", "emater", "senar", "tecnico agricola", "agronomo de graca", "curso rural"],
        "perguntas": ["Onde conseguir assistência técnica de graça?"],
        "resposta": ("Há **assistência técnica e cursos gratuitos** para o produtor.\n\n"
            "- **Emater** (ou órgão estadual de extensão rural): visitas técnicas e projetos de crédito.\n"
            "- **Senar**: cursos e o programa de **assistência técnica e gerencial (ATeG)** por cadeia produtiva.\n"
            "- **Embrapa** e universidades: publicações e dias de campo.\n"
            "- Sindicatos rurais e cooperativas também oferecem técnicos.")},
}


# Ajustes nas palavras-chave dos temas antigos, para não "roubarem" perguntas dos temas novos.
_TIRAR = {"Seguro rural": {"geada", "seca"},
          "Gado de corte": {"confinamento", "arroba", "ganho de peso", "suplementacao"},
          "Clima e irrigação": {"calor", "estresse termico"},
          "Nutrição da vaca de leite": {"agua para as vacas"}}
_POR = {"Seguro rural": ["seguro agricola", "seguro da lavoura", "seguro contra"],
        "Milho e safrinha": ["produtividade do milho", "milho verde"],
        "Bezerros": ["diarreia", "bezerro doente", "desmamar"],
        "Clima e irrigação": ["irrigacao por gotejamento", "quando irrigar"]}


def _montar() -> dict:
    temas = {}
    for titulo, dados in _BASE_ANTIGA.items():
        cat, perguntas = _EXTRA_ANTIGOS.get(titulo, ("gestao", []))
        chaves = [c for c in dados["chaves"] if c not in _TIRAR.get(titulo, set())] + _POR.get(titulo, [])
        temas[titulo] = {"cat": cat, "chaves": chaves, "resposta": dados["resposta"], "perguntas": perguntas}
    temas.update(TEMAS_NOVOS)
    return temas


TEMAS = _montar()


_PARADAS = set("""a o as os um uma uns umas de da do das dos e em no na nos nas para pra pro por com sem que qual quais
quanto quanta quantos quantas como quando onde porque por que se ser sao sou esta estao estou ta tem ter tenho minha meu
minhas meus sua seu suas seus isso esse essa este esta mais menos muito muita pouco vale pena fazer faz fica ficar
qual melhor certo certa tipo jeito coisa coisas posso pode devo deve precisa preciso sobre ate ja ao aos ele ela eles
elas voce gente nao sim ou mas depois antes hoje dia dias vez vezes la aqui ai nossa nosso bom boa usar usa uso
""".split())


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " " + re.sub(r"[^a-z0-9 ]", " ", t) + " "


def _raiz(w: str) -> str:
    """Raiz bem simples: 'vacas'/'vaca', 'plantar'/'plantio', 'vermifugar'/'vermifugo' ficam iguais."""
    return w[:5] if len(w) > 5 else w.rstrip("s") or w


def _raizes(texto: str) -> list[str]:
    return [_raiz(w) for w in _norm(texto).split()
            if w not in _PARADAS and (len(w) > 2 or w.isdigit() or w in ("nr", "ph", "ua"))]


def _indexar():
    import math
    vocab, frases = {}, {}
    for t, d in TEMAS.items():
        palavras = _raizes(" ".join(d["chaves"]) + " " + t + " " + " ".join(d["perguntas"]))
        vocab[t] = set(palavras)
        frases[t] = [(set(_raizes(ch)), ch) for ch in d["chaves"] if _raizes(ch)]
    df = {}
    for v in vocab.values():
        for w in v:
            df[w] = df.get(w, 0) + 1
    n = len(TEMAS)
    peso = {w: math.log(1 + n / c) for w, c in df.items()}
    return vocab, frases, peso


_VOCAB, _FRASES, _PESO = _indexar()


def _pontos(qr: set, titulo: str) -> float:
    p = sum(_PESO.get(w, 0) for w in qr & _VOCAB[titulo])          # palavras em comum (as raras valem mais)
    for raizes, ch in _FRASES[titulo]:                               # palavra-chave inteira presente
        if raizes and raizes <= qr:
            p += 1.5 * len(raizes) + (2 if len(raizes) > 1 else 0)
    return p


def buscar(pergunta: str, quantos: int = 4) -> list[tuple[str, float]]:
    """Temas mais ligados à pergunta, do melhor para o pior: [(título, pontos)]."""
    qr = set(_raizes(pergunta))
    if not qr:
        return []
    pontuados = [(t, round(_pontos(qr, t), 2)) for t in TEMAS]
    bons = sorted([x for x in pontuados if x[1] >= 2.5], key=lambda x: -x[1])
    return bons[:quantos]


def responder(pergunta: str) -> dict:
    """Resposta da base (sem IA): {titulo, resposta, parecidos} ou {titulo: None, ...} se não achou."""
    achados = buscar(pergunta)
    if not achados:
        return {"titulo": None, "resposta": None, "parecidos": []}
    titulo = achados[0][0]
    return {"titulo": titulo, "resposta": TEMAS[titulo]["resposta"], "parecidos": [t for t, _ in achados[1:]]}


def por_categoria() -> dict[str, list[str]]:
    saida = {c: [] for c in CATEGORIAS}
    for t, d in TEMAS.items():
        saida.setdefault(d["cat"], []).append(t)
    return saida


SISTEMA_FAZENDA = """Você é o consultor do campo da AgroCredit AI: um agrônomo, zootecnista e veterinário experiente
que conversa com produtores rurais brasileiros de todos os tamanhos.

- Responda QUALQUER pergunta sobre fazenda e vida no campo: lavouras, solo, adubação, pragas, doenças, mato,
  gado de leite e de corte, sanidade, outras criações (ovinos, suínos, aves, peixes, abelhas), pasto, silagem,
  irrigação, clima, máquinas, gestão, custos, venda da produção, crédito rural, seguro, documentos e meio ambiente.
- Fale português do Brasil simples, direto e prático, como um técnico de confiança. Sem jargão; se usar um termo
  técnico, explique em uma frase. Prefira passos numerados e listas curtas.
- Adapte ao contexto brasileiro (regiões, épocas, ZARC, programas oficiais), deixando claro quando depende da região.
- Nunca invente doses de remédios, vacinas ou defensivos: diga que a dose vem da bula/receituário e do veterinário
  ou agrônomo. Para emergências com animais ou pessoas, mande procurar ajuda na hora.
- Regras oficiais, preços e taxas mudam: dê a orientação geral e indique onde confirmar.
- Se a pergunta não for clara, responda o mais útil possível e faça no máximo uma pergunta para entender melhor."""
