"""Ghostscript-based PDF compression engine (fallback)."""

import os
import shutil
import subprocess
from typing import Optional

from .pymupdf_engine import CompressionResult, ProgressCallback


class GhostscriptEngine:
    """Fallback compression engine using Ghostscript."""

    PRESETS = {
        "screen": "/screen",  # 72 DPI, lowest quality
        "ebook": "/ebook",  # 150 DPI, medium quality
        "printer": "/printer",  # 300 DPI, high quality
        "prepress": "/prepress",  # 300 DPI, highest quality
    }

    def __init__(self):
        self._gs_path: Optional[str] = None

    @property
    def gs_path(self) -> Optional[str]:
        """Locate Ghostscript executable (cached)."""
        if self._gs_path is None:
            # Try common Ghostscript executable names
            for name in ["gs", "gswin64c", "gswin32c"]:
                path = shutil.which(name)
                if path:
                    self._gs_path = path
                    break
        return self._gs_path

    def is_available(self) -> bool:
        """Check if Ghostscript is installed and accessible."""
        return self.gs_path is not None

    def get_version(self) -> Optional[str]:
        """Get Ghostscript version string."""
        if not self.is_available():
            return None

        try:
            result = subprocess.run(
                [self.gs_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.stdout.strip()
        except Exception:
            return None

    def compress(
        self,
        input_path: str,
        output_path: str,
        preset: str = "ebook",
        target_size: int = 20 * 1024 * 1024,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> CompressionResult:
        """
        Compress a PDF file using Ghostscript.

        Args:
            input_path: Path to the input PDF file
            output_path: Path to save the compressed PDF
            preset: Quality preset ('screen', 'ebook', 'printer', 'prepress')
            target_size: Target file size in bytes
            progress_callback: Optional callback for progress updates

        Returns:
            CompressionResult with compression statistics
        """
        if not self.is_available():
            return CompressionResult(
                success=False,
                original_size=os.path.getsize(input_path) if os.path.exists(input_path) else 0,
                final_size=0,
                error="Ghostscript is not installed",
            )

        if preset not in self.PRESETS:
            preset = "ebook"

        original_size = os.path.getsize(input_path)

        if progress_callback:
            progress_callback(10, f"Running Ghostscript ({preset} preset)...")

        cmd = [
            self.gs_path,
            "-sDEVICE=pdfwrite",
            "-dCompatibilityLevel=1.4",
            f"-dPDFSETTINGS={self.PRESETS[preset]}",
            "-dNOPAUSE",
            "-dQUIET",
            "-dBATCH",
            "-dColorImageDownsampleType=/Bicubic",
            "-dGrayImageDownsampleType=/Bicubic",
            "-dMonoImageDownsampleType=/Bicubic",
            f"-sOutputFile={output_path}",
            input_path,
        ]

        try:
            if progress_callback:
                progress_callback(30, "Processing PDF...")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,  # 5 minute timeout
            )

            if progress_callback:
                progress_callback(90, "Finalizing...")

            if result.returncode != 0:
                return CompressionResult(
                    success=False,
                    original_size=original_size,
                    final_size=0,
                    error=f"Ghostscript error: {result.stderr}",
                )

            final_size = os.path.getsize(output_path)

            if progress_callback:
                progress_callback(100, "Compression complete!")

            return CompressionResult(
                success=final_size <= target_size,
                original_size=original_size,
                final_size=final_size,
                compression_level=f"Ghostscript ({preset})",
            )

        except subprocess.TimeoutExpired:
            return CompressionResult(
                success=False,
                original_size=original_size,
                final_size=0,
                error="Ghostscript timed out",
            )
        except Exception as e:
            return CompressionResult(
                success=False,
                original_size=original_size,
                final_size=0,
                error=str(e),
            )
