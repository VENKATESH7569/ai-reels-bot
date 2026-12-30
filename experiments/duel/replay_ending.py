"""From the extracted Windows kit, run python replay_ending.py. No publishing or model calls."""
from pathlib import Path
import subprocess as sp,sys
src=Path(__file__).resolve().parent
for lib in ['stage','clash']:
    sp.run([sys.executable,'-m','ziglang','c++','-std=c++17','-O3','-nostdlib++','-shared',str(src/(lib+'.cpp')),'-o',lib+'.dll'],check=True)
for script in ['ending.py','check_ending.py']:
    sp.run([sys.executable,str(src/script)],check=True)
