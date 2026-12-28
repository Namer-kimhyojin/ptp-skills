"""Local build and checks, with no Cloudflare API credentials."""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CLI=ROOT/'tools/node_modules/wrangler/bin/wrangler.js'


def tool(name):
    path=shutil.which('npm.cmd' if name=='npm' and os.name=='nt' else name)
    if not path:
        raise ValueError("Node.js 24 LTS 이상과 npm을 확인하세요.")
    return path


def environment():
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('CLOUDFLARE_', 'CF_', 'OPENAI_', 'ANTHROPIC_', 'AWS_'))}
    env.update(WRANGLER_SEND_METRICS='false',WRANGLER_LOG_PATH=str(ROOT/'.wrangler/verify.log'))
    return env


def build():
    node,npm=tool("node"),tool("npm")
    if int(subprocess.check_output([node,"-p","process.versions.node.split('.')[0]"],text=True))<24:
        raise ValueError("Node.js 24 이상이 필요합니다.")
    env=environment()
    for folder in (ROOT,ROOT/'tools'):
        subprocess.run([npm,'ci','--ignore-scripts','--no-audit','--no-fund','--prefer-offline'],check=True,cwd=folder,env=env)
    for main in ['scripts/build.mjs','static-ocr.mjs','scripts/test-layout.mjs','scripts/test-photo-upload.mjs',
                 'tools/free-check.mjs','tools/d1-test.mjs']:
        subprocess.run([node,main],check=True,cwd=ROOT,env=env)
    import sys
    subprocess.run([sys.executable,'-X','utf8','verify.py'],check=True,cwd=ROOT,env=env)
    paths=[f for f in (ROOT/'public').rglob('*') if f.is_file()]
    if len(paths)>20000 or any(f.is_symlink() or f.stat().st_size>25*1024*1024 for f in paths):
        raise ValueError("정적 자산 한도 초과 또는 링크 감지")
    subprocess.run([node,str(CLI),"deploy","--config","wrangler-check.json","--dry-run","--outdir","dist/check"],
                   check=True,cwd=ROOT,env=env)
    print("로컬 점검 통과 · 운영 변경 없음")


if __name__=="__main__":
    build()
