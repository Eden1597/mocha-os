#!/usr/bin/env python3
"""Mocha OS: modifica LockScreenUi.qml nella copia locale della shell.
- aurora e velo scuro dietro l'interfaccia
- orologio ModernClock posizionabile (posizione, allineamento, spostamenti, scala al risveglio)
- ombra dell'orologio, azioni e barra in basso regolabili
- a riposo, sotto l'orologio: meteo e brano in riproduzione (Ambient.qml)
Tutti i valori vengono da MochaStyleData.js (Mocha Studio), con ripieghi.
Uso: lockui.py <LockScreenUi.qml>. Esce con 1 senza toccare nulla se i punti essenziali mancano.
"""
import os, re, sys

f = sys.argv[1]
s = open(f).read()

imp = "import org.kde.breeze.components\n"
aur = "            Component.onCompleted: source = wallpaper\n        }\n"
clk = re.search(r"        Clock \{\n            id: clock\n.*?\n        \}\n", s, re.S)
if imp not in s or aur not in s or not clk:
    sys.exit(1)

s = s.replace(imp, imp + 'import "MochaStyleData.js" as MS\nimport "Lingua.js" as Lingua\n', 1)

s = s.replace(aur, aur + """
        Aurora {
            anchors.fill: parent
            visible: MS.s.aurora_visible !== false
            opacity: lockScreenRoot.uiVisible ? (MS.s.aurora_awake ?? 0.85) : (MS.s.aurora_idle ?? 1)
            Behavior on opacity { NumberAnimation { duration: 600 } }
        }
        Rectangle {
            anchors.fill: parent
            color: "black"
            opacity: MS.s.bg_dim ?? 0
            visible: opacity > 0
        }
""", 1)

clk = re.search(r"        Clock \{\n            id: clock\n.*?\n        \}\n", s, re.S)  # posizione dopo le altre modifiche
s = s[:clk.start()] + """        ModernClock {
            id: clock
            property Item shadow: clockShadow
            readonly property string anchorMode: MS.s.clock_anchor ?? "auto"
            readonly property string alignMode: MS.s.clock_align ?? "center"
            readonly property real edge: MS.s.clock_margin ?? 80
            readonly property real autoY: (mainBlock.userList.y + mainStack.y) / 2 - height / 2
            visible: (MS.s.clock_visible !== false) && config.alwaysShowClock && (anchorMode !== "auto" || autoY > 0)
            // posizione scelta in Mocha Studio: e' quella a riposo
            readonly property real restX: (alignMode === "left" ? edge : alignMode === "right" ? parent.width - width - edge : (parent.width - width) / 2)
               + (MS.s.clock_offsetX ?? 0)
            readonly property real restY: (anchorMode === "top" ? edge : anchorMode === "center" ? (parent.height - height) / 2
                : anchorMode === "bottom" ? parent.height - height - edge : autoY) + (MS.s.clock_offsetY ?? 0)
            readonly property real userScale: MS.s.clock_awakeScale ?? 1
            // quando compare l'accesso: se l'orologio finirebbe sopra avatar e password, sale sopra di essi
            // e si rimpicciolisce quanto basta per starci (la scala parte dal bordo basso)
            readonly property real loginTop: mainBlock.userList.y + mainStack.y
            readonly property real loginHalf: Math.max(260, mainStack.width > 0 ? Math.min(mainStack.width, 520) / 2 : 260)
            readonly property real gap: 36
            readonly property real topMin: 28
            readonly property bool crossX: restX < parent.width / 2 + loginHalf && restX + width > parent.width / 2 - loginHalf
            readonly property bool clash: lockScreenRoot.uiVisible && crossX && loginTop > 0
                                          && restY + height * userScale > loginTop - gap
            readonly property real fitScale: Math.max(0.35, Math.min(userScale, (loginTop - gap - topMin) / Math.max(1, height)))
            transformOrigin: clash ? Item.Bottom : Item.Center
            x: restX
            y: clash ? loginTop - gap - height : restY
            scale: clash ? fitScale : (lockScreenRoot.uiVisible ? userScale : 1)
            Behavior on y { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
            Behavior on scale { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        }

        Ambient {
            id: ambient
            idle: !lockScreenRoot.uiVisible
            Connections { target: mainBlock; ignoreUnknownSignals: true; function onSveglia() { lockScreenRoot.uiVisible = true } }
            anchors.horizontalCenter: clock.horizontalCenter
            y: clock.y + clock.height + 26
        }
""" + s[clk.end():]

# ombra dell'orologio (facoltativo)
s = s.replace("visible: !lockScreenUi.softwareRendering && config.alwaysShowClock\n",
              "visible: !lockScreenUi.softwareRendering && config.alwaysShowClock && clock.visible && MS.s.clock_shadow !== false\n", 1)
s = s.replace("            radius: 7\n            verticalOffset: 0.8\n",
              "            radius: MS.s.clock_shadowRadius ?? 7\n            verticalOffset: MS.s.clock_shadowY ?? 0.8\n", 1)
s = s.replace("color : Qt.rgba(0, 0, 0, 0.7)", "color: MS.s.clock_shadowColor ?? Qt.rgba(0, 0, 0, 0.7)", 1)

# azioni (Sospendi / Cambia utente) e barra in basso (facoltativo)
s = s.replace("                showUserList: userList.y + mainStack.y > 0\n",
              "                showUserList: userList.y + mainStack.y > 0\n"
              "                actionItemsVisible: MS.s.actions_visible !== false\n", 1)
s = s.replace("            id: footer\n", "            id: footer\n            visible: MS.s.footer_visible !== false\n", 1)

# «Sospendi», «Ibernare» e «Cambia utente» uguali a quelli della schermata di accesso (facoltativo)
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(f)), "MochaActionButton.qml")):
    s = re.sub(r"(\n +)ActionButton \{", r"\1MochaActionButton {", s)
# la frase di KDE non dice che cosa è andato storto (facoltativo)
s = s.replace('i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:status", "Unlocking failed")', '(mainBlock.passwordInputVisible === false ? Lingua.t("Accesso non riuscito. Riprova.") : Lingua.t("Password sbagliata"))', 1)

# Invio premuto prima che il controllo della password sia pronto: capita quando la schermata si è addormentata e si scrive in fretta.
# KDE la butterebbe via; qui aspetta la domanda e risponde allora. Una volta sola, e solo se nessuna domanda è già aperta. (facoltativo, o tutto o niente)
cambi = [
    ("    property string pendingPassword\n",
     "    property string pendingPassword\n    property string inAttesa\n    Timer { running: lockScreenUi.inAttesa !== \"\"; interval: 8000; onTriggered: lockScreenUi.inAttesa = \"\" }\n"),
    ("                    } else {\n                        authenticator.respond(password)\n                    }\n",
     "                    } else if (password !== \"\" && !authenticator.promptForSecret && !authenticator.prompt) {\n"
     "                        lockScreenUi.inAttesa = password\n                        authenticator.startAuthenticating()\n"
     "                    } else {\n                        lockScreenUi.inAttesa = \"\"\n                        authenticator.respond(password)\n                    }\n"),
    ("        function onPromptForSecretChanged() {\n",
     "        function onPromptForSecretChanged() {\n"
     "            if (lockScreenUi.inAttesa !== \"\" && authenticator.promptForSecret) {\n"
     "                const scritta = lockScreenUi.inAttesa;\n                lockScreenUi.inAttesa = \"\";\n"
     "                authenticator.respond(scritta);\n                return;\n            }\n"),
    ("                return;\n            }\n            const msg = ", "                return;\n            }\n            lockScreenUi.inAttesa = \"\";\n            const msg = "),
    ("        function onAboutToSuspend() {\n", "        function onAboutToSuspend() {\n            lockScreenUi.inAttesa = \"\";\n"),
    ("            // We do not want to show the password prompt in this case.\n", "            // We do not want to show the password prompt in this case.\n            lockScreenUi.inAttesa = \"\";\n"),
]
if all(s.count(a) == 1 for a, _ in cambi):
    for a, b in cambi:
        s = s.replace(a, b)
else:
    print("lockscreen: attesa della password non applicabile", [s.count(a) for a, _ in cambi])

# Sblocco continuo: a password accettata l'orologio va al posto dell'isola, poi si sblocca. (facoltativo, o tutto o niente)
# Lo sblocco lo fa il timer, che parte per primo e non dipende da nessuna animazione: se qualcosa va storto si entra lo stesso.
cambi = [
    ("            if (!lockScreenUi.expectingPrompt) {\n                Qt.quit()\n            }\n",
     "            if (!lockScreenUi.expectingPrompt) {\n                lockScreenUi.esci();\n                return;\n            }\n"),
    ("            if (authenticator.hadPrompt) {\n                Qt.quit();\n", "            if (authenticator.hadPrompt) {\n                lockScreenUi.esci();\n"),
    ("    property string pendingPassword\n", """    property string pendingPassword
    function esci() {
        if (Kirigami.Units.longDuration <= 1) { Qt.quit(); return; }
        fine.start();
        mainBlock.enabled = false;
        if (!continuo.esci()) sfumaOrologio.start();
        sfuma.start();
    }
    Timer { id: fine; interval: continuo.tempo + 20; onTriggered: Qt.quit() }
    NumberAnimation { id: sfuma; targets: [sfondoSfocato, aurora, velo, ambient, mainStack, footer]; property: "opacity"; to: 0; duration: continuo.tempo; easing.type: Easing.OutCubic }
    NumberAnimation { id: sfumaOrologio; target: clock; property: "opacity"; to: 0; duration: continuo.tempo; easing.type: Easing.OutCubic }
"""),
    ("        WallpaperFader {\n", "        WallpaperFader {\n            id: sfondoSfocato\n"),
    ("        Aurora {\n", "        Aurora {\n            id: aurora\n"),
    ('        Rectangle {\n            anchors.fill: parent\n            color: "black"\n', '        Rectangle {\n            id: velo\n            anchors.fill: parent\n            color: "black"\n'),
    ("config.alwaysShowClock && clock.visible && MS", "config.alwaysShowClock && clock.visible && clock.verso === 0 && MS"),
    ("            anchors.fill: clock\n            source: clock\n", "            anchors.fill: clock\n            source: clock\n            scale: clock.scale\n            transformOrigin: clock.transformOrigin\n"),
    ("        ListModel {\n            id: users\n", "        Continuo {\n            id: continuo\n            anchors.fill: parent\n            clock: clock\n        }\n\n        ListModel {\n            id: users\n"),
]
if all(s.count(a) == 1 for a, _ in cambi) and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(f)), "Continuo.qml")):
    for a, b in cambi:
        s = s.replace(a, b)
else:
    print("lockscreen: sblocco continuo non applicabile", [s.count(a) for a, _ in cambi])

open(f, "w").write(s)
print("lockscreen Mocha OS applicata")
