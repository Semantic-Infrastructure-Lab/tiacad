"""argparse wiring for the `tiacad` CLI: one subparser per command."""

import argparse

from .. import __version__
from .audit import cmd_audit
from .build import cmd_build
from .check import cmd_check
from .convert import cmd_convert
from .debug import cmd_debug
from .describe import cmd_describe
from .help import cmd_help
from .info import cmd_info
from .measure import cmd_measure
from .render import cmd_render
from .section import cmd_section
from .validate import cmd_validate
from .validate_geometry import cmd_validate_geometry
from .verify import cmd_verify
from .watch import cmd_watch


def create_parser():
    """Create the argument parser"""
    parser = argparse.ArgumentParser(
        prog='tiacad',
        description='TiaCAD - parametric CAD as short, checkable text files (the TiaCAD language; YAML models still load)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  tiacad help                                                  # every word of the language, by purpose
  tiacad help fillet                                           # what one means, with an example
  tiacad verify examples/language/mounting_plate.tiacad        # build it and check every expect()
  tiacad describe examples/language/mounting_plate.tiacad -p mount   # the finished piece in words
  tiacad build examples/language/mounting_plate.tiacad         # writes mounting_plate.3mf (-o plate.stl or .step)
  tiacad build examples/language/mounting_plate.tiacad --set T=8     # try another value
  tiacad render examples/language/mounting_plate.tiacad        # an 8-view picture

New to the language: docs/user/LANGUAGE_QUICKSTART.md
For more information: https://github.com/Semantic-Infrastructure-Lab/tiacad
        """
    )

    parser.add_argument('--version', action='version', version=f'TiaCAD {__version__}')
    parser.add_argument('--no-color', action='store_true', help='Disable colored output')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Help command
    help_parser = subparsers.add_parser('help', help='Explain a word of the TiaCAD language, or list them all')
    help_parser.add_argument('word', nargs='*', help='A function, side word, check or unit, e.g. fillet, top, holes_in')
    help_parser.add_argument('--markdown', action='store_true', help='Print the whole reference (docs/user/LANGUAGE_REFERENCE.md)')
    help_parser.set_defaults(func=cmd_help)

    # Build command
    build_parser = subparsers.add_parser('build', help='Build a TiaCAD file to 3MF/STL/STEP (modern 3MF format recommended)')
    build_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    build_parser.add_argument('-o', '--output', help='Output file (default: same name with .3mf extension - use .stl or .step to override)')
    build_parser.add_argument('-p', '--part', help='Build this piece instead of what the model exports')
    build_parser.add_argument('-s', '--stats', action='store_true', help='Show build statistics')
    build_parser.add_argument('--validate-schema', action='store_true', help='Enable JSON schema validation')
    build_parser.add_argument('--show-deps', choices=['text', 'dot', 'both'], help='Show dependency graph (text summary or Graphviz DOT)')
    build_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback')
    build_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help="Override a top-level parameter, e.g. --set gap=0.4 (repeatable; derived ${...} parameters recompute; unknown names are rejected)")
    build_parser.set_defaults(func=cmd_build)

    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Check that model files load, without exporting')
    validate_parser.add_argument('files', nargs='+', help='Model file(s) to validate (supports glob patterns)')
    validate_parser.set_defaults(func=cmd_validate)

    # Info command
    info_parser = subparsers.add_parser('info', help='Show information about a TiaCAD file')
    info_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    info_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    info_parser.set_defaults(func=cmd_info)

    # Validate-geometry command
    validate_geom_parser = subparsers.add_parser(
        'validate-geometry',
        help='Validate geometry is printable (checks for disconnected parts, watertightness)'
    )
    validate_geom_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    validate_geom_parser.add_argument('-p', '--part', help='Part to validate (default: every export)')
    validate_geom_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with component details')
    validate_geom_parser.add_argument('--bed', metavar='XxYxZ', help='Printer build volume in mm, e.g. 250x210x200: report whether the part fits (as modeled, or rotated)')
    validate_geom_parser.add_argument('--min-wall', type=float, metavar='MM', help='Warn when the thinnest sampled wall is below this (default 0.8)')
    validate_geom_parser.add_argument('--overhang-angle', type=float, metavar='DEG', help='Faces overhanging more than this from vertical count as needing support (default 45)')
    validate_geom_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help="Override a top-level parameter, e.g. --set slot_l=90.6 (repeatable; derived ${...} parameters recompute; unknown names are rejected)")
    validate_geom_parser.set_defaults(func=cmd_validate_geometry)

    # Check command
    check_parser = subparsers.add_parser(
        'check',
        help='Build a file and report dimensions + volume for every part (no output file)'
    )
    check_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    check_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback on error')
    check_parser.add_argument(
        '--contract', action='store_true',
        help="Also check the file's embedded expect: block against the built geometry"
    )
    check_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help="Override a top-level parameter, e.g. --set gap=0.4 (repeatable; derived ${...} parameters recompute; unknown names are rejected)")
    check_parser.set_defaults(func=cmd_check)

    # Measure command
    measure_parser = subparsers.add_parser(
        'measure',
        help='Measure the distance between two pieces, sides or marks (for YAML references, also angle and alignment)'
    )
    measure_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    measure_parser.add_argument('ref1', help="A piece, side or point, e.g. plate, plate.top, bolt.start (YAML: 'base.face_top')")
    measure_parser.add_argument('ref2', help="What to measure to, e.g. lid.bottom")
    measure_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback on error')
    measure_parser.add_argument('--json', action='store_true', help='Print machine-readable result JSON to stdout')
    measure_parser.set_defaults(func=cmd_measure)

    # Convert command
    convert_parser = subparsers.add_parser(
        'convert', help='Rewrite a YAML model in the TiaCAD language (prints it, or writes it with -o)')
    convert_parser.add_argument('input', help='Input YAML model')
    convert_parser.add_argument('-o', '--output', help='Write the language file here')
    convert_parser.add_argument('--force', action='store_true', help='Overwrite an existing output file')
    convert_parser.set_defaults(func=cmd_convert)

    # Describe command
    describe_parser = subparsers.add_parser(
        'describe',
        help="Describe a piece of a TiaCAD language model in words: sides, size, marks, what each join step "
             "removed or added, and what it touches or overlaps"
    )
    describe_parser.add_argument('input', help='Input TiaCAD language file')
    describe_parser.add_argument('-p', '--part', help='Piece to describe (default: the first export)')
    describe_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback on error')
    describe_parser.add_argument('--json', action='store_true', help='Print machine-readable JSON to stdout')
    describe_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help='Override a parameter (repeatable)')
    describe_parser.set_defaults(func=cmd_describe)

    # Verify command
    verify_parser = subparsers.add_parser(
        'verify',
        help="Build models and check every expect() in them; exit status 0 when all pass"
    )
    verify_parser.add_argument('files', nargs='+', metavar='FILE', help='Model file(s) (.tiacad or .yaml)')
    verify_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback on error')
    verify_parser.add_argument('--json', action='store_true', help='Also print the result as JSON (a list when several files are given)')
    verify_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help="Override a top-level parameter, e.g. --set gap=0.4 (repeatable; derived ${...} parameters recompute; unknown names are rejected)" + " - note: the file's expect: contract is written for the default values and may legitimately fail on a variant")
    verify_parser.set_defaults(func=cmd_verify)

    # Audit command
    audit_parser = subparsers.add_parser(
        'audit',
        help='Audit multiple files: build each, report final-part dimensions and flag failures'
    )
    audit_parser.add_argument('files', nargs='+', help='Model file(s) to audit (supports glob patterns)')
    audit_parser.add_argument('-v', '--verbose', action='store_true', help='Show full tracebacks on failure')
    audit_parser.add_argument(
        '--write-contract', action='store_true',
        help='Seed an expect: block per file from its current build, for human review (does not modify files)'
    )
    audit_parser.set_defaults(func=cmd_audit)

    # Watch command
    watch_parser = subparsers.add_parser(
        'watch',
        help='Rebuild and re-check a file on every save'
    )
    watch_parser.add_argument('input', help='Model file to watch (.tiacad or .yaml)')
    watch_parser.add_argument(
        '--export', '-e', metavar='PATH',
        help='Auto-export final part to STL/3MF/STEP on each successful rebuild'
    )
    watch_parser.set_defaults(func=cmd_watch)

    # Render command
    render_parser = subparsers.add_parser(
        'render',
        help='Write the trust-check PNG for a file (8-view: iso/x-ray/orthographic) without a full debug bundle'
    )
    render_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    render_parser.add_argument('-p', '--part', action='append', metavar='NAME', help='Draw this part instead of what the model exports (repeatable, e.g. a housing and the piece that goes in it)')
    render_parser.add_argument('-o', '--output', help='Output PNG path (default: INPUT stem + _trust.png, written next to the input file; use -o to send it elsewhere)')
    render_parser.add_argument('--section', metavar='AXIS=VALUE', help='Render a capped cutaway at this plane instead of the 8-view overview, e.g. y=79.5 (mm); default output INPUT stem + _section.png')
    render_parser.add_argument('--no-markers', action='store_true', help='Hide validation-issue markers (the orange/blue crosshairs) on the overview render')
    render_parser.add_argument('--validate-schema', action='store_true', help='Enable JSON schema validation')
    render_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback')
    render_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help="Override a top-level parameter, e.g. --set gap=0.4 (repeatable; derived ${...} parameters recompute; unknown names are rejected)")
    render_parser.set_defaults(func=cmd_render)

    # Section command
    section_parser = subparsers.add_parser(
        'section',
        help='Report where a part is solid (thin walls, floors, skins) at a plane or along a line'
    )
    section_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    section_parser.add_argument('-p', '--part', help='Part to probe (default: the first export)')
    section_parser.add_argument('--plane', metavar='AXIS=VALUE', help='Scan the plane AXIS=VALUE (mm) along both in-plane axes and group solid thicknesses, e.g. y=79.5')
    section_parser.add_argument('--line', metavar='AXIS@A=V,B=V', help='List solid intervals along one line, e.g. x@y=79.5,z=25.4')
    section_parser.add_argument('--step', type=float, default=1.0, help='Spacing of scan lines for --plane, mm (default 1.0)')
    section_parser.add_argument('--set', action='append', metavar='NAME=VALUE', help='Override a top-level parameter (repeatable)')
    section_parser.add_argument('--json', action='store_true', help='Print machine-readable result JSON to stdout')
    section_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback')
    section_parser.set_defaults(func=cmd_section)

    # Debug command
    debug_parser = subparsers.add_parser(
        'debug',
        help='Build an AI/debug bundle with resolved model, summaries, validation, and trust render'
    )
    debug_parser.add_argument('input', help='Model file (.tiacad or .yaml)')
    debug_parser.add_argument(
        '--bundle', '-b',
        help='Output directory for bundle artifacts (default: INPUT stem + .tiacad-debug)'
    )
    debug_parser.add_argument('--json', action='store_true', help='Print manifest JSON to stdout')
    debug_parser.add_argument('--validate-schema', action='store_true', help='Enable JSON schema validation')
    debug_parser.add_argument(
        '--no-trust-render',
        action='store_true',
        help='Skip trust-render generation in the debug bundle'
    )
    debug_parser.add_argument(
        '--compare',
        help='Compare against a previous debug bundle directory and emit compare_report.json'
    )
    debug_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output with traceback')
    debug_parser.set_defaults(func=cmd_debug)

    return parser
