"""Owner-side, one-time import into the existing restricted app vault."""
import sys
from pathlib import Path
import json
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v16 import Vault, load, ensure

def seed(config,engine,state):
    with tempfile.TemporaryDirectory() as tmp:
        load(Path(tmp),engine,state)
    vault=Vault(config)
    prior=vault.latest_item('state')
    ensure(prior is None or prior==state)
    code=vault.latest_item('engine')
    if code is None:
        vault.put('engine',engine)
    else:
        ensure(code==engine)
    if prior is None:
        vault.put('state',state)
    ensure(vault.latest_item('state')==state and vault.latest_item('engine')==engine)

if __name__=='__main__':
    try:
        _,code,live=sys.argv
        cfg=Path.home()/'.parl'/'PARL_DRIVE_CONFIG.json'
        seed(json.loads(cfg.read_text()),Path(code).read_bytes(),Path(live).read_bytes())
        print('Private V16 import verified.')
    except Exception:
        sys.exit('Import stopped. Check private local files and vault. Never share credentials.')
