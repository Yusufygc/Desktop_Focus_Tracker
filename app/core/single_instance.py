"""
Tek örnek (Single-Instance) kilidi.
Uygulama ikinci kez başlatıldığında yeni süreci sonlandırıp mevcut örneğe
pencereyi öne getirme sinyali gönderir.
"""

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from app.core.logger import logger


class SingleInstanceGuard(QObject):
    """QLocalServer/QLocalSocket tabanlı tek örnek kilidi."""

    activateRequested = Signal()

    def __init__(self, server_name: str = "FocusTracker_SingleInstance_v1", parent=None):
        super().__init__(parent)
        self._server_name = server_name
        self._server: QLocalServer | None = None

    def try_acquire(self) -> bool:
        """Kilidi almaya çalışır; zaten çalışan örnek varsa onu uyandırıp False döner."""
        socket = QLocalSocket()
        socket.connectToServer(self._server_name)
        if socket.waitForConnected(250):
            socket.write(b"SHOW\n")
            socket.waitForBytesWritten(250)
            socket.disconnectFromServer()
            socket.deleteLater()
            return False
        socket.deleteLater()

        # Önceki çökmeden kalan bayat socket'i temizle
        QLocalServer.removeServer(self._server_name)
        server = QLocalServer(self)
        server.newConnection.connect(self._on_new_connection)
        if not server.listen(self._server_name):
            logger.warning(f"Tek örnek sunucusu dinlenemedi ({self._server_name}): {server.errorString()}")
            server.deleteLater()
            return True
        self._server = server
        return True

    def _on_new_connection(self) -> None:
        if not self._server:
            return
        while self._server.hasPendingConnections():
            conn = self._server.nextPendingConnection()
            if conn:
                conn.waitForReadyRead(100)
                conn.readAll()
                conn.close()
                conn.deleteLater()
                self.activateRequested.emit()

    def release(self) -> None:
        """Sunucu kilidini ve soket adını temizler."""
        if self._server:
            self._server.close()
            self._server.deleteLater()
            self._server = None
        QLocalServer.removeServer(self._server_name)
