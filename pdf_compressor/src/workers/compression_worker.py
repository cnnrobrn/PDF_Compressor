"""Background worker for PDF compression tasks."""

from PySide6.QtCore import QThread, Signal

from src.compression.controller import CompressionController


class CompressionWorker(QThread):
    """
    Background worker that runs PDF compression in a separate thread.

    Signals:
        progress: Emitted with (percent: int, message: str) during compression
        finished: Emitted with result dict when compression completes
        error: Emitted with error message string if an exception occurs
    """

    progress = Signal(int, str)
    finished = Signal(dict)
    error = Signal(str)

    def __init__(
        self,
        input_path: str,
        output_path: str,
        target_size: int | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.input_path = input_path
        self.output_path = output_path
        self.target_size = target_size
        self._cancelled = False

    def cancel(self) -> None:
        """Request cancellation of the compression task."""
        self._cancelled = True

    def run(self) -> None:
        """Execute compression in background thread."""
        try:
            controller = CompressionController(target_size=self.target_size)

            def on_progress(percent: int, message: str) -> None:
                if not self._cancelled:
                    self.progress.emit(percent, message)

            result = controller.compress(
                self.input_path,
                self.output_path,
                progress_callback=on_progress,
            )

            if self._cancelled:
                self.error.emit("Compression cancelled")
            else:
                self.finished.emit(result.to_dict())

        except Exception as e:
            self.error.emit(str(e))


class BatchCompressionWorker(QThread):
    """
    Background worker for batch PDF compression.

    Signals:
        file_progress: Emitted with (file_index: int, percent: int, message: str)
        file_finished: Emitted with (file_index: int, result: dict) when each file completes
        all_finished: Emitted with list of all results when batch completes
        error: Emitted with (file_index: int, error: str) if an error occurs
    """

    file_progress = Signal(int, int, str)
    file_finished = Signal(int, dict)
    all_finished = Signal(list)
    error = Signal(int, str)

    def __init__(
        self,
        files: list[tuple[str, str]],  # List of (input_path, output_path)
        target_size: int | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.files = files
        self.target_size = target_size
        self._cancelled = False

    def cancel(self) -> None:
        """Request cancellation of the batch compression."""
        self._cancelled = True

    def run(self) -> None:
        """Execute batch compression in background thread."""
        results = []
        controller = CompressionController(target_size=self.target_size)

        for idx, (input_path, output_path) in enumerate(self.files):
            if self._cancelled:
                break

            try:

                def on_progress(percent: int, message: str) -> None:
                    if not self._cancelled:
                        self.file_progress.emit(idx, percent, message)

                result = controller.compress(
                    input_path,
                    output_path,
                    progress_callback=on_progress,
                )

                result_dict = result.to_dict()
                result_dict["input_path"] = input_path
                result_dict["output_path"] = output_path
                results.append(result_dict)

                self.file_finished.emit(idx, result_dict)

            except Exception as e:
                error_result = {
                    "success": False,
                    "error": str(e),
                    "input_path": input_path,
                    "output_path": output_path,
                }
                results.append(error_result)
                self.error.emit(idx, str(e))

        if not self._cancelled:
            self.all_finished.emit(results)
