# -*- coding: utf-8 -*-
from qgis.PyQt.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTextBrowser
from ..loaders import AVAILABLE_LOADERS

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About Data & RMN Data Loader")
        self.resize(650, 480)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)

        sources_html = "".join([
            f"<li><b>{l.country_name}</b> ({l.source_name}): {l.description}</li>"
            for l in AVAILABLE_LOADERS
        ])

        html = f"""
        <h2>Radiation Monitoring Networks (RMN) Data Loader</h2>
        <p><b>Version:</b> 1.0.0<br>
        <b>License:</b> CC0 1.0 Universal / Public Domain<br>
        <b>Author:</b> Jan Helebrant (czechrad@suro.cz)<br>
        <b>Home Page:</b> <a href="https://www.suro.cz">https://www.suro.cz</a> | <a href="https://github.com/czechrad">GitHub</a></p>

        <hr>
        <h3>About Radiation Monitoring Networks</h3>
        <p>This plugin connects to official early warning networks and radiation safety portals across Europe,
        aggregating ambient gamma dose-rate measurements into standard in-memory vector layers (EPSG:4326).</p>

        <h4>Supported Data Sources:</h4>
        <ul>
            {sources_html}
        </ul>

        <h4>Symbology & Standards:</h4>
        <p>All layers are visualized using unified triangular symbols. The default <b>CzechRad</b> 10-class scale provides high-sensitivity differentiation for environmental background radiation (0.05 – 0.30 µSv/h), while retaining emergency warning levels up to &gt; 10 µSv/h.</p>
        """
        browser.setHtml(html)
        layout.addWidget(browser)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)