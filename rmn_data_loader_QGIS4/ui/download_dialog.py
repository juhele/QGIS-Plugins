# -*- coding: utf-8 -*-
from qgis.PyQt.QtCore import Qt, QCoreApplication
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QCheckBox, QPushButton, QButtonGroup,
    QHeaderView, QMessageBox, QTextBrowser, QWidget, QProgressDialog
)
from qgis.core import QgsProject
from ..loaders import AVAILABLE_LOADERS
from ..loaders.ukraine import UkraineLoader

# Compatible enum definitions for both PyQt5 (QGIS 3) and PyQt6 (QGIS 4)
ResizeModeStretch = getattr(QHeaderView, "ResizeMode", QHeaderView).Stretch
AlignCenter = getattr(Qt, "AlignmentFlag", Qt).AlignCenter
WindowModal = getattr(Qt, "WindowModality", Qt).WindowModal


class DownloadDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.setWindowTitle("Download Station Data - RMN Data Loader")
        self.resize(780, 520)
        self.row_controls = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("<h3>Download radiation monitoring station data from these sources:</h3>")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Fetch", "Network / Country", "CzechRad colors", "Service default colors"
        ])
        self.table.horizontalHeader().setSectionResizeMode(1, ResizeModeStretch)
        self.table.setRowCount(len(AVAILABLE_LOADERS))

        for idx, loader in enumerate(AVAILABLE_LOADERS):
            cb_fetch = QCheckBox()
            cb_fetch.setChecked(True)
            self.table.setCellWidget(idx, 0, self._wrap_widget(cb_fetch))

            info_text = f"<b>{loader.country_name}</b><br><small>{loader.source_name}</small>"
            lbl = QLabel(info_text)
            self.table.setCellWidget(idx, 1, lbl)

            group = QButtonGroup(self)
            rb_czech = QCheckBox()
            rb_czech.setChecked(True)
            rb_service = QCheckBox()
            rb_service.setChecked(False)

            if not loader.has_custom_service_style:
                rb_service.setEnabled(False)

            group.addButton(rb_czech)
            group.addButton(rb_service)
            group.setExclusive(True)

            self.table.setCellWidget(idx, 2, self._wrap_widget(rb_czech))
            self.table.setCellWidget(idx, 3, self._wrap_widget(rb_service))

            self.row_controls.append({
                "loader": loader,
                "fetch": cb_fetch,
                "czech": rb_czech,
                "service": rb_service
            })

        self.table.resizeRowsToContents()
        layout.addWidget(self.table)

        self.cb_force_refresh_ukraine = QCheckBox(
            "Force refresh stations.csv cache (SaveEcoBot Ukraine) – may take 2–3 minutes"
        )
        self.cb_force_refresh_ukraine.setChecked(False)
        self.cb_force_refresh_ukraine.setToolTip(
            "Downloads fresh station metadata, descriptions, and regional details directly from SaveEcoBot.\n"
            "This process takes several minutes due to rate-limiting protection."
        )
        layout.addWidget(self.cb_force_refresh_ukraine)

        self.desc_box = QTextBrowser()
        self.desc_box.setMaximumHeight(65)
        self.desc_box.setHtml(
            "<i>Select the sources you wish to download into the active QGIS project. "
            "Data will be loaded into EPSG:4326 vector point layers with unified triangle styling.</i>"
        )
        layout.addWidget(self.desc_box)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_download = QPushButton("Download Selected")
        self.btn_download.clicked.connect(self._run_download)
        btn_layout.addWidget(self.btn_download)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _wrap_widget(self, w):
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.addWidget(w)
        lay.setAlignment(AlignCenter)
        lay.setContentsMargins(0, 0, 0, 0)
        return container

    def _run_download(self):
        loaded_count = 0
        self.btn_download.setEnabled(False)
        self.btn_download.setText("Downloading...")

        force_ukraine = self.cb_force_refresh_ukraine.isChecked()

        for row in self.row_controls:
            if not row["fetch"].isChecked():
                continue

            loader = row["loader"]
            use_service = row["service"].isChecked()

            try:
                if isinstance(loader, UkraineLoader):
                    progress_dialog = None
                    if force_ukraine:
                        progress_dialog = QProgressDialog("Initializing SaveEcoBot cache...", "Cancel", 0, 100, self)
                        progress_dialog.setWindowTitle("Building Station Cache")
                        progress_dialog.setWindowModality(WindowModal)
                        progress_dialog.setMinimumDuration(0)
                        progress_dialog.show()

                    def handle_progress(current, total, label):
                        if progress_dialog:
                            if progress_dialog.wasCanceled():
                                return False
                            progress_dialog.setMaximum(total)
                            progress_dialog.setValue(current)
                            progress_dialog.setLabelText(label)
                            QCoreApplication.processEvents()
                        return True

                    layer = loader.fetch_layer(
                        force_refresh=force_ukraine,
                        progress_fn=handle_progress if force_ukraine else None
                    )

                    if progress_dialog:
                        progress_dialog.close()
                else:
                    layer = loader.fetch_layer()

                if layer and layer.isValid():
                    loader.apply_style(layer, use_service_style=use_service)
                    QgsProject.instance().addMapLayer(layer)
                    loaded_count += 1
            except Exception as e:
                QMessageBox.warning(self, "Download Error", f"Error loading {loader.country_name}: {e}")

        self.btn_download.setEnabled(True)
        self.btn_download.setText("Download Selected")

        if loaded_count > 0:
            QMessageBox.information(self, "Finished", f"Successfully loaded {loaded_count} network layer(s).")
            self.accept()
