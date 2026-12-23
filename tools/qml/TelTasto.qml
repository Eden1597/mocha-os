import QtQuick
import Mocha

// Il pulsante della finestra «Telefono»: come Btn, raggiungibile da tastiera e con un nome per chi ascolta lo schermo.
Btn {
    property bool spento: false
    opacity: spento ? 0.45 : 1; enabled: !spento
    activeFocusOnTab: true
    Accessible.role: Accessible.Button; Accessible.name: text; Accessible.onPressAction: clicked()
}
