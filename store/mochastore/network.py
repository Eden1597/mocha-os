"""Segnala quando NetworkManager cambia la connessione principale."""
from PySide6.QtCore import QObject, SLOT, Signal, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage

NM = "org.freedesktop.NetworkManager"


class Watcher(QObject):
    connectionChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ok = QDBusConnection.systemBus().connect(
            NM, "/org/freedesktop/NetworkManager", "org.freedesktop.DBus.Properties",
            "PropertiesChanged", self, SLOT("_changed(QDBusMessage)"))

    @Slot(QDBusMessage)
    def _changed(self, msg):
        args = msg.arguments()
        if len(args) >= 2 and isinstance(args[1], dict) and (
                "PrimaryConnection" in args[1] or "Connectivity" in args[1]):
            self.connectionChanged.emit()
