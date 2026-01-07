"""Main application window."""

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QFrame,
    QSizePolicy,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from .drop_zone import DropZone
from src.workers.compression_worker import CompressionWorker
from src.compression.controller import CompressionController


def format_size(size_bytes: int) -> str:
    """Format bytes as human-readable string."""
    for unit in ["B", "KB", "MB", "GB"]:
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


class FileListItem(QListWidgetItem):
    """List item representing a PDF file."""

    def __init__(self, file_path: str):
        super().__init__()
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.file_size = os.path.getsize(file_path)
        self.setText(f"{self.file_name}  ({format_size(self.file_size)})")


class MainWindow(QMainWindow):
    """Main application window."""

    TARGET_SIZE_MB = 20
    TARGET_SIZE_BYTES = TARGET_SIZE_MB * 1024 * 1024

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF Compressor")
        self.setMinimumSize(650, 500)
        self.resize(700, 550)

        self._worker: CompressionWorker | None = None
        self._current_input: str = ""
        self._current_output: str = ""

        self._setup_ui()
        self._connect_signals()
        self._update_ui_state()

    def _setup_ui(self) -> None:
        """Set up the user interface."""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QLabel("PDF Compressor")
        header.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(header)

        subtitle = QLabel(f"Compress PDFs to {self.TARGET_SIZE_MB} MB or less")
        subtitle.setStyleSheet("font-size: 14px; color: #666;")
        layout.addWidget(subtitle)

        # Drop zone
        self.drop_zone = DropZone()
        layout.addWidget(self.drop_zone)

        # File list section
        file_section = QFrame()
        file_layout = QVBoxLayout(file_section)
        file_layout.setContentsMargins(0, 0, 0, 0)

        file_header_layout = QHBoxLayout()
        file_label = QLabel("Selected Files:")
        file_label.setStyleSheet("font-weight: bold;")
        file_header_layout.addWidget(file_label)

        self.clear_btn = QPushButton("Clear All")
        self.clear_btn.setFixedWidth(80)
        file_header_layout.addWidget(self.clear_btn)
        file_layout.addLayout(file_header_layout)

        self.file_list = QListWidget()
        self.file_list.setMaximumHeight(120)
        self.file_list.setAlternatingRowColors(True)
        file_layout.addWidget(self.file_list)

        layout.addWidget(file_section)

        # Progress section
        self.progress_frame = QFrame()
        progress_layout = QVBoxLayout(self.progress_frame)
        progress_layout.setContentsMargins(0, 0, 0, 0)

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #666;")
        progress_layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        progress_layout.addWidget(self.progress_bar)

        layout.addWidget(self.progress_frame)

        # Results section
        self.results_frame = QFrame()
        self.results_frame.setStyleSheet("""
            QFrame {
                background-color: #f0f9f0;
                border: 1px solid #c0e0c0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        results_layout = QVBoxLayout(self.results_frame)
        results_layout.setContentsMargins(15, 15, 15, 15)

        self.results_label = QLabel()
        self.results_label.setWordWrap(True)
        self.results_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        results_layout.addWidget(self.results_label)

        self.results_frame.setVisible(False)
        layout.addWidget(self.results_frame)

        # Button section
        button_layout = QHBoxLayout()

        self.browse_btn = QPushButton("Browse Files...")
        self.browse_btn.setMinimumHeight(40)
        button_layout.addWidget(self.browse_btn)

        self.compress_btn = QPushButton("Compress PDF")
        self.compress_btn.setMinimumHeight(40)
        self.compress_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #006cc1;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        button_layout.addWidget(self.compress_btn)

        layout.addLayout(button_layout)

        # Engine status
        controller = CompressionController()
        status = controller.get_status()
        if status["ghostscript_available"]:
            gs_status = "available - full compression enabled"
            gs_color = "#4a4"
        else:
            gs_status = "not installed - install for image compression (brew install ghostscript)"
            gs_color = "#c80"
        engine_label = QLabel(f"PyMuPDF (optimization) | Ghostscript ({gs_status})")
        engine_label.setStyleSheet(f"font-size: 11px; color: {gs_color};")
        layout.addWidget(engine_label)

        layout.addStretch()

    def _connect_signals(self) -> None:
        """Connect widget signals to slots."""
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.drop_zone.clicked.connect(self._browse_files)
        self.browse_btn.clicked.connect(self._browse_files)
        self.compress_btn.clicked.connect(self._start_compression)
        self.clear_btn.clicked.connect(self._clear_files)
        self.file_list.itemDoubleClicked.connect(self._remove_file)

    def _update_ui_state(self) -> None:
        """Update UI element states based on current state."""
        has_files = self.file_list.count() > 0
        is_compressing = self._worker is not None and self._worker.isRunning()

        self.compress_btn.setEnabled(has_files and not is_compressing)
        self.browse_btn.setEnabled(not is_compressing)
        self.clear_btn.setEnabled(has_files and not is_compressing)
        self.drop_zone.setEnabled(not is_compressing)

        if is_compressing:
            self.compress_btn.setText("Compressing...")
        else:
            self.compress_btn.setText("Compress PDF")

    def _on_files_dropped(self, files: list[str]) -> None:
        """Handle files dropped on the drop zone."""
        for file_path in files:
            # Check if already in list
            existing = False
            for i in range(self.file_list.count()):
                item = self.file_list.item(i)
                if isinstance(item, FileListItem) and item.file_path == file_path:
                    existing = True
                    break

            if not existing:
                self.file_list.addItem(FileListItem(file_path))

        self.results_frame.setVisible(False)
        self._update_ui_state()

    def _browse_files(self) -> None:
        """Open file browser to select PDF files."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select PDF Files",
            "",
            "PDF Files (*.pdf);;All Files (*)",
        )
        if files:
            self._on_files_dropped(files)

    def _clear_files(self) -> None:
        """Clear the file list."""
        self.file_list.clear()
        self.results_frame.setVisible(False)
        self._update_ui_state()

    def _remove_file(self, item: QListWidgetItem) -> None:
        """Remove a file from the list (double-click)."""
        row = self.file_list.row(item)
        self.file_list.takeItem(row)
        self._update_ui_state()

    def _start_compression(self) -> None:
        """Start the compression process."""
        if self.file_list.count() == 0:
            return

        # Get first file (single file compression for now)
        item = self.file_list.item(0)
        if not isinstance(item, FileListItem):
            return

        input_path = item.file_path

        # Get output path
        default_output = str(Path(input_path).parent / f"{Path(input_path).stem}_compressed.pdf")
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Compressed PDF",
            default_output,
            "PDF Files (*.pdf)",
        )

        if not output_path:
            return

        self._current_input = input_path
        self._current_output = output_path

        # Reset UI
        self.progress_bar.setValue(0)
        self.status_label.setText("Starting compression...")
        self.results_frame.setVisible(False)

        # Create and start worker
        self._worker = CompressionWorker(
            input_path,
            output_path,
            target_size=self.TARGET_SIZE_BYTES,
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

        self._update_ui_state()

    def _on_progress(self, percent: int, message: str) -> None:
        """Handle progress updates from worker."""
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)

    def _on_finished(self, result: dict) -> None:
        """Handle compression completion."""
        self._worker = None
        self.progress_bar.setValue(100)
        self.status_label.setText("Complete!")

        if result.get("success"):
            original_mb = result["original_size"] / (1024 * 1024)
            final_mb = result["final_size"] / (1024 * 1024)
            reduction = result.get("reduction_percent", 0)
            level = result.get("compression_level", "")

            self.results_frame.setStyleSheet("""
                QFrame {
                    background-color: #f0f9f0;
                    border: 1px solid #c0e0c0;
                    border-radius: 8px;
                }
            """)
            self.results_label.setText(
                f"<b>Compression Successful!</b><br><br>"
                f"Original: {original_mb:.1f} MB<br>"
                f"Compressed: {final_mb:.1f} MB<br>"
                f"Reduction: {reduction:.1f}%<br>"
                f"Level: {level}<br><br>"
                f"<small>Saved to: {self._current_output}</small>"
            )
        else:
            error = result.get("error", "Unknown error")
            original_mb = result.get("original_size", 0) / (1024 * 1024)
            final_mb = result.get("final_size", 0) / (1024 * 1024)

            self.results_frame.setStyleSheet("""
                QFrame {
                    background-color: #fff4e5;
                    border: 1px solid #ffd699;
                    border-radius: 8px;
                }
            """)

            if final_mb > 0:
                self.results_label.setText(
                    f"<b>Target Size Not Reached</b><br><br>"
                    f"Original: {original_mb:.1f} MB<br>"
                    f"Compressed: {final_mb:.1f} MB<br>"
                    f"Target: {self.TARGET_SIZE_MB} MB<br><br>"
                    f"<small>The file was compressed as much as possible but "
                    f"couldn't reach the {self.TARGET_SIZE_MB} MB target.</small>"
                )
            else:
                self.results_label.setText(
                    f"<b>Compression Failed</b><br><br>{error}"
                )

        self.results_frame.setVisible(True)
        self._update_ui_state()

    def _on_error(self, error: str) -> None:
        """Handle worker error."""
        self._worker = None
        self.progress_bar.setValue(0)
        self.status_label.setText("Error")

        QMessageBox.critical(
            self,
            "Compression Error",
            f"An error occurred during compression:\n\n{error}",
        )

        self._update_ui_state()

    def closeEvent(self, event) -> None:
        """Handle window close event."""
        if self._worker and self._worker.isRunning():
            reply = QMessageBox.question(
                self,
                "Compression in Progress",
                "A compression is in progress. Cancel and exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._worker.cancel()
                self._worker.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
