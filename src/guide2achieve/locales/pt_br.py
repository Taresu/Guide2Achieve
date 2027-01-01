"""User-facing text in Brazilian Portuguese (pt-BR)."""

TIER_LABELS = {"BRONZE": "Bronze", "SILVER": "Prata", "GOLD": "Ouro", "PLATINUM": "Platina"}
BAND_LABELS = {"LEGENDARY": "Lendária", "ULTRA_RARE": "Ultra rara", "VERY_RARE": "Muito rara",
               "RARE": "Rara", "UNCOMMON": "Incomum", "COMMON": "Comum", "VERY_COMMON": "Muito comum",
               "NEAR_UNIVERSAL": "Quase universal"}
RARITY_ALL = "Todas as raridades"
RARITY_UNKNOWN = "Raridade desconhecida"
RARITY_EXPLANATION = "Raridade baseada no percentual global de jogadores que desbloquearam a conquista na Steam."

PLATINUM_TITLE = "PLATINA"
PLATINUM_COUNT = "{n}/{n} conquistas"
PLATINUM_RARITY = "Você está entre os {pct} que completaram"
SUMMARY_TITLE = "+{n} troféus"
PLATINUM_CLOSE_HINT = "Segure B / ○ ou Esc para fechar"
PLATINUM_WON = "Conquistada em {date}"
PLATINUM_REPLAY = "Rever a Platina"
JOURNEY_PLAYED = "de jogo"
JOURNEY_DAYS = ("dia de jornada", "dias de jornada")
JOURNEY_OPENED = ("vez aberto", "vezes aberto")
JOURNEY_RAREST = "Suas conquistas mais raras"
JOURNEY_FIRST = "Primeira: {name} · {date}"
JOURNEY_LAST = "Última: {name} · {date}"
DETAIL_SEP = " · "

APP_NAME = "Guide2Achieve"
MENU_NOTIFICATIONS = "Notificações ativas"
MENU_SOUND = "Som"
MENU_VIBRATION = "Vibrar o controle"
MENU_CLICK_DETAILS = "Clicar na notificação mostra os detalhes"
MENU_PLATINUM_SURPRISE = "Mostrar a Platina ao abrir um jogo completo"
MENU_TEST = "Testar troféus"
MENU_AUTOSTART = "Iniciar com o sistema"
MENU_QUIT = "Sair"
TRAY_TOOLTIP = "Guide2Achieve — acompanhando suas conquistas"

STEAM_NOT_FOUND_TITLE = "Steam não encontrada"
STEAM_NOT_FOUND = (
    "Não encontrei a instalação da Steam ou um usuário logado neste computador.\n"
    "Abra a Steam, faça login uma vez e tente de novo."
)

FIRST_RUN_TITLE = "Bem-vindo ao Guide2Achieve"
FIRST_RUN = (
    "O Guide2Achieve mostra seus troféus por cima do jogo, em tela cheia ou em janela.\n\n"
    "Para não ver duas notificações por conquista, você pode desativar o aviso de conquistas "
    "da Steam nas configurações de notificação dela.\n\n"
    "O app fica no ícone da bandeja do sistema."
)
FIRST_RUN_TRAY_WINDOWS = ("No Windows, o ícone pode ficar escondido na seta ^ ao lado do relógio. "
                          "Arraste-o para a barra de tarefas para mantê-lo sempre visível.")
TRAY_RUNNING = "O Guide2Achieve está rodando. O ícone de troféu fica na bandeja, ao lado do relógio; se não estiver à vista, clique na seta ^."

DEMO_TROPHY_TITLE = "Primeiro troféu"
DEMO_PLATINUM_GAME = "Guide2Achieve"
DEMO_PLATINUM_DETAIL = "42/42 conquistas · Você está entre os 4,1% que completaram"

ALREADY_RUNNING = "O Guide2Achieve já está rodando. Procure o ícone de troféu na bandeja do sistema."

FILTER_LABELS = {"ALL": "Todas", "PENDING": "Pendentes", "UNLOCKED": "Obtidas", "HIDDEN": "Secretas"}
SORT_LABELS = {"DEFAULT": "Padrão", "RARITY": "Raridade", "DATE": "Data", "NAME": "Nome"}
UNLOCKED_ON = "Obtida em {date}"
UNLOCKED_NO_DATE = "Obtida"
RECENT_TITLE = "Obtidas recentemente"
NEW_BADGE = "NOVA"
AGO_NOW = "Agora mesmo"
AGO_MINUTES = "Há {n} min"
AGO_HOURS = "Há {n} h"
AGO_DAYS = "Há {n} d"

PANEL_LAST_GAME = "Último jogo: {game}"
PANEL_PROGRESS = "{unlocked}/{total} · {pct}%"
PANEL_SORT = "Ordenar: {label}"
PANEL_SEARCH = "Buscar conquista…"
PANEL_SECRET = "Confirme para revelar por 5 segundos"
SECRET_NAME = "Conquista secreta"
PANEL_FOOTER = "▼ Confirmar   ▶ Voltar   ◀ Ordenar   ▲ Revelar secretas   LB/RB Filtros"
PANEL_NO_GAME = "Nenhum jogo com conquistas encontrado ainda."

MENU_OPEN_PANEL = "Abrir painel"
MENU_RECORD_COMBO = "Gravar atalho do controle…"
COMBO_TITLE = "Atalho do controle"
COMBO_PROMPT = "Segure no controle a combinação que vai abrir o painel (2 a 4 botões) e solte."
COMBO_DONE = "Atalho gravado"
COMBO_TIMEOUT = "Nenhuma combinação detectada"


SORT_ASC = "Crescente"
SORT_DESC = "Decrescente"
PANEL_FOOTER_2 = "Start Inverter ordem   ·   F2 inverte no teclado"

MENU_PAUSE_GAME = "Pausar o jogo ao abrir o painel"

MENU_RESTART = "Reiniciar"

BAR_TOOLTIP = "{tier}: {got} de {total} ({pct}%)"

GUIDE_STEAM = "Guias da Steam"
GUIDE_YOUTUBE = "Vídeo no YouTube"
GUIDE_WEB = "Buscar na web"
CARD_CLOSE = "Fechar"
CARD_HINT = "D-pad / setas: escolher  ·  botão de baixo / Enter: abrir  ·  botão da direita / Esc: fechar"
CARD_HOW = "Como conseguir"

OPEN_SALA = "🏆 Sala de Troféus"

SALA_TITLE = "Sala de Troféus"
MISSING_TABS = {"pending": "Pendentes", "all": "Todas", "unlocked": "Obtidas"}
MISSING_SORTS = {"percent": "% global", "name": "Nome", "game": "Jogo", "date": "Data"}
MISSING_MODES = {"list": "Lista", "compact": "Compacto"}
MISSING_COUNT = "{n} conquistas"

OV_LEVEL = "Nível {level}"
OV_LEVEL_NEXT = "{pct}% para o nível {next}"
NEXT_HIDE_TIP = "Ocultar este jogo da lista"
OV_CONTINUE = "Continue jogando"
OV_REACH = "Platinas ao alcance"
OV_RECENT = "Obtidas recentemente"
OV_NEXT_UP = "As mais comuns que ainda faltam"
OV_MISSING_ONE = "Falta 1"
OV_MISSING = "Faltam {n}"
OV_HARDEST = "A mais difícil: {pct}"
OV_PLAYED = "Jogado em {date}"
OV_SUMMARY = "Conquistas nos últimos 30 dias: {recent} · Jogos em andamento: {games}"
OV_RAREST = "Suas conquistas mais raras"
OV_SEE_ALL = "Ver tudo"
OV_TIER_TIP = "Ver seus troféus de {tier}"
TROPHIES_TITLE = "{tier} · {n} troféus · {games} jogos"
TROPHIES_EMPTY = "Nenhum troféu aqui ainda."
TROPHIES_ORDERS = {"count": "Mais troféus", "name": "Jogo", "date": "Mais recentes"}
CARD_MINUS = "−1"
CARD_PLUS = "+1"
CARD_COUNT = "Sua contagem"
CARD_TARGET = "Meta"
PROGRESS_MANUAL_MARK = "✎"
PROGRESS_MANUAL_HINT = "contado por você"
PROGRESS_UNKNOWN_HELP_NOCOUNT = (
    "A Steam e o jogo não informam este progresso enquanto você joga. A meta vem da descrição."
)
PROGRESS_UNKNOWN_HELP = (
    "A Steam e o jogo não informam este progresso enquanto você joga. "
    "A meta vem da descrição; faça sua própria contagem com −1 / +1."
)
NEXT_BY_GAME = "Por jogo"
NEXT_OVERALL = "Mais fáceis no geral"
SALA_SECRET = "Clique para revelar até fechar o aplicativo"
SALA_SECRET_UNKNOWN = "A Steam não divulga a descrição desta conquista secreta."
SALA_REVEAL_SECRETS = "Revelar secretas"
SALA_HIDE_SECRETS = "Esconder secretas"
NEXT_STARTED_ONLY = "Só jogos que já comecei"
NEXT_EMPTY = "Nada por aqui — jogue um pouco e volte!"
GAMES_SORTS = {"percent": "% concluída", "name": "Nome", "playtime": "Tempo jogado", "last": "Último jogado"}
GAMES_FILTERS = {"all": "Todos", "with": "Com conquistas", "complete": "Completos", "in_progress": "Em andamento", "not_started": "Não iniciados"}

SALA_SECTIONS = ["Visão geral", "Recentes", "O que desbloquear a seguir", "Todas as conquistas que faltam", "Meus jogos", "Amigos", "Comparar"]
SALA_SYNCING = "Sincronizando {done}/{total} jogos…"
SALA_SYNC_DONE = "Biblioteca atualizada"
SALA_REFRESH = "Atualizar"
KEY_TITLE = "Conecte sua biblioteca da Steam"
KEY_STEPS = (
    "<div>"
    "<p style='margin:0 0 12px 0; line-height:140%'><b>1.</b> Abra <a href=\"https://steamcommunity.com/dev/apikey\" style=\"color:#9fb4ff\">"
    "steamcommunity.com/dev/apikey</a>. A conta precisa ter pelo menos US$ 5 gastos na Steam.</p>"
    "<p style='margin:0 0 12px 0; line-height:140%'><b>2.</b> Em <b>Domain Name</b>, escreva <b>localhost</b> e gere a chave.</p>"
    "<p style='margin:0; line-height:140%'><b>3.</b> Cole a chave abaixo. Ela fica neste computador e é enviada à Steam Web API para ler seu perfil, jogos e conquistas.</p>"
    "<p>Os termos da Steam restringem o compartilhamento de chaves. Ainda não confirmamos com a Valve se é permitido usar sua chave neste aplicativo.</p>"
    "<p><a href=\"https://github.com/Taresu/Guide2Achieve/blob/main/PRIVACY.md\" style=\"color:#9fb4ff\">Aviso de privacidade</a></p>"
    "</div>"
)
KEY_PLACEHOLDER = "Cole aqui a chave da Steam Web API"
KEY_VALIDATE = "Validar"
KEY_SKIP = "Agora não"
KEY_REMOVE = "Remover chave"
KEY_CHECKING = "Validando…"
KEY_INVALID = "Chave inválida. Confira se copiou a chave inteira."
PROFILE_PRIVATE = ("Seu perfil está com os detalhes de jogo privados. Na Steam: Perfil → Editar perfil → Privacidade → "
                   "\"Detalhes dos jogos\" = Público. Enquanto isso, mostramos os jogos deste computador.")
KEY_NETWORK = "Não foi possível falar com a Steam agora. Tente de novo em instantes."
KEY_MISSING_BANNER = "Usando dados locais e em cache. Adicione uma chave da Steam Web API para buscar sua biblioteca e conquistas."
MENU_SALA = "Sala de Troféus"
MENU_KEY = "Chave da Steam…"
MENU_PRIVACY = "Aviso de privacidade…"
MENU_CLEAR_DATA = "Remover dados locais…"
PRIVACY_NOTICE_TITLE = "Privacidade e dados"
PRIVACY_FIRST_RUN = ("O Guide2Achieve lê dados da Steam neste computador e armazena dados locais de jogos e conquistas. "
                     "Ele acessa a Steam para dados públicos e o GitHub para atualizações quando disponíveis. "
                     "A chave da Steam Web API é opcional. Consulte Aviso de privacidade no menu para detalhes e exclusão.")
PRIVACY_CLEAR_TITLE = "Remover dados locais"
PRIVACY_CLEAR_CONFIRM = ("Fechar agora e remover a chave da Steam salva, suas contagens manuais de conquistas e todo o cache do Guide2Achieve "
                         "de todas as contas na próxima abertura? As configurações serão mantidas. "
                         "Isso não revoga a chave na Steam nem apaga arquivos da Steam ou dados de terceiros.")
PRIVACY_CLEAR_FAILED = "Não foi possível remover ou agendar a remoção dos dados locais. Verifique as permissões e tente novamente."
PRIVACY_CLEAR_DONE = "A chave salva e os dados locais em cache foram removidos. Dados da Steam podem ser lidos novamente ao iniciar."

KEY_SAVED_TITLE = "Chave da Steam"
KEY_SAVED_STATUS = "Há uma chave salva neste computador. Teste a conexão ou escolha trocar ou remover a chave."
KEY_TEST = "Testar chave"
KEY_CHANGE = "Trocar chave"
KEY_BACK = "Voltar"

NEXT_GAME_LINE = "{pct}% · faltam {left}  —  próxima: {name}"

MENU_LANGUAGE = "Idioma / Language"

DECIMAL_SEP = ","
THOUSANDS_SEP = "."
SCALES = (("milhão", "milhões"), ("bilhão", "bilhões"), ("trilhão", "trilhões"))
LARGE_SCALES = (('quatrilhão', 'quatrilhões'), ('quintilhão', 'quintilhões'), ('sextilhão', 'sextilhões'), ('septilhão', 'septilhões'), ('octilhão', 'octilhões'), ('nonilhão', 'nonilhões'), ('decilhão', 'decilhões'), ('undecilhão', 'undecilhões'), ('duodecilhão', 'duodecilhões'), ('tredecilhão', 'tredecilhões'), ('quatuordecilhão', 'quatuordecilhões'), ('quindecilhão', 'quindecilhões'), ('sexdecilhão', 'sexdecilhões'), ('septendecilhão', 'septendecilhões'), ('octodecilhão', 'octodecilhões'), ('novendecilhão', 'novendecilhões'), ('vigintilhão', 'vigintilhões'))
DATE_FORMAT = "%d/%m/%Y"

MENU_UPDATES = "Atualizações"
MENU_UPDATE_STABLE = "Versões publicadas"
MENU_UPDATE_TESTING = "Versões de teste ({branch})"
MENU_UPDATE_CHECK = "Verificar agora"
MENU_UPDATE_APPLY = "Atualizar para {label} e reiniciar"
UPDATE_AVAILABLE_TITLE = "Atualização disponível"
UPDATE_AVAILABLE = "O Guide2Achieve {label} está disponível. Abra o menu da bandeja para atualizar."
UPDATE_NONE = "Você já está na versão mais recente."
UPDATE_INSTALLING = "Atualizando… o Guide2Achieve reinicia ao terminar."
UPDATE_FAILED = "Não foi possível atualizar: {error}"
UPDATE_DEV = "Instalação de desenvolvimento: roda o código da pasta do projeto. Use Reiniciar depois de mudar algo."
VERSION_DEV = "desenvolvimento"
VERSION_TEST = "teste {build}"
VERSION_PORTABLE = "portátil"
UPDATE_PORTABLE = "Versão portátil: baixe uma versão mais recente para atualizar."

# Trophy Room command bar
NAV_OPEN = "Abrir jogo"
NAV_MENU = "Menu"
NAV_BACK = "Voltar"
NAV_PAGES = "Trocar página"
NAV_CHOOSE_PAGE = "Escolher página"
NAV_ENTER = "Entrar na página"
NAV_MOVE = "Mover"
NAV_SORT = "Ordenar"
NAV_REVERSE = "Inverter"
NAV_FILTER = "Filtro"
NAV_COMPACT = "Lista / compacto"
NAV_MODE = "Por jogo / no geral"
NAV_HIDE = "Ocultar jogo"
NAV_STARTED = "Só jogos iniciados"
NAV_REVEAL = "Revelar secretas"
NAV_DETAILS = "Detalhes"
NAV_FOLD_ONE = "Abrir / fechar"
NAV_TROPHY = "Trocar troféu"
NAV_FOLD = "Abrir / fechar todos"

# achievement table
COL_ACHIEVEMENT = "Conquista"
COL_GAME = "Jogo"
COL_RARITY = "Raridade"
COL_PERCENT = "% global"
COL_PROGRESS = "Progresso"
COL_UNLOCKED = "Obtida"
COL_PROGRESS_OR_DATE = "Progresso / data"

# Friends page
FR_PLAYING = "Jogando agora"
FR_ONLINE = "Online"
FR_POPULAR = "Mais jogados pelos amigos nas últimas 2 semanas"
FR_OFFLINE = "Offline"
FR_FOR = "há {time}"
FR_AT_LEAST = "há pelo menos {time}"
FR_JUST_NOW = "visto agora"
FR_YOU = "Você: {count}"
FR_NOT_IN_LIBRARY = "Fora da sua biblioteca"
FR_LAST_SEEN = "Visto por último: {when}"
FR_LAST_SEEN_UNKNOWN = "Offline"
FR_ONE_FRIEND = "1 amigo · {hours}"
FR_N_FRIENDS = "{n} amigos · {hours}"
FR_MORE_GAMES = "+{n} jogos"
FR_ONE_MORE_GAME = "+1 jogo"
FR_NO_RECENT = "Nada jogado nas últimas 2 semanas"
FR_PRIVATE = "Detalhes de jogos não visíveis para você"
FR_LOADING_GAMES = "Carregando jogos…"
FR_SUMMARY = "{total} amigos · {online} online · {playing} jogando"
FR_LOADING = "Carregando seus amigos…"
FR_LOADING_DETAILS = "carregando jogos e conquistas…"
FR_NOTE = "Consultado na Steam só com esta página aberta. Os dados dos amigos não são salvos."
FR_NO_KEY = "Para ver seus amigos, adicione sua chave da Steam no menu da bandeja: Chave da Steam…"
FR_LIST_PRIVATE = ("Sua lista de amigos está privada. Na Steam: Perfil → Editar perfil → Privacidade → Lista de amigos, "
                   "escolha Público.")
FR_KEY_INVALID = "A Steam recusou a chave salva. Confira no menu da bandeja: Chave da Steam…"
FR_NETWORK = "Não foi possível falar com a Steam agora. Nova tentativa em um minuto."
FR_NONE = "Sua lista de amigos está vazia."
NAV_PROFILE = "Abrir perfil na Steam"
NAV_STORE = "Ver na loja"

# Compare page
CMP_PLACEHOLDER = "Link do perfil na Steam, SteamID ou nome personalizado…"
CMP_BUTTON = "Comparar"
CMP_INTRO = "Compare suas conquistas com qualquer pessoa que tenha os detalhes de jogos públicos na Steam."
CMP_PICK = "Escolher um amigo"
CMP_PICK_NOTE = "Abre a página Amigos: escolha alguém lá para comparar"
CMP_NOTE = "Consultado na Steam só com esta página aberta. Os dados da outra pessoa não são salvos."
CMP_LOADING = "Carregando o perfil…"
CMP_READING = "{name}: lendo conquistas, {done} de {total} jogos…"
CMP_READY = "Você e {name} · {n} jogos em comum"
CMP_READY_ONE = "Você e {name} · 1 jogo em comum"
CMP_BAD_INPUT = "Isso não parece um perfil da Steam. Cole o link do perfil, por exemplo steamcommunity.com/id/nome."
CMP_NOT_FOUND = "A Steam não encontrou esse perfil."
CMP_SELF = "Esse é o seu próprio perfil. Escolha outra pessoa."
CMP_PRIVATE = "Os detalhes de jogos desse perfil não são visíveis para você, então não há o que comparar."
CMP_NO_KEY = "Para comparar, adicione sua chave da Steam no menu da bandeja: Chave da Steam…"
CMP_YOU = "Você"
CMP_LEVEL = "Nível"
CMP_PLATINUM = "Platinas"
CMP_GOLD = "Ouro"
CMP_SILVER = "Prata"
CMP_BRONZE = "Bronze"
CMP_TOTAL = "Obtidas"
CMP_RAREST_MINE = "Suas mais raras"
CMP_RAREST_THEIRS = "Mais raras de {name}"
CMP_SCOPE_COMMON = "jogos em comum"
CMP_SCOPE_ANY = "qualquer jogo"
CMP_SHOW_ANY = "Ver qualquer jogo"
CMP_SHOW_COMMON = "Ver jogos em comum"
CMP_BOTH_HAVE = "Vocês dois têm"
CMP_ONLY_YOU = "Só você"
CMP_YOU_LACK = "Você não tem"
CMP_COMMON = "Jogos em comum"
CMP_NOT_VISIBLE = "{name}: não visível"
CMP_COUNT = "{name}: {count}"
CMP_FILTERS = ["Todas", "Só {name}", "Só você", "Os dois", "Nenhum"]
CMP_GAME_EMPTY = "Nenhuma conquista aqui."
NAV_COMPARE = "Comparar"
NAV_COMPARE_GAME = "Comparar este jogo"
NAV_CHOOSE_FRIEND = "Escolher amigo"

# Spacewar (app 480)
SPACEWAR_NOTE = "Jogo de teste da Valve: pode ser outro com esse nome"
NAV_SPACEWAR = "O que é o Spacewar?"

# About window
MENU_ABOUT = "Sobre o Guide2Achieve…"
ABOUT_TITLE = "Sobre o Guide2Achieve"
ABOUT_VERSION = "Versão {version}"
ABOUT_CHECK = "Verificar atualizações"
ABOUT_CHECKING = "Verificando atualizações…"
ABOUT_AVAILABLE = "A {label} está disponível."
ABOUT_NEWS = "Novidades"
ABOUT_SITE = "Projeto no GitHub"
ABOUT_ISSUE = "Relatar um problema"
ABOUT_PRIVACY = "Privacidade"
ABOUT_CLOSE = "Fechar"
ABOUT_LEGAL = "Gratuito e de código aberto (GPL-3.0). Projeto independente, sem vínculo com a Valve ou a Sony."
NAV_ABOUT = "Sobre"
