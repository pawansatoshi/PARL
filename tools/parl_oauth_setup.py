#!/usr/bin/env python3
"""One-time owner-side OAuth bootstrap. Stdlib only, no secret output.

For mobile: use a Web OAuth client and Google's OAuth Playground with your own
credentials, offline access and only drive.file. Paste the resulting refresh
token into the hidden local prompt. For a real desktop: use the installed
Desktop client with a PKCE loopback browser flow. This script creates an
app-owned private folder rather than asking for wider Drive access.
"""
import argparse,base64,getpass,hashlib,http.server,json,os,pathlib,re,secrets,sys,time,urllib.error,urllib.parse,urllib.request,uuid,webbrowser,zipfile,io,datetime
SCOPE='https://www.googleapis.com/auth/drive.file'
TOKEN='https://oauth2.googleapis.com/token'
AUTH='https://accounts.google.com/o/oauth2/v2/auth'
API='https://www.googleapis.com/drive/v3'
UPLOAD='https://www.googleapis.com/upload/drive/v3/files'
MAX=12*1024*1024
FIELDS='id,name,mimeType,size,sha256Checksum,ownedByMe,shared,parents,permissions(type,role)'
class SafeError(Exception):pass
def require(ok,reason):
    if not ok:raise SafeError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()
def query(url,**params):return url+'?'+urllib.parse.urlencode(params)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def request(url,method='GET',data=None,headers=None,limit=MAX):
    require(urllib.parse.urlparse(url).scheme=='https' and urllib.parse.urlparse(url).hostname in ('oauth2.googleapis.com','www.googleapis.com'),'unexpected endpoint')
    req=urllib.request.Request(url,method=method,data=data,headers=headers or {})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=40) as response:out=response.read(limit+1)
    except urllib.error.HTTPError as e:raise SafeError('Google API HTTP '+str(e.code)+'; check authorization, API enablement and quota') from None
    except urllib.error.URLError:raise SafeError('Google HTTPS connection failed') from None
    require(len(out)<=limit,'response exceeds limit');return out
def json_api(url,method='GET',data=None,headers=None):
    return json.loads(request(url,method,data,headers,limit=128*1024))
def form(params):return json_api(TOKEN,'POST',urllib.parse.urlencode(params).encode(),{'Content-Type':'application/x-www-form-urlencoded'})
def valid_client(client):
    require(isinstance(client.get('client_id'),str) and client['client_id'].endswith('.apps.googleusercontent.com') and isinstance(client.get('client_secret'),str) and client['client_secret'],'invalid OAuth client JSON')
    return client['client_id'],client['client_secret']
def load_client(path):
    p=pathlib.Path(path).expanduser()
    require(p.stat().st_size<=32768,'credential file too large')
    data=json.loads(p.read_text(encoding='utf-8'))
    matching=[k for k in ('web','installed') if k in data]
    require(len(matching)==1 and isinstance(data[matching[0]],dict),'expected a Google Web or Desktop client JSON')
    cid,secret=valid_client(data[matching[0]])
    return matching[0],cid,secret
def validate_token(response):
    require(set(response.get('scope','').split())=={SCOPE},'token does not prove exactly drive.file; re-authorize only this scope')
    require(isinstance(response.get('access_token'),str) and response['access_token'],'no access token')
    if response.get('refresh_token_expires_in') is not None:
        finish=datetime.datetime(2027,1,28,23,59,tzinfo=datetime.timezone.utc)
        require(int(response['refresh_token_expires_in'])>=max(0,(finish-datetime.datetime.now(datetime.timezone.utc)).total_seconds()),'refresh grant expires before competition deadline')
    return response['access_token']
def refresh(cid,secret,token):
    require(isinstance(token,str) and token and len(token)<=8192 and not any(c.isspace() for c in token),'invalid refresh token')
    return validate_token(form({'client_id':cid,'client_secret':secret,'refresh_token':token,'grant_type':'refresh_token'}))
def desktop_grant(cid,secret):
    # Google no longer supports mobile loopback client flows. Use a Web client
    # on the phone; desktop loopback only for local operating systems.
    require(not os.environ.get('ANDROID_ROOT') and '/com.termux/' not in os.environ.get('PREFIX',''),'on Android use the supported Web-client Playground flow')
    state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(64)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    got={}
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            p=urllib.parse.urlparse(self.path);q=urllib.parse.parse_qs(p.query)
            if p.path=='/' and q.get('state')==[state]:
                if q.get('code') and len(q['code'])==1:got['code']=q['code'][0]
                elif 'error' in q:got['error']=True
            body=b'Authorization received. Return to your local terminal.' if got else b'No valid authorization received.'
            self.send_response(200 if got else 400);self.send_header('Content-Type','text/plain');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
        redirect='http://127.0.0.1:'+str(server.server_port)+'/';server.timeout=1
        url=query(AUTH,client_id=cid,redirect_uri=redirect,response_type='code',scope=SCOPE,access_type='offline',prompt='consent',state=state,code_challenge=challenge,code_challenge_method='S256')
        if not webbrowser.open(url):
            print('Open this Google authorization URL on this same desktop browser:');print(url)
        end=time.monotonic()+300
        while not got and time.monotonic()<end:server.handle_request()
    require('code' in got,'authorization not completed')
    result=form({'client_id':cid,'client_secret':secret,'code':got['code'],'code_verifier':verifier,'redirect_uri':redirect,'grant_type':'authorization_code'})
    validate_token(result);require(result.get('refresh_token'),'no offline refresh token');return result['refresh_token']
def owner_only(m):
    return m.get('ownedByMe') is True and m.get('shared') is False and bool(m.get('permissions')) and all(p.get('type')=='user' and p.get('role')=='owner' for p in m['permissions'])
def fid(x):require(isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_-]{10,128}',x),'bad file ID');return x
class Drive:
    def __init__(self,token):self.h={'Authorization':'Bearer '+token}
    def meta(self,id):return json_api(query(API+'/files/'+fid(id),fields=FIELDS),headers=self.h)
    def quota(self,size):
        d=json_api(query(API+'/about',fields='storageQuota,user(emailAddress)'),headers=self.h);q=d.get('storageQuota',{})
        require(q.get('limit') and int(q['limit'])-int(q.get('usage',q['limit']))>=size+10*1024**2,'insufficient or unverified Drive quota; do not buy storage')
        email=d.get('user',{}).get('emailAddress','')
        return email
    def folder(self):
        body=json.dumps({'name':'PARL Autonomous Research - private','mimeType':'application/vnd.google-apps.folder'}).encode()
        x=json_api(query(API+'/files',fields='id'),'POST',body,{**self.h,'Content-Type':'application/json'});id=fid(x['id']);m=self.meta(id)
        require(owner_only(m) and m.get('mimeType')=='application/vnd.google-apps.folder','new folder is not owner-only');return id
    def bootstrap(self,folder,data):
        b=uuid.uuid4().hex
        m={'name':'PARL_bootstrap.zip','mimeType':'application/zip','parents':[folder]}
        body=(f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(m).encode()+f'\r\n--{b}\r\nContent-Type: application/zip\r\n\r\n'.encode()+data+f'\r\n--{b}--\r\n'.encode())
        x=json_api(query(UPLOAD,uploadType='multipart',fields='id'),'POST',body,{**self.h,'Content-Type':'multipart/related; boundary='+b})
        id=fid(x['id']);self.check(folder,id,sha(data));return id
    def check(self,folder,id,expected):
        f=self.meta(folder);m=self.meta(id)
        require(owner_only(f) and f.get('mimeType')=='application/vnd.google-apps.folder','folder not owner-only')
        require(owner_only(m) and folder in m.get('parents',[]) and m.get('mimeType')=='application/zip' and m.get('sha256Checksum')==expected,'bootstrap permission/metadata/hash mismatch')
        data=request(query(API+'/files/'+fid(id),alt='media'),headers=self.h)
        require(sha(data)==expected,'bootstrap content hash mismatch');self.quota(len(data));return data
def read_archive(path,expected):
    require(re.fullmatch('[0-9a-f]{64}',expected) is not None,'expected SHA-256 must be 64 lowercase hex digits')
    p=pathlib.Path(path).expanduser();require(0<p.stat().st_size<=MAX,'archive size limit')
    data=p.read_bytes();require(sha(data)==expected,'download checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=set(z.namelist())
        require({'puzzles.csv','autonomous/state/champion.csv','autonomous/state/research.sqlite3','autonomous/state/manifest.json'}<=names,'not a complete PARL recovery archive')
    return data
def save(path,config):
    p=pathlib.Path(path).expanduser();p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not p.exists(),'config already exists; use --check-config or a new output path')
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(config,f,separators=(',',':'));f.write('\n');f.flush();os.fsync(f.fileno())
    return p
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--credentials');ap.add_argument('--bootstrap');ap.add_argument('--expected-sha256');ap.add_argument('--output',default='~/.parl/PARL_DRIVE_CONFIG.json');ap.add_argument('--check-config')
    args=ap.parse_args();os.umask(0o077)
    if args.check_config:
        cfg=json.loads(pathlib.Path(args.check_config).expanduser().read_text());require(set(cfg.get('scopes',[]))=={SCOPE},'wrong scope');cid,secret=valid_client(cfg)
        d=Drive(refresh(cid,secret,cfg['refresh_token']));d.check(cfg['folder_id'],cfg['bootstrap_file_id'],cfg['bootstrap_sha256']);print('PASS: offline refresh, exact scope, private folder, bootstrap hash and storage quota.');return
    require(args.credentials and args.bootstrap and args.expected_sha256,'credentials, bootstrap and expected SHA-256 required')
    require(not pathlib.Path(args.output).expanduser().exists(),'output already exists; avoid duplicate initialization')
    raw=read_archive(args.bootstrap,args.expected_sha256);kind,cid,secret=load_client(args.credentials)
    if kind=='installed':token=desktop_grant(cid,secret)
    else:
        require(sys.stdin.isatty(),'use an interactive private terminal for the hidden token prompt')
        token=getpass.getpass('Paste the refresh token from the official OAuth Playground (hidden): ').strip()
    d=Drive(refresh(cid,secret,token))
    email=d.quota(len(raw))
    print('Authorized Google account:',email or '(not returned; confirm the account selected in Google consent)')
    require(input('Create an owner-only app folder and upload the verified private bootstrap? Type YES: ').strip()=='YES','cancelled')
    folder=d.folder();bootstrap=d.bootstrap(folder,raw)
    cfg={'client_id':cid,'client_secret':secret,'refresh_token':token,'scopes':[SCOPE],'folder_id':folder,'bootstrap_file_id':bootstrap,'bootstrap_sha256':args.expected_sha256}
    # Actual second token exchange and full download with the saved configuration.
    Drive(refresh(cid,secret,token)).check(folder,bootstrap,args.expected_sha256)
    out=save(args.output,cfg)
    print('PASS: offline refresh, exact scope, owner-only folder, upload/download hash and storage quota.')
    print('Private configuration saved locally at',out)
    print('Set this JSON only as the GitHub environment secret PARL_DRIVE_CONFIG. Never paste it into chat, an issue, or source code.')
if __name__=='__main__':
    try:main()
    except SafeError as e:print('STOP:',e,file=sys.stderr);sys.exit(1)
    except (OSError,KeyError,TypeError,ValueError,zipfile.BadZipFile) as e:print('STOP: invalid local file or Google response. No credentials printed.',file=sys.stderr);sys.exit(1)
    except KeyboardInterrupt:print('Cancelled.',file=sys.stderr);sys.exit(1)
