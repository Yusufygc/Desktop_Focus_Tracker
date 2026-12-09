"""
AppConfig birim testleri.
"""

import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QRect

from app.ui.app_config import AppConfig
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


class TestAppConfig(unittest.TestCase):

    def setUp(self):
        self.config = AppConfig()

    def test_properties_match_config_file(self):
        self.assertEqual(self.config.appName, APP_NAME)
        self.assertEqual(self.config.appVersion, APP_VERSION)
        self.assertEqual(self.config.windowMinWidth, WINDOW_MIN_WIDTH)
        self.assertEqual(self.config.windowMinHeight, WINDOW_MIN_HEIGHT)
        self.assertEqual(self.config.windowDefaultWidth, WINDOW_DEFAULT_WIDTH)
        self.assertEqual(self.config.windowDefaultHeight, WINDOW_DEFAULT_HEIGHT)
        self.assertEqual(self.config.miniWindowWidth, MINI_WINDOW_WIDTH)
        self.assertEqual(self.config.miniWindowHeight, MINI_WINDOW_HEIGHT)

    def test_screen_available_geometry_returns_monitor_bounds(self):
        mock_screen = Mock()
        mock_screen.name.return_value = "DELL U2720Q"
        mock_screen.availableGeometry.return_value = QRect(1920, 0, 1920, 1040)

        mock_app = Mock()
        mock_app.screenAt.return_value = mock_screen

        with patch("app.ui.app_config.QGuiApplication.instance", return_value=mock_app):
            geom = self.config.screenAvailableGeometry(3800, 1020)

        self.assertEqual(geom, {"x": 1920, "y": 0, "width": 1920, "height": 1040})

    def test_screen_available_geometry_ignores_virtual_screen(self):
        virtual_screen = Mock()
        virtual_screen.name.return_value = "VDD Virtual Display"
        primary_screen = Mock()
        primary_screen.availableGeometry.return_value = QRect(0, 0, 1366, 728)

        mock_app = Mock()
        mock_app.screenAt.return_value = virtual_screen
        mock_app.primaryScreen.return_value = primary_screen

        with patch("app.ui.app_config.QGuiApplication.instance", return_value=mock_app):
            geom = self.config.screenAvailableGeometry(10, 10)

        self.assertEqual(geom, {"x": 0, "y": 0, "width": 1366, "height": 728})


if __name__ == "__main__":
    unittest.main()
