"""
Phase 4 — Watch Mode

Watches a TiaCAD YAML file for changes and rebuilds incrementally,
reusing cached geometry from the prior build via IncrementalBuilder.

Usage:
    tiacad watch examples/bracket.yaml
    # [14:32:01] initial      ✓  1842ms  1 rebuilt, 0 cached
    # [14:32:07] changed      ✓   112ms  1 rebuilt, 3 cached
"""

import logging
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Set

import yaml

from .language.evaluator import used_file
from .loader import LANGUAGE, detect_format
from .parser.component_importer import ComponentImporter

logger = logging.getLogger(__name__)

_USE = re.compile(r"""\buse\(\s*["']([^"']+)["']""")      # the files a language model reads

# Debounce window: editors often emit 2-3 events per save (write, chmod, rename).
# 300ms quiet period ensures we only rebuild once.
_DEBOUNCE_SECONDS = 0.3


@dataclass
class WatchBuildResult:
    """Result from a single watch rebuild cycle."""
    rebuild_ms: float = 0.0
    rebuilt: int = 0
    cached: int = 0
    total_parts: int = 0
    error: Optional[str] = None
    is_initial: bool = False
    exported_path: Optional[str] = None   # set if --export succeeded

    @property
    def ok(self) -> bool:
        return self.error is None


class FileWatcher:
    """
    Watch a TiaCAD YAML file for changes and rebuild on modification.

    Uses watchdog for OS-level filesystem events. Debounces rapid saves.
    On each rebuild, calls on_rebuild(WatchBuildResult) with timing and
    cache statistics. Uses IncrementalBuilder to reuse unchanged geometry
    across consecutive rebuilds.

    Example::

        def on_rebuild(result):
            if result.ok:
                print(f"Done in {result.rebuild_ms:.0f}ms  "
                      f"({result.rebuilt} rebuilt, {result.cached} cached)")
            else:
                print(f"Error: {result.error}")

        watcher = FileWatcher(Path("examples/bracket.yaml"), on_rebuild)
        watcher.start()   # blocks until KeyboardInterrupt or stop()
    """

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
        self._state = None          # IncrementalState from last successful build
        self._pending = threading.Event()
        self._stop = threading.Event()
        self._watched_files: Set[Path] = {self.file_path}

    def _resolve_watch_paths(self) -> Set[Path]:
        """
        Return the root YAML file plus recursively imported local/stdlib files.

        GitHub imports are intentionally excluded because watch mode should track
        author-edited local files, not remote fetch targets.
        """
        visited: Set[Path] = set()

        def walk(path: Path) -> None:
            resolved = path.resolve()
            if resolved in visited or not resolved.exists():
                return

            visited.add(resolved)

            text = resolved.read_text(encoding="utf-8")
            if detect_format(text) == LANGUAGE:
                for used in _USE.findall(text):
                    walk(Path(used_file(used, str(resolved))))
                return

            try:
                with open(resolved, encoding="utf-8") as fh:
                    yaml_data = yaml.safe_load(fh) or {}
            except yaml.YAMLError:
                # Temporary syntax errors should not break watch mode. Keep watching
                # the file that changed and let the normal rebuild path report errors.
                return

            if not isinstance(yaml_data, dict):     # read halfway through a save: a fragment such as "w"
                return

            for import_def in yaml_data.get("imports") or []:
                if not isinstance(import_def, dict):
                    continue

                path_spec = import_def.get("path")
                if not path_spec or path_spec.startswith("github:"):
                    continue

                if path_spec.startswith("tiacad://std/"):
                    imported = Path(ComponentImporter._resolve_stdlib(path_spec))
                else:
                    imported = (resolved.parent / path_spec).resolve()

                if imported.exists():
                    walk(imported)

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

    def _rebuild_language(self, is_initial: bool) -> WatchBuildResult:
        from .loader import load_model
        from .testing.contracts import check_contract
        t0 = time.monotonic()
        result = WatchBuildResult(is_initial=is_initial)
        try:
            doc = load_model(self.file_path)
            result.rebuilt = result.total_parts = len(doc.parts.list_parts())
            if self.export_path:
                getattr(doc, f"export_{self.export_path.suffix[1:].lower()}")(str(self.export_path))
                result.exported_path = str(self.export_path)
            contract = check_contract(doc)
            if not contract.ok:
                result.error = contract.summary()
        except Exception as e:
            result.error = str(e)
        result.rebuild_ms = (time.monotonic() - t0) * 1000
        return result

    def _rebuild(self, is_initial: bool = False) -> None:
        """
        Rebuild the file. Uses IncrementalState from the previous build
        so unchanged parts are served from cache rather than re-computed.
        A language model is rebuilt whole and its expect() checks are run.
        """
        try:
            source = self.file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:        # some editors save by replacing the file
            self.on_rebuild(WatchBuildResult(is_initial=is_initial, error=str(exc)))
            return
        if detect_format(source) == LANGUAGE:
            self.on_rebuild(self._rebuild_language(is_initial))
            return
        from .dag.incremental_builder import IncrementalBuilder
        from .parser.constraint_builder import ConstraintBuilder
        from .parser.operations_builder import OperationsBuilder
        from .parser.parse_pipeline import normalize_yaml_aliases, prepare_build_context
        from .parser.parts_builder import PartsBuilder
        from .parser.tiacad_parser import TiaCADDocument
        from .spatial_resolver import SpatialResolver
        t0 = time.monotonic()
        result = WatchBuildResult(is_initial=is_initial)

        try:
            # 1. Load and normalize YAML
            with open(self.file_path) as fh:
                yaml_data = yaml.safe_load(fh)
            yaml_data = normalize_yaml_aliases(yaml_data)
            context = prepare_build_context(
                yaml_data,
                load_imports=ComponentImporter.load_imports,
                file_path=str(self.file_path),
            )
            sections = context.sections

            # 2. Build fine-grained builders for IncrementalBuilder
            parts_builder = PartsBuilder(context.param_resolver, context.color_parser)
            ops_builder = OperationsBuilder(
                context.registry,
                context.param_resolver,
                context.sketches,
                context.spatial_resolver,
                color_parser=context.color_parser,
            )

            # 3. Incremental build — reuses unchanged geometry from _state
            inc_result = IncrementalBuilder().build(
                yaml_data=yaml_data,
                parts_spec=sections['parts'],
                operations_spec=sections['operations'],
                registry=context.registry,
                parts_builder=parts_builder,
                ops_builder=ops_builder,
                old_state=self._state,
            )

            self._state = inc_result.state

            # 4. Solve `constraints:` (TCAD-CON-5: constraints are now real DAG
            # nodes/edges — see graph_builder.py's _add_constraint_nodes /
            # _extract_constraint_dependencies — so `constraints_dirty` tells us
            # whether any part a constraint references actually changed this
            # rebuild). Skip re-solving entirely when nothing did: every part a
            # constraint could touch was either untouched or restored from
            # cache, and step 4b below keeps that cache holding *post*-constraint
            # geometry, so a clean restore already reflects the last solve.
            #
            # When constraints DO need solving, `apply_constraints` bundles them
            # all into one joint CadQuery solve (parts can share constraints —
            # see constraint_builder.py's module docstring), so this step
            # itself is still all-or-nothing, not per-constraint — the
            # incrementality TCAD-CON-5 adds is "solve vs. don't", not "solve
            # only the changed ones".
            constraints_spec = sections.get('constraints', [])
            if constraints_spec and inc_result.constraints_dirty:
                spatial_resolver = SpatialResolver(context.registry, context.resolved_references)
                touched_parts = ConstraintBuilder(context.registry, spatial_resolver).apply_constraints(
                    constraints_spec
                )

                # 4b. Refresh the cache entries for every part the solve baked a
                # position into. BuildCache stores whatever was `put()` right
                # after the part/operation was built (step 3/4 above), which is
                # always the *pre*-constraint geometry — without this, the next
                # rebuild's cache-restore path would silently hand back
                # unconstrained geometry the moment constraints_dirty goes False.
                for part_name in touched_parts:
                    for prefix in ('part', 'operation'):
                        node_id = f"{prefix}:{part_name}"
                        node = inc_result.graph.nodes.get(node_id)
                        if node is not None and node.hash_value is not None:
                            self._state.cache.put(node_id, node.hash_value, context.registry.get(part_name))
                            break

            result.rebuild_ms = (time.monotonic() - t0) * 1000
            result.rebuilt = inc_result.stats.rebuilt
            result.cached = inc_result.stats.cached
            result.total_parts = len(
                [p for p in context.registry.list_parts() if not p.startswith('_')]
            )

            if self.export_path:
                doc = TiaCADDocument(
                    metadata=context.metadata,
                    parameters=context.resolved_params,
                    parts=context.registry,
                    operations=sections['operations'],
                    references=context.resolved_references,
                    export_config=context.export_config,
                    file_path=str(self.file_path),
                )
                self._export(doc, result)

        except Exception as exc:
            result.rebuild_ms = (time.monotonic() - t0) * 1000
            result.error = str(exc)
            logger.debug("Watch rebuild error", exc_info=True)

        self.on_rebuild(result)

    def _export(self, doc, result: WatchBuildResult) -> None:
        """Export the selected build result to self.export_path after a successful rebuild."""
        ext = self.export_path.suffix.lower()
        try:
            if ext == '.stl':
                doc.export_stl(str(self.export_path))
            elif ext == '.3mf':
                selected_part = doc.default_part_name()
                doc.export_3mf(str(self.export_path), part_name=selected_part)
            elif ext == '.step':
                doc.export_step(str(self.export_path))
            else:
                logger.warning("Unsupported export format: %s", ext)
                return
            result.exported_path = str(self.export_path)
        except Exception as exc:
            logger.warning("Auto-export failed: %s", exc)
