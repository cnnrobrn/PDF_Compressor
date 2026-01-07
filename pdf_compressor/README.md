# PDF Compressor

A Python GUI application that compresses PDFs to 20 MB or less while maintaining quality.

## Features

- Drag-and-drop PDF file selection
- Progressive compression strategy
- Real-time progress with status messages
- Before/after size display with reduction percentage
- Batch file support

## Requirements

**Ghostscript is required for image compression.** Without it, the tool can only perform basic optimizations (metadata removal, font subsetting) which typically provides minimal size reduction for image-heavy PDFs.

### Install Ghostscript

```bash
# macOS
brew install ghostscript

# Ubuntu/Debian
sudo apt-get install ghostscript

# Windows
# Download from https://ghostscript.com/download/gsdnld.html
```

## Installation

```bash
cd pdf_compressor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
source venv/bin/activate
python main.py
```

1. Drag and drop PDF files onto the window, or click "Browse Files"
2. Click "Compress PDF"
3. Choose where to save the compressed file
4. Wait for compression to complete

## How It Works

The tool uses a two-phase compression strategy:

### Phase 1: PyMuPDF Optimization (Safe, preserves images)
- Removes metadata and thumbnails
- Subsets fonts (removes unused glyphs)
- Garbage collection (removes unused objects)
- Stream deflation

### Phase 2: Ghostscript Compression (Progressive image recompression)

If PyMuPDF optimization alone doesn't reach the target, Ghostscript is used with progressively aggressive presets:

| Preset | DPI | Description |
|--------|-----|-------------|
| printer | 300 | High quality, minimal compression |
| ebook | 150 | Medium quality, good compression |
| screen | 72 | Lower quality, maximum compression |

The tool tries each preset in order, stopping as soon as the target size is reached.

## Dependencies

- **PySide6** - Qt-based GUI framework
- **PyMuPDF** - PDF optimization (metadata, fonts, garbage collection)
- **Ghostscript** - Image recompression (system dependency)

## Project Structure

```
pdf_compressor/
├── main.py                    # Application entry point
├── requirements.txt           # Python dependencies
├── README.md
└── src/
    ├── gui/
    │   ├── main_window.py     # Main application window
    │   └── drop_zone.py       # Drag-and-drop widget
    ├── compression/
    │   ├── controller.py      # Progressive compression logic
    │   ├── pymupdf_engine.py  # Safe PDF optimization
    │   └── ghostscript_engine.py  # Image recompression
    └── workers/
        └── compression_worker.py  # Background thread worker
```

## Configuration

The default target size is 20 MB. This can be modified in `src/gui/main_window.py`:

```python
TARGET_SIZE_MB = 20
```

## Troubleshooting

**"Ghostscript not installed" warning:**
Install Ghostscript using the commands above. Without it, the tool cannot recompress images.

**File still too large after compression:**
Some PDFs contain high-resolution images that cannot be compressed further without significant quality loss. Consider:
- Manually reducing image resolution before creating the PDF
- Using the original source files to recreate a smaller PDF

## License

MIT
