"""Build C locally with GCC, Clang or Microsoft cl; never load a DLL."""
import os, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXE=ROOT/('resqnet_engine.exe' if os.name=='nt' else 'resqnet_engine')
def build():
    source=ROOT/'algorithms.c'
    if EXE.exists() and EXE.stat().st_mtime>=source.stat().st_mtime:return EXE
    for name in ('gcc','clang','cl'):
        compiler=shutil.which(name)
        if not compiler:continue
        args=([compiler,'/nologo','/W4','/O2',str(source),'/Fe:'+str(EXE)] if name=='cl' else [compiler,'-std=c11','-O2','-Wall','-Wextra',str(source),'-o',str(EXE),'-lm'])
        subprocess.run(args,cwd=ROOT,check=True)
        return EXE
    raise RuntimeError('C compiler not found. Install GCC (MSYS2 UCRT64), add C:\\msys64\\ucrt64\\bin to PATH and reopen CMD; or run from a Visual Studio Developer Command Prompt. See START-HERE.txt.')
if __name__=='__main__':
    print('C engine ready:',build())
