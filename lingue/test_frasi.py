"""I comandi scritti nelle altre lingue danno la stessa frase italiana.  python3 -m pytest lingue/test_frasi.py"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frasi  # noqa: E402
import frasi_dati  # noqa: E402

ATTESE = {
    "en": """turn on wifi = accendi il wi-fi
turn the wifi off = spegni il wi-fi
set volume to 40% = volume al 40%
turn up the volume a bit = alza un po' il volume
mute = togli l'audio
make the screen brighter = alza la luminosità
remind me tomorrow at 9 to call Luca = ricordami domani alle 9 di call Luca
remind me to call mom in 10 minutes = ricordami tra 10 minuti di call mom
remind me every Monday at 9:30 pm to go out = ricordami ogni lunedi alle 21:30 di go out
remind me on March 5 at 3 pm about the dentist = ricordami il 5 marzo alle 15 di the dentist
remind me at half past 7 to eat = ricordami alle 7 e mezza di eat
10 minute timer = timer di 10 minuti
do not disturb for an hour = attiva non disturbare per un'ora
note: buy milk = nota: buy milk
open Firefox = apri Firefox
open downloads = apri la cartella scaricati
open printer settings = apri le impostazioni stampante
how many km are 5 miles = converti 5 miglia in km
turn off the pc at 11 pm = spegni il pc alle 23
turn on the night light and set the volume to 20 = accendi la luce notturna e volume al 20%
copy report.pdf to documents = copia in documenti il file report.pdf
go to github.com = apri il sito github.com
game mode = attiva la modalità gioco
search youtube for lofi = cerca su youtube lofi""",
    "es": """enciende el wifi = accendi il wi-fi
apaga el bluetooth = spegni il bluetooth
pon el volumen al 40% = volume al 40%
sube un poco el volumen = alza un po' il volume
silencio = togli l'audio
baja el brillo = abbassa la luminosità
recuérdame mañana a las 9 llamar a Luca = ricordami domani alle 9 di llamar a Luca
recuérdame comprar pan en 10 minutos = ricordami tra 10 minuti di comprar pan
recuérdame todos los lunes a las 9 de la noche sacar la basura = ricordami ogni lunedi alle 21 di sacar la basura
recuérdame el 5 de marzo a las 15:30 ir al dentista = ricordami il 5 marzo alle 15:30 di ir al dentista
temporizador de 10 minutos = timer di 10 minuti
no molestar durante una hora = attiva non disturbare per un'ora
nota: comprar leche = nota: comprar leche
abre Firefox = apri Firefox
abre la carpeta de descargas = apri la cartella scaricati
abre los ajustes de impresora = apri le impostazioni stampante
¿cuántos km son 5 millas? = converti 5 miglia in km
apaga el PC a las 11 de la noche = spegni il pc alle 23
enciende la luz nocturna y pon el volumen al 20 = accendi la luce notturna e volume al 20%
copia informe.pdf a documentos = copia in documenti il file informe.pdf
modo juego = attiva la modalità gioco
busca en YouTube lofi = cerca su youtube lofi
¿qué tiempo hace mañana? = che tempo fa domani
siguiente canción = prossima canzone
reinicia el ordenador = riavvia il pc
instala GIMP = installa GIMP""",
    "de": """WLAN einschalten = accendi il wi-fi
schalte das WLAN aus = spegni il wi-fi
mach Bluetooth an = accendi il bluetooth
Lautstärke auf 40% = volume al 40%
stelle die Lautstärke auf 40 Prozent = volume al 40%
mach die Musik etwas leiser = abbassa un po' il volume
lauter = alza il volume
Helligkeit erhöhen = alza la luminosità
erinnere mich morgen um 9 daran, Luca anzurufen = ricordami domani alle 9 di Luca anzurufen
erinnere mich in 10 Minuten an den Ofen = ricordami tra 10 minuti di den Ofen
erinnere mich jeden Montag um 21:30 Uhr an den Müll = ricordami ogni lunedi alle 21:30 di den Müll
erinnere mich am 5. März um 15 Uhr an den Zahnarzt = ricordami il 5 marzo alle 15 di den Zahnarzt
erinnere mich um halb 8 ans Essen = ricordami alle 7 e mezza di Essen
Timer 10 Minuten = timer di 10 minuti
nicht stören für eine Stunde = attiva non disturbare per un'ora
Notiz: Milch kaufen = nota: Milch kaufen
öffne Firefox = apri Firefox
öffne Downloads = apri la cartella scaricati
öffne die Drucker-Einstellungen = apri le impostazioni stampante
wie viele km sind 5 Meilen = quanti km sono 5 miglia
fahre den PC um 23 Uhr herunter = spegni il pc alle 23
PC in 30 Minuten herunterfahren = spegni il pc tra 30 minuti
starte den PC neu = riavvia il pc
Nachtlicht einschalten und Lautstärke auf 20 = accendi la luce notturna e volume al 20%
kopiere Bericht.pdf in Dokumente = copia in documenti il file Bericht.pdf
Spielmodus = attiva la modalità gioco
suche auf YouTube Lofi = cerca su youtube Lofi
wie wird das Wetter morgen? = che tempo fa domani
nächstes Lied = prossima canzone
installiere GIMP = installa GIMP
schließe Spotify = chiudi Spotify""",
    "fr": """allume le wifi = accendi il wi-fi
désactive le Bluetooth = spegni il bluetooth
mets le volume à 40 % = volume al 40%
augmente un peu le volume = alza un po' il volume
coupe le son = togli l'audio
baisse la luminosité = abbassa la luminosità
rappelle-moi demain à 9h d'appeler Luca = ricordami domani alle 9 di appeler Luca
rappelle-moi dans 10 minutes de sortir le gâteau = ricordami tra 10 minuti di sortir le gâteau
rappelle-moi tous les lundis à 21h30 de sortir la poubelle = ricordami ogni lunedi alle 21:30 di sortir la poubelle
rappelle-moi le 5 mars à 15 h d'aller chez le dentiste = ricordami il 5 marzo alle 15 di aller chez le dentiste
minuteur 10 minutes = timer di 10 minuti
ne pas déranger pendant une heure = attiva non disturbare per un'ora
note : acheter du lait = nota: acheter du lait
ouvre Firefox = apri Firefox
ouvre les téléchargements = apri la cartella scaricati
ouvre les réglages de l'imprimante = apri le impostazioni della stampante
combien de km font 5 miles = quanti km sono 5 miglia
éteins le PC à 23h = spegni il pc alle 23
allume l'éclairage nocturne et mets le volume à 20 = accendi la luce notturna e volume al 20%
copie rapport.pdf dans documents = copia in documenti il file rapport.pdf
mode jeu = attiva la modalità gioco
cherche sur YouTube lofi = cerca su youtube lofi
quel temps fait-il demain ? = che tempo fa domani
chanson suivante = prossima canzone
redémarre l'ordinateur = riavvia il pc
installe GIMP = installa GIMP""",
    "pt_BR": """ligar o wifi = accendi il wi-fi
desligue o Bluetooth = spegni il bluetooth
coloque o volume em 40% = volume al 40%
aumente um pouco o volume = alza un po' il volume
mudo = togli l'audio
diminua o brilho = abbassa la luminosità
me lembre amanhã às 9 de ligar para o Luca = ricordami domani alle 9 di ligar para o Luca
me lembre de tirar o bolo em 10 minutos = ricordami tra 10 minuti di tirar o bolo
me lembre toda segunda às 21h30 de tirar o lixo = ricordami ogni lunedi alle 21:30 di tirar o lixo
me lembre no dia 5 de março às 3 da tarde de ir ao dentista = ricordami il 5 marzo alle 15 di ir ao dentista
timer de 10 minutos = timer di 10 minuti
não perturbe por uma hora = attiva non disturbare per un'ora
nota: comprar leite = nota: comprar leite
abra o Firefox = apri Firefox
abra a pasta de downloads = apri la cartella scaricati
abra as configurações de impressora = apri le impostazioni stampante
quantos km são 5 milhas = quanti km sono 5 miglia
desligue o PC às 11 da noite = spegni il pc alle 23
ligue a luz noturna e coloque o volume em 20 = accendi la luce notturna e volume al 20%
copie relatorio.pdf para documentos = copia in documenti il file relatorio.pdf
modo jogo = attiva la modalità gioco
busque no YouTube lofi = cerca su youtube lofi
previsão do tempo amanhã = che tempo fa domani
próxima música = prossima canzone
reinicie o computador = riavvia il pc
instale o GIMP = installa GIMP""",
}
CASI = [(l, *r.split(" = ")) for l, righe in ATTESE.items() for r in righe.split("\n")]


@pytest.mark.parametrize("lingua,detto,atteso", CASI)
def test_stessa_frase(lingua, detto, atteso):
    assert frasi._frasari.setdefault(lingua, frasi.Frasario(lingua)).italiano(detto).lower().strip("?") == atteso.lower()


@pytest.mark.parametrize("lingua,detto", [("en", "tell me a joke about cats"), ("en", "why is the sky blue"), ("es", "cuéntame un chiste"), ("de", "erzähl mir einen Witz"),
                                          ("fr", "raconte-moi une blague"), ("pt_BR", "conte uma piada"), ("it", "alza il volume")])
def test_il_resto_non_si_tocca(lingua, detto):
    assert frasi.italiano(detto, lingua) == detto


def test_hover_e_promemoria():
    assert frasi.hover("ask how do I boil an egg", "en") == "chiedi how do I boil an egg"
    assert frasi.quando("tomorrow at 9 call Luca", "en") == "domani alle 9 di call Luca"
    assert frasi.quando("ricordami domani alle 9 di call Luca at 10 pm", "en") == "ricordami domani alle 9 di call Luca at 10 pm"
    assert "cleanup" in frasi.parole_hover("pulizia", "en") and frasi.parole_hover("pulizia", "it") == []


def test_ogni_lingua_ha_tutto():
    for l, d in frasi_dati.LINGUE.items():
        assert set(d["hover"]) >= {"pulizia", "appunti", "telefono"} and len(d["giorni"]) == 7 and len(d["mesi"]) == 12, l
