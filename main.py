"""
DoramaAI Bot — Telegram (Versao Completa Standalone)
=====================================================
Videos cinematograficos com imagens em movimento + voz integrada.
Historias de romance intenso narradas com voz suave.
Funciona SEM API externa. Dados locais.
"""

import io
import os
import json
import asyncio
import logging
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from gtts import gTTS
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters,
)
from telegram.constants import ParseMode

# -- Importa gerador de video --
try:
    from video_gen import gerar_video, DRAMA_SCENES
    VIDEO_DISPONIVEL = True
except Exception as e:
    VIDEO_DISPONIVEL = False
    logging.warning(f"video_gen nao disponivel: {e}")

# -- Config --

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN           = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ADMIN_ID        = int(os.environ.get("TELEGRAM_ADMIN_ID", "8658181538"))
DID_API_KEY     = os.environ.get("DID_API_KEY", "")
PIX_KEY         = os.environ.get("PIX_KEY", "")
TONCOIN_ADDRESS = os.environ.get("TONCOIN_ADDRESS", "")
VIP_PRICE_BRL   = float(os.environ.get("VIP_PRICE_BRL", "29.90"))
VIP_PRICE_TON   = float(os.environ.get("VIP_PRICE_TON", "2.5"))

if not TOKEN:
    logging.warning("TELEGRAM_BOT_TOKEN nao definido. Bot nao vai iniciar.")

# ============================================================================
#  DADOS LOCAIS
# ============================================================================

SUBSCRIBERS_FILE = Path(__file__).parent / "subscribers.json"

def _load_subscribers() -> dict:
    if SUBSCRIBERS_FILE.exists():
        try:
            return json.loads(SUBSCRIBERS_FILE.read_text())
        except Exception:
            pass
    return {}

def _save_subscribers(subs: dict):
    try:
        SUBSCRIBERS_FILE.write_text(json.dumps(subs, indent=2, ensure_ascii=False))
    except Exception as e:
        logger.error(f"Erro ao salvar subscribers: {e}")

SUBSCRIBERS: dict = _load_subscribers()

# ============================================================================
#  CATALOGO — Doramas com Romance Intenso
# ============================================================================

DRAMAS = [
    {
        "id": 1,
        "title": "Desejo Proibido",
        "genre": "Romance Historico",
        "status": "ongoing",
        "episodeCount": 6,
        "synopsis": (
            "Na corte imperial do seculo XVIII, uma jovem pintora talentosa e rebelde "
            "cruza o caminho de um general misterioso e temido por todos. O que comeca "
            "com um encontro acidental em um jardim proibido se transforma em uma paixao "
            "avassaladora que desafia as leis do imperio. Cada encontro secreto entre eles "
            "e mais intenso que o anterior — olhares que queimam, toques que arrepiam, "
            "beijos roubados na escuridao. Mas o imperador tem outros planos para o general, "
            "e descobrir esse romance pode significar a morte de ambos."
        ),
        "coverImageUrl": "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=900&q=90",
        "tags": "#romance #historico #paixao #proibido #intenso",
    },
    {
        "id": 2,
        "title": "Noite de Segredos",
        "genre": "Thriller Romantico",
        "status": "ongoing",
        "episodeCount": 6,
        "synopsis": (
            "A detetive Kim Soo-ah e conhecida por sua mente brilhante e seu coracao frio. "
            "Mas quando investiga uma serie de desaparecimentos em Gangnam, ela conhece "
            "Park Joon-ho — o homem mais sedutor e perigoso que ja cruzou seu caminho. "
            "Cada noite juntos e um jogo de gato e rato entre desejo e desconfianca. "
            "Ele a atrai com seu charme irresistivel, ela tenta resistir mas seu corpo "
            "trai sua razao. Entre beijos apaixonados e interrogatorios tensos, a linha "
            "entre amor e perigo se dissolve completamente."
        ),
        "coverImageUrl": "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?w=900&q=90",
        "tags": "#thriller #suspense #romance #misterio #noite",
    },
    {
        "id": 3,
        "title": "Dragao e Fenix",
        "genre": "Fantasia Romantica",
        "status": "ongoing",
        "episodeCount": 6,
        "synopsis": (
            "Dois guerreiros imortais — ele o Dragao, ela a Fenix — sao destinados "
            "a se destruir. Mas quando uma ameaca antiga obriga os dois a lutar lado a lado, "
            "a tensao entre eles se transforma em algo muito mais perigoso que qualquer batalha. "
            "Cada vez que seus corpos se tocam durante o combate, uma energia eletrica percorre "
            "ambos. O que comeca como rivalidade se torna uma atracao impossivel de controlar. "
            "Entre batalhas epicas e noites sob as estrelas, Dragao e Fenix descobrem que "
            "o fogo que arde entre eles pode salvar o mundo ou consumi-los por completo."
        ),
        "coverImageUrl": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=900&q=90",
        "tags": "#fantasia #guerreiros #romance #destino #fogo",
    },
    {
        "id": 4,
        "title": "Amnesia do Coracao",
        "genre": "Drama Romantico",
        "status": "completed",
        "episodeCount": 6,
        "synopsis": (
            "Apos um acidente devastador, Hana acorda sem nenhuma memoria dos ultimos "
            "cinco anos — incluindo o homem que ama profundamente. Junho, seu marido, "
            "recusa-se a desistir. Dia apos dia ele aparece com flores, com historias, "
            "com paciencia infinita, tentando reconquistar o coracao dela do zero. "
            "Cada toque e como a primeira vez. Cada beijo e uma descoberta. Ela sente "
            "uma atracao inexplicavel por esse estranho familiar, como se seu corpo "
            "lembrasse o que sua mente esqueceu. Mas um segredo enterrado no passado "
            "ameaca destruir tudo antes que ela possa se apaixonar novamente."
        ),
        "coverImageUrl": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=900&q=90",
        "tags": "#drama #amnesia #romance #segundachance #paixao",
    },
    {
        "id": 5,
        "title": "Executiva de Seda",
        "genre": "Romance Corporativo",
        "status": "ongoing",
        "episodeCount": 6,
        "synopsis": (
            "Yoon Sera e a CEO mais poderosa e desejada da Coreia do Sul. Fria como gelo "
            "nos negocios, ela nunca misturou prazer com trabalho — ate conhecer Kang Dohyun, "
            "o empresario rival que quer comprar sua empresa. Entre reunioes tensas e "
            "jantares regados a champagne, a rivalidade se transforma em uma atracao "
            "magnetica e incontrolavel. Olhares que duram mais do que deveriam, "
            "maos que se tocam por acidente, uma tensao que corta o ar de cada sala "
            "onde estao juntos. Quando finalmente cedem ao desejo em uma viagem de negocios "
            "a Toquio, descobrem que o verdadeiro poder nao esta nos contratos — "
            "esta no que sentem um pelo outro."
        ),
        "coverImageUrl": "https://images.unsplash.com/photo-1488716820095-cbe80883c496?w=900&q=90",
        "tags": "#corporativo #romance #poder #luxo #desejo",
    },
]

# ============================================================================
#  EPISODIOS — Historias longas de romance intenso
# ============================================================================

EPISODES_DB: dict[int, list[dict]] = {
    1: [
        {"id": 101, "dramaId": 1, "episodeNumber": 1, "title": "O Encontro no Jardim Proibido",
         "synopsis": (
             "Era uma noite quente de verao quando Min-ji invadiu acidentalmente o jardim secreto do general. "
             "A lua cheia iluminava as cerejeiras em flor. Ela estava pintando quando ouviu passos. "
             "Ao se virar, seus olhos encontraram os dele — escuros, profundos, hipnotizantes. "
             "O general Seo-joon ficou parado, incapaz de desviar o olhar daquela mulher com tinta nos dedos "
             "e fogo nos olhos. Nenhum dos dois disse nada. O silencio era ensurdecedor. "
             "O coracao dela disparou quando ele deu um passo a frente. A respiracao dele falhou "
             "quando ela nao recuou. Naquele jardim proibido, sob a luz da lua, "
             "dois destinos se cruzaram e nada mais seria como antes."
         ),
         "duration": "28", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=900&q=90"},
        {"id": 102, "dramaId": 1, "episodeNumber": 2, "title": "Retrato Secreto",
         "synopsis": (
             "Min-ji nao conseguia tirar o general da cabeca. De dia, fingia indiferenca. "
             "De noite, voltava ao jardim esperando encontra-lo novamente. Na terceira noite, ele apareceu. "
             "Sem palavras, sentou-se diante dela. Ela comecou a pinta-lo em segredo. "
             "Cada pincelada era uma caricia que ela nao ousava dar com as maos. "
             "Ele observava seus labios enquanto ela se concentrava, sua respiracao ficando mais pesada. "
             "Quando ela se inclinou para corrigir um detalhe e seus rostos ficaram a centimetros de distancia, "
             "o mundo parou. Ele levantou a mao e tocou suavemente o rosto dela, "
             "tirando uma mancha de tinta da bochecha. O toque foi eletrico. "
             "Ambos sabiam que estavam brincando com fogo."
         ),
         "duration": "26", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1516589178581-6cd7833ae3b2?w=900&q=90"},
        {"id": 103, "dramaId": 1, "episodeNumber": 3, "title": "A Carta Queimada",
         "synopsis": (
             "Min-ji escreveu uma carta confessando tudo que sentia — o desejo que a consumia, "
             "os sonhos que tinha com ele, a dor de nao poder toca-lo livremente. "
             "Mas a carta foi interceptada por um espiao da corte. O general foi convocado "
             "pelo conselheiro imperial. Com o coracao apertado, ele queimou a carta antes "
             "que pudesse ser lida, mas as cinzas carregavam o perfume dela. "
             "Naquela noite, ele foi ate ela. Sem palavras, segurou suas maos tremulas. "
             "Ela olhou nos olhos dele e viu medo pela primeira vez. "
             "Ele a puxou para perto e a abraçou com uma intensidade que dizia tudo "
             "que a carta jamais conseguiria expressar. O perigo so tornava a paixao mais forte."
         ),
         "duration": "30", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=900&q=90"},
        {"id": 104, "dramaId": 1, "episodeNumber": 4, "title": "Noite na Fortaleza",
         "synopsis": (
             "Uma tempestade violenta os prendeu juntos na fortaleza abandonada. "
             "Encharcados, tremendo de frio, tinham apenas um cobertor e o calor um do outro. "
             "O vento uivava la fora enquanto dentro o silencio era preenchido apenas "
             "pela respiracao acelerada de ambos. Ela se aproximou buscando calor. "
             "Ele a envolveu nos bracos, sentindo o coracao dela batendo contra seu peito. "
             "A chuva caia sem parar. Os labios dele roçaram a testa dela. "
             "Ela levantou o rosto. Os olhos se encontraram na penumbra. "
             "O primeiro beijo foi suave, quase um sussurro. O segundo foi intenso, desesperado, "
             "como se o mundo fosse acabar naquela noite. As maos dele percorriam seus cabelos, "
             "as maos dela agarravam sua roupa. Naquela fortaleza esquecida pelo mundo, "
             "eles se encontraram de uma forma que nenhum dos dois jamais esqueceria."
         ),
         "duration": "35", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=900&q=90"},
        {"id": 105, "dramaId": 1, "episodeNumber": 5, "title": "Traicao na Corte",
         "synopsis": (
             "Um rival ciumento e obcecado por Min-ji descobriu o romance secreto. "
             "Com um sorriso cruel, revelou tudo ao imperador. O general foi preso. "
             "Min-ji, desesperada, invadiu a cela na calada da noite. "
             "Atraves das barras de ferro, suas maos se encontraram. Ele disse para ela fugir. "
             "Ela disse que preferia morrer ao lado dele a viver sem ele. "
             "Os dedos dele acariciaram o rosto dela com uma ternura que contrastava "
             "com a brutalidade da situacao. Um beijo entre as barras — labios quentes, "
             "lagrimas salgadas, um adeus que nenhum dos dois aceitava. "
             "Min-ji sabia que tinha poucas horas para salva-lo. "
             "E ela estava disposta a tudo — absolutamente tudo."
         ),
         "duration": "32", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=900&q=90"},
        {"id": 106, "dramaId": 1, "episodeNumber": 6, "title": "Alem das Muralhas",
         "synopsis": (
             "No confronto final, Min-ji enfrentou o imperador com uma coragem que ninguem esperava. "
             "Com uma prova que revelava a traicao do rival, ela libertou o general. "
             "Mas o preco era o exilio — juntos, para sempre longe da corte. "
             "Na ultima noite dentro das muralhas, eles se encontraram pela ultima vez "
             "no jardim onde tudo comecou. As cerejeiras floresciam novamente. "
             "Ele a tomou nos bracos e a beijou como se fosse a primeira e a ultima vez. "
             "Ela sentiu o coracao explodir de emocao. As maos dele em sua cintura, "
             "os labios dela em seu pescoco, uma paixao que superou imperios e ameacas de morte. "
             "Ao amanhecer, partiram juntos alem das muralhas — sem olhar para tras. "
             "Porque o maior imperio que ja conquistaram era o amor um do outro."
         ),
         "duration": "38", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1516589178581-6cd7833ae3b2?w=900&q=90"},
    ],
    2: [
        {"id": 201, "dramaId": 2, "episodeNumber": 1, "title": "Sombras em Gangnam",
         "synopsis": (
             "A detetive Kim Soo-ah recebeu o caso mais estranho de sua carreira: "
             "tres mulheres desaparecidas em Gangnam, todas lindas, todas bem-sucedidas, "
             "todas receberam um buque de rosas negras antes de sumir. "
             "Soo-ah visitou a ultima cena de desaparecimento — um bar exclusivo no topo de um arranha-ceu. "
             "Foi la que viu Park Joon-ho pela primeira vez. Ele estava no bar, sozinho, "
             "com um whisky na mao e um olhar que parecia enxergar atraves dela. "
             "Alto, misterioso, com um sorriso que era ao mesmo tempo encantador e perturbador. "
             "Quando seus olhos se cruzaram, Soo-ah sentiu um arrepio percorrer todo seu corpo. "
             "Ele levantou o copo em sua direcao. Ela deveria investiga-lo. "
             "Em vez disso, sentou-se ao lado dele. A noite em Gangnam estava apenas comecando."
         ),
         "duration": "30", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?w=900&q=90"},
        {"id": 202, "dramaId": 2, "episodeNumber": 2, "title": "O Suspeito Encantador",
         "synopsis": (
             "Joon-ho aparecia em todas as cenas de crime. Coincidencia demais. "
             "Soo-ah decidiu se aproximar para investiga-lo de perto. "
             "Ele a convidou para jantar em um restaurante discreto com velas e musica suave. "
             "Ela foi como detetive. Saiu como mulher. "
             "Ele falava olhando diretamente nos olhos dela, com uma voz grave e sedutora "
             "que fazia seu coracao acelerar contra sua vontade. "
             "Quando ele se inclinou para sussurrar algo em seu ouvido, "
             "o perfume dele a envolveu como uma armadilha. "
             "A mao dele tocou a dela sobre a mesa. Ela nao retirou. "
             "Ao final da noite, na porta do restaurante, sob a chuva fina, "
             "ele se aproximou devagar. Ela sabia que deveria recuar. "
             "Mas seus labios ja estavam nos dele antes que sua mente pudesse protestar."
         ),
         "duration": "28", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?w=900&q=90"},
        {"id": 203, "dramaId": 2, "episodeNumber": 3, "title": "Jantar com o Inimigo",
         "synopsis": (
             "Soo-ah se odiava por ter cedido. Ela era uma detetive, nao uma adolescente. "
             "Mas cada vez que o celular tocava e era ele, seu corpo inteiro reagia. "
             "No segundo jantar, ela tentou manter o foco na investigacao. "
             "Fez perguntas diretas. Ele respondeu com meias verdades e sorrisos provocantes. "
             "Por baixo da mesa, o pe dele tocou o dela. Ela sentiu o rosto queimar. "
             "Quando saíram, ele a encostou suavemente contra a parede do beco ao lado. "
             "Os olhos dele escuros de desejo. Os labios a centimetros dos dela. "
             "Ela respirou fundo. Ele esperou. O beijo que se seguiu foi mais intenso que qualquer interrogatorio. "
             "Ela agarrou a gola da camisa dele. Ele segurou a cintura dela com firmeza. "
             "Quem estava usando quem? Naquele momento, nenhum dos dois se importava."
         ),
         "duration": "32", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1469334031218-e382a71b716b?w=900&q=90"},
        {"id": 204, "dramaId": 2, "episodeNumber": 4, "title": "A Quarta Rosa",
         "synopsis": (
             "Uma quarta mulher desapareceu. E desta vez, um buque de rosas negras "
             "foi encontrado no apartamento de Joon-ho. As evidencias eram esmagadoras. "
             "Soo-ah precisou confronta-lo na delegacia, sob luzes frias e cameras. "
             "Ela sentou diante dele — o homem cujos beijos ainda queimavam em seus labios. "
             "Ele a olhava com uma calma perturbadora. Quando ela perguntou sobre as rosas, "
             "ele se inclinou e disse baixinho: Voce sabe que eu nunca machucaria ninguem. "
             "Voce sentiu meu toque. Voce sabe do que sou capaz... e do que nao sou. "
             "O coracao dela se partiu entre o dever e o desejo. "
             "Quando saiu da sala de interrogatorio, suas maos tremiam "
             "e seus olhos estavam cheios de lagrimas que ela se recusava a derramar."
         ),
         "duration": "34", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1500917293891-ef795e70e1f6?w=900&q=90"},
        {"id": 205, "dramaId": 2, "episodeNumber": 5, "title": "Confissao a Meia-Noite",
         "synopsis": (
             "A meia-noite, Soo-ah voltou a delegacia sozinha. A cela dele estava escura. "
             "Ela se sentou do outro lado das grades. O silencio pesava como chumbo. "
             "Ele se aproximou devagar e disse: Eu tenho um segredo. Mas nao e o que voce pensa. "
             "E entao contou tudo — ele estava investigando os desaparecimentos por conta propria, "
             "por razoes pessoais que o destruíam por dentro. Uma das desaparecidas era sua irma. "
             "As lagrimas finalmente cairam — as dele e as dela. "
             "Atraves das grades, ele segurou o rosto dela com as duas maos. "
             "Ela cobriu as maos dele com as suas. O beijo foi salgado, desesperado, cheio de verdade. "
             "Naquela noite, pela primeira vez, nao havia mascaras entre eles."
         ),
         "duration": "30", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1508214751196-bcfd4ca60f91?w=900&q=90"},
        {"id": 206, "dramaId": 2, "episodeNumber": 6, "title": "Verdade nas Sombras",
         "synopsis": (
             "Juntos, Soo-ah e Joon-ho desvendaram o verdadeiro culpado — "
             "o socio de negocios de Joon-ho, obcecado pelas mulheres que ele nao podia ter. "
             "A confrontacao final aconteceu no mesmo bar onde tudo comecou. "
             "Depois de prender o criminoso, exaustos e encharcados de adrenalina, "
             "eles se encontraram no terraço sob o ceu estrelado de Gangnam. "
             "Nao havia mais segredos, nao havia mais suspeitas, nao havia mais medo. "
             "Ele a puxou para si com uma mao na cintura e outra em seus cabelos. "
             "O beijo foi longo, profundo, como uma promessa. "
             "Ela encostou a testa na dele e sussurrou: Nunca mais me esconda nada. "
             "Ele sorriu: Nunca mais. Exceto o quanto eu te amo. "
             "A noite de Gangnam finalmente tinha paz. E eles tinham um ao outro."
         ),
         "duration": "36", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1487412720507-e7ab37603c6f?w=900&q=90"},
    ],
    3: [
        {"id": 301, "dramaId": 3, "episodeNumber": 1, "title": "O Despertar do Dragao",
         "synopsis": (
             "Na montanha sagrada de Cheonbong, o guerreiro Dragao despertou apos mil anos de sono. "
             "Seu corpo irradiava uma energia antiga e poderosa. A terra tremeu. "
             "Do outro lado do mundo, a guerreira Fenix sentiu sua presenca como uma chama "
             "que acendeu dentro de seu peito. Ela sabia — seu inimigo eterno havia retornado. "
             "Quando finalmente se encontraram no vale entre as montanhas, "
             "o ar ficou carregado de eletricidade. Ele era imponente, com olhos dourados "
             "que pareciam derreter tudo ao redor. Ela era feroz, com cabelos vermelhos "
             "que dancavam como chamas. Ele ergueu a espada. Ela ergueu as maos. "
             "O primeiro golpe fez o ceu tremer. Mas quando seus corpos se chocaram no combate, "
             "ambos sentiram algo que nao era odio. Era algo muito mais perigoso."
         ),
         "duration": "32", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=900&q=90"},
        {"id": 302, "dramaId": 3, "episodeNumber": 2, "title": "Fogo e Cinzas",
         "synopsis": (
             "O segundo confronto entre Dragao e Fenix destruiu uma vila inteira. "
             "Fogo e vento colidiam enquanto eles lutavam com uma ferocidade que assustava "
             "ate os deuses. Mas em meio as cinzas, quando a poeira baixou, "
             "ele a segurava nos bracos. Ambos estavam feridos, respirando com dificuldade. "
             "Os rostos a centimetros de distancia. O olhar dele mudou — "
             "de raiva para algo mais vulneravel. Ela sentiu o calor do corpo dele "
             "contra o seu e por um instante esqueceu que eram inimigos. "
             "A mao dele subiu devagar pelo braco dela, tirando cinzas de sua pele. "
             "Ela estremeceu. Ele recuou, confuso. Naquela noite, "
             "ambos dormiram separados, mas sonharam o mesmo sonho."
         ),
         "duration": "30", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=900&q=90"},
        {"id": 303, "dramaId": 3, "episodeNumber": 3, "title": "Alianca Impossivel",
         "synopsis": (
             "Uma criatura das trevas, mais antiga que ambos, despertou e ameacava devorar o mundo. "
             "Dragao e Fenix nao tinham escolha — precisavam lutar juntos. "
             "Treinar juntos era uma tortura deliciosa. Cada movimento sincronizado, "
             "cada toque necessario para a tecnica de combate combinado, "
             "fazia a tensao entre eles crescer ate ser quase insuportavel. "
             "Durante um treino ao por do sol, ela tropeçou e ele a segurou pela cintura. "
             "O tempo congelou. Os labios dele estavam tao perto dos dela. "
             "O coracao dela batia tao forte que ele podia ouvir. "
             "Ele a soltou devagar, os dedos arrastando pela cintura dela, "
             "e disse com a voz rouca: Se eu te beijar agora, nao vou conseguir parar. "
             "Ela respondeu: Entao nao pare. Mas ele recuou. Ainda nao era a hora."
         ),
         "duration": "34", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=900&q=90"},
        {"id": 304, "dramaId": 3, "episodeNumber": 4, "title": "A Cachoeira dos Imortais",
         "synopsis": (
             "Depois de uma batalha brutal contra as forcas das trevas, ambos estavam gravemente feridos. "
             "Encontraram refugio na cachoeira sagrada dos imortais, cujas aguas tinham poder de cura. "
             "Na agua cristalina, sob a luz da lua, as armaduras cairam — literal e figurativamente. "
             "Ela cuidou dos ferimentos dele com maos tremulas e carinhosas. "
             "Ele trancou no cabelo dela uma flor que crescia nas margens. "
             "Os olhares eram mais eloquentes que qualquer palavra. "
             "Quando ela terminou de limpar o ultimo ferimento, ele segurou sua mao "
             "e a trouxe para perto. Desta vez, ninguem recuou. "
             "O beijo foi como a fusao de duas chamas — lento no inicio, "
             "depois intenso, consumindo tudo ao redor. A cachoeira caia sobre eles "
             "enquanto o mundo la fora podia esperar."
         ),
         "duration": "36", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=900&q=90"},
        {"id": 305, "dramaId": 3, "episodeNumber": 5, "title": "Batalha nos Ceus",
         "synopsis": (
             "O exercito das trevas atacou os ceus. Dragao e Fenix voaram juntos pela primeira vez — "
             "suas asas se tocando, seus poderes se entrelaçando em uma danca de luz e fogo. "
             "A batalha foi epica — raios, chamas, espadas de energia cortando as nuvens. "
             "Mas quando ele foi atingido e comecou a cair, ela mergulhou atras dele "
             "com um grito que ecoou por todos os reinos. Ela o segurou nos bracos em pleno voo. "
             "O rosto dele estava palido. Os olhos se fechando. "
             "Ela encostou os labios nos dele e transferiu sua propria energia vital para ele. "
             "Um beijo que era vida. Um beijo que era sacrificio. Um beijo que era amor puro. "
             "Ele abriu os olhos e a viu — radiante, poderosa, linda. "
             "E soube que lutaria por ela ate o fim da eternidade."
         ),
         "duration": "38", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=900&q=90"},
        {"id": 306, "dramaId": 3, "episodeNumber": 6, "title": "A Fusao Eterna",
         "synopsis": (
             "O confronto final contra o Senhor das Trevas exigia o sacrificio supremo: "
             "Dragao e Fenix precisavam fundir suas almas em uma unica entidade. "
             "Se a fusao falhasse, ambos morreriam. Se funcionasse, ficariam unidos para sempre. "
             "Diante do abismo, ele segurou as maos dela. Voce tem medo? ela perguntou. "
             "De morrer nao, ele respondeu. So de viver sem voce. "
             "A fusao comecou com um abraco — seus corpos brilhando, "
             "suas energias se entrelaçando como fios de ouro e carmesim. "
             "O beijo final foi transcendente — alem do fisico, alem do espiritual. "
             "Dois se tornaram um. A explosao de luz varreu as trevas do mundo. "
             "Quando a poeira baixou, la estavam eles — juntos, vivos, eternos. "
             "O Dragao e a Fenix, um unico ser, um unico amor, para toda a eternidade."
         ),
         "duration": "40", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=900&q=90"},
    ],
    4: [
        {"id": 401, "dramaId": 4, "episodeNumber": 1, "title": "O Acidente",
         "synopsis": (
             "A chuva caia torrencialmente quando o carro de Hana derrapou na curva. "
             "O impacto foi violento. Quando abriu os olhos no hospital, "
             "nao reconhecia nada — nem o quarto, nem a cidade, nem o homem desesperado "
             "sentado ao lado da cama segurando sua mao. Junho, disse a enfermeira, "
             "e seu marido. Ele nao saiu do seu lado por tres dias. "
             "Hana olhou para aquele estranho bonito com olhos vermelhos de tanto chorar "
             "e sentiu... nada. Nenhuma memoria, nenhum reconhecimento. "
             "Mas quando ele tocou suavemente seu rosto e disse Eu estou aqui, meu amor, "
             "algo no fundo do peito dela se agitou. Uma sombra de emocao. "
             "Um eco de um amor que seu cerebro esqueceu, mas que seu coracao "
             "parecia se recusar a abandonar."
         ),
         "duration": "30", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=900&q=90"},
        {"id": 402, "dramaId": 4, "episodeNumber": 2, "title": "Estranho Familiar",
         "synopsis": (
             "Junho aparecia todos os dias com flores diferentes. Cada flor, dizia ele, "
             "representava um momento especial que viveram juntos. Rosas pelo primeiro encontro. "
             "Lirios pelo primeiro beijo. Girassois pelo dia do casamento. "
             "Hana ouvia tudo como se fosse a historia de outra pessoa. "
             "Mas algo nele a intrigava — a forma como ele a olhava, "
             "com uma devoção tao profunda que parecia doer. "
             "Um dia, enquanto ele arrumava as flores no vaso, suas maos se tocaram por acidente. "
             "Um arrepio percorreu o braco dela. Ela puxou a mao rapidamente, assustada. "
             "Ele sorriu tristemente. Antigamente, disse ele, voce nunca soltava minha mao. "
             "Naquela noite, deitada no escuro, Hana pensou naquele toque "
             "e se perguntou por que seu corpo respondia ao dele quando sua mente nao lembrava de nada."
         ),
         "duration": "28", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1516726817505-f5ed825624d8?w=900&q=90"},
        {"id": 403, "dramaId": 4, "episodeNumber": 3, "title": "Flashbacks",
         "synopsis": (
             "Os flashbacks comecaram sem aviso. Fragmentos — um jantar a luz de velas, "
             "uma dança sob a chuva, uma risada que parecia sua mas que ela nao reconhecia. "
             "E sempre ele. Junho. Presente em cada fragmento como uma constante inabalavel. "
             "No mais intenso dos flashbacks, ela viu um beijo — apaixonado, arrebatador, "
             "o tipo de beijo que tira o folego. Acordou ofegante, com o coracao disparado. "
             "Quando Junho chegou naquela manha, ela o olhou diferente. "
             "Pela primeira vez, nao viu um estranho — viu uma possibilidade. "
             "Enquanto tomavam cafe, seus joelhos se tocaram sob a mesa. "
             "Desta vez, ela nao se afastou. Junho percebeu e seus olhos brilharam "
             "com uma esperanca que ele ja nao ousava sentir."
         ),
         "duration": "32", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=900&q=90"},
        {"id": 404, "dramaId": 4, "episodeNumber": 4, "title": "O Segredo Enterrado",
         "synopsis": (
             "Hana encontrou fotos escondidas em uma gaveta — fotos de Junho com outra mulher, "
             "rindo, abraçados, intimos. O ciume que sentiu a surpreendeu — como podia ter ciume "
             "de alguem que supostamente nao lembrava? Quando confrontou Junho, "
             "ele empalideceu. Era minha melhor amiga, disse ele. Ela morreu antes do nosso casamento. "
             "Eu nunca te contei porque doia demais. O segredo nao era traição — era dor. "
             "Hana viu pela primeira vez a vulnerabilidade completa dele. "
             "Sem pensar, ela se aproximou e o abraçou. Ele desmoronou nos bracos dela, "
             "chorando anos de dor reprimida. Ela acariciou seus cabelos com uma ternura "
             "que surpreendeu a ambos. Naquele abraco, algo se reconectou. "
             "Nao era memoria — era algo mais profundo. Era empatia. Era começo de amor."
         ),
         "duration": "34", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1521119989659-a83eee488004?w=900&q=90"},
        {"id": 405, "dramaId": 4, "episodeNumber": 5, "title": "Reaprender a Amar",
         "synopsis": (
             "Hana tomou uma decisao: nao ia mais tentar lembrar. Ia criar novas memorias. "
             "Convidou Junho para um encontro — como se fosse o primeiro. "
             "Ele a buscou nervoso, como um adolescente. Jantaram, riram, "
             "contaram historias como se nunca tivessem se conhecido antes. "
             "Na saida do restaurante, sob as luzes da cidade, ela parou e se virou para ele. "
             "Ele a olhou com aqueles olhos que carregavam cinco anos de amor e meses de dor. "
             "Ela ficou na ponta dos pes e encostou seus labios nos dele. "
             "Suave. Delicado. Um primeiro beijo — de novo. "
             "Ele colocou as maos na cintura dela e a puxou para mais perto. "
             "O beijo se aprofundou. Lagrimas escorriam pelo rosto dela. "
             "Nao de tristeza. De alivio. De finalmente entender "
             "que o amor nao mora na memoria — mora no coracao."
         ),
         "duration": "36", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=900&q=90"},
        {"id": 406, "dramaId": 4, "episodeNumber": 6, "title": "Memorias Novas",
         "synopsis": (
             "As memorias antigas nunca voltaram completamente. Apenas fragmentos, "
             "como estrelas em uma noite nublada. Mas Hana e Junho nao precisavam delas. "
             "Construíram um amor novo — diferente do primeiro, talvez ate mais forte, "
             "porque foi escolhido, nao lembrado. Cada dia era uma aventura. "
             "Cada beijo tinha o gosto de começo. Cada abraco era uma promessa de continuação. "
             "Na manha em que Hana acordou e disse Eu te amo — nao porque eu lembro, "
             "mas porque eu sinto, Junho chorou pela ultima vez. "
             "Ela o abraçou com toda a forca. Ele a ergueu do chao e a rodopiou "
             "como fazia antigamente — segundo as fotos que ela nunca mais escondeu. "
             "O riso dela ecoou pela casa. O coracao dele finalmente descansou. "
             "Porque o maior amor nao e o que sobrevive a memoria — "
             "e o que renasce das cinzas."
         ),
         "duration": "38", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1516726817505-f5ed825624d8?w=900&q=90"},
    ],
    5: [
        {"id": 501, "dramaId": 5, "episodeNumber": 1, "title": "A Reuniao de Diretoria",
         "synopsis": (
             "Yoon Sera entrou na sala de reunioes como uma rainha entrando em seu territorio. "
             "Terno impecavel, salto alto que ecoava poder, olhar que congelava qualquer homem. "
             "Mas quando Kang Dohyun se levantou do outro lado da mesa, "
             "algo nela vacilou pela primeira vez em anos. "
             "Ele era diferente dos outros empresarios — nao desviava o olhar, "
             "nao se intimidava, e tinha um sorriso que era quase um desafio. "
             "A reuniao sobre a aquisição hostil foi tensa. Cada argumento dele era preciso. "
             "Cada contra-argumento dela era brilhante. Os olhares entre eles duravam "
             "mais do que o profissional. Quando ele apertou sua mao ao final, "
             "segurou por um segundo a mais. Sera sentiu o calor da mao dele "
             "percorrer todo o seu corpo. Ela retirou a mao rapido demais, "
             "denunciando o efeito que ele causava. Ele percebeu. E sorriu."
         ),
         "duration": "30", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1488716820095-cbe80883c496?w=900&q=90"},
        {"id": 502, "dramaId": 5, "episodeNumber": 2, "title": "Jantar de Negocios",
         "synopsis": (
             "O jantar para discutir termos da fusão foi em um restaurante com estrelas Michelin. "
             "Champagne, musica suave, uma mesa privativa. Dohyun chegou antes dela. "
             "Quando Sera apareceu — vestido preto justo, cabelos soltos pela primeira vez — "
             "ele esqueceu momentaneamente o que ia dizer. "
             "A conversa comecou profissional. Numeros, porcentagens, estrategias. "
             "Mas conforme as tacas de champagne se acumulavam, as mascaras corporativas caiam. "
             "Ele contou sobre a infancia pobre. Ela contou sobre a solidao do topo. "
             "Quando ele disse Voce e a mulher mais fascinante que eu ja conheci, "
             "nao era uma cantada — era uma confissão. "
             "Na saida, esperando o carro, a chuva comecou. Ele tirou o blazer e colocou "
             "sobre os ombros dela. A proximidade era embriagante. "
             "Ela sentiu a respiracao dele no pescoco. Nenhum dos dois se moveu por longos segundos. "
             "O carro chegou e quebrou o momento. Mas o momento ja tinha quebrado todas as barreiras."
         ),
         "duration": "32", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1542740348-39501cd6e2b4?w=900&q=90"},
        {"id": 503, "dramaId": 5, "episodeNumber": 3, "title": "Contrato Perigoso",
         "synopsis": (
             "Sera descobriu que a aquisição nao era apenas negocios — Dohyun estava tentando salvar "
             "a empresa do pai, que estava a beira da falencia. A fusão era a unica saida. "
             "A raiva dela se misturou com compaixao. "
             "Na reuniao seguinte, ela o encurralou. Voce mentiu para mim, disse ela com olhos frios. "
             "Ele nao desviou o olhar. Eu omiti. Porque se eu te contasse a verdade no primeiro dia, "
             "voce nunca teria me dado uma chance. "
             "O silencio entre eles era carregado de tensao. Ele se aproximou devagar. "
             "Ela recuou ate bater nas costas na parede de vidro do escritorio. "
             "A cidade inteira brilhava atras dela. Ele colocou uma mao ao lado da cabeca dela. "
             "Me da uma chance, sussurrou. Nao como empresario. Como homem. "
             "O coracao dela martelava. A razao dizia recua. O corpo dizia fica. "
             "Ela ficou."
         ),
         "duration": "34", "isVip": False,
         "thumbnailUrl": "https://images.unsplash.com/photo-1519699047748-de8e457a634e?w=900&q=90"},
        {"id": 504, "dramaId": 5, "episodeNumber": 4, "title": "Viagem a Toquio",
         "synopsis": (
             "Uma conferencia de negocios em Toquio. Mesmo hotel, andares diferentes. "
             "Durante o dia, profissionais impecaveis. A noite, a tensao era insuportavel. "
             "Na segunda noite, depois de um jantar de negocios tedioso, "
             "eles se encontraram por acaso no bar do hotel. "
             "Sake, risadas, confissões sussurradas. "
             "Ele a acompanhou ate o quarto. Na porta, ela se virou. "
             "Os olhos dele eram escuros de desejo. Os dela, brilhantes de decisao. "
             "Ela puxou a gravata dele e o beijou. O beijo foi urgente, faminto, "
             "como se ambos estivessem se segurando havia semanas — porque estavam. "
             "As maos dele nos cabelos dela. Os bracos dela em volta do pescoco dele. "
             "Tres dias em Toquio. O poder ficou na porta do hotel. "
             "Dentro, eram apenas um homem e uma mulher que nao conseguiam mais resistir."
         ),
         "duration": "36", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=900&q=90"},
        {"id": 505, "dramaId": 5, "episodeNumber": 5, "title": "Traicao Corporativa",
         "synopsis": (
             "De volta a Seul, a realidade bateu com forca. O conselheiro de Sera "
             "descobriu o romance e vazou para a imprensa. As acoes despencaram. "
             "O board exigiu que Sera escolhesse: a empresa ou Dohyun. "
             "Ele apareceu no escritorio dela a noite, quando todos ja tinham ido embora. "
             "Encontrou-a chorando pela primeira vez. A mulher de ferro finalmente derreteu. "
             "Ele se ajoelhou diante dela, segurou suas maos e disse: "
             "Eu vou embora se for melhor para voce. Mas saiba que eu te amo "
             "mais do que qualquer empresa, qualquer contrato, qualquer cifra neste mundo. "
             "Ela o puxou para cima e o beijou com lagrimas escorrendo. "
             "O beijo tinha gosto de sal, de medo, de coragem. "
             "Naquela noite, juntos no escritorio vazio com vista para a cidade, "
             "eles decidiram lutar. Nao um contra o outro. Juntos, contra tudo."
         ),
         "duration": "34", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1488716820095-cbe80883c496?w=900&q=90"},
        {"id": 506, "dramaId": 5, "episodeNumber": 6, "title": "Fusao do Coracao",
         "synopsis": (
             "A fusao das empresas foi aprovada por unanimidade — nao como aquisição, "
             "mas como parceria de iguais. Sera e Dohyun lado a lado na coletiva de imprensa, "
             "profissionais e impecaveis. Ninguem na sala sabia que sob a mesa "
             "as maos deles estavam entrelaçadas. "
             "Na festa de celebração, entre os convidados e as cameras, "
             "ele a puxou discretamente para a varanda. A cidade brilhava abaixo deles. "
             "Ele tirou uma caixa pequena do bolso. Nao era um anel — era uma chave. "
             "A chave do apartamento dele. Para que voce saiba, disse ele, "
             "que minha porta estara sempre aberta para voce. Sem contratos. Sem clausulas. Sem prazo. "
             "Ela riu e chorou ao mesmo tempo. Tomou a chave e o beijou — "
             "um beijo longo, doce, cheio de futuro. "
             "A fusao mais importante daquela noite nao foi entre empresas. "
             "Foi entre dois coracoes que aprenderam que o verdadeiro poder e amar sem medo."
         ),
         "duration": "40", "isVip": True,
         "thumbnailUrl": "https://images.unsplash.com/photo-1542740348-39501cd6e2b4?w=900&q=90"},
    ],
}

# -- Funcoes locais de dados --

def registrar_local(user) -> dict:
    uid = str(user.id)
    if uid not in SUBSCRIBERS:
        SUBSCRIBERS[uid] = {
            "telegramId": uid,
            "username": user.username or "",
            "firstName": user.first_name or "",
            "isVip": False,
            "vipExpiresAt": None,
        }
        _save_subscribers(SUBSCRIBERS)
    return SUBSCRIBERS[uid]

def is_vip_local(uid: str) -> bool:
    sub = SUBSCRIBERS.get(uid)
    if not sub or not sub.get("isVip"):
        return False
    exp = sub.get("vipExpiresAt")
    if exp:
        try:
            if datetime.fromisoformat(exp.replace("Z", "+00:00")) < datetime.now(timezone.utc):
                sub["isVip"] = False
                _save_subscribers(SUBSCRIBERS)
                return False
        except Exception:
            pass
    return True

def get_drama(drama_id: int) -> dict | None:
    for d in DRAMAS:
        if d["id"] == drama_id:
            return d
    return None

def get_episodes(drama_id: int) -> list[dict]:
    return EPISODES_DB.get(drama_id, [])

def get_episode(ep_id: int) -> dict | None:
    for eps in EPISODES_DB.values():
        for ep in eps:
            if ep["id"] == ep_id:
                return ep
    return None

# -- Idiomas / vozes (gTTS) --

VOZES = {
    "PT-BR": ("pt", "com.br"),
    "PT-PT": ("pt", "pt"),
    "EN-US": ("en", "com"),
    "EN-UK": ("en", "co.uk"),
    "EN-AU": ("en", "com.au"),
    "ES-ES": ("es", "es"),
    "ES-MX": ("es", "com.mx"),
    "KO":    ("ko", "com"),
    "JA":    ("ja", "com"),
    "FR":    ("fr", "fr"),
    "IT":    ("it", "com"),
    "DE":    ("de", "com"),
    "ZH":    ("zh-CN", "com"),
    "HI":    ("hi", "co.in"),
}

VOZES_DISPLAY = {
    "PT-BR": "Portugues (BR)",
    "PT-PT": "Portugues (PT)",
    "EN-US": "English (US)",
    "EN-UK": "English (UK)",
    "EN-AU": "English (AU)",
    "ES-ES": "Espanol (ES)",
    "ES-MX": "Espanol (MX)",
    "KO":    "Hangugeo (KO)",
    "JA":    "Nihongo (JA)",
    "FR":    "Francais (FR)",
    "IT":    "Italiano (IT)",
    "DE":    "Deutsch (DE)",
    "ZH":    "Zhongwen (ZH)",
    "HI":    "Hindi (HI)",
}

VOZES_LIST       = list(VOZES.items())
VOZ_PADRAO       = ("pt", "com.br")
VOZ_LABEL_PADRAO = "PT-BR"

DEMOS_VOZ = {
    "PT-BR": "Ola! Bem-vindo ao DoramaAI. Vou narrar suas historias de amor e paixao com toda a emocao que voce merece.",
    "PT-PT": "Ola! Bem-vindo ao DoramaAI. Estou aqui para narrar as historias mais apaixonantes para si.",
    "EN-US": "Hello! Welcome to DoramaAI. I will narrate your favorite passionate stories with warmth and emotion.",
    "EN-UK": "Hello darling! Welcome to DoramaAI. Let me narrate the most captivating drama stories for you.",
    "EN-AU": "G'day! Welcome to DoramaAI. I'll be your narrator for the most passionate drama stories.",
    "ES-ES": "Hola! Bienvenido a DoramaAI. Te voy a narrar las historias mas apasionantes con toda mi emocion.",
    "ES-MX": "Hola! Bienvenido a DoramaAI. Sere tu narradora en las historias mas emocionantes.",
    "KO":    "Annyeonghaseyo! DoramaAI-e osin geoseul hwan-yeong hamnida.",
    "JA":    "Konnichiwa! DoramaAI e youkoso. Mottomo jounetsu-teki na monogatari wo otodoke shimasu.",
    "FR":    "Bonjour! Bienvenue sur DoramaAI. Je vais vous raconter les histoires les plus passionnees.",
    "IT":    "Ciao! Benvenuto su DoramaAI. Saro la tua narratrice per le storie piu appassionanti.",
    "DE":    "Hallo! Willkommen bei DoramaAI. Ich werde die leidenschaftlichsten Geschichten fuer Sie erzaehlen.",
    "ZH":    "Ni hao! Huan ying lai dao DoramaAI. Wo jiang wei nin jiang shu zui dong ren de ai qing gu shi.",
    "HI":    "Namaste! DoramaAI mein aapka swaagat hai. Main aapke liye sabse romaanchak kahaaniyaan sunaaoongi.",
}

# ============================================================================
#  BOAS-VINDAS — Yuna (com video D-ID se disponivel)
# ============================================================================

YUNA_PHOTO = "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=900&q=90"

# Imagens variadas da Yuna para video de boas-vindas Ken Burns
YUNA_SCENES = [
    "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=1280&q=90",
    "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=1280&q=90",
    "https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=1280&q=90",
    "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=1280&q=90",
]

WELCOME_CAPTION = (
    "✦ Y U N A ✦\n"
    "Inteligencia Artificial Narradora\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "Eu sou a voz que sussurra historias no escuro.\n"
    "Eu sou os olhos que te guiam por mundos de paixao.\n"
    "Eu sou Yuna — e a partir de agora, suas noites nunca mais serao as mesmas.\n\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "🎬  O Q U E  E U  F A C O:\n\n"
    "◆ Narro historias de romance intenso com minha propria voz\n"
    "◆ Gero videos onde os personagens FALAM e se movem\n"
    "◆ Cada episodio e uma experiencia cinematografica completa\n"
    "◆ 14 idiomas disponiveis — do portugues ao japones\n"
    "◆ 5 doramas exclusivos com 6 episodios cada\n\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "🎁  G R A T I S:\n\n"
    "◆ Episodio 1 de CADA dorama — completo, sem cortes\n"
    "◆ Video com personagens falando + narracao por voz\n"
    "◆ Escolha seu idioma e mergulhe agora\n\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "👑  V I P:\n\n"
    "◆ Todos os episodios desbloqueados\n"
    "◆ Zero propaganda\n"
    "◆ Acesso imediato a tudo\n\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "Aperte play... feche os olhos... e deixe minha voz te levar."
)

WELCOME_AUDIO = (
    "Ola... Eu sou a Yuna... "
    "Eu sou a voz que sussurra historias no escuro... "
    "os olhos que te guiam por mundos de paixao... "
    "A partir de agora... suas noites nunca mais serao as mesmas... "
    "Eu narro historias de romance intenso... "
    "com personagens que falam... que se movem... que ganham vida diante dos seus olhos... "
    "Cada episodio e uma experiencia cinematografica completa... "
    "em quatorze idiomas diferentes... do portugues ao japones... "
    "O primeiro episodio de cada dorama e totalmente gratuito... "
    "sem cortes... sem limites... "
    "Aperte play... feche os olhos... e deixe minha voz te levar..."
)

# -- Propagandas --

ADS = [
    {
        "text": "Patrocinador DoramaAI\n\nCrie seu proprio bot de doramas com IA!\nAcesse agora",
        "button_label": "Criar Meu Bot",
        "button_url": "https://t.me/DoramaAIBot",
    },
    {
        "text": (
            f"Voce acabou de ver um episodio incrivel!\n\n"
            f"Quer continuar sem propaganda?\n"
            f"Assine o VIP por apenas R$ {VIP_PRICE_BRL:.2f}/mes e desbloqueie TUDO."
        ),
        "button_label": "Quero o VIP",
        "button_url": None,
        "button_callback": "assinar_vip",
    },
]

# -- Helpers --

def get_voz(ctx: ContextTypes.DEFAULT_TYPE) -> tuple:
    return ctx.user_data.get("voz", VOZ_PADRAO)

def get_voz_label(ctx: ContextTypes.DEFAULT_TYPE) -> str:
    return ctx.user_data.get("voz_label", VOZ_LABEL_PADRAO)

async def gerar_audio(texto: str, voz: tuple) -> bytes | None:
    try:
        lang, tld = voz
        buf = io.BytesIO()
        loop = asyncio.get_event_loop()
        def _gen():
            t = gTTS(text=texto, lang=lang, tld=tld, slow=True)
            t.write_to_fp(buf)
        await loop.run_in_executor(None, _gen)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        logger.error(f"TTS: {e}")
        return None

async def enviar_voz(ctx, chat_id: int, texto: str, voz: tuple):
    audio = await gerar_audio(texto, voz)
    if audio:
        try:
            await ctx.bot.send_voice(
                chat_id=chat_id,
                voice=InputFile(io.BytesIO(audio), filename="narration.mp3"),
            )
        except Exception as e:
            logger.error(f"send_voice: {e}")

async def baixar_foto(url: str) -> bytes | None:
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
            r = await c.get(url)
            r.raise_for_status()
            return r.content
    except Exception as e:
        logger.error(f"foto dl: {e}")
        return None

# ============================================================================
#  D-ID Lip-Sync (Yuna falando com boca mexendo)
# ============================================================================

async def gerar_video_did(texto: str, foto_url: str) -> bytes | None:
    """Gera video com lip-sync usando D-ID API. Yuna falando de verdade."""
    if not DID_API_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            # Criar o video com lip-sync
            resp = await client.post(
                "https://api.d-id.com/talks",
                headers={
                    "Authorization": f"Basic {DID_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "source_url": foto_url,
                    "script": {
                        "type": "text",
                        "input": texto,
                        "provider": {
                            "type": "microsoft",
                            "voice_id": "pt-BR-FranciscaNeural",
                        },
                    },
                    "config": {"fluent": True, "stitch": True},
                },
            )
            if resp.status_code not in (200, 201):
                logger.error(f"D-ID create: {resp.status_code} {resp.text[:200]}")
                return None

            talk_id = resp.json().get("id")
            if not talk_id:
                return None

            # Aguardar processamento
            for _ in range(60):
                await asyncio.sleep(3)
                status_resp = await client.get(
                    f"https://api.d-id.com/talks/{talk_id}",
                    headers={"Authorization": f"Basic {DID_API_KEY}"},
                )
                data = status_resp.json()
                if data.get("status") == "done":
                    video_url = data.get("result_url")
                    if video_url:
                        video_resp = await client.get(video_url)
                        if video_resp.status_code == 200:
                            logger.info(f"D-ID video ok: {len(video_resp.content)//1024}KB")
                            return video_resp.content
                    return None
                elif data.get("status") == "error":
                    logger.error(f"D-ID error: {data}")
                    return None

            logger.error("D-ID timeout")
            return None
    except Exception as e:
        logger.error(f"D-ID error: {e}")
        return None

# ============================================================================
#  TECLADOS INTUITIVOS
# ============================================================================

def teclado_principal(vip: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("🎬 Ver Doramas", callback_data="catalogo")],
        [InlineKeyboardButton("⭐ Destaques", callback_data="destaque"),
         InlineKeyboardButton("📊 Stats", callback_data="stats")],
        [InlineKeyboardButton("🗣️ Mudar Idioma", callback_data="idioma_menu")],
    ]
    if vip:
        rows.append([InlineKeyboardButton("👑 Minha Area VIP", callback_data="area_vip")])
    else:
        rows.append([
            InlineKeyboardButton("▶️ Assistir Gratis", callback_data="catalogo"),
            InlineKeyboardButton("👑 Ser VIP", callback_data="assinar_vip"),
        ])
    rows.append([InlineKeyboardButton("❓ Ajuda", callback_data="ajuda")])
    return InlineKeyboardMarkup(rows)

def ad_keyboard(ad: dict) -> InlineKeyboardMarkup:
    rows = []
    if ad.get("button_url"):
        rows.append([InlineKeyboardButton(ad["button_label"], url=ad["button_url"])])
    elif ad.get("button_callback"):
        rows.append([InlineKeyboardButton(ad["button_label"], callback_data=ad["button_callback"])])
    rows.append([InlineKeyboardButton("⏭️ Pular propaganda", callback_data="skip_ad")])
    return InlineKeyboardMarkup(rows)

def teclado_vip_upsell(drama_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👑 QUERO O VIP!", callback_data="assinar_vip")],
        [InlineKeyboardButton("📋 Mais Episodios", callback_data=f"eps_{drama_id}")],
        [InlineKeyboardButton("🏠 Menu", callback_data="menu")],
    ])

# ============================================================================
#  HANDLERS
# ============================================================================

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user    = update.effective_user
    chat_id = update.effective_chat.id

    registrar_local(user)
    vip = is_vip_local(str(user.id))
    voz = get_voz(ctx)

    # Tentar gerar video da Yuna com lip-sync (D-ID)
    if DID_API_KEY:
        aviso = await ctx.bot.send_message(
            chat_id=chat_id,
            text="🎬 Yuna esta se preparando para falar com voce... Aguarde!",
        )
        video_bytes = await gerar_video_did(WELCOME_AUDIO, YUNA_PHOTO)
        try:
            await aviso.delete()
        except Exception:
            pass
        if video_bytes:
            await ctx.bot.send_video(
                chat_id=chat_id,
                video=InputFile(io.BytesIO(video_bytes), filename="yuna_welcome.mp4"),
                caption=WELCOME_CAPTION,
                supports_streaming=True,
            )
        else:
            # Fallback: foto + audio separados
            foto = await baixar_foto(YUNA_PHOTO)
            if foto:
                await ctx.bot.send_photo(
                    chat_id=chat_id,
                    photo=InputFile(io.BytesIO(foto), filename="yuna.jpg"),
                    caption=WELCOME_CAPTION,
                )
            await enviar_voz(ctx, chat_id, WELCOME_AUDIO, voz)
    else:
        # Sem D-ID: gerar video Ken Burns com imagens da Yuna + voz integrada
        if VIDEO_DISPONIVEL:
            aviso = await ctx.bot.send_message(
                chat_id=chat_id,
                text="🎬 Yuna esta preparando sua apresentacao... Aguarde!",
            )
            try:
                video_bytes = await gerar_video(
                    drama_id=1,
                    titulo_drama="DoramaAI",
                    ep_numero=0,
                    titulo_ep="Bem-vindo ao DoramaAI",
                    sinopse=WELCOME_AUDIO,
                    voz=voz,
                )
                if video_bytes:
                    await ctx.bot.send_video(
                        chat_id=chat_id,
                        video=InputFile(io.BytesIO(video_bytes), filename="yuna_welcome.mp4"),
                        caption=WELCOME_CAPTION,
                        supports_streaming=True,
                    )
                else:
                    foto = await baixar_foto(YUNA_PHOTO)
                    if foto:
                        await ctx.bot.send_photo(
                            chat_id=chat_id,
                            photo=InputFile(io.BytesIO(foto), filename="yuna.jpg"),
                            caption=WELCOME_CAPTION,
                        )
                    await enviar_voz(ctx, chat_id, WELCOME_AUDIO, voz)
            except Exception as e:
                logger.error(f"welcome video: {e}")
            finally:
                try:
                    await aviso.delete()
                except Exception:
                    pass
        else:
            foto = await baixar_foto(YUNA_PHOTO)
            if foto:
                await ctx.bot.send_photo(
                    chat_id=chat_id,
                    photo=InputFile(io.BytesIO(foto), filename="yuna.jpg"),
                    caption=WELCOME_CAPTION,
                )
            await enviar_voz(ctx, chat_id, WELCOME_AUDIO, voz)

    voz_label = get_voz_label(ctx)
    display_voz = VOZES_DISPLAY.get(voz_label, voz_label)
    if vip:
        status = (
            f"👑 {user.first_name}, voce e VIP!\n"
            "Todos os episodios desbloqueados. Sem propaganda.\n"
            "Sua experiencia exclusiva comeca agora."
        )
    else:
        status = (
            f"Ola, {user.first_name}!\n\n"
            "🎁 Seu acesso gratuito inclui:\n"
            "◆ Episodio 1 de cada dorama — completo\n"
            "◆ Video com personagens falando + voz\n"
            "◆ Escolha entre 14 idiomas\n\n"
            "👑 Quer tudo? Assine o VIP e desbloqueie\n"
            "todos os episodios sem propaganda."
        )
    await update.message.reply_text(
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"✦ D O R A M A  A I ✦\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{status}\n\n"
        f"🗣️ Voz atual: {display_voz}\n\n"
        f"Escolha uma opcao abaixo:",
        reply_markup=teclado_principal(vip),
    )

async def menu_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    vip = is_vip_local(str(q.from_user.id))
    voz_label = get_voz_label(ctx)
    display_voz = VOZES_DISPLAY.get(voz_label, voz_label)
    await q.edit_message_text(
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"✦ D O R A M A  A I ✦\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🗣️ Voz atual: {display_voz}\n\n"
        f"Escolha uma opcao abaixo:",
        reply_markup=teclado_principal(vip),
    )

async def ajuda_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(
        "❓ Como funciona o DoramaAI:\n\n"
        "1. Escolha um dorama no catalogo\n"
        "2. Assista o Episodio 1 GRATIS (video completo com voz)\n"
        "3. Ep 2-3 sao gratis com propaganda\n"
        "4. Ep 4+ sao exclusivos VIP\n\n"
        "Cada episodio gera um VIDEO com:\n"
        "- Imagens em movimento (efeito cinematografico)\n"
        "- Narracao por voz suave\n"
        "- Historia de romance intenso\n\n"
        "Voce pode mudar o idioma da voz a qualquer momento!\n"
        f"👑 VIP: R$ {VIP_PRICE_BRL:.2f}/mes - tudo liberado, zero propaganda.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Ver Doramas", callback_data="catalogo")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu")],
        ]),
    )

# -- Idioma --

async def idioma_menu_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    atual = get_voz_label(ctx)
    rows = []
    for i, (label, _) in enumerate(VOZES_LIST):
        display = VOZES_DISPLAY.get(label, label)
        check = " ✅" if label == atual else ""
        rows.append([InlineKeyboardButton(f"{display}{check}", callback_data=f"setvoz_{i}")])
    rows.append([InlineKeyboardButton("🏠 Menu", callback_data="menu")])
    display_atual = VOZES_DISPLAY.get(atual, atual)
    await q.edit_message_text(
        f"🗣️ Escolha o idioma da narracao:\n\nAtual: {display_atual}",
        reply_markup=InlineKeyboardMarkup(rows),
    )

async def setvoz_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    idx = int(q.data.replace("setvoz_", ""))
    label, voz = VOZES_LIST[idx]
    ctx.user_data["voz"] = voz
    ctx.user_data["voz_label"] = label
    display = VOZES_DISPLAY.get(label, label)
    await q.answer(f"✅ {display} selecionado!", show_alert=True)

    demo = DEMOS_VOZ.get(label, "Welcome to DoramaAI!")
    await enviar_voz(ctx, q.message.chat_id, demo, voz)

    await q.edit_message_text(
        f"✅ Voz: {display}\n\nOuca a demo acima!",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🎬 Ver Doramas", callback_data="catalogo")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu")],
        ]),
    )

# -- Catalogo --

async def catalogo_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rows = []
    for d in DRAMAS:
        icon = {"ongoing": "🔥", "completed": "✅", "upcoming": "🔜"}.get(d.get("status", ""), "")
        rows.append([InlineKeyboardButton(f"{icon} {d['title']} — {d['genre']}", callback_data=f"drama_{d['id']}")])
    rows.append([InlineKeyboardButton("🏠 Menu", callback_data="menu")])
    await q.edit_message_text(
        "🎬 Catalogo DoramaAI\n\n🎁 Ep 1 de cada dorama: GRATIS com video!\nEscolha:",
        reply_markup=InlineKeyboardMarkup(rows),
    )

# -- Detalhe dorama --

async def drama_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    drama_id = int(q.data.split("_")[1])
    drama = get_drama(drama_id)
    if not drama:
        await q.edit_message_text("❌ Dorama nao encontrado.")
        return

    if drama.get("coverImageUrl"):
        foto = await baixar_foto(drama["coverImageUrl"])
        if foto:
            try:
                await ctx.bot.send_photo(
                    chat_id=q.message.chat_id,
                    photo=InputFile(io.BytesIO(foto), filename="cover.jpg"),
                )
            except Exception as e:
                logger.error(f"cover: {e}")

    st = {"ongoing": "🔥 Em andamento", "completed": "✅ Completo", "upcoming": "🔜 Em breve"}
    txt = (
        f"🎬 {drama['title']}\n\n"
        f"🎭 {drama.get('genre','')}\n"
        f"📺 {st.get(drama.get('status',''), '')}\n"
        f"🎞️ {drama.get('episodeCount',0)} episodios\n\n"
        f"📖 Sinopse:\n{drama.get('synopsis','')}\n\n"
        f"🎁 Episodio 1 GRATIS — com video + narracao!"
    )

    await q.edit_message_text(txt,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("▶️ Ver Episodios", callback_data=f"eps_{drama_id}")],
            [InlineKeyboardButton("🔙 Catalogo", callback_data="catalogo")],
        ]))

# -- Episodios --

async def episodios_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    drama_id = int(q.data.split("_")[1])
    user_vip = is_vip_local(str(q.from_user.id))
    drama = get_drama(drama_id)
    episodes = get_episodes(drama_id)

    if not episodes:
        await q.edit_message_text("📭 Nenhum episodio.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙", callback_data=f"drama_{drama_id}")]]))
        return

    titulo = drama["title"] if drama else "Dorama"
    voz_label = get_voz_label(ctx)
    display_voz = VOZES_DISPLAY.get(voz_label, voz_label)
    txt = f"📋 {titulo}\n🗣️ {display_voz}\n\n🎁 Ep 1: GRATIS!\n"
    if not user_vip:
        txt += "▶️ Ep 2-3: gratis com propaganda\n👑 Ep 4+: VIP\n"

    rows = []
    for ep in episodes:
        n = ep.get("episodeNumber", 0)
        if n == 1:
            rows.append([InlineKeyboardButton(f"🎁 Ep {n}: {ep['title']} — GRATIS", callback_data=f"ep_{ep['id']}")])
        elif ep.get("isVip") and not user_vip:
            rows.append([InlineKeyboardButton(f"🔒 Ep {n}: {ep['title']} — VIP", callback_data=f"ep_{ep['id']}")])
        else:
            rows.append([InlineKeyboardButton(f"▶️ Ep {n}: {ep['title']}", callback_data=f"ep_{ep['id']}")])

    rows.append([InlineKeyboardButton("🔙 Dorama", callback_data=f"drama_{drama_id}")])
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(rows))

# -- Episodio individual --

async def episodio_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ep_id = int(q.data.split("_")[1])
    episode = get_episode(ep_id)
    user_vip = is_vip_local(str(q.from_user.id))

    if not episode:
        await q.edit_message_text("❌ Episodio nao encontrado.")
        return

    n = episode.get("episodeNumber", 0)
    is_pilot = (n == 1)
    is_locked = episode.get("isVip") and not user_vip

    if is_locked and not is_pilot:
        await q.edit_message_text(
            f"🔒 Conteudo VIP\n\n"
            f"{episode['title']} e exclusivo VIP.\n"
            f"Assine por R$ {VIP_PRICE_BRL:.2f}/mes!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("👑 Assinar VIP", callback_data="assinar_vip")],
                [InlineKeyboardButton("🎁 Ver Ep 1 Gratis", callback_data=f"eps_{episode['dramaId']}")],
                [InlineKeyboardButton("🔙 Voltar", callback_data=f"eps_{episode['dramaId']}")],
            ]),
        )
        return

    if not user_vip and not is_pilot and not episode.get("isVip"):
        ad = random.choice(ADS)
        ctx.user_data["pending_ep"] = ep_id
        await q.edit_message_text(
            f"📢 Patrocinador\n\n{ad['text']}\n\nSeu episodio carrega em seguida...",
            reply_markup=ad_keyboard(ad),
        )
        return

    await _mostrar_episodio(q, ctx, episode, user_vip, is_pilot)

async def skip_ad_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer("Propaganda encerrada!")
    ep_id = ctx.user_data.get("pending_ep")
    if not ep_id:
        await q.edit_message_text("❌ Use /start."); return
    episode = get_episode(ep_id)
    user_vip = is_vip_local(str(q.from_user.id))
    if not episode:
        await q.edit_message_text("❌ Episodio nao encontrado."); return
    await _mostrar_episodio(q, ctx, episode, user_vip, False)

async def _mostrar_episodio(q, ctx, episode: dict, vip: bool, is_pilot: bool):
    """Envia video com lip-sync D-ID (Yuna narrando com boca mexendo). Fallback: Ken Burns."""
    chat_id   = q.message.chat_id
    voz       = get_voz(ctx)
    voz_label = get_voz_label(ctx)
    display_voz = VOZES_DISPLAY.get(voz_label, voz_label)
    drama_id  = episode.get("dramaId", 1)
    n         = episode.get("episodeNumber", 0)
    sinopse   = episode.get("synopsis", "")

    # Texto para narracao
    texto_narrado = f"{episode['title']}... {sinopse}"

    aviso = await ctx.bot.send_message(
        chat_id=chat_id,
        text="🎬 Gerando seu video com IA...\nYuna esta narrando sua historia. Aguarde!",
    )

    video_bytes = None
    video_enviado = False

    try:
        # 1. Tentar D-ID lip-sync (Yuna falando com boca mexendo)
        if DID_API_KEY:
            thumb_url = episode.get("thumbnailUrl", YUNA_PHOTO)
            video_bytes = await gerar_video_did(texto_narrado, thumb_url)
            if video_bytes:
                await ctx.bot.send_video(
                    chat_id=chat_id,
                    video=InputFile(io.BytesIO(video_bytes), filename="dorama_ep.mp4"),
                    caption=(
                        f"🎬 Ep {n}: {episode['title']}\n"
                        f"🗣️ {display_voz}\n"
                        f"⏱️ {episode.get('duration','?')} min\n"
                        "🤖 Gerado por IA com lip-sync"
                    ),
                    supports_streaming=True,
                )
                video_enviado = True

        # 2. Fallback: Ken Burns (imagens em movimento + voz integrada no MP4)
        if not video_enviado and VIDEO_DISPONIVEL:
            drama = get_drama(drama_id)
            drama_title = drama["title"] if drama else "DoramaAI"
            video_bytes = await gerar_video(
                drama_id=drama_id,
                titulo_drama=drama_title,
                ep_numero=n,
                titulo_ep=episode["title"],
                sinopse=sinopse,
                voz=voz,
            )
            if video_bytes:
                await ctx.bot.send_video(
                    chat_id=chat_id,
                    video=InputFile(io.BytesIO(video_bytes), filename="dorama_ep.mp4"),
                    caption=(
                        f"🎬 Ep {n}: {episode['title']}\n"
                        f"🗣️ {display_voz}\n"
                        f"⏱️ {episode.get('duration','?')} min\n"
                        "🤖 Gerado por IA"
                    ),
                    supports_streaming=True,
                )
                video_enviado = True

        # 3. Fallback final: foto + audio separados
        if not video_enviado:
            thumb = episode.get("thumbnailUrl")
            if thumb:
                foto = await baixar_foto(thumb)
                if foto:
                    await ctx.bot.send_photo(
                        chat_id=chat_id,
                        photo=InputFile(io.BytesIO(foto), filename="ep.jpg"),
                        caption=f"🎬 Ep {n}: {episode['title']}",
                    )
            await enviar_voz(ctx, chat_id, f"Episodio {n}... {texto_narrado}", voz)

    except Exception as e:
        logger.error(f"video send: {e}")
    finally:
        try:
            await aviso.delete()
        except Exception:
            pass

    # Texto com sinopse + navegacao
    txt = (
        f"🎬 Ep {n}: {episode['title']}\n\n"
        f"⏱️ {episode.get('duration','?')} min\n"
        f"🗣️ {display_voz}\n\n"
        f"📖 {sinopse[:300]}...\n"
    )
    if not vip and not is_pilot:
        txt += "\n📢 Episodio com propaganda."

    nav_rows = [
        [InlineKeyboardButton("🗣️ Mudar Voz", callback_data="idioma_menu")],
        [InlineKeyboardButton("📋 Episodios", callback_data=f"eps_{drama_id}")],
        [InlineKeyboardButton("🏠 Menu", callback_data="menu")],
    ]
    await q.edit_message_text(txt, disable_web_page_preview=False,
                              reply_markup=InlineKeyboardMarkup(nav_rows))

    # Upsell VIP
    if is_pilot and not vip:
        drama = get_drama(drama_id)
        total_eps = drama.get("episodeCount", 6) if drama else 6
        await ctx.bot.send_message(
            chat_id=chat_id,
            text=(
                f"🔥 Gostou? Foram so os primeiros minutos!\n\n"
                f"Ainda faltam {total_eps - 1} episodios de romance intenso.\n\n"
                "👑 VIP = tudo liberado:\n"
                "- Videos com imagens em movimento + voz\n"
                "- 14 idiomas\n"
                "- Zero propaganda\n\n"
                f"💰 R$ {VIP_PRICE_BRL:.2f}/mes"
            ),
            reply_markup=teclado_vip_upsell(drama_id),
        )

# -- Destaque --

async def destaque_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    featured = [d for d in DRAMAS if d["status"] == "ongoing"][:3]
    completed = [d for d in DRAMAS if d["status"] == "completed"][:3]
    txt = "⭐ Destaques\n\n"
    rows = []
    for d in featured:
        txt += f"🔥 {d['title']} — {d.get('genre','')}\n"
        rows.append([InlineKeyboardButton(f"🔥 {d['title']}", callback_data=f"drama_{d['id']}")])
    for d in completed:
        txt += f"✅ {d['title']}\n"
        rows.append([InlineKeyboardButton(f"✅ {d['title']}", callback_data=f"drama_{d['id']}")])
    rows.append([InlineKeyboardButton("🏠 Menu", callback_data="menu")])
    await q.edit_message_text(txt, reply_markup=InlineKeyboardMarkup(rows))

# -- Stats --

async def stats_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(
        f"📊 DoramaAI Stats\n\n"
        f"🎬 {len(DRAMAS)} doramas\n"
        f"🎞️ {sum(len(e) for e in EPISODES_DB.values())} episodios\n"
        f"👥 {len(SUBSCRIBERS)} usuarios\n"
        f"👑 {sum(1 for s in SUBSCRIBERS.values() if s.get('isVip'))} VIPs\n",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Menu", callback_data="menu")]]),
    )

# -- VIP --

async def assinar_vip_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    txt = (
        "👑 Assinatura VIP\n\n"
        "O que voce ganha:\n"
        "🎬 Todos os episodios\n"
        "🎥 Videos com imagens em movimento + voz\n"
        "🗣️ 14 idiomas\n"
        "🚫 Zero propaganda\n\n"
        f"💰 R$ {VIP_PRICE_BRL:.2f}/mes ou {VIP_PRICE_TON:.1f} TON\n\n"
    )
    if PIX_KEY:
        txt += f"📲 PIX: {PIX_KEY}\n\n"
    if TONCOIN_ADDRESS:
        txt += f"💎 Toncoin: {TONCOIN_ADDRESS}\n\n"
    txt += "📩 Envie o comprovante aqui (foto ou texto).\n✅ VIP em ate 30 min!"
    await q.edit_message_text(txt,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Menu", callback_data="menu")]]))

async def area_vip_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_vip_local(str(q.from_user.id)):
        await q.edit_message_text("🔒 Area VIP exclusiva.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("👑 Ser VIP", callback_data="assinar_vip")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu")],
            ]))
        return
    rows = [[InlineKeyboardButton(f"🎬 {d['title']}", callback_data=f"drama_{d['id']}")] for d in DRAMAS]
    rows.append([InlineKeyboardButton("🏠 Menu", callback_data="menu")])
    await q.edit_message_text("👑 Area VIP — Acesso Total\n", reply_markup=InlineKeyboardMarkup(rows))

# -- Comprovantes --

async def comprovante_texto(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if is_vip_local(str(user.id)):
        await update.message.reply_text("👑 Voce ja e VIP!"); return
    try:
        await ctx.bot.send_message(ADMIN_ID,
            f"💰 Comprovante de {user.first_name} (@{user.username or '-'}) ID: {user.id}\n/setvip {user.id} true")
    except Exception as e:
        logger.error(e)
    await update.message.reply_text("✅ Comprovante recebido! VIP em ate 30 min.")

async def comprovante_foto(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    try:
        await ctx.bot.forward_message(ADMIN_ID, update.effective_chat.id, update.message.message_id)
        await ctx.bot.send_message(ADMIN_ID,
            f"💰 Comprovante de {user.first_name} (@{user.username or '-'}) ID: {user.id}\n/setvip {user.id} true")
    except Exception as e:
        logger.error(e)
    await update.message.reply_text("✅ Comprovante recebido! VIP em ate 30 min.")

# -- Admin --

def admin_only(fn):
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if update.effective_user.id != ADMIN_ID:
            await update.message.reply_text("🚫 Admin apenas."); return
        return await fn(update, ctx)
    return wrapper

@admin_only
async def cmd_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Uso: /broadcast <msg>"); return
    msg = " ".join(ctx.args)
    ok = fail = 0
    for uid in SUBSCRIBERS:
        try:
            await ctx.bot.send_message(int(uid), f"📢 DoramaAI:\n\n{msg}")
            ok += 1
        except Exception:
            fail += 1
    await update.message.reply_text(f"✅ {ok} enviados, {fail} falhas.")

@admin_only
async def cmd_setvip(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text("Uso: /setvip <id> <true/false>"); return
    tid = ctx.args[0]
    ativo = ctx.args[1].lower() in ("true","1","sim","yes")
    if tid not in SUBSCRIBERS:
        SUBSCRIBERS[tid] = {"telegramId": tid, "username": "", "firstName": "", "isVip": False, "vipExpiresAt": None}
    exp = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat() if ativo else None
    SUBSCRIBERS[tid]["isVip"] = ativo
    SUBSCRIBERS[tid]["vipExpiresAt"] = exp
    _save_subscribers(SUBSCRIBERS)
    await update.message.reply_text(f"{'✅ VIP ativado' if ativo else '❌ VIP removido'} para {tid}.")
    try:
        await ctx.bot.send_message(int(tid),
            "👑 Seu VIP foi ativado! 30 dias de acesso total. Use /start." if ativo
            else "VIP encerrado. Use /start para renovar.")
    except Exception:
        pass

@admin_only
async def cmd_setpix(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args: await update.message.reply_text("Uso: /setpix <chave>"); return
    global PIX_KEY
    PIX_KEY = " ".join(ctx.args)
    await update.message.reply_text(f"✅ PIX: {PIX_KEY}")

@admin_only
async def cmd_settoncoin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args: await update.message.reply_text("Uso: /settoncoin <endereco>"); return
    global TONCOIN_ADDRESS
    TONCOIN_ADDRESS = " ".join(ctx.args)
    await update.message.reply_text(f"✅ Toncoin: {TONCOIN_ADDRESS}")

@admin_only
async def cmd_addad(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(ctx.args)
    parts = [p.strip() for p in raw.split("|")]
    ADS.append({"text": parts[0], "button_label": parts[2] if len(parts) > 2 else "Saiba Mais", "button_url": parts[1] if len(parts) > 1 else None})
    await update.message.reply_text(f"✅ Propaganda adicionada! Total: {len(ADS)}")

@admin_only
async def cmd_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"📊 Admin Stats\n🎬 {len(DRAMAS)} doramas\n🎞️ {sum(len(e) for e in EPISODES_DB.values())} eps\n"
        f"👥 {len(SUBSCRIBERS)} usuarios\n👑 {sum(1 for s in SUBSCRIBERS.values() if s.get('isVip'))} VIPs")

@admin_only
async def cmd_adminhelp(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Comandos Admin:\n/broadcast <msg>\n/setvip <id> <true/false>\n"
        "/setpix <chave>\n/settoncoin <end>\n/addad <texto>|<url>|<label>\n/stats\n/adminhelp")

# ============================================================================
#  MAIN
# ============================================================================

def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN nao definido.")
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("setvip", cmd_setvip))
    app.add_handler(CommandHandler("setpix", cmd_setpix))
    app.add_handler(CommandHandler("settoncoin", cmd_settoncoin))
    app.add_handler(CommandHandler("addad", cmd_addad))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("adminhelp", cmd_adminhelp))

    app.add_handler(CallbackQueryHandler(menu_cb, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(catalogo_cb, pattern="^catalogo$"))
    app.add_handler(CallbackQueryHandler(destaque_cb, pattern="^destaque$"))
    app.add_handler(CallbackQueryHandler(stats_cb, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(assinar_vip_cb, pattern="^assinar_vip$"))
    app.add_handler(CallbackQueryHandler(area_vip_cb, pattern="^area_vip$"))
    app.add_handler(CallbackQueryHandler(skip_ad_cb, pattern="^skip_ad$"))
    app.add_handler(CallbackQueryHandler(idioma_menu_cb, pattern="^idioma_menu$"))
    app.add_handler(CallbackQueryHandler(setvoz_cb, pattern=r"^setvoz_\d+$"))
    app.add_handler(CallbackQueryHandler(drama_cb, pattern=r"^drama_\d+$"))
    app.add_handler(CallbackQueryHandler(episodios_cb, pattern=r"^eps_\d+$"))
    app.add_handler(CallbackQueryHandler(episodio_cb, pattern=r"^ep_\d+$"))
    app.add_handler(CallbackQueryHandler(ajuda_cb, pattern="^ajuda$"))

    app.add_handler(MessageHandler(filters.PHOTO, comprovante_foto))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, comprovante_texto))

    logger.info("🤖 DoramaAI Bot rodando!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
