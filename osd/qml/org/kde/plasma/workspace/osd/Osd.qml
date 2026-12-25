/*
    SPDX-FileCopyrightText: 2014 Martin Klapetek <mklapetek@kde.org>
    SPDX-FileCopyrightText: 2026 David Edmundson <davidedmundson@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

import QtQuick
import QtCore
import org.kde.kirigami as Kirigami

import org.kde.plasma.workspace.osd

OsdWindow {

    LayoutMirroring.enabled: Application.layoutDirection === Qt.RightToLeft
    LayoutMirroring.childrenInherit: true

    property alias timeout: osd.timeout
    property alias osdValue: osd.osdValue
    property alias osdMaxValue: osd.osdMaxValue
    property alias osdAdditionalText: osd.osdAdditionalText
    property alias icon: osd.icon
    property alias showingProgress: osd.showingProgress

    // Mocha OS: pillola compatta, larga quanto serve
    width: Math.max(Math.min(Screen.desktopAvailableWidth / 2, mainItem.implicitWidth), 300) + leftPadding + rightPadding
    height: mainItem.implicitHeight + topPadding + bottomPadding

    // Mocha OS: se la Mocha Island e' attiva, il volume lo mostra lei (stessa isola in alto al centro)
    function islandAlive() {
        try {
            // volume tolto dall'isola in Studio: allora lo mostra questa pillola
            let c = new XMLHttpRequest()
            c.open("GET", StandardPaths.writableLocation(StandardPaths.GenericConfigLocation) + "/mochaglass/isola.json", false); c.send()
            try { if ((JSON.parse(c.responseText).mostra || {}).volume === false) return false } catch (e) {}
            let run = StandardPaths.writableLocation(StandardPaths.RuntimeLocation).toString()
            let x = new XMLHttpRequest()
            x.open("GET", run + "/mochaglass-island.pid", false); x.send()
            let pid = (x.responseText || "").trim()
            if (pid === "") return false
            let y = new XMLHttpRequest()
            y.open("GET", "file:///proc/" + pid + "/cmdline", false); y.send()
            return /mt\.py\0(isola|island)/.test(y.responseText || "")
        } catch (e) { return false }
    }
    function maybeHide() { if (visible && (icon + "").indexOf("audio-volume") === 0 && islandAlive()) visible = false }
    onVisibleChanged: maybeHide()
    onIconChanged: maybeHide()

    mainItem: OsdItem {
        id: osd
    }
}
