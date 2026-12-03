from Qt import QtWidgets
from Qt import QtGui


class ItemButton(QtWidgets.QToolButton):

    def __init__(self, image_path, hover_path=None, press_path=None):
        super(ItemButton, self).__init__()

        self.image_pixmap = QtGui.QPixmap(image_path)
        self.hover_pixmap = self._load(hover_path, self.image_pixmap)
        self.press_pixmap = self._load(press_path, self.hover_pixmap)

        self.pixmap = self.image_pixmap

    @staticmethod
    def _load(path, fallback):
        pixmap = QtGui.QPixmap(path) if path else QtGui.QPixmap()
        return fallback if pixmap.isNull() else pixmap

    def _set_pixmap(self, pixmap):
        if self.pixmap is not pixmap:
            self.pixmap = pixmap
            self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        # Draw over the whole button, not only the area being repainted.
        painter.drawPixmap(self.rect(), self.pixmap)
        painter.end()

    def enterEvent(self, event):
        super(ItemButton, self).enterEvent(event)
        self._set_pixmap(self.hover_pixmap)

    def leaveEvent(self, event):
        super(ItemButton, self).leaveEvent(event)
        self._set_pixmap(self.image_pixmap)

    def mousePressEvent(self, event):
        super(ItemButton, self).mousePressEvent(event)
        self._set_pixmap(self.press_pixmap)

    def mouseReleaseEvent(self, event):
        super(ItemButton, self).mouseReleaseEvent(event)
        if self.underMouse():
            self._set_pixmap(self.hover_pixmap)
        else:
            self._set_pixmap(self.image_pixmap)
