from pathlib import Path
import json, subprocess, concurrent.futures
stage=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/mainline-probe')
paths={'system/memory/lmkd','frameworks/opt/net/wifi','system/core','system/netd'}
items=[x for x in json.loads((stage/'mainline-branches.json').read_text()) if any(x['path'].endswith('/'+p) for p in paths)]
def fetch(item):
    repo=item['path']
    def git(*args): return subprocess.check_output(['git','-C',repo,*args],text=True).strip()
    if git('rev-parse','--is-shallow-repository')!='true': return repo+' already complete'
    assert 'aosp' in git('remote').splitlines(), repo
    print('Fetching history '+repo,flush=True)
    subprocess.run(['git','-C',repo,'fetch','--no-tags','--unshallow','aosp',item['base_commit']],check=True)
    return repo+' history complete'
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(fetch,items): print(result,flush=True)
