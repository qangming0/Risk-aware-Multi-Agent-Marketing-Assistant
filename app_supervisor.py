"""Production supervisor UI; app.py retains the historical UI entrypoint."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name('app.py')), run_name='__main__',
               init_globals={'COORDINATOR_INTERFACE':'supervisor-v2'})
