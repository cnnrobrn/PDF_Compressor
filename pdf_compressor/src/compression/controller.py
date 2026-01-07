"""Compression controller with progressive strategy."""

import os
import tempfile
import shutil
from typing import Optional

from .pymupdf_engine import PyMuPDFEngine, CompressionSettings, CompressionResult, ProgressCallback
from .ghostscript_engine import GhostscriptEngine


class CompressionController:
    """
    Orchestrates PDF compression strategy.

    Strategy:
    1. First try PyMuPDF optimization (metadata, fonts, garbage collection)
       - This is safe and preserves image quality
    2. If still over target and Ghostscript is available, use progressively
       more aggressive Ghostscript presets for image recompression
    """

    TARGET_SIZE = 20 * 1024 * 1024  # 20 MB

    # Ghostscript presets in order of quality (best to worst)
    GS_PRESETS = [
        ("printer", "High Quality (300 DPI)"),
        ("ebook", "Medium Quality (150 DPI)"),
        ("screen", "Low Quality (72 DPI)"),
    ]

    def __init__(self, target_size: Optional[int] = None):
        self.target_size = target_size or self.TARGET_SIZE
        self.pymupdf = PyMuPDFEngine()
        self.ghostscript = GhostscriptEngine()

    def compress(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> CompressionResult:
        """
        Compress PDF to target size using progressive strategy.

        Args:
            input_path: Path to the input PDF file
            output_path: Path to save the compressed PDF
            progress_callback: Optional callback for progress updates

        Returns:
            CompressionResult with final compression statistics
        """
        original_size = os.path.getsize(input_path)

        # Check if already under target size
        if original_size <= self.target_size:
            if progress_callback:
                progress_callback(5, "File already under target size, optimizing...")

            settings = CompressionSettings(target_size=self.target_size)
            result = self.pymupdf.compress(input_path, output_path, settings, progress_callback)
            result.compression_level = "Already under target (optimized)"
            result.success = True
            return result

        # Calculate progress portions
        gs_available = self.ghostscript.is_available()
        total_steps = 1 + (len(self.GS_PRESETS) if gs_available else 0)

        # Step 1: Try PyMuPDF optimization first
        if progress_callback:
            progress_callback(5, "Trying PyMuPDF optimization...")

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            temp_path = tmp.name

        try:
            def pymupdf_progress(percent: int, message: str) -> None:
                if progress_callback:
                    # PyMuPDF gets first portion of progress
                    scaled = int((percent / 100) * (100 / total_steps))
                    progress_callback(scaled, f"[Optimization] {message}")

            settings = CompressionSettings(target_size=self.target_size)
            result = self.pymupdf.compress(input_path, temp_path, settings, pymupdf_progress)

            if result.final_size <= self.target_size:
                # Success with just optimization!
                shutil.copy2(temp_path, output_path)
                result.compression_level = "PyMuPDF Optimization"
                result.success = True
                if progress_callback:
                    progress_callback(100, "Compression complete!")
                return result

            # If PyMuPDF alone isn't enough, we need Ghostscript
            if not gs_available:
                # No Ghostscript - return best effort
                shutil.copy2(temp_path, output_path)
                result.compression_level = "PyMuPDF Only (Ghostscript not available)"
                result.success = False
                result.error = (
                    f"File is {result.final_size / (1024*1024):.1f} MB. "
                    f"Install Ghostscript for image compression to reach {self.target_size / (1024*1024):.0f} MB target."
                )
                if progress_callback:
                    progress_callback(100, "Optimization complete (target not reached)")
                return result

        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

        # Step 2: Try Ghostscript with progressively aggressive presets
        best_result: Optional[CompressionResult] = None
        best_temp_path: Optional[str] = None

        for preset_idx, (preset, preset_name) in enumerate(self.GS_PRESETS):
            step_num = 1 + preset_idx
            base_progress = int((step_num / total_steps) * 100)

            if progress_callback:
                progress_callback(base_progress, f"Trying Ghostscript ({preset_name})...")

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                temp_path = tmp.name

            try:
                def gs_progress(percent: int, message: str) -> None:
                    if progress_callback:
                        step_portion = 100 / total_steps
                        scaled = base_progress + int((percent / 100) * step_portion)
                        progress_callback(min(scaled, 99), message)

                result = self.ghostscript.compress(
                    input_path, temp_path, preset, self.target_size, gs_progress
                )

                # Track best result
                if result.final_size > 0:
                    if best_result is None or result.final_size < best_result.final_size:
                        # Clean up previous best temp file
                        if best_temp_path and os.path.exists(best_temp_path):
                            os.unlink(best_temp_path)
                        best_result = result
                        best_temp_path = temp_path
                        temp_path = None  # Don't delete this one yet

                # Check if we hit target
                if result.success and result.final_size <= self.target_size:
                    shutil.copy2(best_temp_path, output_path)
                    result.compression_level = f"Ghostscript ({preset_name})"
                    if progress_callback:
                        progress_callback(100, "Compression complete!")
                    # Clean up
                    if best_temp_path and os.path.exists(best_temp_path):
                        os.unlink(best_temp_path)
                    return result

            finally:
                if temp_path and os.path.exists(temp_path):
                    os.unlink(temp_path)

        # Couldn't reach target - use best result we got
        if best_result and best_temp_path and os.path.exists(best_temp_path):
            shutil.copy2(best_temp_path, output_path)
            os.unlink(best_temp_path)
            best_result.success = False
            best_result.compression_level = "Maximum compression (target not reached)"
            best_result.error = (
                f"Best compression achieved: {best_result.final_size / (1024*1024):.1f} MB. "
                f"Target: {self.target_size / (1024*1024):.0f} MB."
            )
            if progress_callback:
                progress_callback(100, "Compression complete (target not reached)")
            return best_result

        # Complete failure
        return CompressionResult(
            success=False,
            original_size=original_size,
            final_size=0,
            error="Compression failed - no output generated",
        )

    def get_status(self) -> dict:
        """Get status of compression engines."""
        return {
            "pymupdf_available": True,
            "ghostscript_available": self.ghostscript.is_available(),
            "ghostscript_version": self.ghostscript.get_version(),
            "target_size_mb": self.target_size / (1024 * 1024),
            "compression_presets": [name for _, name in self.GS_PRESETS],
        }
