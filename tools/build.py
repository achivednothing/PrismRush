"""Compile the two Windows programs from source and assemble a minimal ZIP."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / 'native'
DIST = ROOT / 'dist'
CSC = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
FLAGS = ['/nologo', '/target:exe', '/optimize+', '/platform:x64', '/codepage:65001',
         '/r:System.Web.Extensions.dll']
EXTENSION = ('aperture.png', 'bridge.mjs', 'editor.html', 'editor.mjs', 'link.mjs',
             'source.mjs', 'worker.mjs', 'manifest.json', 'studio.css', 'icon16.png',
             'icon24.png', 'icon32.png', 'icon48.png', 'icon64.png', 'icon128.png')


def build():
    if not CSC.is_file():
        raise SystemExit('Install .NET Framework 4.8 with the x64 C# compiler.')
    if any((NATIVE / name).exists() for name in ('host.json', 'tools.json')):
        raise SystemExit('Build in a clean source checkout, not a registered installation.')
    version = json.loads((ROOT / 'extension/manifest.json').read_text(encoding='utf-8'))['version']
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){2}', version):
        raise SystemExit('Expected a three-part manifest version.')
    name = f'PrismRush-v{version}-Windows-x64'
    DIST.mkdir(exist_ok=True)
    files = [ROOT / 'Setup.cmd', ROOT / 'START-HERE.txt']
    files.extend(ROOT / 'extension' / path for path in EXTENSION)
    for stem in ('PrismRush', 'Setup'):
        subprocess.run([CSC, *FLAGS, '/out:' + stem + '.exe', stem + '.cs'], cwd=NATIVE, check=True)
        files.append(NATIVE / (stem + '.exe'))
    archive = DIST / (name + '.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as package:
        for path in sorted(files):
            if path.resolve() != path or not path.is_file():
                raise SystemExit(f'Expected a regular release file: {path.name}')
            relative = path.relative_to(ROOT).as_posix()
            payload = path.read_bytes()
            if path.suffix in ('.cmd', '.txt'):
                payload = payload.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            package.writestr(name + '/' + relative, payload)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (DIST / 'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n', encoding='ascii')
    print(archive.name, digest)


if __name__ == '__main__':
    build()
