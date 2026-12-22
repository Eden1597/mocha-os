"""Una sola finestra per app: se e' gia' aperta, la si porta davanti (e le si passa il messaggio)."""
from PySide6.QtCore import QByteArray
from PySide6.QtNetwork import QLocalServer, QLocalSocket


def already_running(name, message=""):
    s = QLocalSocket()
    s.connectToServer(name)
    if not s.waitForConnected(300):
        return False
    s.write(QByteArray(message.encode()))
    s.flush(); s.waitForBytesWritten(500); s.disconnectFromServer()
    return True


def serve(name, on_message, parent=None):
    QLocalServer.removeServer(name)
    srv = QLocalServer(parent)
    srv.listen(name)

    def conn():
        c = srv.nextPendingConnection()
        def read():
            on_message(bytes(c.readAll()).decode(errors="ignore"))
        c.readyRead.connect(read)
        c.disconnected.connect(lambda: (read(), c.deleteLater()))
    srv.newConnection.connect(conn)
    return srv
