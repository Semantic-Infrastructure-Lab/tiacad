"""`tiacad watch`: rebuild a model, and run its checks, every time it or a file it uses is saved."""

import logging
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Set

from .language.evaluator import used_file

logger = logging.getLogger(__name__)

_USE = re.compile(r"""\buse\(\s*["']([^"']+)["']""")      # the files a model reads

# Debounce window: editors often emit 2-3 events per save (write, chmod, rename).
# 300ms quiet period ensures we only rebuild once.
_DEBOUNCE_SECONDS = 0.3


@dataclass
class WatchBuildResult:
    """Result from a single watch rebuild cycle."""
    rebuild_ms: float = 0.0
    parts: int = 0
    error: Optional[str] = None
    is_initial: bool = False
    exported_path: Optional[str] = None   # set if --export succeeded

    @property
    def ok(self) -> bool:
        return self.error is None


class FileWatcher:
    """Calls on_rebuild(WatchBuildResult) once at the start and after every save, until stop() or Ctrl+C.

    Editors often report one save as several events; they are answered with one rebuild."""

    def __init__(
        self,
        file_path: Path,
        on_rebuild: Callable[[WatchBuildResult], None],
        debounce: float = _DEBOUNCE_SECONDS,
        export_path: Optional[Path] = None,
    ) -> None:
        self.file_path = Path(file_path).resolve()
        self.on_rebuild = on_rebuild
        self.debounce = debounce
        self.export_path = Path(export_path) if export_path else None
        self._pending = threading.Event()
        self._stop = threading.Event()
        self._watched_files: Set[Path] = {self.file_path}

    def _resolve_watch_paths(self) -> Set[Path]:
        """The model and every file it reads with use(), however deep."""
        visited: Set[Path] = set()

        def walk(path: Path) -> None:
            resolved = path.resolve()
            if resolved in visited or not resolved.exists():
                return
            visited.add(resolved)
            for used in _USE.findall(resolved.read_text(encoding="utf-8")):
                walk(Path(used_file(used, str(resolved))))

        walk(self.file_path)
        return visited

    def _refresh_watch_roots(self, observer, handler) -> None:
        """Resubscribe the observer to parent directories of all watched files."""
        try:
            watch_paths = self._resolve_watch_paths()
        except Exception as exc:
            # A file caught mid-save, or an import that names nothing yet. The rebuild reports it; here it must
            # not end the watch, so keep following what was followed before.
            logger.debug("Could not list the files to watch: %s", exc)
            watch_paths = self._watched_files or {self.file_path}
        if watch_paths == self._watched_files:
            return

        observer.unschedule_all()
        for parent in sorted({path.parent for path in watch_paths}):
            observer.schedule(handler, str(parent), recursive=False)

        self._watched_files = watch_paths

    def start(self) -> None:
        """
        Start watching. Performs an initial build immediately, then loops
        watching for file changes. Blocks until KeyboardInterrupt or stop().
        """
        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer

        watcher = self
        pending = self._pending

        class _Handler(FileSystemEventHandler):
            @staticmethod
            def _queue_matching_file(event_path: str) -> None:
                if Path(event_path).resolve() in watcher._watched_files:
                    pending.set()

            @staticmethod
            def _matches(event_path: str) -> bool:
                return Path(event_path).resolve() in watcher._watched_files

            def on_modified(self, event):
                if not event.is_directory:
                    self._queue_matching_file(event.src_path)

            def on_attrib(self, event):
                # watchdog 7+ reports a timestamp-only change (`touch`) here
                # instead of as a modification; older versions never call this.
                self.on_modified(event)

            def on_created(self, event):
                # Atomic saves: editor writes a new file, renames over old one
                if not event.is_directory:
                    self.on_modified(event)

            def on_moved(self, event):
                if not event.is_directory and (
                    self._matches(event.src_path) or self._matches(event.dest_path)
                ):
                    pending.set()

        observer = Observer()
        handler = _Handler()
        self._watched_files = set()
        self._refresh_watch_roots(observer, handler)
        observer.start()

        try:
            self._rebuild(is_initial=True)
            self._refresh_watch_roots(observer, handler)
            while not self._stop.is_set():
                fired = self._pending.wait(timeout=0.5)
                if fired:
                    self._pending.clear()
                    time.sleep(self.debounce)   # wait for quiet period
                    self._pending.clear()        # discard events during sleep
                    self._rebuild(is_initial=False)
                    self._refresh_watch_roots(observer, handler)
        finally:
            observer.stop()
            observer.join()

    def stop(self) -> None:
        """Signal the watch loop to stop."""
        self._stop.set()

    def _rebuild(self, is_initial: bool = False) -> None:
        """Build the whole model, export it if asked, and run its checks."""
        from .loader import load_model
        from .testing.contracts import check_contract
        started = time.monotonic()
        result = WatchBuildResult(is_initial=is_initial)
        try:
            doc = load_model(self.file_path)
            result.parts = len(doc.parts.list_parts())
            if self.export_path:
                getattr(doc, f"export_{self.export_path.suffix[1:].lower()}")(str(self.export_path))
                result.exported_path = str(self.export_path)
            contract = check_contract(doc)
            if not contract.ok:
                result.error = contract.summary()
        except Exception as e:          # a mistake in the model, or a file caught mid-save: say so and keep watching
            result.error = str(e)
        result.rebuild_ms = (time.monotonic() - started) * 1000
        self.on_rebuild(result)
