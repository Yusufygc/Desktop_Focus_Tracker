"""
QML tarafına merkezi konfigürasyon ve pencere sabitlerini aktaran adaptör.
"""

from PySide6.QtCore import QObject, Property, QPoint, Slot
from PySide6.QtGui import QGuiApplication
from config import (
    APP_NAME,
    APP_VERSION,
    WINDOW_MIN_WIDTH,
    WINDOW_MIN_HEIGHT,
    WINDOW_DEFAULT_WIDTH,
    WINDOW_DEFAULT_HEIGHT,
    MINI_WINDOW_WIDTH,
    MINI_WINDOW_HEIGHT,
)


class AppConfig(QObject):

    @Property(str, constant=True)
    def appName(self) -> str:
        return APP_NAME

    @Property(str, constant=True)
    def appVersion(self) -> str:
        return APP_VERSION

    @Property(int, constant=True)
    def windowMinWidth(self) -> int:
        return WINDOW_MIN_WIDTH

    @Property(int, constant=True)
    def windowMinHeight(self) -> int:
        return WINDOW_MIN_HEIGHT

    @Property(int, constant=True)
    def windowDefaultWidth(self) -> int:
        return WINDOW_DEFAULT_WIDTH

    @Property(int, constant=True)
    def windowDefaultHeight(self) -> int:
        return WINDOW_DEFAULT_HEIGHT

    @Property(int, constant=True)
    def miniWindowWidth(self) -> int:
        return MINI_WINDOW_WIDTH

    @Property(int, constant=True)
    def miniWindowHeight(self) -> int:
        return MINI_WINDOW_HEIGHT

    @Slot(int, int, result="QVariantMap")
    def screenAvailableGeometry(self, x: int, y: int) -> dict:
        """Verilen küresel koordinatın bulunduğu fiziksel ekranın kullanılabilir alanını döner."""
        app = QGuiApplication.instance()
        scr = app.screenAt(QPoint(int(x), int(y))) if (app and hasattr(app, "screenAt")) else None
        if scr is not None:
            name = (scr.name() or "").lower()
            if "vdd" in name or "virtual" in name:
                scr = None
        if scr is None and app and hasattr(app, "primaryScreen"):
            scr = app.primaryScreen()
        if scr is None:
            return {"x": 0, "y": 0, "width": 1920, "height": 1080}
        avail = scr.availableGeometry()
        return {
            "x": int(avail.x()),
            "y": int(avail.y()),
            "width": int(avail.width()),
            "height": int(avail.height()),
        }
