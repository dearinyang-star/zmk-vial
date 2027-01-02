"""Entry point inside the desktop firmware build container."""
from pathlib import Path
import sys

from builds import Builds
from projects import read_json


if __name__ == '__main__':
    folder = Path('/job')
    runner = Builds(Path('/data'), None)
    runner.run(folder, read_json(folder / 'job.json'), '--refresh' in sys.argv[1:])
