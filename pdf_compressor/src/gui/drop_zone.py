"""Drag-and-drop zone widget for PDF files."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QPalette, QColor


class DropZone(QWidget):
    """
    A drag-and-drop zone widget that accepts PDF files.

    Signals:
        files_dropped: Emitted with list of file paths when PDF files are dropped
        clicked: Emitted when the widget is clicked
    """

    files_dropped = Signal(list)
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumSize(400, 180)
        self._is_hovering = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the widget UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Icon label
        self.icon_label = QLabel()
        self.icon_label.setText("\U0001F4C4")  # Document emoji
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = self.icon_label.font()
        font.setPointSize(48)
        self.icon_label.setFont(font)
        layout.addWidget(self.icon_label)

        # Text label
        self.text_label = QLabel("Drop PDF files here\nor click to browse")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = self.text_label.font()
        font.setPointSize(14)
        self.text_label.setFont(font)
        layout.addWidget(self.text_label)

        # Subtitle
        self.subtitle_label = QLabel("Supports multiple files for batch processing")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setStyleSheet("color: #888;")
        layout.addWidget(self.subtitle_label)

        self._update_style()

    def _update_style(self) -> None:
        """Update widget styling based on state."""
        if self._is_hovering:
            self.setStyleSheet("""
                DropZone {
                    border: 3px dashed #0078d4;
                    border-radius: 12px;
                    background-color: #e8f4fd;
                }
            """)
        else:
            self.setStyleSheet("""
                DropZone {
                    border: 2px dashed #aaa;
                    border-radius: 12px;
                    background-color: #f5f5f5;
                }
                DropZone:hover {
                    border-color: #666;
                    background-color: #ebebeb;
                }
            """)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Handle drag enter events."""
        if event.mimeData().hasUrls():
            # Check if any of the files are PDFs
            urls = event.mimeData().urls()
            has_pdf = any(
                url.toLocalFile().lower().endswith(".pdf")
                for url in urls
                if url.isLocalFile()
            )
            if has_pdf:
                event.acceptProposedAction()
                self._is_hovering = True
                self._update_style()
                return

        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        """Handle drag leave events."""
        self._is_hovering = False
        self._update_style()

    def dropEvent(self, event: QDropEvent) -> None:
        """Handle drop events."""
        self._is_hovering = False
        self._update_style()

        if event.mimeData().hasUrls():
            pdf_files = [
                url.toLocalFile()
                for url in event.mimeData().urls()
                if url.isLocalFile() and url.toLocalFile().lower().endswith(".pdf")
            ]
            if pdf_files:
                self.files_dropped.emit(pdf_files)
                event.acceptProposedAction()
                return

        event.ignore()

    def mousePressEvent(self, event) -> None:
        """Handle mouse click events."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def setCursor(self, cursor) -> None:
        """Override to set pointing hand cursor."""
        super().setCursor(Qt.CursorShape.PointingHandCursor)

    def enterEvent(self, event) -> None:
        """Set cursor on enter."""
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().enterEvent(event)
