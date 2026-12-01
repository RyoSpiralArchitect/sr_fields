"""Run the shared weather-wish pipeline on the frozen English study."""
import argparse
from importlib import import_module
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name('weather-wish-attribution')))
import location
location.DIRECTORY = HERE

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('study','judge','score','verify_pairs','plot'))
    options, rest = parser.parse_known_args()
    sys.argv[1:] = rest
    module = import_module(options.stage)
    if options.stage == 'verify_pairs':
        with sqlite3.connect(':memory:') as db:
            module.main(db)
    else:
        module.main()
