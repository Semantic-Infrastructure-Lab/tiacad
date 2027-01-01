"""`tiacad convert` — rewrite a YAML model in the TiaCAD language (tiacad_core/language/convert.py)."""

from pathlib import Path

from .output import print_error, print_info, print_success


def cmd_convert(args):
    """Print the converted source, or write it with -o. """
    from ..language.convert import Unsupported, convert_file

    input_file = Path(args.input)
    if not input_file.exists():
        print_error(f"File not found: {input_file}")
        return 1
    try:
        src, renamed = convert_file(input_file)
    except Unsupported as e:
        print_error(f"Cannot convert yet: {e}")
        return 1
    if not args.output:
        print(src, end="")
        return 0
    out = Path(args.output)
    if out.exists() and not args.force:
        print_error(f"{out} exists; pass --force to overwrite")
        return 1
    out.write_text(src)
    print_success(f"Wrote {out}")
    if renamed:
        print_info("Renamed (built-in words): " + ", ".join(f"{a} -> {b}" for a, b in renamed.items()))
    print_info(f"Check it: tiacad verify {out}, and look at it: tiacad render {out}. To compare it with the YAML, use commit "
               "15bf54e, the last that builds both: scripts/compare_models.py")
    return 0
