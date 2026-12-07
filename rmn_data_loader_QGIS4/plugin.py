# -*- coding: utf-8 -*-
import os
from qgis.PyQt.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from qgis.PyQt.QtWidgets import QAction
from .ui.download_dialog import DownloadDialog
from .ui.about_dialog import AboutDialog

class RMNDataLoaderPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.actions = []
        self.toolbar = None

    def _get_or_create_icon(self, filename: str, label_letter: str, bg_color: QColor) -> QIcon:
        """Loads PNG from resources/ or creates a fallback procedural icon."""
        path = os.path.join(self.plugin_dir, "resources", filename)
        if os.path.exists(path):
            return QIcon(path)

        # Generic procedural 24x24 icon fallback
        pix = QPixmap(24, 24)
        pix.fill(QColor(0, 0, 0, 0))
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(bg_color)
        p.setPen(QColor(0, 0, 0))
        p.drawRoundedRect(1, 1, 22, 22, 4, 4)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont("Arial", 9, QFont.Bold))
        p.drawText(pix.rect(), 0x0004 | 0x0080, label_letter)
        p.end()
        return QIcon(pix)

    def initGui(self):
        self.toolbar = self.iface.addToolBar("RMN Data Loader")
        self.toolbar.setObjectName("RMNDataLoaderToolbar")

        # 1. Download Action
        icon_download = self._get_or_create_icon("icon_download.png", "▼", QColor(0, 102, 204))
        self.action_download = QAction(icon_download, "Download station data", self.iface.mainWindow())
        self.action_download.setToolTip("Download station data")
        self.action_download.triggered.connect(self.open_download_dialog)
        self.toolbar.addAction(self.action_download)
        self.actions.append(self.action_download)

        # 2. About Action
        icon_about = self._get_or_create_icon("icon_about.png", "i", QColor(40, 167, 69))
        self.action_about = QAction(icon_about, "About data etc.", self.iface.mainWindow())
        self.action_about.setToolTip("About data etc.")
        self.action_about.triggered.connect(self.open_about_dialog)
        self.toolbar.addAction(self.action_about)
        self.actions.append(self.action_about)

    def unload(self):
        for action in self.actions:
            self.iface.removePluginMenu("RMN Data Loader", action)
            self.iface.removeToolBarIcon(action)
        if self.toolbar:
            del self.toolbar

    def open_download_dialog(self):
        dlg = DownloadDialog(self.iface, self.iface.mainWindow())
        if hasattr(dlg, "exec"):
            dlg.exec()
        else:
            dlg.exec_()

    def open_about_dialog(self):
        dlg = AboutDialog(self.iface.mainWindow())
        if hasattr(dlg, "exec"):
            dlg.exec()
        else:
            dlg.exec_()
