from Qt import QtWidgets
from Qt import QtCore

from core import qt_utils

TUTORIAL_HTML = """
<h2>DEED Virtual Drive</h2>
<p>Gives a folder its own drive letter, so <b>C:\\Projects\\Game</b>
can be opened as <b>P:</b>. It uses the Windows <code>subst</code> command.</p>

<h3>Add a drive</h3>
<ol>
  <li>Pick a free drive letter.</li>
  <li>Type a folder path, click <b>Browse…</b>, or drop a folder on the window.</li>
  <li>Click <b>Add Drive</b> or press <b>Enter</b>.</li>
</ol>
<p>The path field turns red while the folder can't be found.</p>

<h3>Use a drive</h3>
<p>Double-click a drive to open it in Explorer. Right-click it to open it,
copy its folder path, or remove it.</p>

<h3>Remove a drive</h3>
<p>Click the remove button on the drive's row, or select it and press
<b>Delete</b>. <b>Tool &gt; Remove All Drives…</b> removes every drive.
Removing a drive never deletes the folder or its files.</p>

<h3>Keep drives after restarting</h3>
<p>Windows removes these drives when it restarts. In <b>Tool &gt; Settings…</b>:</p>
<ul>
  <li><b>Save drives when the app closes</b></li>
  <li><b>Load saved drives when the app opens</b></li>
  <li><b>Start with Windows and restore saved drives</b> &ndash; opens the app
      at sign-in and adds the saved drives.</li>
</ul>
<p>Pressing <b>OK</b> in Settings also saves the current drives.</p>

<h3>Share drives with others</h3>
<p><b>File &gt; Export Preset…</b> saves your drives to a preset file.
<b>File &gt; Import Preset…</b> adds the drives from a preset. Drives whose
letter is already in use, or whose folder doesn't exist on this PC, are skipped.</p>

<h3>Shortcuts</h3>
<table cellpadding="3">
  <tr><td><b>F5</b></td><td>Refresh the drive list</td></tr>
  <tr><td><b>Enter</b></td><td>Add the drive</td></tr>
  <tr><td><b>Delete</b></td><td>Remove the selected drive</td></tr>
  <tr><td><b>Ctrl+O</b> / <b>Ctrl+S</b></td><td>Import / export a preset</td></tr>
  <tr><td><b>F1</b></td><td>This tutorial</td></tr>
  <tr><td><b>Ctrl+Q</b></td><td>Exit</td></tr>
</table>
"""


class TutorialWidget(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super(TutorialWidget, self).__init__(parent)
        qt_utils.dark_title_bar(self)

        self.setWindowTitle("Tutorial")
        self.setWindowFlags(
            QtCore.Qt.Dialog
            | QtCore.Qt.WindowTitleHint
            | QtCore.Qt.WindowCloseButtonHint
        )
        self.resize(480, 520)

        text_browser = QtWidgets.QTextBrowser(self)
        text_browser.setHtml(TUTORIAL_HTML)

        close_button = QtWidgets.QPushButton("Close", self)
        close_button.setDefault(True)
        close_button.clicked.connect(self.accept)

        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(text_browser)
        layout.addLayout(button_layout)
