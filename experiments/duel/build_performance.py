"""One-off performance build, no publishing path. Run from the repository root."""
from pathlib import Path
import argparse, os, subprocess, sys

ROOT=Path(__file__).resolve().parent.parent.parent
SRC=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--offline",action="store_true")
    args=parser.parse_args()
    work=args.work.resolve()
    def run(*cmd):
        subprocess.run(cmd,cwd=work,check=True)
    def py(file,*options):
        run(sys.executable,str(SRC/file),*options)
    assert all((work/p).is_file() for p in ("duel.wav","duel.ass","cast/0.jpg","cast/1.jpg","cast/3.jpg"))
    if not all((work/f"move{i}.mp4").exists() for i in range(2)):
        if args.offline: raise RuntimeError("Missing Wan bow shots")
        subprocess.run([sys.executable,"-m","experiments.duel.motion_test",str(work),"0","1"],cwd=ROOT,check=True)
    if not args.offline:
        # Image-to-video shots alone cannot track the exact Telugu voices.
        # Use audio conditioning on every speaking shot regardless of GPU budget.
        if not all((work/f'poses/{i}.npz').exists() for i in range(6)):py('neural.py','drive')
        py('neural.py','render')
    if os.name=="nt":
        run(sys.executable,"-m","ziglang","c++","-O3","-std=c++17","-nostdlib++","-shared",str(SRC/"clash.cpp"),"-o","clash.dll")
    else:
        run("g++","-O3","-std=c++17","-fPIC","-shared",str(SRC/"clash.cpp"),"-o","clash.so")
    py('performance.py')
    py('check_performance.py')
if __name__=="__main__":main()
