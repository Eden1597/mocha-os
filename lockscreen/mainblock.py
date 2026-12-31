#!/usr/bin/env python3
"""Mocha OS: campo password, pulsante di sblocco e avatar regolabili (MochaStyleData.js).
Uso: mainblock.py <MainBlock.qml>. Esce con 1 senza toccare nulla se il file di sistema è cambiato.
"""
import os
import sys

f = sys.argv[1]
s = open(f).read()

imp = "import org.kde.breeze.components\n"
old_font = "            font.pointSize: Kirigami.Theme.defaultFont.pointSize + 1\n"
field_anchor = "            focus: true\n\n            // In Qt this is implicitly active"
button_anchor = '            icon.name: LayoutMirroring.enabled ? "go-previous" : "go-next"\n'
layout_anchor = "        id: passwordLayout\n        Layout.fillWidth: true\n"
placeholder = 'placeholderText: i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:placeholder in text field", "Password")'
btn_size = "            Layout.preferredWidth: loginButton.Layout.preferredHeight\n"
for a in (imp, old_font, field_anchor, button_anchor, layout_anchor, placeholder, btn_size):
    if a not in s:
        sys.exit(1)

s = s.replace(imp, imp + 'import "MochaStyleData.js" as MS\n', 1)
s = s.replace(old_font, '            font.pointSize: (sessionManager.ms.pw_textSize ?? 0) > 0 ? sessionManager.ms.pw_textSize : Kirigami.Theme.defaultFont.pointSize + 1\n', 1)

# valori comuni + avatar e nome
s = s.replace("    signal passwordResult(string password)\n", """    signal passwordResult(string password)
    signal sveglia()

    // ---- Mocha Studio
    readonly property var ms: MS.s
    readonly property color msAccent: Kirigami.Theme.focusColor
    Item {   // contenitore invisibile: qui i figli devono essere elementi grafici
    visible: false
    // l'avviso sopra la password («Password sbagliata») è in corsivo dentro un componente di KDE: qui torna dritto
    function dritto(o) { if (o.font !== undefined && o.font.italic) o.font.italic = false; for (const c of o.children || []) dritto(c) }
    Component.onCompleted: dritto(sessionManager)
    Binding { target: sessionManager.userList; property: "opacity"; value: sessionManager.ms.avatar_visible === false ? 0 : 1 }
    Binding {
        target: sessionManager.userListCurrentItem; property: "faceSize"
        when: sessionManager.userListCurrentItem !== null && (sessionManager.ms.avatar_size ?? 0) > 0
        value: sessionManager.ms.avatar_size ?? 112
    }
    Binding {
        target: sessionManager.userListCurrentItem; property: "nameFontSize"
        when: sessionManager.userListCurrentItem !== null && (sessionManager.ms.avatar_nameSize ?? 0) > 0
        value: sessionManager.ms.avatar_nameSize ?? 12
    }
    }
""", 1)

# la barra spaziatrice che sveglia lo schermo non deve finire nella password (facoltativo)
s = s.replace("            Keys.onPressed: event => {\n                if (event.key === Qt.Key_Left && !text) {", """            Keys.onPressed: event => {
                if (event.key === Qt.Key_Space && !text && !sessionManager.lockScreenUiVisible) {
                    event.accepted = true
                    sessionManager.sveglia()
                    return
                }
                if (event.key === Qt.Key_Left && !text) {""", 1)

s = s.replace(placeholder, 'placeholderText: !["", "Password"].includes(sessionManager.ms.pw_placeholder ?? "") ? sessionManager.ms.pw_placeholder : i18ndc("plasma_shell_org.kde.plasma.desktop", "@info:placeholder in text field", "Password")', 1)

s = s.replace(field_anchor, '''            focus: true
            readonly property var ms: sessionManager.ms
            implicitHeight: ms.pw_height ?? 48
            Layout.minimumWidth: (ms.pw_width ?? 0) > 0 ? ms.pw_width : -1
            leftPadding: ms.pw_padX ?? 22
            rightPadding: (ms.pw_padX ?? 22) + 22
            color: ms.pw_text ?? "#cdd6f4"
            placeholderTextColor: Qt.rgba(0.80, 0.84, 0.96, 0.5)
            selectionColor: Qt.alpha(sessionManager.msAccent, 0.45)
            background: Rectangle {
                readonly property var ms: sessionManager.ms
                radius: Math.min(height / 2, ms.pw_radius ?? 24)
                color: passwordBox.activeFocus ? (ms.pw_bgFocus ?? "#9e12121c") : (ms.pw_bg ?? "#7a12121c")
                border.width: passwordBox.activeFocus ? (ms.pw_focusBorder ?? 2) : (ms.pw_border ?? 1)
                border.color: passwordBox.activeFocus
                              ? ((ms.pw_focusMode ?? "accent") === "accent" ? sessionManager.msAccent : (ms.pw_focusColor ?? "#80d7f0"))
                              : (ms.pw_borderColor ?? "#1fffffff")
                Behavior on color { ColorAnimation { duration: 200 } }
                Behavior on border.color { ColorAnimation { duration: 200 } }
            }

            // In Qt this is implicitly active''', 1)

s = s.replace(button_anchor, button_anchor + '''            visible: sessionManager.ms.btn_visible !== false
            icon.color: sessionManager.ms.btn_icon ?? "#11111b"
            icon.width: sessionManager.ms.btn_iconSize ?? 22
            icon.height: sessionManager.ms.btn_iconSize ?? 22
            background: Rectangle {
                readonly property var ms: sessionManager.ms
                readonly property string mode: ms.btn_colorMode ?? "accent"
                readonly property color base: mode === "accent" ? sessionManager.msAccent
                                            : mode === "glass" ? (ms.pw_bg ?? "#7a12121c") : (ms.btn_color ?? "#80d7f0")
                radius: (ms.btn_shape ?? "circle") === "circle" ? height / 2 : (ms.btn_shape === "rounded" ? height / 4 : 0)
                color: loginButton.down ? Qt.darker(base, 1.25) : loginButton.hovered ? Qt.lighter(base, 1.12) : base
                border.width: loginButton.visualFocus || mode === "glass" ? (mode === "glass" ? 1 : 2) : 0
                border.color: mode === "glass" ? (ms.pw_borderColor ?? "#1fffffff") : "#cdd6f4"
                Behavior on color { ColorAnimation { duration: 150 } }
            }
''', 1)

s = s.replace(layout_anchor, layout_anchor + "        spacing: sessionManager.ms.btn_gap ?? 10\n", 1)

# l'icona dell'utente, «Anello vivo»: prende il posto della foto tonda di KDE, sopra lo stesso riquadro (facoltativo, o tutto o niente)
qui = os.path.dirname(os.path.abspath(f))
gancio = "    Component.onCompleted: dritto(sessionManager)\n"
if s.count(gancio) == 1 and all(os.path.exists(os.path.join(qui, x)) for x in ("Utente.qml", "MochaForme.js", "MochaForma.js")):
    s = s.replace('import "MochaStyleData.js" as MS\n', 'import "MochaStyleData.js" as MS\nimport "MochaForma.js" as Icone\n', 1)
    s = s.replace(gancio, gancio + """    Utente {
        id: utente
        readonly property Item posto: sessionManager.userListCurrentItem
        // via la foto di KDE: tutto quello che sta nel riquadro, tranne il nome e la zona da premere
        onPostoChanged: if (posto) for (const c of posto.children) if (c !== utente && c.text === undefined && c.containsMouse === undefined) c.opacity = 0
        parent: posto
        visible: posto !== null
        anchors.top: parent ? parent.top : undefined
        anchors.horizontalCenter: parent ? parent.horizontalCenter : undefined
        width: posto ? posto.faceSize : 112; height: width
        foto: posto ? posto.avatarPath : ""
        nome: posto ? posto.name : ""
        accento: sessionManager.msAccent
        forma: Icone.forma; raggio: Icone.raggio
        passo: Kirigami.Units.longDuration / 200
        vivo: true
        lettere: passwordBox.text.length
    }
    Connections {
        target: authenticator
        function onFailed(kind) { if (kind == 0) utente.sbagliato() }
        function onSucceeded() { utente.dentro = true }
    }
""", 1)
else:
    print("icona dell'utente: resta quella di KDE", file=sys.stderr)

open(f, "w").write(s)
print("campo password Mocha OS applicato")
