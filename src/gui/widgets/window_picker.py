"""Window picker dialog."""

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLabel,
)
from PyQt6.QtCore import Qt

from src.windows.manager import WindowInfo


class WindowPicker(QDialog):
    """Dialog for picking windows to tile."""

    def __init__(self, windows: list[WindowInfo], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Windows to Tile")
        self.resize(400, 500)

        self.windows = windows
        self.selected_hwnds: list[int] = []

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Choose one or more windows to arrange:"))

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.NoSelection)

        for win in self.windows:
            item = QListWidgetItem(win.title)
            item.setData(Qt.ItemDataRole.UserRole, win.hwnd)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.list_widget.addItem(item)

        layout.addWidget(self.list_widget)

        # Buttons
        btn_layout = QHBoxLayout()

        self.btn_select_all = QPushButton("Select All")
        self.btn_select_all.clicked.connect(self._select_all)
        btn_layout.addWidget(self.btn_select_all)

        self.btn_select_none = QPushButton("Clear All")
        self.btn_select_none.clicked.connect(self._select_none)
        btn_layout.addWidget(self.btn_select_none)

        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_tile = QPushButton("Tile")
        self.btn_tile.setDefault(True)
        self.btn_tile.clicked.connect(self._on_tile_clicked)
        btn_layout.addWidget(self.btn_tile)

        layout.addLayout(btn_layout)

    def _select_all(self):
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(Qt.CheckState.Checked)

    def _select_none(self):
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(Qt.CheckState.Unchecked)

    def _on_tile_clicked(self):
        self.selected_hwnds = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                self.selected_hwnds.append(item.data(Qt.ItemDataRole.UserRole))

        if not self.selected_hwnds:
            # Maybe show a warning or just accept it as empty selection
            pass

        self.accept()

    @classmethod
    def get_selection(cls, windows: list[WindowInfo], parent=None) -> list[int] | None:
        """Static helper to show dialog and get results.

        Returns:
            list[int] | None: List of HWNDs if accepted, None if canceled.
        """
        dialog = cls(windows, parent)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.selected_hwnds
        return None
