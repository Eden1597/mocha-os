#!/bin/bash
# Mocha OS: installs or updates Mocha OS on Fedora KDE with one command.
#   bash <(curl -fsSL https://raw.githubusercontent.com/Eden1597/mocha-os/main/installa.sh)
# Options: --keep-look  keep the current look of the desktop
#          --file ZIP   use a file already downloaded (the checksum is still verified)
# It shows what it will do and asks before changing anything. Personal files are never touched.
# È tutto dentro una funzione: se lo scaricamento si interrompe a metà, non parte niente.
set -uo pipefail

# 1.4 ritirata: finché non c'è la versione corretta il comando si ferma qui, senza toccare niente.
case "${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}}" in
it*) echo "Una nuova versione di Mocha OS è in arrivo: la 1.4 è stata ritirata per un difetto. Non ho cambiato niente." ;;
es*) echo "Pronto habrá una nueva versión de Mocha OS: la 1.4 se ha retirado por un fallo. No he cambiado nada." ;;
de*) echo "Eine neue Version von Mocha OS ist in Arbeit: 1.4 wurde wegen eines Fehlers zurückgezogen. Es wurde nichts geändert." ;;
fr*) echo "Une nouvelle version de Mocha OS arrive : la 1.4 a été retirée à cause d'un défaut. Rien n'a été modifié." ;;
pt*) echo "Uma nova versão do Mocha OS está a caminho: a 1.4 foi retirada por causa de uma falha. Nada foi alterado." ;;
*) echo "A new version of Mocha OS is on its way: 1.4 has been withdrawn because of a fault. Nothing was changed." ;;
esac
echo "https://github.com/Eden1597/mocha-os"
exit 1

VERSIONE=1.4
IMPRONTA=62e63ab22657db5fd7b7c56bbf5100be9f1e061959f85f67f0fbafde445c3825
FEDORA=45
PLASMA=6.8
lavoro=
INDIRIZZO="https://github.com/Eden1597/mocha-os/releases/download/v$VERSIONE/Mocha-OS-$VERSIONE.zip"

testi() {
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}}" in
    it*) T_UTENTE="Lancialo dal tuo utente, senza sudo: la password la chiede lui."
         T_FEDORA="Serve Fedora $FEDORA con KDE Plasma, su un PC a 64 bit Intel o AMD. Questo PC non lo è: non ho cambiato niente."
         T_PLASMA="Serve KDE Plasma $PLASMA o più nuovo. Aggiorna il PC con «sudo dnf upgrade», riavvia e rilancia questo comando."
         T_SPAZIO="Servono almeno 5 GB liberi sul disco di sistema: libera un po' di spazio e rilancia."
         T_NUOVO="Installo Mocha OS $VERSIONE su questa Fedora. I tuoi file e le tue app restano."
         T_AGGIORNO="Aggiorno Mocha OS alla versione $VERSIONE. File, app e impostazioni restano."
         T_FONTI="Aggiungo due fonti di programmi fuori da Fedora (Copr): Darkly e Panel Colorizer."
         T_ASPETTO="Al prossimo accesso la scrivania prende l'aspetto di Mocha OS. Di quello di adesso tengo una copia."
         T_TENGO="L'aspetto della scrivania resta quello di adesso."
         T_CHIEDO="Continuo? [s/N] "; T_SI="sS"; T_ANNULLATO="Va bene, non ho cambiato niente."
         T_SCARICO="Scarico Mocha OS…"; T_NOSCARICO="Non riesco a scaricare Mocha OS. Controlla la connessione e rilancia: non ho cambiato niente."
         T_ROTTO="Il file scaricato non è quello giusto: mi fermo. Non ho cambiato niente."
         T_INSTALLO="Installo i pacchetti…"; T_ERRORE="L'installazione non è riuscita: l'errore è qui sopra. Puoi rilanciare lo stesso comando."
         T_FATTO="Fatto. Riavvia il PC per entrare in Mocha OS." ;;
    es*) T_UTENTE="Ejecútalo con tu usuario, sin sudo: la contraseña te la pedirá él."
         T_FEDORA="Hace falta Fedora $FEDORA con KDE Plasma, en un PC Intel o AMD de 64 bits. Este PC no lo es: no he cambiado nada."
         T_PLASMA="Hace falta KDE Plasma $PLASMA o posterior. Actualiza el PC con «sudo dnf upgrade», reinicia y vuelve a ejecutar este comando."
         T_SPAZIO="Hacen falta al menos 5 GB libres en el disco del sistema: libera espacio y vuelve a ejecutarlo."
         T_NUOVO="Voy a instalar Mocha OS $VERSIONE en esta Fedora. Tus archivos y aplicaciones se conservan."
         T_AGGIORNO="Voy a actualizar Mocha OS a la versión $VERSIONE. Archivos, aplicaciones y ajustes se conservan."
         T_FONTI="Añado dos fuentes de programas ajenas a Fedora (Copr): Darkly y Panel Colorizer."
         T_ASPETTO="En el próximo inicio de sesión el escritorio tendrá el aspecto de Mocha OS. Guardo una copia del actual."
         T_TENGO="El aspecto del escritorio se queda como está."
         T_CHIEDO="¿Continúo? [s/N] "; T_SI="sS"; T_ANNULLATO="De acuerdo, no he cambiado nada."
         T_SCARICO="Descargando Mocha OS…"; T_NOSCARICO="No puedo descargar Mocha OS. Comprueba la conexión y vuelve a intentarlo: no he cambiado nada."
         T_ROTTO="El archivo descargado no es el correcto: me detengo. No he cambiado nada."
         T_INSTALLO="Instalando los paquetes…"; T_ERRORE="La instalación ha fallado: el error está aquí arriba. Puedes volver a ejecutar el mismo comando."
         T_FATTO="Listo. Reinicia el PC para entrar en Mocha OS." ;;
    de*) T_UTENTE="Bitte mit deinem Benutzer ausführen, ohne sudo: Das Passwort wird bei Bedarf abgefragt."
         T_FEDORA="Benötigt wird Fedora $FEDORA mit KDE Plasma auf einem 64-Bit-PC mit Intel oder AMD. Das trifft hier nicht zu: Es wurde nichts geändert."
         T_PLASMA="Benötigt wird KDE Plasma $PLASMA oder neuer. Aktualisiere den PC mit „sudo dnf upgrade“, starte neu und führe diesen Befehl noch einmal aus."
         T_SPAZIO="Auf der Systemfestplatte müssen mindestens 5 GB frei sein: Schaffe Platz und versuche es noch einmal."
         T_NUOVO="Mocha OS $VERSIONE wird auf diesem Fedora installiert. Deine Dateien und Apps bleiben erhalten."
         T_AGGIORNO="Mocha OS wird auf Version $VERSIONE aktualisiert. Dateien, Apps und Einstellungen bleiben erhalten."
         T_FONTI="Zwei Paketquellen außerhalb von Fedora (Copr) kommen dazu: Darkly und Panel Colorizer."
         T_ASPETTO="Ab der nächsten Anmeldung sieht der Schreibtisch aus wie Mocha OS. Vom jetzigen Aussehen wird eine Kopie aufbewahrt."
         T_TENGO="Das Aussehen des Schreibtischs bleibt, wie es ist."
         T_CHIEDO="Fortfahren? [j/N] "; T_SI="jJ"; T_ANNULLATO="In Ordnung, es wurde nichts geändert."
         T_SCARICO="Mocha OS wird heruntergeladen…"; T_NOSCARICO="Mocha OS lässt sich nicht herunterladen. Prüfe die Verbindung und versuche es noch einmal: Es wurde nichts geändert."
         T_ROTTO="Die heruntergeladene Datei ist nicht die richtige: Abbruch. Es wurde nichts geändert."
         T_INSTALLO="Pakete werden installiert…"; T_ERRORE="Die Installation ist fehlgeschlagen: Der Fehler steht hier oben. Du kannst denselben Befehl noch einmal ausführen."
         T_FATTO="Fertig. Starte den PC neu, um Mocha OS zu öffnen." ;;
    fr*) T_UTENTE="Lancez-le depuis votre compte, sans sudo : il demandera lui-même le mot de passe."
         T_FEDORA="Il faut Fedora $FEDORA avec KDE Plasma, sur un PC Intel ou AMD 64 bits. Ce n’est pas le cas ici : rien n’a été modifié."
         T_PLASMA="Il faut KDE Plasma $PLASMA ou plus récent. Mettez le PC à jour avec « sudo dnf upgrade », redémarrez et relancez cette commande."
         T_SPAZIO="Il faut au moins 5 Go libres sur le disque système : libérez de la place et relancez."
         T_NUOVO="Je vais installer Mocha OS $VERSIONE sur cette Fedora. Vos fichiers et vos applications sont conservés."
         T_AGGIORNO="Je vais mettre à jour Mocha OS vers la version $VERSIONE. Fichiers, applications et réglages sont conservés."
         T_FONTI="J’ajoute deux sources de logiciels hors de Fedora (Copr) : Darkly et Panel Colorizer."
         T_ASPETTO="À la prochaine connexion, le bureau prendra l’apparence de Mocha OS. Je garde une copie de l’actuelle."
         T_TENGO="L’apparence du bureau reste la même."
         T_CHIEDO="Continuer ? [o/N] "; T_SI="oO"; T_ANNULLATO="D’accord, rien n’a été modifié."
         T_SCARICO="Téléchargement de Mocha OS…"; T_NOSCARICO="Impossible de télécharger Mocha OS. Vérifiez la connexion et relancez : rien n’a été modifié."
         T_ROTTO="Le fichier téléchargé n’est pas le bon : je m’arrête. Rien n’a été modifié."
         T_INSTALLO="Installation des paquets…"; T_ERRORE="L’installation a échoué : l’erreur est affichée ci-dessus. Vous pouvez relancer la même commande."
         T_FATTO="Terminé. Redémarrez le PC pour entrer dans Mocha OS." ;;
    pt*) T_UTENTE="Execute com o seu usuário, sem sudo: a senha será pedida quando for preciso."
         T_FEDORA="É preciso ter o Fedora $FEDORA com KDE Plasma, em um PC Intel ou AMD de 64 bits. Este PC não tem: nada foi alterado."
         T_PLASMA="É preciso ter o KDE Plasma $PLASMA ou mais novo. Atualize o PC com “sudo dnf upgrade”, reinicie e execute este comando de novo."
         T_SPAZIO="São necessários pelo menos 5 GB livres no disco do sistema: libere espaço e execute de novo."
         T_NUOVO="Vou instalar o Mocha OS $VERSIONE neste Fedora. Seus arquivos e aplicativos continuam aqui."
         T_AGGIORNO="Vou atualizar o Mocha OS para a versão $VERSIONE. Arquivos, aplicativos e configurações continuam aqui."
         T_FONTI="Adiciono duas fontes de programas fora do Fedora (Copr): Darkly e Panel Colorizer."
         T_ASPETTO="No próximo acesso, a área de trabalho terá a aparência do Mocha OS. Guardo uma cópia da atual."
         T_TENGO="A aparência da área de trabalho continua como está."
         T_CHIEDO="Continuar? [s/N] "; T_SI="sS"; T_ANNULLATO="Tudo bem, nada foi alterado."
         T_SCARICO="Baixando o Mocha OS…"; T_NOSCARICO="Não consigo baixar o Mocha OS. Verifique a conexão e tente de novo: nada foi alterado."
         T_ROTTO="O arquivo baixado não é o correto: vou parar. Nada foi alterado."
         T_INSTALLO="Instalando os pacotes…"; T_ERRORE="A instalação falhou: o erro está logo acima. Você pode executar o mesmo comando de novo."
         T_FATTO="Pronto. Reinicie o PC para entrar no Mocha OS." ;;
    *)   T_UTENTE="Run it as your own user, without sudo: it asks for the password itself."
         T_FEDORA="You need Fedora $FEDORA with KDE Plasma, on a 64-bit Intel or AMD PC. This PC is different: nothing was changed."
         T_PLASMA="You need KDE Plasma $PLASMA or newer. Update the PC with “sudo dnf upgrade”, restart and run this command again."
         T_SPAZIO="You need at least 5 GB free on the system disk: make some room and run it again."
         T_NUOVO="This installs Mocha OS $VERSIONE on this Fedora. Your files and apps stay."
         T_AGGIORNO="This updates Mocha OS to version $VERSIONE. Files, apps and settings stay."
         T_FONTI="It adds two software sources from outside Fedora (Copr): Darkly and Panel Colorizer."
         T_ASPETTO="From the next sign-in the desktop gets the Mocha OS look. A copy of the current one is kept."
         T_TENGO="The look of the desktop stays as it is."
         T_CHIEDO="Continue? [y/N] "; T_SI="yY"; T_ANNULLATO="All right, nothing was changed."
         T_SCARICO="Downloading Mocha OS…"; T_NOSCARICO="Mocha OS can't be downloaded. Check the connection and try again: nothing was changed."
         T_ROTTO="The downloaded file is not the right one, so this stops here. Nothing was changed."
         T_INSTALLO="Installing the packages…"; T_ERRORE="The installation failed: the error is shown above. You can run the same command again."
         T_FATTO="Done. Restart the PC to enter Mocha OS." ;;
    esac
}

basta() { printf '\n%s\n' "$1" >&2; exit 1; }

fonte() {       # PROPRIETARIO PROGETTO NOME: la stessa che scriverebbe «dnf copr enable»
    local f="/etc/yum.repos.d/_copr:copr.fedorainfracloud.org:$1:$2.repo" b="https://download.copr.fedorainfracloud.org/results/$1/$2"
    [ -e "$f" ] && return 0
    # priority: la stessa Darkly può esserci anche in altre fonti, costruita per un altro KDE
    printf '[copr:copr.fedorainfracloud.org:%s:%s]\nname=%s (Copr)\nbaseurl=%s/fedora-$releasever-$basearch/\ntype=rpm-md\nskip_if_unavailable=True\ngpgcheck=1\ngpgkey=%s/pubkey.gpg\nrepo_gpgcheck=0\nenabled=1\nenabled_metadata=1\npriority=90\n' \
        "$1" "$2" "$3" "$b" "$b" | sudo tee "$f" >/dev/null
}

principale() {
    local tieni=0 zip="" id="" vid="" plasma nuovo=1 r pacchetti
    while [ $# -gt 0 ]; do
        case "$1" in
            --keep-look) tieni=1 ;;
            --file) zip=$(readlink -f "${2:-}"); shift ;;
            *) echo "?: $1" >&2; exit 2 ;;
        esac
        shift
    done
    testi
    [ "$(id -u)" != 0 ] || basta "$T_UTENTE"
    id=$(. /etc/os-release; echo "$ID"); vid=$(. /etc/os-release; echo "$VERSION_ID")
    { [ "$id" = fedora ] || [ "$id" = mochaos ]; } && [ "$vid" = "$FEDORA" ] && [ "$(uname -m)" = x86_64 ] \
        && [ ! -e /run/ostree-booted ] && rpm -q plasma-workspace >/dev/null || basta "$T_FEDORA"
    plasma=$(rpm -q --qf '%{VERSION}\n' plasma-workspace | head -n 1)
    [ "$(printf '%s\n' "$PLASMA" "$plasma" | sort -V | head -n 1)" = "$PLASMA" ] || basta "$T_PLASMA"
    [ "$(df --output=avail -k /usr | tail -n 1)" -ge 5000000 ] || basta "$T_SPAZIO"
    rpm -q mocha-os >/dev/null && nuovo=0

    printf '\n  Mocha OS\n\n'
    if [ $nuovo = 1 ]; then
        printf '  • %s\n' "$T_NUOVO" "$T_FONTI"
        [ $tieni = 1 ] && printf '  • %s\n' "$T_TENGO" || printf '  • %s\n' "$T_ASPETTO"
    else
        printf '  • %s\n' "$T_AGGIORNO" "$T_FONTI"
    fi
    printf '\n'
    read -r -p "$T_CHIEDO" r </dev/tty || r=
    case "$r" in ["$T_SI"]*) ;; *) echo "$T_ANNULLATO"; exit 0 ;; esac

    lavoro=$(mktemp -d /var/tmp/mocha-os.XXXXXX) || exit 1
    trap 'rm -rf "$lavoro"' EXIT
    if [ -z "$zip" ]; then
        printf '\n%s\n' "$T_SCARICO"
        zip="$lavoro/mocha.zip"
        curl -fL --retry 3 --progress-bar -o "$zip" "$INDIRIZZO" || basta "$T_NOSCARICO"
    fi
    [ "$(sha256sum "$zip" 2>/dev/null | cut -d' ' -f1)" = "$IMPRONTA" ] || basta "$T_ROTTO"
    python3 -m zipfile -e "$zip" "$lavoro" || basta "$T_ROTTO"

    printf '\n%s\n' "$T_INSTALLO"
    sudo -v || basta "$T_ANNULLATO"
    fonte deltacopy darkly Darkly && fonte peridot-augustus plasma-panel-colorizer "Panel Colorizer" || basta "$T_ERRORE"
    pacchetti=("$lavoro/Mocha-OS-$VERSIONE"/mocha-os-"$VERSIONE"-*.rpm "$lavoro/Mocha-OS-$VERSIONE"/mocha-testata-*.rpm)
    # la schermata di accesso di Mocha OS è fatta per quella di Plasma: chi usa ancora SDDM tiene la sua
    [ "$(basename "$(readlink -f /etc/systemd/system/display-manager.service)")" != plasmalogin.service ] \
        || pacchetti+=("$lavoro/Mocha-OS-$VERSIONE"/mocha-os-login-*.rpm)
    sudo dnf install -y "${pacchetti[@]}" darkly plasma-panel-colorizer merkuro kdepim-runtime qt6-qtwebengine || basta "$T_ERRORE"
    if [ $nuovo = 1 ] && [ $tieni = 0 ]; then
        mkdir -p "${HOME:?}/.config/mochaos" && : >"$HOME/.config/mochaos/aspetto-di-mocha"
    fi
    printf '\n%s\n' "$T_FATTO"
}

principale "$@"
