#!/usr/bin/env python3
"""PDF Compressor - A GUI tool to compress PDFs to 20 MB or less."""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from src.gui.main_window import MainWindow


def main() -> int:
    """Run the PDF Compressor application."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("PDF Compressor")
    app.setOrganizationName("PDFTools")
    app.setApplicationVersion("1.0.0")

    # Use Fusion style for consistent cross-platform look
    app.setStyle("Fusion")

    # Apply global stylesheet
    app.setStyleSheet("""
        QMainWindow {
            background-color: #ffffff;
        }
        QLabel {
            color: #333333;
        }
        QListWidget {
            border: 1px solid #ddd;
            border-radius: 4px;
            background-color: #fafafa;
        }
        QListWidget::item {
            padding: 8px;
        }
        QListWidget::item:selected {
            background-color: #e3f2fd;
            color: #1976d2;
        }
        QProgressBar {
            border: 1px solid #ddd;
            border-radius: 4px;
            text-align: center;
            background-color: #f5f5f5;
        }
        QProgressBar::chunk {
            background-color: #0078d4;
            border-radius: 3px;
        }
        QPushButton {
            padding: 8px 16px;
            border: 1px solid #ddd;
            border-radius: 4px;
            background-color: #fafafa;
        }
        QPushButton:hover {
            background-color: #f0f0f0;
            border-color: #bbb;
        }
        QPushButton:pressed {
            background-color: #e0e0e0;
        }
    """)

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
