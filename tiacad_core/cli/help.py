"""`tiacad help [WORD]`: what a word of the TiaCAD language means, from the terminal."""

from .output import print_error


def cmd_help(args):
    from ..language import reference
    if args.markdown:
        print(reference.markdown(), end="")
        return 0
    if not args.word:
        print(reference.index())
        return 0
    failed = False
    for i, word in enumerate(args.word):
        if i: print()
        try:
            print(reference.explain(word))
        except KeyError as e:
            print_error(e.args[0])
            failed = True
    return 1 if failed else 0
