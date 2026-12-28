"""Private PARL research transport. Import from same trusted checkout only."""
import datetime as dt
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import urllib.request
import uuid
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import drive_research as drive

PIN = 'b0d4295856055b35f262cf4200ab6ce78de7cf4ddb42bb9ad33edf8c8590b90a'
DEADLINE = dt.datetime(2027, 1, 28, 23, 59, tzinfo=dt.timezone.utc)
SCOPE = 'parl_v16'
MAX = drive.MAX_ZIP

def ensure(condition):
    if not condition:
        raise ValueError('guard failed')

def now():
    return dt.datetime.now(dt.timezone.utc)

def signal(host):
    ensure(re.fullmatch(r'parl-v16\.[a-z0-9-]{1,63}\.workers\.dev',host))
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open('https://'+host+'/ready', timeout=12) as result:
        ensure(result.status==200)
        body=json.loads(result.read(512))
    return body.get('ready') is True and body.get('day')==now().date().isoformat()

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError('redirect refused')

class Vault(drive.Drive):
    def latest_item(self,kind):
        ensure(kind in ('engine','state','lease'))
        q=(f"'{self.folder}' in parents and trashed=false and appProperties has "
           f"{{ key='{SCOPE}' and value='{kind}' }}")
        found=self.api('/files',q=q,fields='files('+drive.FIELDS+')',
                       orderBy='createdTime desc',pageSize=1).get('files',[])
        return self.read(found[0]) if found else None

    def read(self,m):
        ensure(drive.private(m) and self.folder in m['parents'] and int(m['size'])<=MAX)
        data=drive.request(drive.query(drive.API+'/files/'+drive.validate_id(m['id']),alt='media'),
                           headers=self.headers)
        ensure(drive.sha(data)==m['sha256Checksum'])
        return data

    def put(self,kind,data):
        ensure(len(data)<=MAX and kind in ('state','engine','lease'))
        q=self.api('/about',fields='storageQuota')['storageQuota']
        ensure(int(q['limit'])-int(q['usage'])>len(data)+10*1024*1024)
        boundary=uuid.uuid4().hex
        ext='zip' if kind=='engine' else 'json'
        mime='application/zip' if ext=='zip' else 'application/json'
        meta=dict(name=f'PARL_V16_{kind}_{now():%Y%m%dT%H%M%SZ}_{boundary[:6]}.{ext}',
                  parents=[self.folder],appProperties={SCOPE:kind},mimeType=mime)
        body=(f'--{boundary}\r\nContent-Type: application/json\r\n'.encode()+json.dumps(meta).encode()
              +f'\r\n--{boundary}\r\nContent-Type: {mime}\r\n\r\n'.encode()+data
              +f'\r\n--{boundary}--\r\n'.encode())
        response=drive.request(drive.query(drive.UPLOAD,uploadType='multipart',fields='id'),
            'POST',body,{**self.headers,'Content-Type':f'multipart/related; boundary={boundary}'},8192)
        ensure(self.read(self.meta(json.loads(response)['id']))==data)

def load(root,engine,state):
    ensure(drive.sha(engine)==PIN)
    with zipfile.ZipFile(io.BytesIO(engine)) as z:
        z.extractall(root)  # exact reviewed archive digest checked before extraction
    (root/'state.json').write_bytes(state)
    drive.quiet(['sha256sum','-c','SHA256SUMS'],root,15)
    drive.quiet([sys.executable,'mission.py','check'],root,25)
    info=json.loads(state)
    ensure(info['history'][-1]['hash']==drive.sha((root/'champion.csv').read_bytes()))
    return info

def cycle(vault,root,preflight):
    old=vault.latest_item('state')
    info=load(root,vault.latest_item('engine'),old)
    if preflight:
        return 'Preflight passed. Private state validated. No search.'
    day=now().date().isoformat()
    last=json.loads(vault.latest_item('lease') or b'{}')
    if last.get('day')==day or info['reserved'].get(day,0) or info['score']<=99999:
        return 'Closed by reservation or goal.'
    ensure(now()+dt.timedelta(minutes=8)<DEADLINE and now().hour<23)
    vault.put('lease',json.dumps({'day':day,'seq':info['seq']}).encode())
    shutil.copyfile(root/'champion.csv',root/'prior.csv')
    drive.quiet(['bash','compile.sh'],root,120)
    drive.quiet([sys.executable,'mission.py','run'],root,150)
    check=json.loads(drive.quiet([sys.executable,'audit.py','prior.csv','champion.csv'],root,25))
    drive.quiet([sys.executable,'verify.py','puzzles.csv','champion.csv'],root,25)
    new=(root/'state.json').read_bytes()
    result=json.loads(new)
    ensure(check['valid']==1000 and check['regressions']==0 and
           check['score']==result['score']<=info['score'] and result['seq']==info['seq']+1 and
           result['history'][-1]['seq']==result['seq'] and
           result['history'][-1]['hash']==check['sha256'] and
           result['reserved'][day]==1 and now().date().isoformat()==day)
    ensure(vault.latest_item('state')==old)
    vault.put('state',new)
    return 'Private batch verified and restored from Drive readback.'

def main():
    os.umask(0o077)
    env=os.environ
    ensure(env['GITHUB_REPOSITORY']=='pawansatoshi/PARL' and env['GITHUB_REF']=='refs/heads/main'
           and env.get('RUNNER_DEBUG')!='1' and now()<DEADLINE)
    manual=env['GITHUB_EVENT_NAME']=='workflow_dispatch'
    ensure(manual or env['GITHUB_EVENT_NAME']=='schedule')
    if not manual:
        ensure(env.get('PARL_ZERO_OVERAGE_VERIFIED')=='1')
        if not signal(env['V16_HOST']):
            print('No current signal.')
            return
    vault=Vault(json.loads(env.pop('PARL_DRIVE_CONFIG')))
    with tempfile.TemporaryDirectory() as tmp:
        print(cycle(vault,pathlib.Path(tmp),manual))

if __name__=='__main__':
    try:
        main()
    except Exception:
        sys.exit('V16 stopped. Check restricted vault bootstrap, signal and guards privately.')
