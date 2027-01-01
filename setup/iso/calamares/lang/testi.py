"""Le frasi dell'installatore nelle altre lingue. L'italiano sta in genera.py (VOCE), con le stesse chiavi: l'inglese di Calamares.

Ordine: inglese, spagnolo, tedesco, francese, portoghese del Brasile. None = va bene la frase ufficiale.
Come negli strumenti: es «tú», de «du», fr «vous», pt «você».
"""
LINGUE = ("en", "es", "de", "fr", "pt_BR")
ROSSO = '<font color="#f38ba8">%s</font>'

# avviso chiesto da Fedora a chi distribuisce un sistema derivato: titolo, frase, «Fedora originale»
AVVISO = {
    "it_IT": ("Installa %1", "Basato su Fedora Linux, ma non fornito né assistito dal Progetto Fedora.", "Fedora originale"),
    "en": ("Install %1", "Based on Fedora Linux, but not provided or supported by the Fedora Project.", "Original Fedora"),
    "es": ("Instala %1", "Basado en Fedora Linux, pero no lo ofrece ni le da soporte el Proyecto Fedora.", "Fedora original"),
    "de": ("%1 installieren", "Basiert auf Fedora Linux, wird aber nicht vom Fedora-Projekt bereitgestellt oder unterstützt.", "Original-Fedora"),
    "fr": ("Installer %1", "Basé sur Fedora Linux, mais ni fourni ni pris en charge par le projet Fedora.", "Fedora d'origine"),
    "pt_BR": ("Instalar %1", "Baseado no Fedora Linux, mas não fornecido nem mantido pelo Projeto Fedora.", "Fedora original"),
}

VOCE = {
    "%1 Installer": ("Install %1", "Instalar %1", "%1 installieren", "Installer %1", "Instalar %1"),
    "This program will ask you some questions and set up %2 on your computer.": (
        "A few questions, then %2 installs itself.", "Unas pocas preguntas y %2 se instala solo.", "Ein paar Fragen, dann installiert sich %2 von selbst.",
        "Quelques questions, puis %2 s'installe tout seul.", "Poucas perguntas e o %2 se instala sozinho."),
    "Requirements checking for module '%1' is complete.": (
        "Checking whether the PC is suitable…", "Compruebo si el PC es adecuado…", "Es wird geprüft, ob der PC geeignet ist…", "Vérification du PC…", "Verificando se o PC é adequado…"),
    "System-requirements checking is complete.": ("Check finished.", "Comprobación terminada.", "Prüfung beendet.", "Vérification terminée.", "Verificação concluída."),
    "Partitions": ("Disk", "Disco", "Laufwerk", "Disque", "Disco"),
    "Users": ("Account", "Cuenta", "Konto", "Compte", "Conta"),
    "Welcome": (None, "Bienvenida", "Willkommen", "Bienvenue", "Início"),
    "Finish": ("Done", "Fin", "Fertig", "Fin", "Fim"),
    "Select storage de&vice:": ("Install o&n:", "Instalar e&n:", "I&nstallieren auf:", "I&nstaller sur :", "I&nstalar em:"),
    "Current:": ("Now:", "Ahora:", "Jetzt:", "Maintenant :", "Agora:"),
    "Unpartitioned space or unknown partition table": (
        "Empty or unrecognised space", "Espacio vacío o no reconocido", "Leer oder nicht erkannt", "Espace vide ou non reconnu", "Espaço vazio ou não reconhecido"),
    '<strong>Erase disk</strong><br/>This will <font color="red">delete</font> all data currently present on the selected storage device.': (
        "<strong>Use the whole disk</strong><br/>" + ROSSO % "Deletes everything" + " on the disk: files, programs and other systems.",
        "<strong>Usar todo el disco</strong><br/>" + ROSSO % "Borra todo" + " lo que hay en el disco: archivos, programas y otros sistemas.",
        "<strong>Ganzes Laufwerk verwenden</strong><br/>" + ROSSO % "Löscht alles" + " auf dem Laufwerk: Dateien, Programme und andere Systeme.",
        "<strong>Utiliser tout le disque</strong><br/>" + ROSSO % "Efface tout" + " ce qui est sur le disque : fichiers, programmes et autres systèmes.",
        "<strong>Usar o disco inteiro</strong><br/>" + ROSSO % "Apaga tudo" + " o que está no disco: arquivos, programas e outros sistemas."),
    "<strong>Install alongside</strong><br/>The installer will shrink a partition to make room for %1.": (
        "<strong>Next to the current system</strong><br/>Shrinks a partition to make room for %1. Copy your important files elsewhere first.",
        "<strong>Junto al sistema actual</strong><br/>Reduce una partición para hacer sitio a %1. Antes copia en otro lugar los archivos importantes.",
        "<strong>Neben dem vorhandenen System</strong><br/>Verkleinert eine Partition, um Platz für %1 zu schaffen. Kopiere vorher wichtige Dateien an einen anderen Ort.",
        "<strong>À côté du système actuel</strong><br/>Réduit une partition pour faire de la place à %1. Copiez d'abord ailleurs vos fichiers importants.",
        "<strong>Ao lado do sistema atual</strong><br/>Reduz uma partição para abrir espaço para o %1. Antes, copie os arquivos importantes para outro lugar."),
    "<strong>Replace a partition</strong><br/>Replaces a partition with %1.": (
        "<strong>Replace a partition</strong><br/>" + ROSSO % "Deletes" + " the partition you choose and puts %1 there. The others stay as they are.",
        "<strong>Reemplazar una partición</strong><br/>" + ROSSO % "Borra" + " la partición que elijas y pone %1 en ella. Las demás se quedan como están.",
        "<strong>Eine Partition ersetzen</strong><br/>" + ROSSO % "Löscht" + " die gewählte Partition und installiert dort %1. Die anderen bleiben unverändert.",
        "<strong>Remplacer une partition</strong><br/>" + ROSSO % "Efface" + " la partition choisie et y met %1. Les autres ne changent pas.",
        "<strong>Substituir uma partição</strong><br/>" + ROSSO % "Apaga" + " a partição escolhida e coloca o %1 nela. As outras ficam como estão."),
    "<strong>Manual partitioning</strong><br/>You can create or resize partitions yourself.": (
        "<strong>Choose the partitions yourself</strong><br/>For those who already know how to divide the disk.",
        "<strong>Elegir tú las particiones</strong><br/>Para quien ya sabe cómo dividir el disco.",
        "<strong>Partitionen selbst wählen</strong><br/>Für alle, die schon wissen, wie sie das Laufwerk aufteilen.",
        "<strong>Choisir vous-même les partitions</strong><br/>Pour qui sait déjà comment diviser le disque.",
        "<strong>Escolher as partições</strong><br/>Para quem já sabe como dividir o disco."),
    "Type here to test your keyboard": ("Try the keyboard here", "Prueba el teclado aquí", "Tastatur hier ausprobieren", "Essayez le clavier ici", "Teste o teclado aqui"),
    "Type here to test your keyboard…": ("Try the keyboard here", "Prueba el teclado aquí", "Tastatur hier ausprobieren", "Essayez le clavier ici", "Teste o teclado aqui"),
    "Switch Keyboard:": ("Switch keyboard:", "Cambiar de teclado:", "Tastatur wechseln:", "Changer de clavier :", "Trocar o teclado:"),
    "What is your name?": (None, "¿Cómo te llamas?", "Wie heißt du?", "Comment vous appelez-vous ?", "Como você se chama?"),
    "Your Full Name": ("First and last name", "Nombre y apellidos", "Vor- und Nachname", "Prénom et nom", "Nome e sobrenome"),
    "What name do you want to use to log in?": (
        "Name for signing in to the PC", "Nombre para entrar en el PC", "Name für die Anmeldung am PC", "Nom pour ouvrir la session", "Nome para entrar no PC"),
    "login": ("lowercase, no spaces", "minúsculas, sin espacios", "Kleinbuchstaben, ohne Leerzeichen", "minuscules, sans espaces", "minúsculas, sem espaços"),
    "En&crypt system": (
        "En&crypt the disk. If you lose the password, you lose your data.", "&Cifrar el disco. Si pierdes la contraseña, pierdes los datos.",
        "Laufwerk vers&chlüsseln. Ohne das Passwort sind deine Daten verloren.", "&Chiffrer le disque. Si vous perdez le mot de passe, vous perdez vos données.",
        "&Criptografar o disco. Se perder a senha, você perde os dados."),
    "Passphrase": ("Disk password", "Contraseña del disco", "Passwort des Laufwerks", "Mot de passe du disque", "Senha do disco"),
    "Confirm passphrase": ("Repeat the password", "Repite la contraseña", "Passwort wiederholen", "Répétez le mot de passe", "Repita a senha"),
    "Password is too short": ("At least 6 characters", "Al menos 6 caracteres", "Mindestens 6 Zeichen", "Au moins 6 caractères", "Pelo menos 6 caracteres"),
    "What is the name of this computer?": ("What is this PC called?", "¿Cómo se llama este PC?", "Wie heißt dieser PC?", "Comment s'appelle ce PC ?", "Como se chama este PC?"),
    "<small>This name will be used if you make the computer visible to others on a network.</small>": (
        "<small>The other devices on your network can see it.</small>", "<small>Lo ven los demás dispositivos de tu red.</small>",
        "<small>Andere Geräte in deinem Netzwerk sehen ihn.</small>", "<small>Les autres appareils de votre réseau le voient.</small>",
        "<small>Os outros dispositivos da sua rede veem esse nome.</small>"),
    "Computer Name": ("PC name", "Nombre del PC", "Name des PCs", "Nom du PC", "Nome do PC"),
    "Choose a password to keep your account safe.": ("Choose a password", "Elige una contraseña", "Wähle ein Passwort", "Choisissez un mot de passe", "Escolha uma senha"),
    "Repeat Password": ("Repeat the password", "Repite la contraseña", "Passwort wiederholen", "Répétez le mot de passe", "Repita a senha"),
    "Log in automatically without asking for the password.": (
        "Sign in without asking for the password", "Entrar sin pedir la contraseña", "Ohne Passwortabfrage anmelden", "Ouvrir la session sans demander le mot de passe", "Entrar sem pedir a senha"),
    "<small>If more than one person will use this computer, you can create multiple accounts after installation.</small>": (
        "<small>If several people use the PC, add the other accounts later.</small>", "<small>Si varias personas usan el PC, añade después las otras cuentas.</small>",
        "<small>Wenn mehrere Personen den PC nutzen, füge die anderen Konten später hinzu.</small>",
        "<small>Si plusieurs personnes utilisent le PC, ajoutez les autres comptes plus tard.</small>",
        "<small>Se mais pessoas usam o PC, adicione as outras contas depois.</small>"),
    "The %1 installer is about to make changes to your disk in order to install %2.<br/><strong>You will not be able to undo these changes.</strong>": (
        "The disk will be changed as described in the summary.<br/><strong>Deleted data cannot be recovered.</strong>",
        "El disco se modificará como dice el resumen.<br/><strong>Los datos borrados no se pueden recuperar.</strong>",
        "Das Laufwerk wird wie in der Übersicht beschrieben geändert.<br/><strong>Gelöschte Daten lassen sich nicht wiederherstellen.</strong>",
        "Le disque sera modifié comme indiqué dans le résumé.<br/><strong>Les données effacées ne peuvent pas être récupérées.</strong>",
        "O disco será modificado como descrito no resumo.<br/><strong>Os dados apagados não podem ser recuperados.</strong>"),
    "This is an overview of what will happen once you start the install procedure.": (
        "Here is what happens when you press “Install”.", "Esto es lo que pasa cuando pulsas «Instalar».", "Das passiert, wenn du auf „Installieren“ klickst.",
        "Voici ce qui se passe quand vous cliquez sur « Installer ».", "Veja o que acontece quando você clica em “Instalar”."),
    "Go &Back": ("&Back to the summary", "Volver al &resumen", "&Zurück zur Übersicht", "&Retour au résumé", "Voltar ao &resumo"),
    "This computer does not satisfy some of the recommended requirements for installing %1.<br/>Installation can continue, but some features might be disabled.": (
        "You can install %1 anyway, but read this first:", "Puedes instalar %1 igualmente, pero antes lee esto:", "Du kannst %1 trotzdem installieren, lies aber zuerst das hier:",
        "Vous pouvez quand même installer %1, mais lisez d'abord ceci :", "Você pode instalar o %1 mesmo assim, mas leia isto antes:"),
    "There is not enough drive space. At least %1 GiB is required.": (
        "Not enough disk space: at least %1 GB is needed", "Poco espacio en el disco: hacen falta al menos %1 GB", "Zu wenig Speicherplatz: Mindestens %1 GB sind nötig",
        "Pas assez de place sur le disque : il faut au moins %1 Go", "Pouco espaço no disco: são necessários pelo menos %1 GB"),
    "Please enter the same passphrase in both boxes.": (
        "The two passwords are not the same", "Las dos contraseñas no coinciden", "Die beiden Passwörter sind nicht gleich", "Les deux mots de passe sont différents", "As duas senhas não são iguais"),
    "Install %1 <strong>alongside</strong> another operating system": (
        "Install %1 <strong>next to</strong> the current system", "Instalar %1 <strong>junto al</strong> sistema actual", "%1 <strong>neben</strong> dem vorhandenen System installieren",
        "Installer %1 <strong>à côté</strong> du système actuel", "Instalar o %1 <strong>ao lado</strong> do sistema atual"),
    "Install %1 <strong>alongside</strong> another operating system on disk <strong>%2</strong> (%3)": (
        "Install %1 <strong>next to</strong> the current system on disk <strong>%2</strong> (%3)", "Instalar %1 <strong>junto al</strong> sistema actual en el disco <strong>%2</strong> (%3)",
        "%1 <strong>neben</strong> dem vorhandenen System auf Laufwerk <strong>%2</strong> (%3) installieren",
        "Installer %1 <strong>à côté</strong> du système actuel sur le disque <strong>%2</strong> (%3)", "Instalar o %1 <strong>ao lado</strong> do sistema atual no disco <strong>%2</strong> (%3)"),
    "Continue with Installation?": ("Install Mocha OS?", "¿Instalar Mocha OS?", "Mocha OS installieren?", "Installer Mocha OS ?", "Instalar o Mocha OS?"),
    "Cancel Installation?": ("Cancel the installation?", "¿Cancelar la instalación?", "Installation abbrechen?", "Annuler l'installation ?", "Cancelar a instalação?"),
    "Do you really want to cancel the current install process?\nThe installer will quit and all changes will be lost.": (
        "The installation stops and your choices are lost.", "La instalación se detiene y se pierden tus elecciones.", "Die Installation wird beendet und deine Auswahl geht verloren.",
        "L'installation s'arrête et vos choix sont perdus.", "A instalação para e suas escolhas são perdidas."),
    "Cancel the installation process without changing the system.": (
        "Leave without changing anything.", "Salir sin cambiar nada.", "Beenden, ohne etwas zu ändern.", "Quitter sans rien changer.", "Sair sem mudar nada."),
    "&Yes": (None, "&Sí", "&Ja", "&Oui", "&Sim"),
    "<h1>All done.</h1><br/>%1 has been installed on your computer.<br/>You may now restart into your new system, or continue using the %2 Live environment.": (
        "<h1>Done</h1><br/>%1 is installed.<br/>Restart to begin. Remove the USB stick when the PC turns back on.",
        "<h1>Listo</h1><br/>%1 está instalado.<br/>Reinicia para empezar. Saca la memoria USB cuando el PC vuelva a encenderse.",
        "<h1>Fertig</h1><br/>%1 ist installiert.<br/>Starte neu, um loszulegen. Zieh den USB-Stick ab, sobald der PC wieder angeht.",
        "<h1>Terminé</h1><br/>%1 est installé.<br/>Redémarrez pour commencer. Retirez la clé USB quand le PC se rallume.",
        "<h1>Pronto</h1><br/>O %1 está instalado.<br/>Reinicie para começar. Remova o pendrive quando o PC ligar de novo."),
    "&Restart now": (
        "&Restart when I press “Done”", "&Reiniciar cuando pulse «Hecho»", "&Neu starten, wenn ich auf „Fertig“ klicke", "&Redémarrer quand je clique sur « Terminé »", "&Reiniciar quando eu clicar em “Concluído”"),
    "<h1>Installation Failed</h1><br/>%1 has not been installed on your computer.<br/>The error message was: %2.": (
        "<h1>The installation stopped</h1><br/>%1 was not installed.<br/>Message: %2.", "<h1>La instalación se ha detenido</h1><br/>%1 no se ha instalado.<br/>Mensaje: %2.",
        "<h1>Die Installation wurde angehalten</h1><br/>%1 wurde nicht installiert.<br/>Meldung: %2.", "<h1>L'installation s'est arrêtée</h1><br/>%1 n'a pas été installé.<br/>Message : %2.",
        "<h1>A instalação parou</h1><br/>O %1 não foi instalado.<br/>Mensagem: %2."),
    "Installation Failed": ("The installation stopped", "La instalación se ha detenido", "Die Installation wurde angehalten", "L'installation s'est arrêtée", "A instalação parou"),
    "This computer does not satisfy the minimum requirements for installing %1.<br/>Installation cannot continue.": (
        "%1 cannot be installed on this PC. Here is what is missing:", "En este PC no se puede instalar %1. Esto es lo que falta:", "Auf diesem PC lässt sich %1 nicht installieren. Das fehlt:",
        "%1 ne peut pas être installé sur ce PC. Voici ce qui manque :", "Não é possível instalar o %1 neste PC. Veja o que falta:"),
    "The system does not have enough working memory. At least %1 GiB is required.": (
        "Not enough memory: at least %1 GB is needed", "Poca memoria: hacen falta al menos %1 GB", "Zu wenig Arbeitsspeicher: Mindestens %1 GB sind nötig",
        "Pas assez de mémoire : il faut au moins %1 Go", "Pouca memória: são necessários pelo menos %1 GB"),
    "The system is not plugged in to a power source.": (
        "Plug in the charger: if the battery runs out, the installation is ruined", "Conecta el cargador: si se agota la batería, la instalación se estropea",
        "Schließe das Netzteil an: Ist der Akku leer, geht die Installation kaputt", "Branchez le chargeur : si la batterie se vide, l'installation est perdue",
        "Conecte o carregador: se a bateria acabar, a instalação se perde"),
    "The system is not connected to the Internet.": (
        "No Internet: you can install anyway and update later", "Sin Internet: puedes instalar igualmente y actualizar después", "Kein Internet: Du kannst trotzdem installieren und später aktualisieren",
        "Pas d'Internet : vous pouvez installer quand même et mettre à jour plus tard", "Sem Internet: você pode instalar mesmo assim e atualizar depois"),
}

# solo in una lingua: di solito quelle che la traduzione ufficiale lascia in inglese e che si possono vedere
SOLO = {
    "fr": {
        "Set filesystem label <strong>%1</strong> to partition <strong>%2</strong>": "Nom <strong>%1</strong> pour la partition <strong>%2</strong>",
        "Setting filesystem label <strong>%1</strong> to partition <strong>%2</strong>…": "Nom <strong>%1</strong> pour la partition <strong>%2</strong>…",
        "Set flags on partition <strong>%1</strong> to <strong>%2</strong>": "Partition <strong>%1</strong> : drapeau <strong>%2</strong>",
        "Set flags on %1MiB <strong>%2</strong> partition to <strong>%3</strong>": "Partition <strong>%2</strong> de %1 Mio : drapeau <strong>%3</strong>",
        "Set flags on new partition to <strong>%1</strong>": "Nouvelle partition : drapeau <strong>%1</strong>",
        "Unpack filesystems": "Copie de Mocha OS",
    },
    "pt_BR": {"Waiting for %n module(s)…": ["Um momento…", "Um momento…"], "Unpack filesystems": "Copiando o Mocha OS"},
    "de": {"&Done": "&Fertig"},             # quella ufficiale dice «Erledigt»
}
MOCHA = {("calamares-sidebar", "current step", ""): ("current step", "paso actual", "aktueller Schritt", "étape actuelle", "etapa atual"),
         ("calamares-sidebar", "done", ""): ("done", "hecho", "fertig", "terminé", "concluído"),
         ("calamares-sidebar", "About", ""): ("About", "Información", "Info", "À propos", "Sobre")}

# le righe sotto la barra dell'installazione (frasi-python.py)
RIGHE = {
    "Unpacking image {}/{}, file {}/{}": ("Copying Mocha OS: file {2} of {3}", "Copiando Mocha OS: archivo {2} de {3}", "Mocha OS wird kopiert: Datei {2} von {3}",
                                          "Copie de Mocha OS : fichier {2} sur {3}", "Copiando o Mocha OS: arquivo {2} de {3}"),
    "Starting to unpack {}": ("Preparing to copy Mocha OS", "Preparando la copia de Mocha OS", "Das Kopieren von Mocha OS wird vorbereitet", "Préparation de la copie de Mocha OS", "Preparando a cópia do Mocha OS"),
    "Filling up filesystems.": ("Copying Mocha OS", "Copiando Mocha OS", "Mocha OS wird kopiert", "Copie de Mocha OS", "Copiando o Mocha OS"),
    "Mounting partitions.": ("Opening the disk", "Abriendo el disco", "Laufwerk wird geöffnet", "Ouverture du disque", "Abrindo o disco"),
    "Configuring locales.": ("Setting the language", "Configurando el idioma", "Sprache wird eingestellt", "Réglage de la langue", "Configurando o idioma"),
    "Writing fstab.": ("Noting down the disks", "Anotando los discos", "Laufwerke werden eingetragen", "Enregistrement des disques", "Registrando os discos"),
    "Saving network configuration.": ("Keeping the network you are using", "Guardando la red que estás usando", "Dein aktuelles Netzwerk wird übernommen", "Conservation du réseau utilisé", "Mantendo a rede que você está usando"),
    "Setting hardware clock.": ("Setting the clock", "Ajustando el reloj", "Uhr wird gestellt", "Réglage de l'horloge", "Ajustando o relógio"),
}
