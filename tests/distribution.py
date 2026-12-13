"""Validate the public Windows archive without changing the registered installation."""
import hashlib,json,subprocess as sp,zipfile,tempfile,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
version=json.loads((ROOT/'extension/manifest.json').read_text(encoding='utf-8'))['version']
base=f'PrismRush-v{version}-Windows-x64'
archive=ROOT/'dist'/(base+'.zip')
expected={'Setup.cmd','START-HERE.txt','native/PrismRush.exe','native/Setup.exe'}
expected.update('extension/'+k for k in ('editor.html','editor.mjs','link.mjs','source.mjs','worker.mjs','bridge.mjs','manifest.json','studio.css','aperture.png','icon16.png','icon24.png','icon32.png','icon48.png','icon64.png','icon128.png'))
assert archive.is_file(), 'No versioned Windows release ZIP'
scratch=Path(os.environ.get('PRISMRUSH_TEST_TMP',ROOT/'.test-temp'));scratch.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory(dir=scratch,prefix='Studio review ') as out:
    assert z.testzip() is None
    assert sorted(z.namelist())==sorted(base+'/'+p for p in expected),z.namelist()
    z.extractall(out);root=Path(out)/base
    for p in expected:
        raw=(root/p).read_bytes()
        assert raw and b'C:\\Users\\' not in raw and b'AppData\\Local' not in raw,p
        if p.startswith('extension/'):assert raw==(ROOT/p).read_bytes(),p
        if p.endswith('.exe'):assert raw[:2]==b'MZ'
    data=json.loads(sp.check_output([str(root/'native/Setup.exe'),'--check'],cwd=root,encoding='utf-8-sig'))
    assert Path(data['host']['path'])==root/'native/PrismRush.exe'
    assert all(Path(data['tools'][key]).is_file() for key in ['ffmpeg','ffprobe','ytdlp'])
    launch=sp.check_output(['cmd.exe','/d','/c',r'.\Setup.cmd','--check'],cwd=root,encoding='utf-8-sig',timeout=15)
    assert json.loads(launch)==data, 'Launcher must preflight the extracted copy'
    assert not list((root/'native').glob('*.json'))
    assert hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name in (ROOT/'dist/SHA256SUMS.txt').read_text().splitlines()
    print('Release archive: exact contents, setup preflight, read-only launcher and SHA-256 passed')
