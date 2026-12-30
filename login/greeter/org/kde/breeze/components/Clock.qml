import QtQuick

// Mocha OS: la schermata di KDE mette qui il suo orologio. Al suo posto si carica Blocco.qml, cioè sfondo, velo e orologio
// uguali a quelli del blocco schermo. Se per qualunque motivo non si carica, resta un orologio semplice: password e campo
// non dipendono da questo file, quindi si entra sempre.
Item {
    id: posto
    implicitWidth: riserva.item ? riserva.item.implicitWidth : 1
    implicitHeight: riserva.item ? riserva.item.implicitHeight : 1

    property Item blocco: null
    Component.onCompleted: {
        const c = Qt.createComponent("Blocco.qml")
        if (c.status === Component.Ready && parent)
            blocco = c.createObject(parent, { radice: parent, posto: posto })
        if (!blocco) {
            console.warn("Mocha OS: schermata del blocco non caricata, orologio semplice.", c.errorString())
            riserva.source = "ModernClock.qml"
        }
    }
    Loader { id: riserva }
}
