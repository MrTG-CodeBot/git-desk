from PySide6.QtCore import QRunnable, QObject, Signal, Slot
import traceback
import sys

class GitWorkerSignals(QObject):
    """
    Defines the signals available from a running worker thread.
    Supported signals:
        started: emitted when processing starts
        finished: emitted when processing completes successfully
        error: tuple (exctype, value, traceback.format_exc() string)
        result: object returned from processing function (e.g. GitCommandResult)
        progress: str containing line of console output or percent status
    """
    started = Signal()
    finished = Signal()
    error = Signal(tuple)
    result = Signal(object)
    progress = Signal(str)

class GitWorker(QRunnable):
    """
    Worker thread runnable for running background tasks.
    Inherits from QRunnable to handle worker thread setup, signals and clean wraps.
    """
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = list(args)
        self.kwargs = kwargs
        self.signals = GitWorkerSignals()

        # If the function accepts a progress/output callback, inject it
        # We look for a keyword argument 'on_output' and map it to signal emission
        if 'on_output' in kwargs:
            # Wrap user callback or route directly to progress signal
            original_callback = kwargs['on_output']
            def progress_callback(text, is_stderr=False):
                self.signals.progress.emit(text)
                if original_callback:
                    original_callback(text, is_stderr)
            self.kwargs['on_output'] = progress_callback
        else:
            # Automatically inject dynamic progress forwarding if parameter signature matches
            # or if we want to route output streams through progress signal.
            pass

    @Slot()
    def run(self):
        """Initialise the runner function with passed args, kwargs."""
        self.signals.started.emit()
        try:
            res = self.fn(*self.args, **self.kwargs)
        except Exception:
            exctype, value = sys.exc_info()[:2]
            tb_string = traceback.format_exc()
            self.signals.error.emit((exctype, value, tb_string))
        else:
            self.signals.result.emit(res)
        finally:
            self.signals.finished.emit()
            
    @classmethod
    def run_async(cls, pool, fn, *args, on_result=None, on_error=None, on_progress=None, on_finished=None, **kwargs):
        """
        Convenience factory to initialize, bind signals, and start a worker in a pool.
        """
        # Inject standard output hook for streaming commands if needed
        if on_progress and 'on_output' not in kwargs:
            kwargs['on_output'] = lambda text, is_err: None # Trigger init mapping

        worker = cls(fn, *args, **kwargs)
        
        if on_result:
            worker.signals.result.connect(on_result)
        if on_error:
            worker.signals.error.connect(on_error)
        if on_progress:
            worker.signals.progress.connect(on_progress)
        if on_finished:
            worker.signals.finished.connect(on_finished)

        pool.start(worker)
        return worker
