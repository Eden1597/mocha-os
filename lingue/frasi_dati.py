"""Le parole dei comandi, lingua per lingua. Le legge frasi.py.

comandi: una riga per comando, «come si dice => come lo capisce Mocha OS». A sinistra è una regex, scritta senza accenti e
senza le parole di «riempitivi» (articoli e cortesie). {VERBO} viene da «macro»; <x> è testo libero, <n> un numero,
<t> un quando; {x:cartelle} cerca la parola nell'elenco «cartelle». Vince la prima riga che corrisponde.
"""

# uguali per tutte: a destra le frasi di Mocha OS, a sinistra solo macro
COMUNI = """
{OFF} {PC} => spegni il pc
{REBOOT}(?: {PC})? => riavvia il pc
{SLEEP}(?: {PC})? => sospendi
{LOCK}(?: (?:{SCREEN}|{PC}))? => blocca lo schermo
{LOGOUT} => esci
{OFF} {PC} <t> => spegni il pc {t}
{REBOOT} {PC} <t> => riavvia il pc {t}
{SLEEP} {PC} <t> => sospendi il pc {t}
{OFF} {SCREEN}|{SCREEN} {OFFW} => spegni lo schermo
{ON} {WIFI}|{WIFI} {ONW} => accendi il wi-fi
{OFF} {WIFI}|{WIFI} {OFFW} => spegni il wi-fi
{ON} bluetooth|bluetooth {ONW} => accendi il bluetooth
{OFF} bluetooth|bluetooth {OFFW} => spegni il bluetooth
{ON} {MIC}|{MIC} {ONW}|{UNMUTE} {MIC} => accendi il microfono
{OFF} {MIC}|{MIC} {OFFW}|{MUTE} {MIC} => spegni il microfono
{ON} {NIGHT}|{NIGHT}(?: {ONW})? => accendi la luce notturna
{OFF} {NIGHT}|{NIGHT} {OFFW} => spegni la luce notturna
{ON} {DND}|{DND}(?: {ONW})? => attiva non disturbare
{ON} {DND} <t>|{DND} <t> => attiva non disturbare {t}
{OFF} {DND}|{DND} {OFFW} => disattiva non disturbare
{ON} {SUBS}|{SUBS}(?: {ONW})? => attiva i sottotitoli
{OFF} {SUBS}|{SUBS} {OFFW} => disattiva i sottotitoli
{MUTE}(?: (?:{VOL}|{PC}))?|{OFF} {VOL} => togli l'audio
{UNMUTE}(?: (?:{VOL}|{PC}))?|{ON} {VOL} => riattiva l'audio
(?:{SET} )?{VOL}(?: {TO})? <n> ?(?:%|{PCT})? => volume al {n}%
(?:{UP}|{DOWN}) {VOL} {TO} <n> ?(?:%|{PCT})? => volume al {n}%
(?:{SET} )?{VOL}(?: {TO})? {MAX} => volume al massimo
(?:{SET} )?{VOL}(?: {TO})? {MIN} => volume al minimo
{UP} {VOL} {BY} <n> ?(?:%|{PCT})? => alza il volume di {n}%
{DOWN} {VOL} {BY} <n> ?(?:%|{PCT})? => abbassa il volume di {n}%
{UP} {VOL} {BIT}|{BIT} {LOUDER} => alza un po' il volume
{DOWN} {VOL} {BIT}|{BIT} {QUIETER} => abbassa un po' il volume
{UP} {VOL} {LOT}|{MUCH} {LOUDER} => alza molto il volume
{DOWN} {VOL} {LOT}|{MUCH} {QUIETER} => abbassa molto il volume
{UP} {BIT} {VOL}|{VOL} {BIT} {UPW} => alza un po' il volume
{DOWN} {BIT} {VOL}|{VOL} {BIT} {DOWNW} => abbassa un po' il volume
{UP} {VOL}|{VOL} {UPW}|{LOUDER} => alza il volume
{DOWN} {VOL}|{VOL} {DOWNW}|{QUIETER} => abbassa il volume
(?:{SET} )?{BRI}(?: {TO})? <n> ?(?:%|{PCT})? => luminosità al {n}%
(?:{UP}|{DOWN}) {BRI} {TO} <n> ?(?:%|{PCT})? => luminosità al {n}%
(?:{SET} )?{BRI}(?: {TO})? {MAX} => luminosità al massimo
(?:{SET} )?{BRI}(?: {TO})? {MIN} => luminosità al minimo
{UP} {BRI} {BY} <n> ?(?:%|{PCT})? => alza la luminosità di {n}%
{DOWN} {BRI} {BY} <n> ?(?:%|{PCT})? => abbassa la luminosità di {n}%
{UP} {BRI} {BIT}|{BIT} {BRIGHTER} => alza un po' la luminosità
{DOWN} {BRI} {BIT}|{BIT} {DIMMER} => abbassa un po' la luminosità
{UP} {BIT} {BRI}|{BRI} {BIT} {UPW} => alza un po' la luminosità
{DOWN} {BIT} {BRI}|{BRI} {BIT} {DOWNW} => abbassa un po' la luminosità
{UP} {BRI}|{BRI} {UPW}|{BRIGHTER} => alza la luminosità
{DOWN} {BRI}|{BRI} {DOWNW}|{DIMMER} => abbassa la luminosità
"""


def _tutti(*pezzi):
    return "\n".join(p.strip("\n") for p in pezzi)


EN = {
    "riempitivi": r"please|the|my|can you|could you|would you|will you|hey mocha|hey|for me|right now|now|just|i want to|i'd like to",
    "e": r"and then|and|then",
    "riscrivi": [(r"^(turn|switch|put) (.+) (on|off|up|down)$", r"\1 \3 \2"), (r"^make (?:it|the screen|the music|the volume|the sound) (brighter|dimmer|darker|louder|quieter)$", r"\1")],
    "ricordami": r"(?:please |can you |could you )?(?:remind me|set a reminder|create a reminder|add a reminder|make a reminder|new reminder|reminder)(?: to| that| about| for)?",
    "legami": r"to|that|about|for|of",
    "nota": r"(?:write|make|take|add|create|new|save)(?: a)? note(?: that| saying| to)?|note(?: that)?|note down|jot down",
    "uno": r"an?|one", "numeri": {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty-five": 45, "other": 2},
    "unita": {"s": r"seconds?|secs?", "m": r"minutes?|mins?", "h": r"hours?|hrs?|h", "g": r"days?", "w": r"weeks?", "M": r"months?", "y": r"years?"},
    "pm": r"p", "ora": r"(?P<h>\d{1,2})(?:[:.](?P<min>\d{2}))?(?: ?(?P<ap>a\.?m\.?|p\.?m\.?)| ?o'clock)?",
    "ora_nuda": r"(?P<h>\d{1,2})(?:[:.](?P<min>\d{2}))? ?(?P<ap>a\.?m\.?|p\.?m\.?)",
    "giorni": ["mondays?", "tuesdays?", "wednesdays?", "thursdays?", "fridays?", "saturdays?", "sundays?"],
    "mesi": ["january|jan", "february|feb", "march|mar", "april|apr", "may", "june|jun", "july|jul", "august|aug", "september|sept?", "october|oct", "november|nov", "december|dec"],
    "ogni": r"every|each", "tra": r"in", "per": r"for", "alle": r"at|by", "fino": r"until|till", "il_giorno": r"(?:on |next |this )?",
    "tra_mezza": r"in (?:half an hour|a half hour)", "per_mezza": r"for (?:half an hour|a half hour)",
    "ogni_giorno": [(r"every morning", "ogni mattina"), (r"every afternoon", "ogni pomeriggio"), (r"every (?:evening|night)", "ogni sera"), (r"every weekday|on weekdays|monday to friday|weekdays", "ogni giorno feriale"), (r"daily", "ogni giorno"), (r"weekly", "ogni settimana"), (r"monthly", "ogni mese")],
    "parole_ora": [(r"(?:at )?noon|at midday", "a mezzogiorno"), (r"(?:at )?midnight", "a mezzanotte")],
    "frazioni": [(r"(?:at )?half past (?P<h>\d{1,2})(?P<ap> ?[ap]\.?m\.?)?", " e mezza", False), (r"(?:at )?(?:a )?quarter past (?P<h>\d{1,2})(?P<ap> ?[ap]\.?m\.?)?", " e un quarto", False), (r"(?:at )?(?:a )?quarter to (?P<h>\d{1,2})(?P<ap> ?[ap]\.?m\.?)?", " e tre quarti", True)],
    "quando": [(r"(?:the )?day after tomorrow", "dopodomani"), (r"tomorrow morning", "domani mattina"), (r"tomorrow afternoon", "domani pomeriggio"), (r"tomorrow (?:evening|night)", "domani sera"), (r"tomorrow", "domani"), (r"this morning", "stamattina"), (r"this afternoon", "oggi pomeriggio"), (r"this evening|tonight", "stasera"), (r"today", "oggi")],
    "date": [r"(?:on )?(?:the )?(?P<d>\d{1,2})(?:st|nd|rd|th)?(?: of)? MESE", r"(?:on )?MESE (?:the )?(?P<d>\d{1,2})(?:st|nd|rd|th)?"],
    "cartelle": [(r"downloads?(?: folder)?", "scaricati"), (r"documents?(?: folder)?", "documenti"), (r"pictures?(?: folder)?|images?(?: folder)?|photos folder", "immagini"), (r"music folder", "musica"), (r"videos?(?: folder)?", "video"), (r"desktop folder|desktop", "scrivania"), (r"home(?: folder)?", "home")],
    "misure": [(r"miles?", "miglia"), (r"feet|foot", "piedi"), (r"inch(?:es)?", "pollici"), (r"yards?", "iarde"), (r"pounds?|lbs?", "libbre"), (r"ounces?|oz", "once"), (r"gallons?", "galloni"), (r"kilomet(?:er|re)s?", "km"), (r"met(?:er|re)s?", "metri"), (r"centimet(?:er|re)s?", "cm"), (r"kilos?|kilograms?", "kg"), (r"grams?", "grammi"), (r"lit(?:er|re)s?", "litri"), (r"dollars?|usd", "dollari"), (r"euros?|eur", "euro"), (r"degrees? ", ""), (r"to|into", "in"), (r"times|x", "×"), (r"plus", "+"), (r"minus", "-"), (r"divided by", "diviso"), (r"percent of|% of", "% di"), (r"of", "di")],
    "pagine": [(r"printers?", "stampante"), (r"wi-?fi|network|internet", "rete"), (r"bluetooth", "bluetooth"), (r"sound|audio", "suono"), (r"display|screen|monitor", "schermo"), (r"appearance|theme|look", "aspetto"), (r"notifications?", "notifiche"), (r"power|energy|battery", "energia"), (r"keyboard|mouse|touchpad|shortcuts?", "tastiera"), (r"apps?", "app"), (r"accounts?|users?|password", "account"), (r"system|language|date and time|time", "sistema"), (r"accessibility", "accessibilita"), (r"mocha ai", "mocha ai")],
    "feste": [(r"christmas", "natale"), (r"new year(?:'s)?(?: eve| day)?", "capodanno"), (r"easter", "pasqua")],
    "modi": [(r"focus|concentration", "concentrazione"), (r"game|gaming", "gioco"), (r"presentation", "presentazione"), (r"relax|relaxation", "relax")],
    "attivita": [(r"work", "lavoro"), (r"study", "studio"), (r"evening", "serata")],
    "macro": {
        "ON": r"turn on|switch on|enable|activate|start|put on|turn|switch", "OFF": r"turn off|switch off|disable|deactivate|shut down|shutdown|shut off|power off|stop",
        "ONW": r"on", "OFFW": r"off", "PC": r"pc|computer|system|laptop", "REBOOT": r"restart|reboot", "SLEEP": r"suspend|sleep|go to sleep|put to sleep|put", "LOCK": r"lock",
        "LOGOUT": r"log ?out|sign out|log off", "SCREEN": r"screens?|displays?|monitors?", "WIFI": r"wi-?fi|wireless", "MIC": r"mic(?:rophone)?", "NIGHT": r"night (?:light|mode|shift)|blue light filter",
        "DND": r"do not disturb|don't disturb|dnd", "SUBS": r"(?:live )?(?:subtitles|captions)", "MUTE": r"mute|silence", "UNMUTE": r"unmute", "VOL": r"volume|sound|audio", "SET": r"set|put|change|turn",
        "TO": r"to|at", "PCT": r"percent|per cent", "MAX": r"(?:to )?(?:max|maximum|full)", "MIN": r"(?:to )?(?:min|minimum)", "UP": r"turn up|raise|increase|pump up", "DOWN": r"turn down|lower|decrease|reduce",
        "BY": r"by", "BIT": r"a (?:bit|little)|a little bit|slightly", "LOT": r"a lot", "MUCH": r"much|a lot", "LOUDER": r"louder", "QUIETER": r"quieter|softer", "UPW": r"up", "DOWNW": r"down",
        "BRI": r"(?:screen )?brightness", "BRIGHTER": r"brighter|screen brighter", "DIMMER": r"dimmer|dim(?: screen)?|darker", "OPEN": r"open|launch|start|run", "SHOW": r"show|show me|open|see|view",
        "SONG": r"songs?|tracks?|music|playback", "FIND": r"find|search for|search|look for|where is|where's|locate", "WEB": r"internet|web|google"},
    "comandi": _tutti("""
turn {VOL} up => alza il volume
turn {VOL} down => abbassa il volume
turn {VOL} up {BIT} => alza un po' il volume
turn {VOL} down {BIT} => abbassa un po' il volume
turn (?:it )?up => alza il volume
turn (?:it )?down => abbassa il volume
put {PC} to sleep|go to sleep => sospendi
""", COMUNI, """
(?:{ON} )?<x> mode(?: on)? => attiva la modalità {x:modi}
{OFF} <x> mode|<x> mode off => disattiva la modalità {x:modi}
(?:start|begin)(?: a)? (?:<n>|(?:focus|concentration)(?: session)?(?: (?:for|of))? (?P<y>\\d{1,3})) ?(?:minutes?|mins?)(?: (?:focus|concentration) session)? => avvia una sessione di concentrazione di {n}{y} minuti
(?:start|begin)? ?a? ?<n>[ -](?:minutes?|mins?) (?:focus|concentration) session => avvia una sessione di concentrazione di {n} minuti
(?:start|begin|prepare|set up)(?: for)? <x>(?: activity)? => inizia l'attività {x:attivita}
(?:{SET}|start|create)? ?a? ?timer(?: (?:for|of))? <n> ?(?:minutes?|mins?)(?: (?:for )?(?P<x>.+))? => timer di {n} minuti {x}
(?:{SET}|start|create)? ?a? ?timer(?: (?:for|of))? <n> ?(?:hours?|hrs?|h)(?: (?:for )?(?P<x>.+))? => timer di {n} ore {x}
(?:{SET}|start|create)? ?a? ?timer(?: (?:for|of))? <n> ?(?:seconds?|secs?)(?: (?:for )?(?P<x>.+))? => timer di {n} secondi {x}
(?:{SET}|start|create)? ?a? ?timer(?: (?:for|of))? (?:an|one) hour => timer di 1 ora
(?:{SET}|start|create)? ?a? ?timer(?: (?:for|of))? half an hour => timer di 30 minuti
(?:{SET}|start|create)? ?a? ?<n>[ -]?(?:minutes?|mins?) timer => timer di {n} minuti
(?:{SET}|start|create)? ?a? ?<n>[ -]?hours? timer => timer di {n} ore
(?:cancel|stop|delete|remove) (?:all )?timers? => annulla il timer
how (?:much|long)(?: time)?(?: is)?(?: left)?(?: on| in| until)? timer(?: left)?|show timers? => quanto manca al timer
pause(?: {SONG})?|stop {SONG} => metti in pausa la musica
(?:play|resume|start|continue) {SONG} => riprendi la musica
(?:play |skip to |go to )?next {SONG}|skip(?: this)?(?: {SONG})?|change {SONG} => prossima canzone
(?:play |go to |go back to )?(?:previous|last) {SONG} => canzone precedente
(?:what|which) {SONG}(?: is| 's)?(?: this| playing| it)?(?: {SONG})?|(?:what is|what's) (?:playing|this {SONG})|name this {SONG} => che canzone è
(?:change|switch|next)(?: to)?(?: next)? audio output|switch to (?:headphones|speakers) => cambia uscita audio
(?:{SHOW}|go to) desktop|minimize (?:all|everything|all windows) => mostra la scrivania
(?:take|make|grab|capture)? ?(?:a )?(?:screenshot|screen shot)|capture (?:screen|area) => fai uno screenshot
(?:take )?(?:a )?(?:full ?screen screenshot|screenshot of (?:whole|full|entire) screen)|capture (?:whole|full|entire) screen => cattura tutto lo schermo
(?:record|start recording) screen|screen recording => registra lo schermo
(?:copy|read|extract|get) text from (?:screen|image|picture) => copia il testo dallo schermo
(?:take )?(?:a )?(?:scrolling|long) (?:screenshot|capture) => cattura lunga
(?:pick|copy|choose)(?: a)? color(?: from screen)?|color picker|eyedropper => contagocce
(?:am i|are we|is {PC}|is it) (?:connected|online)(?: to internet)?|(?:do i have|is there)(?: an)? internet(?: connection)?|(?:check )?internet connection|(?:why is )?internet (?:not working|isn't working|doesn't work) => sono connesso a internet
(?:what|which) (?:network|wi-?fi)(?: network)? am i (?:on|using|connected to) => che rete sto usando
(?:what is|what's|show)? ?(?:ip|ip address)(?: of this pc)? => indirizzo ip
empty (?:trash|bin|recycle bin) => svuota il cestino
{SHOW} (?:trash|bin|recycle bin) => apri il cestino
(?:{SHOW}|{FIND}) (?:last|latest) (?:download|downloaded file|file i downloaded)|(?:last|latest) (?:download|downloaded file) => mostra l'ultimo file scaricato
(?:copy|duplicate) attach(?:ed file|ment) (?:to|in|into) <x> => copia il file in allegato in {x:cartelle}
move attach(?:ed file|ment) (?:to|in|into) <x> => sposta il file in allegato in {x:cartelle}
copy (?:file )?<x> (?:to|in|into) <y> => copia in {y:cartelle} il file {x}
move (?:file )?<x> (?:to|in|into) <y> => sposta in {y:cartelle} il file {x}
(?:create|make|new)(?: a)?(?: new)? folder(?: (?:called|named))? <x> (?:in|on) <y> => crea la cartella {x} in {y:cartelle}
(?:create|make|new)(?: a)?(?: new)? folder(?: (?:called|named))? <x> => crea la cartella {x}
(?:undo|undo (?:it|that|last (?:copy|move|change))|put it back) => annulla
(?:open|show|go to) <x> => apri la cartella {x:cartelle}
how much (?:disk |free )?space(?: do i have| is left| is there| left)?(?: on disk)?|(?:free|disk) space => quanto spazio ho
(?:free up|free|clear)(?: some)?(?: disk)? space|clean(?: up)?(?: {PC}| disk)?|open cleanup => libera spazio sul disco
what (?:did i copy|have i copied)|read clipboard => cosa ho copiato
(?:clear|empty|clean)(?: out)? clipboard(?: history)? => svuota gli appunti
(?:what|which) reminders(?: do i have)?|{SHOW}(?: all)? reminders|list reminders => che promemoria ho
what time is it|what's time|what is time|time => che ore sono
what day is (?:it|today)(?: today)?|what's (?:today's )?date(?: today)?|what is (?:today's )?date(?: today)?|today's date => che giorno è
what day is (?:it )?tomorrow => che giorno è domani
how (?:long|many days)(?: is it| are there| left)? (?:until|till|to) <x> => quanto manca a {x:feste}
why is (?:it|{PC}|this {PC}) (?:so )?slow|{PC} is(?: so| very)? slow => perché il pc è lento
how much battery(?: do i have| is left| left)?|battery(?: level)?(?: left)? => quanta batteria ho
how much (?:memory|ram)(?: do i have| am i using| is free)?|free memory => quanta memoria ho
(?:what is|what's|how hot is)? ?(?:{PC}|cpu|processor)(?: temperature)?|temperature of {PC} => temperatura del pc
how long (?:has {PC} been|is {PC}) on|uptime => da quanto è acceso il pc
(?:what|which) version(?: of mocha os)?(?: do i have| is this| am i using)?|mocha os version => versione di mocha os
{ON} (?:power sav(?:er|ing)|battery saver)(?: mode)?|save (?:power|battery) => attiva il risparmio energetico
{ON} (?:maximum |high |full )?performance(?: mode)? => attiva prestazioni al massimo
{ON} balanced(?: mode| profile)? => attiva bilanciato
(?:update|upgrade)(?: (?:{PC}|mocha os|(?:all )?apps?|everything))?|(?:check for|are there(?: any)?|install) updates => aggiorna il sistema
install an? (?:app|program)|(?:open )?(?:app )?store|mocha store => apri lo store
(?:install|download|get) (?:app |program |game )?<x> => installa {x}
(?:uninstall|remove|delete) (?:app |program |game )<x>|uninstall (?P<y>.+) => disinstalla {x}{y}
change(?: a)? (?:wallpaper|background|theme)|(?:set |choose )?(?:a )?(?:new )?wallpaper|open mocha studio|customize (?:{PC}|desktop|mocha os) => cambia lo sfondo
(?:{SHOW}|list|what are)?(?: all)? ?(?:keyboard )?shortcuts => mostra le scorciatoie
(?:{SHOW} )?(?:control panel|settings|system settings) => apri le impostazioni
(?:open|show|go to) <x> settings => apri le impostazioni {x:pagine}
(?:open|show|go to) settings (?:for|of) <x> => apri le impostazioni {x:pagine}
(?:add|set up|install|connect)(?: a)? printer => aggiungi una stampante
(?:open )?task manager|system monitor => apri task manager
(?:arrange|set up|configure|change) (?:screens?|displays?|monitors?)|(?:duplicate|mirror|extend) screen => disponi gli schermi
(?:open )?(?:volume|audio) mixer|app volume => apri mixer
{SHOW}(?: quick)? notes => mostra le note
(?:what do i have|what's on|what is on)(?: to do)? today|{SHOW}(?: my)? day => cosa ho oggi
where was i|what was i doing => dove eravamo
(?:connect|pair|link|open) (?:phone|iphone|android)|send (?:a )?(?:photo|file) to phone => collega il telefono
(?:cast|mirror|stream|send)(?: screen)? to tv|connect(?: to)? tv => trasmetti alla tv
(?:make|start|do|create)(?: a)? backup(?: of (?:files|documents|{PC}))?|back up(?: files)? => apri custodia
(?:start )?dictat(?:e|ion)|type with voice => detta
(?:{SHOW} )?screen time|how much time(?: do i spend| have i spent)(?: on)? {PC} => apri tempo d'uso
water(?: and)?(?: breaks)?(?: reminders?)?|remind me to drink => acqua e pause
(?:open )?mocha tv => apri mocha tv
{SHOW} games => mostra i giochi
(?:open |show )?(?:welcome )?guide|how do i use (?:mocha os|this {PC}) => apri la guida
why (?:won't|doesn't|didn't|isn't)(?: an| this| last)?(?: app| program) (?:open|start|opening|starting) => perché un'app non si apre
repair mocha os|restore mocha os|save (?:mocha|settings) => ripristina mocha os
who is using (?:{MIC}|webcam|camera)|{SHOW} privacy => apri la privacy
(?:what's|what is|how's|how is)(?: the)? weather(?: like)?(?: (?:today|outside))?|weather(?: today| forecast)? => che tempo fa oggi
(?:what's|what is|how's|how is|what will)?(?: the)? ?weather(?: be)?(?: like)?(?: for)? tomorrow|will it rain tomorrow => che tempo fa domani
search (?:{WEB}|on {WEB}|online) for <x>|(?:search|google|look up) <x> (?:on|in) (?:{WEB}|internet)|google <y>|search {WEB} <n> => cerca su internet {x}{y}{n}
search youtube(?: for)? <x>|(?:search|find|play) <y> on youtube => cerca su youtube {x}{y}
search wikipedia(?: for)? <x>|(?:search|find|look up) <y> on wikipedia => cerca su wikipedia {x}{y}
{FIND} (?:file|document|photo|folder)(?: (?:called|named))? <x>|{FIND} <y> file => cerca il file {x}{y}
(?:go to|visit|open)(?: website| site| page)? (?P<x>\\S+\\.[a-z]{2,6}(?:/\\S*)?) => apri il sito {x}
open (?:website|site) <x> => apri il sito {x}
(?:how many|how much) <x> (?:are|is|in)(?: in)?(?: there in)? (?P<y>\\d.*) => converti {y:misure} in {x:misure}
convert <x> => converti {x:misure}
(?:what is|what's|how much is|calculate|compute) (?P<x>[\\d(].*) => quanto fa {x:misure}
close (?:all windows|all apps|everything|all) => chiudi tutte le finestre
(?:close|quit|exit) (?:app |program )?<x> => chiudi {x}
{OPEN} (?:app |program )?<x> => apri {x}
"""),
    "inizi": [(r"ask (?:mocha )?(?=\S)", "chiedi "), (r"(?:inside|contains|in files) (?=\S)", "dentro "), (r"(?:clipboard|clips)(?: |$)", "appunti "), (r"save session (?=\S)", "salva sessione "),
              (r"session (?=\S)", "sessione "), (r"(?:ocr|copy text|read text|screen text)$", "testo"), (r"(?:record|recording|screen video)$", "registra"), (r"timers$", "timer")],
    "hover": {
        "audio prossima": "change audio output;next output;headphones;speakers", "audio": "mixer;volume;audio;sound", "schermi": "screens;monitor;display;duplicate screen;projector", "oggi": "today;my day;good morning;summary;resume",
        "riepilogo": "week summary;week", "tempo": "screen time;usage", "iltuomocha": "your mocha;year in numbers;my year", "benessere": "water;breaks;remind me to drink", "note": "notes;quick notes;sticky notes;post-it",
        "attivita": "work;study;evening;activities", "dove": "where was i;timeline;history;what did i do", "lento": "slow;why is it slow;what is using cpu;task manager", "salute": "health;check-up;pc problems", "driver": "drivers;graphics card;device not working",
        "ripristina": "restore;repair;go back;save my mocha;export settings", "pulizia": "cleanup;clean;disk space;free space;disk full", "windows": "windows programs;exe;uninstall windows program;wine", "appunti": "clipboard;clipboard history;saved phrases",
        "incolla": "paste as;paste without formatting;paste special", "custodia": "backup;safety copy;save files;deleted file", "foto-iphone": "iphone photos;import photos;photos from phone", "lento rete": "who is using the network;slow internet;who is downloading",
        "pulizia mappa": "what takes up space;disk map;large folders", "sottotitoli": "subtitles;captions;live captions;transcribe", "detta": "dictate;dictation;voice typing", "cattura": "capture;screenshot;screen capture", "cattura-lunga": "long capture;scrolling screenshot;full page",
        "trasmetti": "cast;cast to tv;miracast;smart view", "telefono": "phone;iphone;bridge;send to phone;pair phone;connect phone", "perche": "won't open;why it doesn't open;app that closes", "testo": "quick text;saved phrases;snippets", "chiedi": "ask", "dentro": "inside;contains", "timer": "timer"},
}

# quello che cambia solo nelle parole: spagnolo, tedesco, francese e portoghese (l'inglese ha le sue righe)
COMUNI2 = """
(?:{ON} )?{MODE} <x> => attiva la modalità {x:modi}
(?:{ON} )?<x>[ -]?{MODE}(?: {ONW})? => attiva la modalità {x:modi}
{OFF} {MODE} <x>|{MODE} <x> {OFFW} => disattiva la modalità {x:modi}
{OFF} <x>[ -]?{MODE}|<x>[ -]?{MODE} {OFFW} => disattiva la modalità {x:modi}
(?:{ON} )?(?:{FOCUS}) (?:{OF} )?<n> ?{MINUTES} => avvia una sessione di concentrazione di {n} minuti
(?:{ON} )?<n>[ -]?{MINUTES} (?:{OF} )?(?:{FOCUS}) => avvia una sessione di concentrazione di {n} minuti
(?:{ON} |{MAKE} |{SET} )?{TIMER}(?: {OF})? <n> ?{MINUTES}(?: (?P<x>.+))? => timer di {n} minuti {x}
(?:{ON} |{MAKE} |{SET} )?{TIMER}(?: {OF})? <n> ?{HOURS}(?: (?P<x>.+))? => timer di {n} ore {x}
(?:{ON} |{MAKE} |{SET} )?{TIMER}(?: {OF})? <n> ?{SECONDS}(?: (?P<x>.+))? => timer di {n} secondi {x}
(?:{ON} |{MAKE} |{SET} )?{TIMER}(?: {OF})? {ONEHOUR} => timer di 1 ora
(?:{ON} |{MAKE} |{SET} )?{TIMER}(?: {OF})? {HALFHOUR} => timer di 30 minuti
(?:{ON} |{MAKE} |{SET} )?<n>[ -]?{MINUTES}[ -]?{TIMER} => timer di {n} minuti
(?:{UNDO}|{OFF}) {TIMER} => annulla il timer
{PAUSE}(?: {SONG})?|{SONG} {PAUSE} => metti in pausa la musica
{PLAY} {SONG}|{SONG} {PLAY} => riprendi la musica
{NEXT} {SONG}|{SONG} {NEXT}|{SKIP} => prossima canzone
{PREV} {SONG}|{SONG} {PREV} => canzone precedente
{SHOW} {DESKTOP} => mostra la scrivania
(?:{MAKE} )?{SHOT}|{SHOT} {MAKE} => fai uno screenshot
(?:{MAKE} )?{SHOT} {OF} {ALLSCREEN} => cattura tutto lo schermo
{RECORD} {SCREEN}|{SCREEN} {RECORD} => registra lo schermo
{EMPTY} {TRASH}|{TRASH} {EMPTY} => svuota il cestino
{SHOW} {TRASH}|{TRASH} {SHOW} => apri il cestino
{COPY} {FILE}<x> {INTO} <y>(?: {COPY})? => copia in {y:cartelle} il file {x}
{MOVE} {FILE}<x> {INTO} <y>(?: {MOVE})? => sposta in {y:cartelle} il file {x}
{MAKE} {NEWFOLDER} <x> {INTO} <y> => crea la cartella {x} in {y:cartelle}
{MAKE} {NEWFOLDER} <x> => crea la cartella {x}
(?:{MAKE} )?{NEWFOLDER} <x> {MAKE} => crea la cartella {x}
{UNDO} => annulla
{SHOW} {SETTINGS} => apri le impostazioni
(?:{SHOW} )?{SETTINGS} (?:{OF} )?<x> => apri le impostazioni {x:pagine}
{SHOW} <x>[ -]?{SETTINGS} => apri le impostazioni {x:pagine}
{SHOW} <x>|<x> {SHOW} => apri la cartella {x:cartelle}
{SEARCH} {ONWEB} <x>|{SEARCH} <x> {ONWEB}|<x> {ONWEB} {SEARCH} => cerca su internet {x}
{SEARCH} {IN} youtube <x>|(?:{SEARCH}|{PLAY}) <x> {IN} youtube|<x> {IN} youtube {SEARCH} => cerca su youtube {x}
{SEARCH} {IN} wikipedia <x>|{SEARCH} <x> {IN} wikipedia|<x> {IN} wikipedia {SEARCH} => cerca su wikipedia {x}
{SEARCH} {FILEW} <x>|{FILEW} <x> {SEARCH} => cerca il file {x}
{SHOW} (?:{SITE} )?(?P<x>\\S+\\.[a-z]{2,6}(?:/\\S*)?) => apri il sito {x}
{HOWMANY} <x> {ARE} (?P<y>\\d.*) => converti {y:misure} in {x:misure}
{CONVERT} (?P<x>\\d.*) => converti {x:misure}
{HOWMUCH} (?P<x>[\\d(].*) => quanto fa {x:misure}
{UNTIL} <x> => quanto manca a {x:feste}
{INSTALL} <x>|<x> {INSTALL} => installa {x}
{REMOVE} <x>|<x> {REMOVE} => disinstalla {x}
{CLOSE} {ALLWINDOWS}|{ALLWINDOWS} {CLOSE} => chiudi tutte le finestre
{CLOSE} <x>|<x> {CLOSE} => chiudi {x}
{SHOW} <x>|<x> {SHOW} => apri {x}
"""
_ES_VOCI = """
(?:cuanto|que) (?:tiempo )?(?:falta|queda)(?: (?:para|del|en el))? {TIMER} => quanto manca al timer
que (?:cancion|tema) (?:es|suena|es esta)|que esta sonando => che canzone è
cambia(?:r)? (?:de )?salida(?: de)? (?:audio|sonido) => cambia uscita audio
(?:copia|copiar|lee|extrae) texto de (?:pantalla|imagen) => copia il testo dallo schermo
captura larga => cattura lunga
(?:elige|coge|copia) color(?: de pantalla)?|cuentagotas => contagocce
(?:estoy|estamos) conectados?(?: a internet)?|hay internet|tengo internet|por que no (?:va|funciona) internet => sono connesso a internet
(?:que|cual es) (?:red|wifi)(?: estoy usando| uso)? => che rete sto usando
(?:cual es |que )?(?:direccion )?ip(?: tengo)? => indirizzo ip
(?:muestra|muestrame|abre) ultim[oa] (?:archivo descargado|descarga) => mostra l'ultimo file scaricato
cuanto espacio(?: libre)?(?: tengo| queda| hay)?(?: en disco)? => quanto spazio ho
(?:libera|liberar)(?: espacio)?(?: en disco)?|limpia (?:pc|disco) => libera spazio sul disco
que he copiado => cosa ho copiato
(?:vacia|borra) portapapeles => svuota gli appunti
(?:que recordatorios (?:tengo|hay)|(?:muestra|ver) recordatorios) => che promemoria ho
que hora es => che ore sono
que (?:dia|fecha) es(?: hoy)? => che giorno è
que dia es manana => che giorno è domani
por que (?:va|esta) (?:tan )?lento(?: {PC})?|por que {PC} (?:va|es|esta)(?: tan)? lento => perché il pc è lento
cuanta bateria(?: tengo| queda)?|bateria => quanta batteria ho
cuanta (?:memoria|ram)(?: tengo| hay)? => quanta memoria ho
temperatura(?: del {PC})? => temperatura del pc
(?:que )?version(?: de mocha os)?(?: tengo)? => versione di mocha os
{ON} (?:ahorro de (?:energia|bateria)|modo ahorro) => attiva il risparmio energetico
{ON} (?:maximo )?rendimiento(?: maximo)? => attiva prestazioni al massimo
(?:actualiza|actualizar)(?: (?:{PC}|mocha os|apps|todo))?|hay actualizaciones => aggiorna il sistema
(?:abre )?tienda => apri lo store
(?:cambia|cambiar) (?:de )?(?:fondo|fondo de pantalla|tema) => cambia lo sfondo
(?:muestra |ver )?atajos(?: de teclado)? => mostra le scorciatoie
(?:anade|agrega|instala|configura) impresora => aggiungi una stampante
(?:organiza|configura|duplica) pantallas? => disponi gli schermi
que tengo hoy => cosa ho oggi
(?:donde|en que) (?:estaba|estabamos) => dove eravamo
(?:conecta|vincula) (?:telefono|movil|celular|iphone) => collega il telefono
(?:transmite|envia|emite)(?: pantalla)? a (?:tele|tv|television) => trasmetti alla tv
(?:haz|hacer) (?:copia de seguridad|backup) => apri custodia
por que no se abre(?: app)? => perché un'app non si apre
(?:que tiempo hace|que tiempo hara|como esta (?:tiempo|clima)|clima|tiempo)(?: hoy)? => che tempo fa oggi
(?:que tiempo (?:hace|hara|va a hacer)|clima|tiempo) manana => che tempo fa domani
"""
ES = {
    "riempitivi": r"por favor|porfa|el|la|los|las|mi|mis|un|una|puedes|podrias|quiero|ahora|al",
    "e": r"y luego|y despues|y|luego",
    "riscrivi": [(r"^(?:pon|haz) (?:la m[uú]sica |el volumen )?m[aá]s (alto|bajo|fuerte)$", r"mas \1")],
    "ricordami": r"(?:recuerdame|recordarme|recordame|acuerdame|(?:pon|crea|anade)(?:me)? un recordatorio|recordatorio)(?: (?:de que|que|de|para))?",
    "legami": r"que|de|para|sobre", "nota": r"(?:toma|crea|escribe|anade|apunta|nueva) (?:una )?nota|nota|apunta",
    "uno": r"una?", "numeri": {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30},
    "unita": {"s": r"segundos?|seg", "m": r"minutos?|min", "h": r"horas?|h", "g": r"dias?", "w": r"semanas?", "M": r"mes(?:es)?", "y": r"anos?"},
    "pm": r"tarde|noche|p", "ora": r"(?P<h>\d{1,2})(?:[:.](?P<min>\d{2}))?(?: ?h)?(?: de la (?P<ap>manana|tarde|noche))?", "ora_nuda": r"(?P<h>\d{1,2}):(?P<min>\d{2})(?: de la (?P<ap>manana|tarde|noche))?",
    "giorni": ["lunes", "martes", "miercoles", "jueves", "viernes", "sabados?", "domingos?"],
    "mesi": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "sep?tiembre", "octubre", "noviembre", "diciembre"],
    "ogni": r"cada|todos los|todas las", "tra": r"en|dentro de", "per": r"por|durante", "alle": r"a las|a la|sobre las", "fino": r"hasta las|hasta la", "il_giorno": r"(?:el |este |el proximo )?",
    "tra_mezza": r"(?:en|dentro de) media hora", "per_mezza": r"(?:por|durante) media hora",
    "ogni_giorno": [(r"(?:todas las|cada) mananas?", "ogni mattina"), (r"(?:todas las|cada) tardes?", "ogni pomeriggio"), (r"(?:todas las|cada) noches?", "ogni sera"), (r"de lunes a viernes|(?:todos los |cada )?dias? laborables?|entre semana", "ogni giorno feriale"), (r"a diario|todos los dias", "ogni giorno")],
    "parole_ora": [(r"a las 12 de la noche|a (?:la )?medianoche", "a mezzanotte"), (r"a(?:l)? mediodia", "a mezzogiorno")],
    "frazioni": [(r"a las? (?P<h>\d{1,2}) y media(?: de la (?P<ap>manana|tarde|noche))?", " e mezza", False), (r"a las? (?P<h>\d{1,2}) y cuarto(?: de la (?P<ap>manana|tarde|noche))?", " e un quarto", False), (r"a las? (?P<h>\d{1,2}) menos cuarto(?: de la (?P<ap>manana|tarde|noche))?", " e tre quarti", True)],
    "quando": [(r"pasado manana", "dopodomani"), (r"manana (?:por|en) la manana", "domani mattina"), (r"manana (?:por|en) la tarde", "domani pomeriggio"), (r"manana (?:por|en) la noche", "domani sera"), (r"esta manana", "stamattina"), (r"esta tarde", "oggi pomeriggio"), (r"esta noche", "stasera"), (r"manana", "domani"), (r"hoy", "oggi")],
    "date": [r"(?:el )?(?P<d>\d{1,2}) de MESE"],
    "cartelle": [(r"(?:carpeta )?(?:de )?descargas", "scaricati"), (r"(?:carpeta )?(?:de )?documentos", "documenti"), (r"(?:carpeta )?(?:de )?(?:imagenes|fotos)", "immagini"), (r"carpeta (?:de )?musica", "musica"), (r"(?:carpeta )?(?:de )?videos", "video"), (r"(?:carpeta )?(?:de )?escritorio", "scrivania"), (r"carpeta personal", "home")],
    "misure": [(r"millas?", "miglia"), (r"pies?", "piedi"), (r"pulgadas?", "pollici"), (r"libras?", "libbre"), (r"onzas?", "once"), (r"galones|galon", "galloni"), (r"kilometros?", "km"), (r"metros?", "metri"), (r"centimetros?", "cm"), (r"kilos?|kilogramos?", "kg"), (r"gramos?", "grammi"), (r"litros?", "litri"), (r"dolar(?:es)?", "dollari"), (r"euros?", "euro"), (r"a|en", "in"), (r"por|x", "×"), (r"mas", "+"), (r"menos", "-"), (r"(?:dividido )?entre|dividido por", "diviso"), (r"por ciento", "%"), (r"de", "di")],
    "pagine": [(r"impresoras?", "stampante"), (r"wi-?fi|red|internet", "rete"), (r"bluetooth", "bluetooth"), (r"sonido|audio", "suono"), (r"pantallas?|monitor", "schermo"), (r"apariencia|tema", "aspetto"), (r"notificaciones", "notifiche"), (r"energia|bateria", "energia"), (r"teclado|raton|atajos", "tastiera"), (r"apps?|aplicaciones", "app"), (r"cuentas?|usuarios?|contrasena", "account"), (r"sistema|idioma|fecha y hora|hora", "sistema"), (r"accesibilidad", "accessibilita"), (r"mocha ai", "mocha ai")],
    "feste": [(r"navidad", "natale"), (r"ano nuevo|nochevieja", "capodanno"), (r"semana santa|pascua", "pasqua")],
    "modi": [(r"concentracion", "concentrazione"), (r"juego|juegos", "gioco"), (r"presentacion", "presentazione"), (r"relax|relajacion", "relax")],
    "macro": {
        "ON": r"activa|activar|enciende|encender|prende|inicia|pon|conecta", "OFF": r"desactiva|desactivar|apaga|apagar|quita|desconecta|deten|para", "ONW": r"encendido|activado|on", "OFFW": r"apagado|desactivado|off",
        "PC": r"pc|ordenador|computadora?|equipo|sistema", "REBOOT": r"reinicia|reiniciar", "SLEEP": r"suspende|suspender", "LOCK": r"bloquea|bloquear", "LOGOUT": r"cierra sesion|cerrar sesion", "SCREEN": r"pantalla", "WIFI": r"wi-?fi",
        "MIC": r"microfono|micro", "NIGHT": r"(?:luz|modo|filtro) (?:nocturn[oa]|noche)", "DND": r"(?:modo )?no molestar", "SUBS": r"subtitulos", "MUTE": r"silencia|silenciar|silencio", "UNMUTE": r"reactiva|reactivar", "VOL": r"volumen|sonido|audio",
        "SET": r"pon|ajusta|cambia|sube|baja", "TO": r"al?|en", "PCT": r"por ciento", "MAX": r"(?:al )?maximo", "MIN": r"(?:al )?minimo", "UP": r"sube|subir|aumenta|aumentar", "DOWN": r"baja|bajar|reduce|reducir|disminuye", "BY": r"en|un", "BIT": r"poco|un poco|algo",
        "LOT": r"mucho", "MUCH": r"mucho", "LOUDER": r"mas (?:alto|fuerte)", "QUIETER": r"mas bajo", "UPW": r"mas alto", "DOWNW": r"mas bajo", "BRI": r"brillo(?: de pantalla)?", "BRIGHTER": r"mas brillo", "DIMMER": r"menos brillo",
        "MODE": r"modo", "FOCUS": r"(?:sesion de )?concentracion", "OF": r"de|del", "MINUTES": r"minutos?|min", "HOURS": r"horas?|h", "SECONDS": r"segundos?|seg", "TIMER": r"temporizador|timer|cuenta atras", "ONEHOUR": r"hora", "HALFHOUR": r"media hora", "MAKE": r"haz|hacer|crea|crear|toma|saca", "UNDO": r"deshaz|deshacer|cancela|anula",
        "PAUSE": r"pausa|pausar|para|deten", "SONG": r"musica|cancion|tema", "PLAY": r"reproduce|reanuda|continua|pon", "NEXT": r"siguiente|proxima", "PREV": r"anterior", "SKIP": r"siguiente|salta(?: cancion)?", "SHOW": r"abre|abrir|abreme|muestra|muestrame|ve a|ver", "DESKTOP": r"escritorio",
        "SHOT": r"captura(?: de pantalla)?|screenshot|pantallazo", "ALLSCREEN": r"toda pantalla|pantalla completa|toda", "RECORD": r"graba|grabar", "EMPTY": r"vacia|vaciar", "TRASH": r"papelera", "COPY": r"copia|copiar", "MOVE": r"mueve|mover|pasa", "FILE": r"(?:archivo |fichero )?", "INTO": r"a|en",
        "NEWFOLDER": r"(?:nueva )?carpeta(?: llamada)?", "SETTINGS": r"ajustes|configuracion", "SEARCH": r"busca|buscar|encuentra", "ONWEB": r"en (?:internet|web|google)", "IN": r"en", "FILEW": r"(?:archivo|fichero|documento|foto|carpeta)", "SITE": r"(?:sitio|pagina)(?: web)?", "HOWMANY": r"cuant[oa]s", "ARE": r"(?:son|hay en)",
        "CONVERT": r"convierte|convertir", "HOWMUCH": r"cuanto (?:es|son)|calcula", "UNTIL": r"cuanto (?:falta|queda)(?: para)?", "INSTALL": r"instala|instalar", "REMOVE": r"desinstala|desinstalar", "CLOSE": r"cierra|cerrar", "ALLWINDOWS": r"tod[oa]s?(?: (?:ventanas|las ventanas|apps))?"},
    "comandi": _tutti(_ES_VOCI, COMUNI, COMUNI2),
    "inizi": [(r"(?:pregunta(?: a mocha)?) (?=\S)", "chiedi "), (r"(?:dentro|contiene) (?=\S)", "dentro "), (r"portapapeles(?: |$)", "appunti "), (r"(?:guarda|guardar) sesion (?=\S)", "salva sessione "), (r"sesion (?=\S)", "sessione "), (r"(?:ocr|copiar texto|leer texto)$", "testo"), (r"(?:grabar|grabacion)$", "registra"), (r"temporizador(?:es)?$", "timer")],
    "hover": {"audio prossima": "cambiar salida;auriculares;altavoces", "audio": "mezclador;volumen;audio;sonido", "schermi": "pantallas;monitor;duplicar pantalla;proyector", "oggi": "hoy;mi dia;buenos dias;resumen de hoy", "riepilogo": "resumen semana;semana", "tempo": "tiempo de uso", "iltuomocha": "tu mocha;ano en numeros;mi ano",
              "benessere": "agua;pausas;agua y pausas", "note": "notas;notas rapidas", "attivita": "trabajo;estudio;actividades", "dove": "donde estabamos;donde estaba;linea de tiempo;historial", "lento": "lento;por que va lento;que consume", "salute": "salud;chequeo;problemas del pc", "driver": "controladores;tarjeta grafica;drivers",
              "ripristina": "restaurar;reparar;volver atras;exportar ajustes", "pulizia": "limpieza;limpiar;espacio en disco;liberar espacio;disco lleno", "windows": "programas windows;exe;wine", "appunti": "portapapeles;historial portapapeles;frases guardadas", "incolla": "pegar como;pegar sin formato;pegado especial", "custodia": "copias;copia de seguridad;backup;archivo borrado",
              "foto-iphone": "fotos iphone;importar fotos;fotos del telefono", "lento rete": "quien usa la red;internet lento;red lenta", "pulizia mappa": "que ocupa espacio;mapa del disco;carpetas grandes", "sottotitoli": "subtitulos;transcribir audio", "detta": "dictar;dictado;escribir con la voz", "cattura": "captura;captura de pantalla",
              "cattura-lunga": "captura larga;pagina entera", "trasmetti": "transmitir;enviar a la tele;miracast", "telefono": "telefono;movil;puente rapido;vincular telefono", "perche": "por que no se abre;no se abre", "testo": "texto rapido;frases guardadas"},
}
_DE_VOCI = """
wie (?:lange|viel zeit)(?: (?:lauft|bleibt|hat))?(?: noch)?(?: {TIMER})?(?: noch)? => quanto manca al timer
(?:welche?[sr]?|was fur) (?:lied|song|musik)(?: (?:ist|lauft)(?: (?:das|gerade))?)?|was lauft(?: gerade)?|wie heist lied => che canzone è
audioausgabe (?:wechseln|andern)|(?:wechsle|andere) audioausgabe => cambia uscita audio
text (?:vom|von) bildschirm kopieren|(?:kopiere|lies) text (?:vom|von) bildschirm => copia il testo dallo schermo
lange(?:r|s)? (?:aufnahme|screenshot) => cattura lunga
farbe (?:vom bildschirm )?(?:aufnehmen|kopieren|wahlen)|pipette => contagocce
(?:bin ich|ist {PC}) (?:mit )?(?:internet )?(?:verbunden|online)|(?:habe ich|gibt es) internet|warum geht internet nicht|internet geht nicht => sono connesso a internet
(?:in )?welche[sm]? (?:netz|netzwerk|wlan)(?: (?:nutze|bin) ich)? => che rete sto usando
(?:wie (?:ist|lautet) )?(?:meine )?ip(?:-?adresse)? => indirizzo ip
(?:zeige? )?letzte[nr]? (?:download|heruntergeladene datei)(?: zeigen)? => mostra l'ultimo file scaricato
wie ?viel (?:speicher)?platz(?: (?:habe ich|ist))?(?: noch)?(?: frei)?(?: auf (?:festplatte|platte))? => quanto spazio ho
(?:speicher)?platz (?:auf festplatte )?(?:freigeben|schaffen)|{PC} aufraumen => libera spazio sul disco
was habe ich kopiert => cosa ho copiato
zwischenablage (?:leeren|loschen)|leere zwischenablage => svuota gli appunti
welche erinnerungen(?: (?:habe ich|gibt es))?|erinnerungen(?: (?:zeigen|anzeigen))?|zeige? erinnerungen => che promemoria ho
wie (?:spat|viel uhr) ist es|uhrzeit => che ore sono
(?:welcher tag|welches datum|was fur tag) (?:ist )?(?:heute|es)?(?: ist)?(?: heute)? => che giorno è
welcher tag ist morgen => che giorno è domani
warum (?:ist )?(?:{PC} |es )?(?:so )?langsam(?: {PC})?(?: ist)? => perché il pc è lento
wie ?viel akku(?: (?:habe ich|ist))?(?: noch)?|akku(?:stand)? => quanta batteria ho
wie ?viel (?:arbeitsspeicher|ram|speicher)(?: habe ich)?(?: frei)? => quanta memoria ho
temperatur(?: (?:des|vom) {PC}s?)?|wie heis ist {PC} => temperatura del pc
(?:welche )?version(?: von mocha os)?(?: habe ich)? => versione di mocha os
{ON} (?:energiesparmodus|stromsparmodus)|(?:energiesparmodus|stromsparmodus)(?: {ONW})?|(?:strom|energie|akku) sparen => attiva il risparmio energetico
(?:{ON} )?(?:maximale |hohe )?leistung(?: {ONW})? => attiva prestazioni al massimo
(?:(?:{PC}|mocha os|apps|alles) )?(?:aktualisieren|updaten)|aktualisiere {PC}|gibt es updates => aggiorna il sistema
(?:offne )?store(?: offnen)? => apri lo store
(?:hintergrund|hintergrundbild|theme|design) (?:wechseln|andern)|(?:wechsle|andere) (?:hintergrund|hintergrundbild|theme|design) => cambia lo sfondo
(?:zeige? )?(?:tastenkurzel|tastenkombinationen)(?: (?:zeigen|anzeigen))? => mostra le scorciatoie
drucker (?:hinzufugen|einrichten|installieren)|fuge drucker hinzu => aggiungi una stampante
bildschirme? (?:anordnen|einrichten|duplizieren) => disponi gli schermi
was (?:habe ich|steht) heute(?: (?:vor|an))? => cosa ho oggi
wo war(?:en)? (?:ich|wir) => dove eravamo
(?:telefon|handy|iphone) (?:verbinden|koppeln)|(?:verbinde|kopple) (?:telefon|handy|iphone) => collega il telefono
(?:bildschirm )?(?:auf|an) (?:tv|fernseher) (?:ubertragen|streamen)|ubertrage (?:bildschirm )?(?:auf|an) (?:tv|fernseher) => trasmetti alla tv
(?:backup|sicherung|dateien) (?:machen|erstellen|starten|sichern)|(?:mach|erstelle) (?:ein )?(?:backup|sicherung) => apri custodia
warum (?:offnet|startet) (?:sich )?(?:app |programm |eine app )?(?:sich )?nicht => perché un'app non si apre
(?:wie (?:ist|wird) )?wetter(?: heute)? => che tempo fa oggi
(?:wie (?:ist|wird) )?wetter morgen|regnet es morgen => che tempo fa domani
"""
DE = {
    "riempitivi": r"bitte|der|die|das|den|dem|mein|meine|meinen|mir|mal|jetzt|kannst du|konntest du|eine|einen|einem|einer",
    "e": r"und dann|und danach|und|dann",
    "riscrivi": [(r"^(?:schalte?|mach[e]?|stell[e]?|dreh[e]?) (.+) (?:an|ein)$", r"einschalten \1"), (r"^(?:schalte?|mach[e]?|stell[e]?|dreh[e]?) (.+) (?:aus|ab)$", r"ausschalten \1"),
                 (r"^(?:mach[e]?|stell[e]?|dreh[e]?) (?:(?:die |den )?(?:musik|ton|lautst[aä]rke|es) )?((?:etwas |ein bisschen |viel )?(?:lauter|leiser))$", r"\1"), (r"^(?:mach[e]?|stell[e]?) (?:(?:den |das )?(?:bildschirm|display|es) )?((?:etwas |ein bisschen )?(?:heller|dunkler))$", r"\1"),
                 (r"^fahre? (.+) herunter(.*)$", r"herunterfahren \1\2"), (r"^fahre? (.+) (in .+|um .+) herunter$", r"herunterfahren \1 \2"), (r"^starte? (.+) neu(.*)$", r"neu starten \1\2"),
                 (r"^(?!erinner|einschalten|ausschalten)(.+?) (herunterfahren|neu starten|neustarten|ausschalten|sperren)$", r"\2 \1"),
                 (r"^((?:den |das )?(?:pc|computer|rechner)) (.+) (herunterfahren|ausschalten|neu starten|neustarten)$", r"\3 \1 \2")],
    "ricordami": r"(?:erinnere? mich|erinnerung|neue erinnerung)(?: (?:daran|an|dass))?", "legami": r"daran|dass|an|ans|zu|zum|zur",
    "nota": r"(?:neue |schreibe? (?:eine )?|mach(?:e)? (?:eine )?|erstelle? (?:eine )?)?notiz|notiere?",
    "uno": r"eine[rmn]?|ein", "numeri": {"zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "funfzehn": 15, "zwanzig": 20, "dreisig": 30},
    "unita": {"s": r"sekunden?|sek", "m": r"minuten?|min", "h": r"stunden?|std|h", "g": r"tag(?:en|e)?", "w": r"wochen?", "M": r"monat(?:en|e)?", "y": r"jahr(?:en|e)?"},
    "pm": r"abends|nachmittags|nachts", "ora": r"(?P<h>\d{1,2})(?:(?:[:.]| ?uhr ?)(?P<min>\d{2}))?(?: ?uhr)?(?: (?P<ap>morgens|vormittags|nachmittags|abends))?", "ora_nuda": r"(?P<h>\d{1,2})(?:[:.](?P<min>\d{2}))? ?uhr(?: (?P<ap>morgens|vormittags|nachmittags|abends))?",
    "giorni": ["montags?", "dienstags?", "mittwochs?", "donnerstags?", "freitags?", "samstags?|sonnabends?", "sonntags?"],
    "mesi": ["januar", "februar", "marz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember"],
    "ogni": r"jede[nrsm]?|alle", "tra": r"in", "per": r"fur", "alle": r"um|gegen", "fino": r"bis(?: um)?", "il_giorno": r"(?:am |nachsten |diesen )?",
    "tra_mezza": r"in (?:einer )?halben stunde", "per_mezza": r"fur (?:eine )?halbe stunde",
    "ogni_giorno": [(r"jeden morgen|morgens(?! um)", "ogni mattina"), (r"jeden nachmittag", "ogni pomeriggio"), (r"jeden abend", "ogni sera"), (r"(?:jeden werktag|an werktagen|werktags|montag bis freitag|von montag bis freitag)", "ogni giorno feriale"), (r"taglich|jeden tag", "ogni giorno"), (r"wochentlich", "ogni settimana"), (r"monatlich", "ogni mese")],
    "parole_ora": [(r"(?:um |gegen )?mitternacht", "a mezzanotte"), (r"(?:am |um )?mittag|mittags", "a mezzogiorno")],
    "frazioni": [(r"(?:um )?halb (?P<h>\d{1,2})(?: uhr)?(?: (?P<ap>morgens|abends|nachmittags))?", " e mezza", True), (r"(?:um )?viertel nach (?P<h>\d{1,2})(?: (?P<ap>morgens|abends|nachmittags))?", " e un quarto", False), (r"(?:um )?viertel vor (?P<h>\d{1,2})(?: (?P<ap>morgens|abends|nachmittags))?", " e tre quarti", True)],
    "quando": [(r"ubermorgen", "dopodomani"), (r"morgen fruh|morgen vormittag|morgen am morgen", "domani mattina"), (r"morgen nachmittag", "domani pomeriggio"), (r"morgen abend", "domani sera"), (r"heute (?:morgen|fruh|vormittag)", "stamattina"), (r"heute nachmittag", "oggi pomeriggio"), (r"heute (?:abend|nacht)", "stasera"), (r"morgen", "domani"), (r"heute", "oggi")],
    "date": [r"(?:am )?(?P<d>\d{1,2})\.? MESE"],
    "cartelle": [(r"downloads?(?:-?ordner)?", "scaricati"), (r"dokumente(?:-?ordner)?|dokumenten", "documenti"), (r"bilder(?:-?ordner)?|fotos|bildern", "immagini"), (r"musik-?ordner", "musica"), (r"videos?(?:-?ordner)?", "video"), (r"schreibtisch-?ordner|schreibtisch|desktop", "scrivania"), (r"personlicher ordner", "home")],
    "misure": [(r"meilen?", "miglia"), (r"fus", "piedi"), (r"zoll", "pollici"), (r"pfund", "libbre"), (r"unzen?", "once"), (r"gallonen?", "galloni"), (r"kilometern?", "km"), (r"zentimetern?", "cm"), (r"metern?", "metri"), (r"kilogramm|kilos?", "kg"), (r"gramm", "grammi"), (r"litern?", "litri"), (r"dollar", "dollari"), (r"euros?", "euro"), (r"in|zu", "in"), (r"mal|x", "×"), (r"plus", "+"), (r"minus", "-"), (r"(?:geteilt )?durch", "diviso"), (r"prozent", "%"), (r"von", "di")],
    "pagine": [(r"drucker", "stampante"), (r"wlan|wi-?fi|netzwerk|internet", "rete"), (r"bluetooth", "bluetooth"), (r"ton|audio|sound|klang", "suono"), (r"bildschirme?|anzeige|monitor", "schermo"), (r"aussehen|design|theme|erscheinungsbild", "aspetto"), (r"benachrichtigungen|benachrichtigungs", "notifiche"), (r"energie|akku", "energia"), (r"tastatur|maus|tastenkurzel", "tastiera"), (r"apps?|app", "app"), (r"konto|konten|benutzer|passwort", "account"), (r"system|sprache|datum und uhrzeit|uhrzeit", "sistema"), (r"barrierefreiheit", "accessibilita"), (r"mocha ai", "mocha ai")],
    "feste": [(r"weihnachten", "natale"), (r"neujahr|silvester", "capodanno"), (r"ostern", "pasqua")],
    "modi": [(r"konzentrations?|fokus", "concentrazione"), (r"spiele?|gaming", "gioco"), (r"prasentations?", "presentazione"), (r"entspannungs?|relax", "relax")],
    "macro": {
        "ON": r"einschalten|aktiviere|aktivieren|starte|starten|anmachen", "OFF": r"ausschalten|deaktiviere|deaktivieren|herunterfahren|ausmachen|stoppe|beende", "ONW": r"an|ein|einschalten|aktivieren|anmachen|starten", "OFFW": r"aus|ausschalten|deaktivieren|ausmachen",
        "PC": r"pc|computer|rechner|laptop|system", "REBOOT": r"neu ?starten|neustart", "SLEEP": r"ruhezustand|standby|energie sparen", "LOCK": r"sperren?", "LOGOUT": r"abmelden", "SCREEN": r"bildschirm|display|monitor", "WIFI": r"wlan|wi-?fi", "MIC": r"mikrofon|mikro",
        "NIGHT": r"nachtlicht|nachtmodus|blaulichtfilter", "DND": r"nicht storen|bitte nicht storen", "SUBS": r"(?:live-?)?untertitel", "MUTE": r"stumm|stummschalten|stumm schalten", "UNMUTE": r"stummschaltung aufheben|ton wieder an", "VOL": r"lautstarke|ton|audio",
        "SET": r"stelle?|setze?|mache?", "TO": r"auf", "PCT": r"prozent", "MAX": r"(?:auf )?(?:max(?:imum|imal)?|voll)", "MIN": r"(?:auf )?(?:min(?:imum|imal)?)", "UP": r"erhohe|erhohen|steigere", "DOWN": r"verringere|verringern|reduziere|senke", "BY": r"um",
        "BIT": r"etwas|ein bisschen|ein wenig|leicht", "LOT": r"viel|stark", "MUCH": r"viel", "LOUDER": r"lauter", "QUIETER": r"leiser", "UPW": r"erhohen|hoch|lauter|hoher", "DOWNW": r"verringern|runter|leiser|senken|reduzieren|niedriger", "BRI": r"(?:bildschirm)?helligkeit", "BRIGHTER": r"heller", "DIMMER": r"dunkler",
        "MODE": r"modus", "FOCUS": r"konzentrationssitzung|konzentration|fokus", "OF": r"von|fur|der|des", "MINUTES": r"minuten?|min", "HOURS": r"stunden?|std|h", "SECONDS": r"sekunden?|sek", "TIMER": r"timer|countdown|wecker", "ONEHOUR": r"stunde", "HALFHOUR": r"halbe stunde",
        "MAKE": r"mache?|machen|erstelle|erstellen|anlegen|lege", "UNDO": r"ruckgangig(?: machen)?|abbrechen|widerrufen", "PAUSE": r"pause|pausiere|pausieren|anhalten|stopp", "SONG": r"lied|song|titel|musik", "PLAY": r"spiele?|abspielen|weiter|fortsetzen|wiedergeben", "NEXT": r"nachste[rs]?", "PREV": r"vorherige[rs]?|letzte[rs]?",
        "SKIP": r"uberspringen|weiter", "SHOW": r"offne|offnen|zeige|zeig|zeigen|anzeigen|starte|gehe? (?:zu|auf)", "DESKTOP": r"schreibtisch|desktop", "SHOT": r"(?:ein )?(?:screenshot|bildschirmfoto)", "ALLSCREEN": r"ganzen bildschirm|ganzem bildschirm", "RECORD": r"aufnehmen|aufzeichnen|nimm",
        "EMPTY": r"leere|leeren", "TRASH": r"papierkorb", "COPY": r"kopiere|kopieren", "MOVE": r"verschiebe|verschieben", "FILE": r"(?:datei )?", "INTO": r"in|nach|zu|auf", "NEWFOLDER": r"(?:neuen |neuer )?ordner(?: (?:namens|mit namen))?", "SETTINGS": r"-?einstellungen",
        "SEARCH": r"suche?|suchen|finde|finden", "ONWEB": r"(?:im|in) (?:internet|web|netz)|(?:bei|mit|auf) google|googeln", "IN": r"auf|bei|in", "FILEW": r"(?:nach )?(?:datei|dokument|foto|ordner)", "SITE": r"(?:seite|website|webseite)", "HOWMANY": r"wie ?viele?", "ARE": r"sind", "CONVERT": r"rechne|umrechnen|wandle",
        "HOWMUCH": r"(?:wie ?viel|was) (?:ist|sind|ergibt)|berechne", "UNTIL": r"wie (?:lange|viele tage)(?: ist es| sind es)?(?: noch)? bis", "INSTALL": r"installiere|installieren", "REMOVE": r"deinstalliere|deinstallieren", "CLOSE": r"schliese|schliesen|beende|beenden", "ALLWINDOWS": r"alle(?:s| fenster| apps)?"},
    "comandi": _tutti(_DE_VOCI, COMUNI, COMUNI2),
    "inizi": [(r"frage? (?:mocha )?(?=\S)", "chiedi "), (r"(?:enthalt|inhalt|in dateien) (?=\S)", "dentro "), (r"zwischenablage(?: (?!leeren|loschen)|$)", "appunti "), (r"sitzung speichern (?=\S)", "salva sessione "), (r"sitzung (?=\S)", "sessione "), (r"(?:ocr|text kopieren|text lesen)$", "testo"), (r"(?:aufnehmen|aufzeichnen|bildschirmaufnahme)$", "registra")],
    "hover": {"audio prossima": "audioausgabe wechseln;kopfhorer;lautsprecher", "audio": "mixer;lautstarke;audio;ton", "schermi": "bildschirme;monitor;bildschirm duplizieren;beamer", "oggi": "heute;mein tag;guten morgen", "riepilogo": "wochenruckblick;woche", "tempo": "nutzungszeit;bildschirmzeit", "iltuomocha": "dein mocha;jahr in zahlen;mein jahr",
              "benessere": "wasser;pausen;wasser und pausen", "note": "notizen;schnelle notizen;haftnotizen", "attivita": "arbeit;lernen;aktivitaten", "dove": "wo waren wir;wo war ich;zeitleiste;verlauf", "lento": "langsam;warum so langsam;was braucht leistung", "salute": "zustand;check;probleme mit dem pc", "driver": "treiber;grafikkarte",
              "ripristina": "wiederherstellen;reparieren;zuruck;einstellungen exportieren", "pulizia": "aufraumen;speicherplatz;platz schaffen;festplatte voll", "windows": "windows-programme;windows programme;exe;wine", "appunti": "zwischenablage;textbausteine", "incolla": "einfugen als;ohne formatierung einfugen", "custodia": "sicherung;backup;geloschte datei",
              "foto-iphone": "iphone-fotos;iphone fotos;fotos importieren", "lento rete": "wer nutzt das netzwerk;internet langsam;langsames internet", "pulizia mappa": "was belegt speicher;grose ordner", "sottotitoli": "untertitel;live-untertitel;transkribieren", "detta": "diktieren;diktat;spracheingabe", "cattura": "aufnahme;screenshot;bildschirmfoto",
              "cattura-lunga": "lange aufnahme;ganze seite", "trasmetti": "ubertragen;auf tv ubertragen;fernseher;miracast", "telefono": "telefon;handy;iphone koppeln;handy verbinden", "perche": "offnet sich nicht;warum offnet es nicht", "testo": "textbausteine;schneller text"},
}
_FR_VOCI = """
(?:combien de temps|combien)(?: reste-t-il| il reste| reste)?(?: (?:sur|au|du|pour))? {TIMER} => quanto manca al timer
quelle?(?: est)?(?: cette)? (?:chanson|musique|morceau)(?: est-ce)?|c'est quoi (?:cette )?(?:chanson|musique) => che canzone è
(?:changer?|change) (?:de )?sortie audio => cambia uscita audio
(?:copier?|lire|lis) texte (?:de|a) ecran => copia il testo dallo schermo
capture longue => cattura lunga
(?:prends|prendre|copier?) (?:une )?couleur(?: a ecran)?|pipette => contagocce
(?:suis-je|est-ce que je suis) connectee?(?: a internet)?|pourquoi internet ne (?:marche|fonctionne) pas|internet ne (?:marche|fonctionne) pas => sono connesso a internet
(?:quel|sur quel) (?:reseau|wifi)(?: (?:j'utilise|suis-je))? => che rete sto usando
(?:quelle est )?adresse ip => indirizzo ip
(?:montre|affiche|ouvre)(?:-moi)? dernier (?:fichier telecharge|telechargement) => mostra l'ultimo file scaricato
combien (?:de place|d ?espace|espace)(?: (?:libre|me reste-t-il|reste-t-il|j'ai))?(?: sur disque)?|espace libre => quanto spazio ho
liberer?(?: de)?(?: la)?(?: place| espace)?(?: sur disque)?|nettoie(?: {PC}| disque) => libera spazio sul disco
qu'est-ce que j'ai copie => cosa ho copiato
vider? presse-papiers => svuota gli appunti
quels rappels(?: (?:ai-je|j'ai))?|(?:montre|affiche)(?:-moi)? rappels => che promemoria ho
quelle heure est-il|il est quelle heure|heure => che ore sono
(?:quel jour|quelle date)(?: (?:sommes-nous|est-on|on est))?(?: aujourd'hui)? => che giorno è
quel jour (?:sommes-nous|serons-nous|est-on) demain => che giorno è domani
pourquoi (?:{PC} est|c'est)(?: (?:si|aussi))? lent|pourquoi {PC} rame => perché il pc è lento
combien (?:de batterie|batterie)(?: (?:reste-t-il|il me reste|j'ai))?|batterie => quanta batteria ho
combien (?:de (?:memoire|ram)|memoire|ram)(?: (?:j'ai|libre))? => quanta memoria ho
temperature(?: du {PC})? => temperatura del pc
(?:quelle )?version(?: de mocha os)?(?: j'ai)? => versione di mocha os
{ON} (?:economie d ?energie|economie energie|economiseur de batterie|economiseur energie) => attiva il risparmio energetico
{ON} performances?(?: maximales?)? => attiva prestazioni al massimo
(?:mets|mettre) a jour(?: (?:{PC}|mocha os|apps|applications|tout))?|y a-t-il des mises a jour => aggiorna il sistema
(?:ouvre )?(?:boutique|store) => apri lo store
(?:changer?|change) (?:de )?(?:fond(?: ecran)?|theme) => cambia lo sfondo
(?:(?:montre|affiche)(?:-moi)? )?raccourcis(?: clavier)? => mostra le scorciatoie
(?:ajouter?|installer?|configurer?) imprimante => aggiungi una stampante
(?:organiser?|configurer?|dupliquer?) ecrans? => disponi gli schermi
(?:qu'est-ce que j'ai|qu'ai-je)(?: (?:de prevu|a faire))? aujourd'hui => cosa ho oggi
ou en (?:etais-je|etions-nous|etait-on) => dove eravamo
(?:connecter?|associer?|relier?|appairer?) (?:telephone|iphone|portable) => collega il telefono
(?:diffuser?|envoyer?|envoie)(?: ecran)? (?:sur|a) (?:tele|tv) => trasmetti alla tv
(?:fais|faire|lancer?) (?:une )?(?:sauvegarde|backup) => apri custodia
pourquoi (?:une )?(?:app|application)?(?: ?ne)? ?(?:s'ouvre pas|s'ouvre-t-elle pas)|pourquoi ca ne s'ouvre pas => perché un'app non si apre
(?:quel temps fait-il|quel temps fera-t-il|meteo)(?: aujourd'hui)? => che tempo fa oggi
(?:quel temps fera-t-il|quel temps fait-il|meteo)(?: de| pour)? demain|(?:va-t-il pleuvoir|il pleut) demain => che tempo fa domani
"""
FR = {
    "riempitivi": r"s'il te plait|s'il vous plait|stp|svp|le|la|les|un|une|mon|ma|mes|peux-tu|pouvez-vous|je veux|maintenant", "apostrofi": r"(?<!\w)[ld]'(?=\w)",
    "e": r"et puis|et ensuite|et|puis",
    "riscrivi": [(r"^(?:mets?|mettez|monte|baisse) (?:la musique |le son )?((?:un peu )?(?:plus|moins) fort)$", r"\1"), (r"(?i)\bcoupe(?:r|z)? le (?:son|volume)$", "muet"), (r"\bremet(?:s|tre|tez) le son$", "reactiver son")],
    "ricordami": r"(?:rappelle[- ]moi|rappelez[- ]moi|(?:cree|ajoute|mets|nouveau)(?: un)? rappel|rappel)(?: (?:que|de|d'))?", "legami": r"que|de|d'|qu'|a propos de|pour",
    "nota": r"(?:cree|ajoute|prends|ecris|nouvelle)(?: une)? note|note",
    "uno": r"une?", "numeri": {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "quinze": 15, "vingt": 20, "trente": 30},
    "unita": {"s": r"secondes?|sec", "m": r"minutes?|min", "h": r"heures?|h", "g": r"jours?", "w": r"semaines?", "M": r"mois", "y": r"ans?|annees?"},
    "pm": r"soir|apres-midi", "ora": r"(?P<h>\d{1,2})(?:(?: ?h ?|:| ?heures? ?)(?P<min>\d{2}))?(?: ?h(?:eures?)?)?(?: (?:du |de l')(?P<ap>matin|soir|apres-midi))?", "ora_nuda": r"(?P<h>\d{1,2})(?: ?h ?|:)(?P<min>\d{2})",
    "giorni": ["lundis?", "mardis?", "mercredis?", "jeudis?", "vendredis?", "samedis?", "dimanches?"],
    "mesi": ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre", "decembre"],
    "ogni": r"chaque|tous les|toutes les", "tra": r"dans|d'ici", "per": r"pendant|pour", "alle": r"a|vers", "fino": r"jusqu'a", "il_giorno": r"(?:le |ce )?", "prossimo": r" prochain",
    "tra_mezza": r"dans (?:une )?demi[- ]heure", "per_mezza": r"pendant (?:une )?demi[- ]heure|pour (?:une )?demi[- ]heure",
    "ogni_giorno": [(r"(?:tous les|chaque) matins?", "ogni mattina"), (r"(?:tous les|toutes les|chaque) apres-midis?", "ogni pomeriggio"), (r"(?:tous les|chaque) soirs?", "ogni sera"), (r"du lundi au vendredi|en semaine|chaque jour ouvrable|les jours ouvrables", "ogni giorno feriale"), (r"tous les jours|chaque jour|quotidiennement", "ogni giorno")],
    "parole_ora": [(r"a minuit", "a mezzanotte"), (r"a midi", "a mezzogiorno")],
    "frazioni": [(r"a (?P<h>\d{1,2}) ?h(?:eures?)? et demie?(?: du (?P<ap>matin|soir))?", " e mezza", False), (r"a (?P<h>\d{1,2}) ?h(?:eures?)? et quart(?: du (?P<ap>matin|soir))?", " e un quarto", False), (r"a (?P<h>\d{1,2}) ?h(?:eures?)? moins le quart(?: du (?P<ap>matin|soir))?", " e tre quarti", True)],
    "quando": [(r"apres-demain|apres demain", "dopodomani"), (r"demain matin", "domani mattina"), (r"demain apres-midi", "domani pomeriggio"), (r"demain soir", "domani sera"), (r"ce matin", "stamattina"), (r"cet? apres-midi", "oggi pomeriggio"), (r"ce soir", "stasera"), (r"demain", "domani"), (r"aujourd'hui", "oggi")],
    "date": [r"(?:le )?(?P<d>\d{1,2})(?:er)? MESE"],
    "cartelle": [(r"(?:dossier )?(?:de |des )?telechargements?", "scaricati"), (r"(?:dossier )?(?:de |des )?documents", "documenti"), (r"(?:dossier )?(?:de |des )?(?:images|photos)", "immagini"), (r"dossier (?:de )?musique", "musica"), (r"(?:dossier )?(?:de |des )?videos", "video"), (r"(?:dossier )?(?:du )?bureau", "scrivania"), (r"dossier personnel", "home")],
    "misure": [(r"mil(?:e|es)|miles?", "miglia"), (r"pieds?", "piedi"), (r"pouces?", "pollici"), (r"livres?", "libbre"), (r"onces?", "once"), (r"gallons?", "galloni"), (r"kilometres?", "km"), (r"centimetres?", "cm"), (r"metres?", "metri"), (r"kilos?|kilogrammes?", "kg"), (r"grammes?", "grammi"), (r"litres?", "litri"), (r"dollars?", "dollari"), (r"euros?", "euro"), (r"en", "in"), (r"fois|x", "×"), (r"plus", "+"), (r"moins", "-"), (r"divise par", "diviso"), (r"pour cent", "%"), (r"de", "di")],
    "pagine": [(r"imprimantes?", "stampante"), (r"wi-?fi|reseau|internet", "rete"), (r"bluetooth", "bluetooth"), (r"son|audio", "suono"), (r"ecrans?|affichage|moniteur", "schermo"), (r"apparence|theme", "aspetto"), (r"notifications?", "notifiche"), (r"energie|batterie|alimentation", "energia"), (r"clavier|souris|raccourcis", "tastiera"), (r"apps?|applications?", "app"), (r"comptes?|utilisateurs?|mot de passe", "account"), (r"systeme|langue|date et heure|heure", "sistema"), (r"accessibilite", "accessibilita"), (r"mocha ai", "mocha ai")],
    "feste": [(r"noel", "natale"), (r"(?:nouvel an|jour de l'an|jour an)", "capodanno"), (r"paques", "pasqua")],
    "modi": [(r"concentration", "concentrazione"), (r"jeux?", "gioco"), (r"presentation", "presentazione"), (r"detente|relax", "relax")],
    "macro": {
        "ON": r"activer?|allumer?|active|lancer?|demarrer?|mets|mettre", "OFF": r"desactiver?|eteindre|eteins|coupe|couper|arreter?", "ONW": r"active|allume|on", "OFFW": r"desactive|eteint|off", "PC": r"pc|ordinateur|ordi|systeme", "REBOOT": r"redemarrer?", "SLEEP": r"(?:mets en |mettre en )?veille", "LOCK": r"verrouiller?",
        "LOGOUT": r"deconnexion|se deconnecter|deconnecte-moi", "SCREEN": r"ecran", "WIFI": r"wi-?fi", "MIC": r"micro(?:phone)?", "NIGHT": r"(?:eclairage|mode|lumiere|filtre) (?:nocturne|nuit)", "DND": r"(?:mode )?ne pas deranger", "SUBS": r"sous-titres", "MUTE": r"muet|couper son|coupe son", "UNMUTE": r"reactiver?", "VOL": r"volume|son|audio",
        "SET": r"mets|mettre|mettez|regler?|monte|baisse", "TO": r"a|sur|au", "PCT": r"pour cent", "MAX": r"(?:au )?max(?:imum)?|a fond", "MIN": r"(?:au )?min(?:imum)?", "UP": r"monter?|augmenter?", "DOWN": r"baisser?|diminuer?|reduis|reduire", "BY": r"de", "BIT": r"peu|un peu|legerement", "LOT": r"beaucoup", "MUCH": r"beaucoup",
        "LOUDER": r"plus fort", "QUIETER": r"moins fort", "UPW": r"plus fort", "DOWNW": r"moins fort", "BRI": r"luminosite(?: (?:de )?(?:ecran))?", "BRIGHTER": r"plus (?:clair|lumineux)|ecran plus (?:clair|lumineux)", "DIMMER": r"moins lumineux|plus sombre|ecran plus sombre", "MODE": r"mode", "FOCUS": r"(?:session de )?concentration",
        "OF": r"de|du|des|pour", "MINUTES": r"minutes?|min", "HOURS": r"heures?|h", "SECONDS": r"secondes?|sec", "TIMER": r"minuteur|timer|minuterie|compte a rebours", "ONEHOUR": r"heure", "HALFHOUR": r"demi[- ]heure", "MAKE": r"fais|faire|creer?|prends|prendre", "UNDO": r"annuler?|defaire", "PAUSE": r"pause|mets en pause|mettre en pause|arreter?",
        "SONG": r"chanson|musique|morceau|titre", "PLAY": r"jouer?|lire|lecture|reprends|reprendre|relancer?", "NEXT": r"suivante?|prochaine?", "PREV": r"precedente?", "SKIP": r"suivant|passer?(?: chanson)?", "SHOW": r"ouvrir|ouvre|ouvrez|montrer?|montre-moi|afficher?|va sur|aller sur|voir", "DESKTOP": r"bureau",
        "SHOT": r"capture(?: (?:ecran|d'ecran))?|screenshot", "ALLSCREEN": r"tout ecran|ecran entier", "RECORD": r"enregistrer?|filmer?", "EMPTY": r"vider?", "TRASH": r"corbeille", "COPY": r"copier?", "MOVE": r"deplacer?", "FILE": r"(?:fichier )?", "INTO": r"dans|vers|sur",
        "NEWFOLDER": r"(?:nouveau )?dossier(?: (?:nomme|appele))?", "SETTINGS": r"reglages|parametres", "SEARCH": r"cherche|chercher|recherche|rechercher|trouver?", "ONWEB": r"sur (?:internet|web|google)", "IN": r"sur", "FILEW": r"(?:fichier|document|photo|dossier)", "SITE": r"(?:site|page)(?: web)?",
        "HOWMANY": r"combien(?: de)?", "ARE": r"(?:font|dans|valent)", "CONVERT": r"convertir|convertis", "HOWMUCH": r"combien (?:font|fait)|calculer?", "UNTIL": r"(?:combien de temps|combien de jours|dans combien de temps)(?: reste-t-il)?(?: (?:avant|jusqu'a))?|c'est quand", "INSTALL": r"installer?", "REMOVE": r"desinstaller?", "CLOSE": r"fermer?|quitter?", "ALLWINDOWS": r"tout(?:es)?(?: (?:fenetres|les fenetres|applications))?"},
    "comandi": _tutti(_FR_VOCI, COMUNI, COMUNI2),
    "inizi": [(r"demander? (?:a mocha )?(?=\S)", "chiedi "), (r"(?:contient|dans les fichiers) (?=\S)", "dentro "), (r"presse-papiers(?: |$)", "appunti "), (r"enregistrer session (?=\S)", "salva sessione "), (r"session (?=\S)", "sessione "), (r"(?:ocr|copier le texte|lire le texte)$", "testo"), (r"(?:enregistrer|enregistrement)$", "registra"), (r"minuteurs?$", "timer")],
    "hover": {"audio prossima": "changer de sortie;casque;enceintes", "audio": "mixeur;volume;audio;son", "schermi": "ecrans;moniteur;dupliquer l'ecran;projecteur", "oggi": "aujourd'hui;ma journee;bonjour", "riepilogo": "resume de la semaine;semaine", "tempo": "temps d'utilisation", "iltuomocha": "votre mocha;annee en chiffres;mon annee",
              "benessere": "eau;pauses;eau et pauses", "note": "notes;notes rapides", "attivita": "travail;etudes;activites", "dove": "ou en etions-nous;ou en etais-je;chronologie;historique", "lento": "lent;pourquoi c'est lent;qui consomme", "salute": "sante;diagnostic;problemes du pc", "driver": "pilotes;carte graphique",
              "ripristina": "restaurer;reparer;revenir en arriere;exporter les reglages", "pulizia": "nettoyage;nettoyer;espace disque;liberer de l'espace;disque plein", "windows": "programmes windows;exe;wine", "appunti": "presse-papiers;phrases pretes", "incolla": "coller comme;coller sans mise en forme;collage special", "custodia": "sauvegarde;backup;fichier supprime",
              "foto-iphone": "photos iphone;importer des photos", "lento rete": "qui utilise le reseau;internet lent;reseau lent", "pulizia mappa": "qu'est-ce qui prend de la place;gros dossiers;carte du disque", "sottotitoli": "sous-titres;transcrire", "detta": "dicter;dictee;ecrire avec la voix", "cattura": "capture;capture d'ecran",
              "cattura-lunga": "capture longue;page entiere", "trasmetti": "diffuser;diffuser sur la tele;miracast", "telefono": "telephone;pont rapide;associer le telephone", "perche": "ne s'ouvre pas;pourquoi ca ne s'ouvre pas", "testo": "texte rapide;phrases pretes"},
}
_PT_VOCI = """
quanto (?:tempo )?falta(?: (?:para|no|do))? {TIMER} => quanto manca al timer
que musica (?:e essa|e esta|esta tocando)|qual (?:e )?(?:musica|e musica)|o que esta tocando => che canzone è
(?:mudar?|trocar?) (?:de )?saida(?: de)? (?:audio|som) => cambia uscita audio
(?:copiar?|ler|extrair) texto da (?:tela|imagem) => copia il testo dallo schermo
captura longa => cattura lunga
(?:escolher?|pegar?|copiar?) cor(?: da tela)?|conta-gotas => contagocce
(?:estou|estamos) conectad[oa]s?(?: a internet| internet)?|tem internet|por que internet nao funciona => sono connesso a internet
(?:que|qual) (?:rede|wi-?fi)(?: (?:estou usando|uso))? => che rete sto usando
(?:qual (?:e )?)?(?:endereco )?ip => indirizzo ip
(?:mostrar?|abrir?|abre) ultimo (?:arquivo baixado|download) => mostra l'ultimo file scaricato
quanto espaco(?: livre)?(?: (?:tenho|tem|resta))?(?: no disco)? => quanto spazio ho
liberar?(?: espaco)?(?: no disco)?|limpar? (?:pc|disco) => libera spazio sul disco
o que copiei|que copiei => cosa ho copiato
(?:esvaziar?|limpar?) area de transferencia => svuota gli appunti
(?:quais|que) lembretes(?: tenho)?|(?:mostrar?|ver) lembretes => che promemoria ho
que horas sao => che ore sono
que dia (?:e )?(?:e )?hoje|que dia e|qual (?:e )?data(?: de hoje)? => che giorno è
que dia (?:e|sera) amanha => che giorno è domani
por que (?:{PC} )?(?:esta|e)(?: tao)? lento(?: {PC})? => perché il pc è lento
quanta bateria(?: (?:tenho|resta))?|bateria => quanta batteria ho
quanta (?:memoria|ram)(?: tenho)? => quanta memoria ho
temperatura(?: do {PC})? => temperatura del pc
(?:qual )?versao(?: do mocha os)?(?: tenho)? => versione di mocha os
{ON} (?:economia de (?:energia|bateria)|modo economia) => attiva il risparmio energetico
{ON} desempenho(?: maximo)? => attiva prestazioni al massimo
atualizar?(?: (?:{PC}|mocha os|apps|tudo))?|ha atualizacoes => aggiorna il sistema
(?:abrir? )?loja => apri lo store
(?:mudar?|trocar?) (?:de )?(?:papel de parede|fundo|tema) => cambia lo sfondo
(?:(?:mostrar?|ver) )?atalhos(?: (?:de|do) teclado)? => mostra le scorciatoie
(?:adicionar?|instalar?|configurar?) impressora => aggiungi una stampante
(?:organizar?|configurar?|duplicar?) telas? => disponi gli schermi
(?:o )?que tenho(?: para)? hoje => cosa ho oggi
onde (?:eu )?(?:estava|estavamos) => dove eravamo
(?:conectar?|parear?|emparelhar?) (?:celular|telefone|iphone) => collega il telefono
(?:transmitir?|transmite|enviar?)(?: tela)? (?:para|na|pra) (?:tv|televisao) => trasmetti alla tv
(?:fazer?|faca|faz) (?:backup|copia de seguranca) => apri custodia
por que (?:app )?nao abre(?: app)? => perché un'app non si apre
(?:como esta (?:tempo|clima)|previsao(?: do tempo)?|clima|tempo)(?: hoje)? => che tempo fa oggi
(?:como (?:vai estar|estara|esta) (?:tempo|clima)|previsao(?: do tempo)?(?: para| de)?|clima|tempo|vai chover) amanha => che tempo fa domani
"""
PT = {
    "riempitivi": r"por favor|o|a|os|as|um|uma|meu|minha|meus|minhas|voce pode|pode|agora|quero",
    "e": r"e depois|e entao|e|depois",
    "riscrivi": [(r"^(?:deixar?|deixe|coloca|coloque|p[oô]e) (?:a m[uú]sica |o som |o volume )?mais (alto|baixo)$", r"mais \1"), (r"^tir(?:a|e|ar) o som$", "mudo")],
    "ricordami": r"(?:me lembr[ae]|lembr[ae][- ]me|lembrar|(?:criar?|crie|novo|adicionar?|colocar?)(?: um)? lembrete|lembrete)(?: (?:de que|que|de|para))?", "legami": r"que|de|para|sobre",
    "nota": r"(?:criar?|crie|nova|anotar?|escrever?|adicionar?)(?: uma)? nota|nota|anot[ae]",
    "uno": r"uma?", "numeri": {"dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "quinze": 15, "vinte": 20, "trinta": 30},
    "unita": {"s": r"segundos?|seg", "m": r"minutos?|min", "h": r"horas?|h", "g": r"dias?", "w": r"semanas?", "M": r"mes(?:es)?", "y": r"anos?"},
    "pm": r"tarde|noite", "ora": r"(?P<h>\d{1,2})(?:(?:[:.]| ?h ?)(?P<min>\d{2}))?(?: ?h(?:oras?)?)?(?: da (?P<ap>manha|tarde|noite))?", "ora_nuda": r"(?P<h>\d{1,2})(?:h|:)(?P<min>\d{2})",
    "giorni": ["segundas?(?:-feiras?)?", "tercas?(?:-feiras?)?", "quartas?(?:-feiras?)?", "quintas?(?:-feiras?)?", "sextas?(?:-feiras?)?", "sabados?", "domingos?"],
    "mesi": ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
    "ogni": r"cada|todos? os|todas? as|toda|todo", "tra": r"em|daqui a|dentro de", "per": r"por|durante", "alle": r"as|a|pelas", "fino": r"ate as|ate a|ate", "il_giorno": r"(?:na |no |nesta |neste )?",
    "tra_mezza": r"(?:em|daqui a) meia hora", "per_mezza": r"por meia hora|durante meia hora",
    "ogni_giorno": [(r"(?:todas as|toda|cada) manhas?", "ogni mattina"), (r"(?:todas as|toda|cada) tardes?", "ogni pomeriggio"), (r"(?:todas as|toda|cada) noites?", "ogni sera"), (r"de segunda a sexta(?:-feira)?|(?:todo )?dias? (?:uteis|util)|(?:nos )?dias uteis", "ogni giorno feriale"), (r"todos os dias|todo dia|diariamente", "ogni giorno")],
    "parole_ora": [(r"(?:a )?meia-noite|(?:a )?meia noite", "a mezzanotte"), (r"(?:ao )?meio-dia|(?:ao )?meio dia", "a mezzogiorno")],
    "frazioni": [(r"as? (?P<h>\d{1,2}) e meia(?: da (?P<ap>manha|tarde|noite))?", " e mezza", False), (r"as? (?P<h>\d{1,2}) e quinze(?: da (?P<ap>manha|tarde|noite))?", " e un quarto", False)],
    "quando": [(r"depois de amanha", "dopodomani"), (r"amanha (?:de|pela) manha", "domani mattina"), (r"amanha (?:a|de|pela) tarde", "domani pomeriggio"), (r"amanha (?:a|de|pela) noite", "domani sera"), (r"hoje de manha|esta manha", "stamattina"), (r"hoje a tarde|esta tarde", "oggi pomeriggio"), (r"hoje a noite|esta noite", "stasera"), (r"amanha", "domani"), (r"hoje", "oggi")],
    "date": [r"(?:no )?(?:dia )?(?P<d>\d{1,2}) de MESE"],
    "cartelle": [(r"(?:pasta )?(?:de )?downloads", "scaricati"), (r"(?:pasta )?(?:de )?documentos", "documenti"), (r"(?:pasta )?(?:de )?(?:imagens|fotos)", "immagini"), (r"pasta (?:de )?musicas?", "musica"), (r"(?:pasta )?(?:de )?videos", "video"), (r"(?:pasta )?(?:da )?area de trabalho", "scrivania"), (r"pasta pessoal", "home")],
    "misure": [(r"milhas?", "miglia"), (r"pes?", "piedi"), (r"polegadas?", "pollici"), (r"libras?", "libbre"), (r"oncas?", "once"), (r"galoes|galao", "galloni"), (r"quilometros?", "km"), (r"centimetros?", "cm"), (r"metros?", "metri"), (r"quilos?|quilogramas?", "kg"), (r"gramas?", "grammi"), (r"litros?", "litri"), (r"dolar(?:es)?", "dollari"), (r"euros?", "euro"), (r"em|para", "in"), (r"vezes|x", "×"), (r"mais", "+"), (r"menos", "-"), (r"dividido por", "diviso"), (r"por cento", "%"), (r"de", "di")],
    "pagine": [(r"impressoras?", "stampante"), (r"wi-?fi|rede|internet", "rete"), (r"bluetooth", "bluetooth"), (r"som|audio", "suono"), (r"telas?|monitor", "schermo"), (r"aparencia|tema", "aspetto"), (r"notificacoes", "notifiche"), (r"energia|bateria", "energia"), (r"teclado|mouse|atalhos", "tastiera"), (r"apps?|aplicativos?", "app"), (r"contas?|usuarios?|senha", "account"), (r"sistema|idioma|data e hora|hora", "sistema"), (r"acessibilidade", "accessibilita"), (r"mocha ai", "mocha ai")],
    "feste": [(r"natal", "natale"), (r"ano novo|reveillon", "capodanno"), (r"pascoa", "pasqua")],
    "modi": [(r"concentracao|foco", "concentrazione"), (r"jogos?", "gioco"), (r"apresentacao", "presentazione"), (r"relax|relaxamento", "relax")],
    "macro": {
        "ON": r"ativar?|ative|ligar?|ligue|iniciar?|inicie|colocar?|coloque", "OFF": r"desativar?|desative|desligar?|desligue|parar?|pare", "ONW": r"ligado|ativado|on", "OFFW": r"desligado|desativado|off", "PC": r"pc|computador|sistema", "REBOOT": r"reiniciar?|reinicie", "SLEEP": r"suspender?|suspenda", "LOCK": r"bloquear?|bloqueie",
        "LOGOUT": r"sair|encerrar sessao", "SCREEN": r"tela", "WIFI": r"wi-?fi", "MIC": r"microfone", "NIGHT": r"(?:luz|modo|filtro) (?:noturn[ao]|noite)", "DND": r"(?:modo )?nao (?:perturbe|perturbar|incomodar)", "SUBS": r"legendas", "MUTE": r"mudo|silenciar?|silencie", "UNMUTE": r"reativar?|reative", "VOL": r"volume|som|audio",
        "SET": r"colocar?|coloque|ajustar?|ajuste|definir|defina|poe|aumentar?|aumente|abaixar?|diminuir?", "TO": r"em|para|no", "PCT": r"por cento", "MAX": r"(?:no |ao )?maximo", "MIN": r"(?:no |ao )?minimo", "UP": r"aumentar?|aumente|subir?", "DOWN": r"abaixar?|abaixe|baixar?|diminuir?|diminua|reduzir?|reduza", "BY": r"em",
        "BIT": r"pouco|um pouco", "LOT": r"muito", "MUCH": r"muito", "LOUDER": r"mais alto", "QUIETER": r"mais baixo", "UPW": r"mais alto", "DOWNW": r"mais baixo", "BRI": r"brilho(?: da tela)?", "BRIGHTER": r"mais brilho", "DIMMER": r"menos brilho", "MODE": r"modo", "FOCUS": r"(?:sessao de )?(?:concentracao|foco)", "OF": r"de|do|da",
        "MINUTES": r"minutos?|min", "HOURS": r"horas?|h", "SECONDS": r"segundos?|seg", "TIMER": r"timer|temporizador|cronometro", "ONEHOUR": r"hora", "HALFHOUR": r"meia hora", "MAKE": r"fazer?|faca|criar?|crie|tirar?|tire", "UNDO": r"desfazer?|desfaca|cancelar?|cancele", "PAUSE": r"pausar?|pause|parar?|pare", "SONG": r"musica|faixa|cancao",
        "PLAY": r"tocar?|toque|continuar?|continue|reproduzir?", "NEXT": r"proxima|seguinte", "PREV": r"anterior", "SKIP": r"proxima|pular?|pule", "SHOW": r"abrir?|abre|abra|mostrar?|mostre|ir para|va para|ver", "DESKTOP": r"area de trabalho", "SHOT": r"(?:captura(?: de)?(?: da)? tela|captura|print|screenshot)", "ALLSCREEN": r"tela inteira|toda tela",
        "RECORD": r"gravar?|grave", "EMPTY": r"esvaziar?|esvazie|limpar?", "TRASH": r"lixeira", "COPY": r"copiar?|copie", "MOVE": r"mover?|mova", "FILE": r"(?:arquivo )?", "INTO": r"para|em|na|no|pra", "NEWFOLDER": r"(?:nova )?pasta(?: chamada)?", "SETTINGS": r"configuracoes|ajustes", "SEARCH": r"buscar?|busque|procurar?|procure|pesquisar?|pesquise|encontrar?|achar?",
        "ONWEB": r"na (?:internet|web)|no google", "IN": r"no|na", "FILEW": r"(?:arquivo|documento|foto|pasta)", "SITE": r"(?:site|pagina)", "HOWMANY": r"quant[oa]s", "ARE": r"(?:sao|tem em)", "CONVERT": r"converter?|converta", "HOWMUCH": r"quanto (?:e|sao|da)|calcular?|calcule", "UNTIL": r"quanto(?: tempo)? falta para|quantos dias faltam para",
        "INSTALL": r"instalar?|instale", "REMOVE": r"desinstalar?|desinstale", "CLOSE": r"fechar?|feche", "ALLWINDOWS": r"tud[oa]|todas?(?: (?:janelas|apps))?"},
    "comandi": _tutti(_PT_VOCI, COMUNI, COMUNI2),
    "inizi": [(r"(?:perguntar?|pergunte)(?: ao mocha)? (?=\S)", "chiedi "), (r"(?:dentro|contem) (?=\S)", "dentro "), (r"area de transferencia(?: |$)", "appunti "), (r"salvar sessao (?=\S)", "salva sessione "), (r"sessao (?=\S)", "sessione "), (r"(?:ocr|copiar texto|ler texto)$", "testo"), (r"(?:gravar|gravacao)$", "registra"), (r"temporizador(?:es)?$", "timer")],
    "hover": {"audio prossima": "mudar saida;fones;caixas de som", "audio": "mixer;volume;audio;som", "schermi": "telas;monitor;duplicar tela;projetor", "oggi": "hoje;meu dia;bom dia", "riepilogo": "resumo da semana;semana", "tempo": "tempo de uso", "iltuomocha": "seu mocha;ano em numeros;meu ano", "benessere": "agua;pausas;agua e pausas",
              "note": "notas;notas rapidas", "attivita": "trabalho;estudo;atividades", "dove": "onde estavamos;onde eu estava;linha do tempo;historico", "lento": "lento;por que esta lento;o que consome", "salute": "saude;diagnostico;problemas do pc", "driver": "drivers;placa de video", "ripristina": "restaurar;reparar;voltar atras;exportar configuracoes",
              "pulizia": "limpeza;limpar;espaco em disco;liberar espaco;disco cheio", "windows": "programas windows;programas do windows;exe;wine", "appunti": "area de transferencia;frases prontas", "incolla": "colar como;colar sem formatacao;colar especial", "custodia": "backup;copia de seguranca;arquivo apagado", "foto-iphone": "fotos do iphone;importar fotos",
              "lento rete": "quem usa a rede;internet lenta;rede lenta", "pulizia mappa": "o que ocupa espaco;mapa do disco;pastas grandes", "sottotitoli": "legendas;transcrever audio", "detta": "ditar;ditado;escrever com a voz", "cattura": "captura;captura de tela;print", "cattura-lunga": "captura longa;pagina inteira",
              "trasmetti": "transmitir;transmitir para a tv;miracast", "telefono": "celular;telefone;ponte rapida;parear celular", "perche": "nao abre;por que nao abre", "testo": "texto rapido;frases prontas"},
}

LINGUE = {"en": EN, "es": ES, "de": DE, "fr": FR, "pt_BR": PT}
