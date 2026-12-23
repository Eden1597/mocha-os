import QtQuick
import Mocha

// Interruttore della finestra «Telefono»: quello comune, con i nomi usati lì.
Interruttore {
    id: it
    property bool acceso
    signal premuto()
    on: acceso
    onToggled: it.premuto()
}
