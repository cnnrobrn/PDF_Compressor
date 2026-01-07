"""PyMuPDF-based PDF compression engine."""

import os
from typing import Optional, Callable
import fitz  # PyMuPDF


class CompressionSettings:
    """Settings for PDF compression."""

    def __init__(
        self,
        remove_metadata: bool = True,
        subset_fonts: bool = True,
        target_size: int = 20 * 1024 * 1024,  # 20 MB
    ):
        self.remove_metadata = remove_metadata
        self.subset_fonts = subset_fonts
        self.target_size = target_size


class CompressionResult:
    """Result of a compression operation."""

    def __init__(
        self,
        success: bool,
        original_size: int,
        final_size: int,
        compression_level: str = "",
        error: Optional[str] = None,
    ):
        self.success = success
        self.original_size = original_size
        self.final_size = final_size
        self.compression_level = compression_level
        self.error = error

    @property
    def reduction_percent(self) -> float:
        if self.original_size == 0:
            return 0.0
        return (1 - self.final_size / self.original_size) * 100

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "original_size": self.original_size,
            "final_size": self.final_size,
            "reduction_percent": self.reduction_percent,
            "compression_level": self.compression_level,
            "error": self.error,
        }


ProgressCallback = Callable[[int, str], None]


class PyMuPDFEngine:
    """
    PDF optimization engine using PyMuPDF.

    This engine performs safe, non-destructive optimizations:
    - Metadata removal
    - Font subsetting
    - Garbage collection (remove unused objects)
    - Stream deflation

    It does NOT recompress images as PyMuPDF's update_stream()
    corrupts image data. For image compression, use GhostscriptEngine.
    """

    def compress(
        self,
        input_path: str,
        output_path: str,
        settings: CompressionSettings,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> CompressionResult:
        """
        Optimize a PDF file using PyMuPDF.

        Args:
            input_path: Path to the input PDF file
            output_path: Path to save the optimized PDF
            settings: Compression settings
            progress_callback: Optional callback for progress updates (percent, message)

        Returns:
            CompressionResult with optimization statistics
        """
        original_size = 0
        try:
            original_size = os.path.getsize(input_path)
            doc = fitz.open(input_path)

            # Step 1: Scrub metadata
            if settings.remove_metadata:
                if progress_callback:
                    progress_callback(20, "Removing metadata...")
                try:
                    doc.scrub(
                        metadata=True,
                        xml_metadata=True,
                        thumbnails=True,
                        attached_files=False,
                    )
                except Exception:
                    # scrub may fail on some PDFs, continue anyway
                    pass

            # Step 2: Subset fonts (remove unused glyphs)
            if settings.subset_fonts:
                if progress_callback:
                    progress_callback(50, "Subsetting fonts...")
                try:
                    doc.subset_fonts()
                except Exception:
                    # Font subsetting may fail on some PDFs, continue anyway
                    pass

            # Step 3: Save with optimization flags
            if progress_callback:
                progress_callback(80, "Saving optimized PDF...")

            doc.save(
                output_path,
                garbage=4,  # Maximum garbage collection (remove unused objects)
                deflate=True,  # Compress streams
                deflate_images=True,  # Compress image streams
                deflate_fonts=True,  # Compress font streams
                clean=True,  # Clean content streams
            )
            doc.close()

            final_size = os.path.getsize(output_path)

            if progress_callback:
                progress_callback(100, "Optimization complete!")

            return CompressionResult(
                success=final_size <= settings.target_size,
                original_size=original_size,
                final_size=final_size,
                compression_level="PyMuPDF Optimization",
            )

        except Exception as e:
            return CompressionResult(
                success=False,
                original_size=original_size,
                final_size=0,
                error=str(e),
            )
