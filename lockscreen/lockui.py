#!/usr/bin/env python3
"""Mocha OS: modifica LockScreenUi.qml nella copia locale della shell.
- aurora e velo scuro dietro l'interfaccia
- orologio ModernClock posizionabile (posizione, allineamento, spostamenti, scala al risveglio)
- ombra dell'orologio, azioni e barra in basso regolabili
- a riposo, sotto l'orologio: meteo e brano in riproduzione (Ambient.qml)
Tutti i valori vengono da MochaStyleData.js (Mocha Studio), con ripieghi.
Uso: lockui.py <LockScreenUi.qml>. Esce con 1 senza toccare nulla se i punti essenziali mancano.
"""
import re, sys

f = sys.argv[1]
s = open(f).read()

imp = "import org.kde.breeze.components\n"
aur = "            Component.onCompleted: source = wallpaper\n        }\n"
clk = re.search(r"        Clock \{\n            id: clock\n.*?\n        \}\n", s, re.S)
if imp not in s or aur not in s or not clk:
    sys.exit(1)

s = s.replace(imp, imp + 'import "MochaStyleData.js" as MS\n', 1)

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

open(f, "w").write(s)
print("lockscreen Mocha OS applicata")
