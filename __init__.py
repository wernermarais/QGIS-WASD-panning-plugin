# -*- coding: utf-8 -*-
from qgis.utils import iface
from qgis.PyQt.QtCore import Qt, QObject, QEvent, QSettings
from qgis.PyQt.QtWidgets import QAction, QInputDialog
from qgis.PyQt.QtGui import QIcon
from qgis.core import QgsPointXY
import os

class CanvasKeyFilter(QObject):
    def __init__(self, canvas, step_pixels=80):
        super().__init__()
        self.canvas = canvas
        self.step_pixels = step_pixels

    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress:
            key = event.key()
            dx = 0
            dy = 0

            if key == Qt.Key_W:
                dy = -self.step_pixels
            elif key == Qt.Key_S:
                dy = self.step_pixels
            elif key == Qt.Key_A:
                dx = -self.step_pixels
            elif key == Qt.Key_D:
                dx = self.step_pixels
            else:
                return False

            if dx == 0 and dy == 0:
                return False

            # Convert pixels to map units
            mup = self.canvas.mapUnitsPerPixel()
            center = self.canvas.center()

            new_center = QgsPointXY(
                center.x() + dx * mup,
                center.y() - dy * mup
            )

            self.canvas.setCenter(new_center)
            self.canvas.refresh()
            return True

        return False


class WasdPan:
    def __init__(self, iface):
        self.iface = iface
        self.filter = None
        self.action = None
        self.enabled = True
        self.step_pixels = 80

    def initGui(self):
        # Load saved settings
        settings = QSettings("QGIS", "WASDPan")
        self.step_pixels = settings.value("step_pixels", 80, type=int)
        self.enabled = settings.value("enabled", True, type=bool)

        # Create toolbar action (checkable)
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        self.action = QAction(QIcon(icon_path) if os.path.exists(icon_path) else QIcon(),
                              "WASD Pan (On/Off)",
                              self.iface.mainWindow())
        self.action.setCheckable(True)
        self.action.setChecked(self.enabled)
        self.action.triggered.connect(self.toggle)

        # Add to toolbar and menu
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&WASD Pan", self.action)

        # Also add Settings action
        self.settings_action = QAction("WASD Pan Settings...", self.iface.mainWindow())
        self.settings_action.triggered.connect(self.show_settings)
        self.iface.addPluginToMenu("&WASD Pan", self.settings_action)

        # Install filter if enabled
        self.update_filter()

    def update_filter(self):
        canvas = self.iface.mapCanvas()
        if self.enabled:
            if not self.filter:
                self.filter = CanvasKeyFilter(canvas, self.step_pixels)
                canvas.installEventFilter(self.filter)
        else:
            if self.filter:
                canvas.removeEventFilter(self.filter)
                self.filter = None

    def toggle(self):
        self.enabled = not self.enabled
        self.action.setChecked(self.enabled)
        
        # Save setting
        settings = QSettings("QGIS", "WASDPan")
        settings.setValue("enabled", self.enabled)
        
        self.update_filter()

        if self.enabled:
            self.iface.messageBar().pushInfo("WASD Pan", "Enabled (Step: {} px)".format(self.step_pixels))
        else:
            self.iface.messageBar().pushInfo("WASD Pan", "Disabled")

    def show_settings(self):
        new_step, ok = QInputDialog.getInt(
            self.iface.mainWindow(),
            "WASD Pan Settings",
            "Pan step size in pixels (recommended: 40–150):",
            self.step_pixels, 10, 500, 10
        )
        if ok:
            self.step_pixels = new_step
            settings = QSettings("QGIS", "WASDPan")
            settings.setValue("step_pixels", self.step_pixels)
            
            # Update filter with new step size
            if self.filter:
                self.filter.step_pixels = self.step_pixels
            self.iface.messageBar().pushInfo("WASD Pan", f"Step size updated to {self.step_pixels} pixels")

    def unload(self):
        if self.filter:
            self.iface.mapCanvas().removeEventFilter(self.filter)
        self.iface.removeToolBarIcon(self.action)
        self.iface.removePluginMenu("&WASD Pan", self.action)
        self.iface.removePluginMenu("&WASD Pan", self.settings_action)


def classFactory(iface):
    return WasdPan(iface)