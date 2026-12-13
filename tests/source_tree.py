"""Fail closed if local-only media, private setup paths, or secrets enter the Git index."""
from pathlib import Path
import subprocess as sp,re,json
root=Path(__file__).resolve().parents[1]
paths=sp.check_output(['git','ls-files','-z'],cwd=root).decode().strip('\0').split('\0')
assert 'README.md' in paths and 'extension/manifest.json' in paths
for path in paths:
    assert not path.lower().endswith(('.mp4','.exe','.zip','.pem','.key','.pfx','.pyc','.log','.env')),path
    assert not path.startswith(('downloads/','dist/','review/','native/host.json','native/tools.json')),path
    assert not (root/path).is_symlink(),path
    contents=sp.check_output(['git','show',':'+path],cwd=root)
    if path.endswith('.png'):continue
    assert not re.search(rb'(?:[A-Za-z]:[\\/]+Users[\\/]+[A-Za-z0-9]|gh[pousr]_[A-Za-z0-9]{28,}|github_pat_[A-Za-z0-9_]{40,}|-{5}BEGIN [^\n]*PRIVATE KEY-{5})',contents),path
    if path.startswith('tests/') and path != 'tests/source_tree.py':
        assert b'/hermes/' not in contents and b'\\hermes\\' not in contents,path
m=json.loads((root/'extension/manifest.json').read_text(encoding='utf-8'))
for logo in m['icons'].values():assert 'extension/'+logo in paths
print('Public index check:',len(paths),'files, no personal media, private setup files, credentials or binaries')
