"""Local build and checks, with no Cloudflare API credentials."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
# Windows pipes default to a local code page, which garbles the Korean questions and results.
for stream in (sys.stdout,sys.stderr):
    if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8')
CLI=ROOT/'tools/node_modules/wrangler/bin/wrangler.js'


def tool(name):
    path=shutil.which('npm.cmd' if name=='npm' and os.name=='nt' else name)
    if not path:
        raise ValueError("Node.js 24 LTS 이상과 npm을 확인하세요.")
    return path


def environment():
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('CLOUDFLARE_', 'CF_', 'OPENAI_', 'ANTHROPIC_', 'AWS_'))}
    if any(env.get(k) for k in ('HTTPS_PROXY','https_proxy')):
        env.setdefault('NODE_USE_ENV_PROXY','1')
    env.update(WRANGLER_SEND_METRICS='false',WRANGLER_LOG_PATH=str(ROOT/'.wrangler/verify.log'))
    return env


def node_major(node):
    return int(subprocess.check_output([node,"-p","process.versions.node.split('.')[0]"],text=True))


def ensure_node():
    """Use a project-only Node.js 24 when the installed one is older; the system copy is untouched."""
    if node_major(tool("node"))>=24:
        return
    runtime=ROOT/'.runtime'
    def find():
        return next((p for name in ('node.exe','node') for p in runtime.glob('node_modules/node/bin/'+name)),None)
    if not find():
        runtime.mkdir(exist_ok=True)
        subprocess.run([tool('npm'),'install','--prefix',str(runtime),'--no-audit','--no-fund','node@24'],check=True,cwd=runtime,env=environment())
    found=find()
    if not found or node_major(str(found))<24:
        raise ValueError("Node.js 24 이상이 필요합니다.")
    os.environ['PATH']=str(found.parent)+os.pathsep+os.environ['PATH']


def install_tools():
    for folder in (ROOT,ROOT/'tools'):
        subprocess.run([tool('npm'),'ci','--ignore-scripts','--no-audit','--no-fund','--prefer-offline'],check=True,cwd=folder,env=environment())


def build():
    ensure_node()
    node=tool("node")
    env=environment()
    install_tools()
    for main in ['scripts/build.mjs','browser-build.mjs','static-ocr.mjs','scripts/test-layout.mjs','scripts/test-photo-upload.mjs',
                 'tools/free-check.mjs','tools/d1-test.mjs','tools/auth-test.mjs',
                 'tools/browser-test.mjs']:
        subprocess.run([node,main],check=True,cwd=ROOT,env=env)
    subprocess.run([sys.executable,'-X','utf8','verify.py'],check=True,cwd=ROOT,env=env)
    paths=[f for f in (ROOT/'public').rglob('*') if f.is_file()]
    if len(paths)>20000 or any(f.is_symlink() or f.stat().st_size>25*1024*1024 for f in paths):
        raise ValueError("정적 자산 한도 초과 또는 링크 감지")
    subprocess.run([node,str(CLI),"deploy","--config","wrangler-check.json","--dry-run","--outdir","dist/check"],
                   check=True,cwd=ROOT,env=env)
    print("로컬 점검 통과 · 운영 변경 없음")


if __name__=="__main__":
    build()
