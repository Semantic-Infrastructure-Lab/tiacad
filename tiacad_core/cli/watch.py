"""`tiacad watch` — rebuild a model and run its checks on every save."""

import time
from pathlib import Path

from .output import Colors, print_error, print_info


def _resolve_watch_export_path(export_arg: str | None) -> Path | None:
    """Resolve and validate the optional watch auto-export path."""
    if not export_arg:
        return None

    export_path = Path(export_arg)
    ext = export_path.suffix.lower()
    if ext not in ('.stl', '.3mf', '.step'):
        print_error(f"Unsupported export format: {ext}  (use .stl, .3mf, or .step)")
        return None
    return export_path


def _format_watch_rebuild_line(result) -> str:
    """Format one watch rebuild status line."""
    ts = time.strftime("%H:%M:%S")
    tag = "initial" if result.is_initial else "changed"

    if result.ok:
        export_str = (
            f"  → {Colors.CYAN}{Path(result.exported_path).name}{Colors.RESET}"
            if result.exported_path else ""
        )
        return (
            f"  {Colors.GRAY}[{ts}]{Colors.RESET}"
            f"  {tag:<9}"
            f"  {Colors.GREEN}✓{Colors.RESET}"
            f"  {result.rebuild_ms:>6.0f}ms"
            f"  {Colors.GRAY}{result.parts} parts{Colors.RESET}"
            f"{export_str}"
        )

    return (
        f"  {Colors.GRAY}[{ts}]{Colors.RESET}"
        f"  {tag:<9}"
        f"  {Colors.RED}✗{Colors.RESET}"
        f"  {Colors.RED}{result.error}{Colors.RESET}"
    )


def _print_watch_start(input_file: Path, export_path: Path | None) -> None:
    """Print watch startup information."""
    print_info(
        f"Watching {Colors.BOLD}{input_file.name}{Colors.RESET}"
        f"  (Ctrl+C to stop)"
    )
    print()
    if export_path:
        print_info(f"Auto-export → {Colors.CYAN}{export_path}{Colors.RESET}")


def _make_watch_rebuild_callback():
    """Create the CLI rebuild callback for watch mode."""
    def on_rebuild(result) -> None:
        print(_format_watch_rebuild_line(result), flush=True)

    return on_rebuild


def cmd_watch(args):
    """Rebuild a model and run its checks on every save."""
    from ..watcher import FileWatcher

    input_file = Path(args.input)
    if not input_file.exists():
        print_error(f"File not found: {input_file}")
        return 1

    export_path = _resolve_watch_export_path(args.export)
    if args.export and export_path is None:
        return 1

    _print_watch_start(input_file, export_path)
    on_rebuild = _make_watch_rebuild_callback()

    watcher = FileWatcher(input_file, on_rebuild=on_rebuild, export_path=export_path)
    try:
        watcher.start()
    except KeyboardInterrupt:
        pass

    print()
    print_info("Stopped.")
    return 0
