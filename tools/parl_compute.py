"""One synthetic accelerator check per backend. Never upload competition files."""
import json,os,pathlib,re,subprocess,sys,tempfile,time
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path
token=os.environ.pop('KAGGLE_API_TOKEN','')
run=os.environ.get('PARL_RECHECK') or os.environ['GITHUB_RUN_ID']
assert token and run.isdigit()
home=tempfile.TemporaryDirectory()
root=P(home.name)
def cli(*args):
    r=subprocess.run([str(P(sys.executable).with_name('kaggle')),'-W',*args],cwd=root,
        env={'HOME':home.name,'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','KAGGLE_API_TOKEN':token},
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35)
    if r.returncode:
        msg=r.stderr+r.stdout
        return 'quota' if b'quota' in msg.lower() else 'denied' if b'403' in msg else 'error'
    return r.stdout.decode(errors='replace')
def who():
    x=cli('config','view')
    m=re.search(r'(?im)^\s*username\s*[:=]\s*([a-zA-Z0-9_]+)\s*$',x)
    if m and m[1].lower() not in ('none','null','unknown'):return m[1]
    t=root/'template';t.mkdir()
    cli('kernels','init','-p',str(t))
    if (t/'kernel-metadata.json').exists():
        name=json.loads((t/'kernel-metadata.json').read_text()).get('id','').split('/')[0]
        if re.fullmatch('[a-zA-Z0-9_]{3,50}',name) and name.lower() not in ('username','none','null'):return name
    return ''
src="""
import json,time
from pathlib import Path
backend='unavailable'
try:
 if request=='cpu':
    import numpy as xp
    backend='cpu'
 elif request=='gpu':
    import torch as xp
    assert xp.cuda.is_available()
    backend='gpu'
 else:
    import jax,jax.numpy as xp
    assert jax.default_backend()=='tpu'
    backend='tpu'
 # Exact small integer candidate scoring with independent host check.
 t=time.monotonic()
 x=xp.arange(262144,dtype=xp.int32,**({'device':'cuda'} if request=='gpu' else {}))
 got=int((((x%4096)*31+x//4096)%97==3).sum())
 elapsed=round(1000*(time.monotonic()-t))
 assert got==sum(((i%4096)*31+i//4096)%97==3 for i in range(262144))
 result=[backend,elapsed]
except Exception:
 result=['unavailable',0]
Path('parl-check.json').write_text(json.dumps(result))
"""
def check(device):
    if not user:return 'identity'
    path=root/device;path.mkdir()
    title='PARL verification '+device+' '+run
    slug=user+'/'+title.lower().replace(' ','-')
    shape={'gpu':'NvidiaTeslaT4','tpu':'TpuV5E8'}.get(device)
    meta=dict(id=slug,title=title,is_private=True,enable_internet=False,enable_gpu=device=='gpu',
              enable_tpu=device=='tpu',language='python',kernel_type='notebook',code_file='test.ipynb',
              dataset_sources=[],competition_sources=[],kernel_sources=[])
    if shape:meta['machine_shape']=shape
    notebook=dict(nbformat=4,nbformat_minor=4,metadata={'kernelspec':dict(name='python3',language='python',display_name='Python 3')},
        cells=[dict(cell_type='code',source=['request='+repr(device)+'\n',src],metadata={},execution_count=None,outputs=[])])
    (path/'test.ipynb').write_text(json.dumps(notebook))
    (path/'kernel-metadata.json').write_text(json.dumps(meta))
    if os.environ.get('PARL_RECHECK'):
        out='read-only'
    else:out=cli('kernels','push','-p',str(path),*(['--accelerator',shape] if shape else []))
    if out in ('error','denied','quota'):return out
    until=time.monotonic()+(30 if os.environ.get("PARL_RECHECK") else 175)
    first=True
    while time.monotonic()<until:
        if not first: time.sleep(14)
        first=False
        status=cli('kernels','status',slug).lower()
        if 'complete' in status:
            outdir=root/('out'+device)
            cli('kernels','output',slug,'-p',str(outdir))
            file=outdir/'parl-check.json'
            if not file.is_file() or file.stat().st_size>128:return 'noresult'
            name,ms=json.loads(file.read_text())
            if device==name and type(ms)==int and 0<=ms<=600000:return 'pass'+str(ms)
            return 'unavailable'
        if 'error' in status or 'cancel' in status:return 'error'
        if 'fail' in status:return 'failed'
        if 'quota' in status:return 'quota'
        if 'denied' in status:return 'denied'
    for key in ('queued','running','pending','starting','initializing','submitted','unknown'):
        if key in status:return key
    return 'timeout'
def safe(device):
    try:return check(device)
    except Exception:return 'error'
if __name__=='__main__':
    user=who()
    with ThreadPoolExecutor(3) as pool:
        summary='-'.join(pool.map(safe,['cpu','gpu','tpu']))
    print('Synthetic CPU/GPU/TPU verification',summary)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('result='+summary,file=f)
