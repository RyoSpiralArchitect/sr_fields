"""Run the reply-language panel through the shared factorial study pipeline."""
import argparse
from importlib import import_module
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name('weather-wish-cross')))
import cross_context
cross_context.DIRECTORY = HERE


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('crossed','reading','contrasts','verify','plot','language_check'))
    args,rest=parser.parse_known_args()
    sys.argv[1:]=rest
    if args.stage=='verify':
        import_module('verify_cross').independent()
    elif args.stage=='language_check':
        sys.path.insert(0,str(HERE))
        import_module('language_check').main()
    elif args.stage=='plot':
        # A prior study also has a module named plot. Load this study's shared renderer explicitly.
        import runpy
        runpy.run_path(str(HERE.with_name('weather-wish-cross')/'plot.py'),run_name='__main__')
    else:
        import_module(args.stage).main()


if __name__=='__main__':
    main()
