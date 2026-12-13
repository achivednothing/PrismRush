"""Run from a clean source checkout on Windows. Does not install the host."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from build import ROOT, NATIVE, FLAGS, CSC, build


def run(*args, cwd=ROOT):
    print('>', *args, flush=True)
    subprocess.run(args, cwd=cwd, check=True)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Disable Python optimization so that test assertions run.')
    build()
    temp = Path(os.environ.get('PRISMRUSH_TEST_TMP', ROOT / '.test-temp')).resolve()
    temp.mkdir(parents=True, exist_ok=True)
    if not (ROOT / 'review/Source.mp4').exists():
        run(sys.executable, 'tests/fixture.py')
    with tempfile.TemporaryDirectory(dir=temp) as work:
        guard = Path(work) / 'Guards.exe'
        run(CSC, *FLAGS, '/main:Guards', '/out:' + str(guard), 'PrismRush.cs',
            str(ROOT / 'tests/GuardTests.cs'), cwd=NATIVE)
        run(guard)
        selector = subprocess.check_output([guard, '--selector'], text=True, cwd=ROOT).strip()
        run(sys.executable, 'tests/playback.py', selector)
    run('node', '--test', *sorted((ROOT / 'tests').glob('*.test.mjs')))
    for suite in ('native', 'setup', 'ytdlp_native', 'distribution', 'brave', 'studio',
                  'link', 'linkpermissions', 'post', 'startup'):
        run(sys.executable, f'tests/{suite}.py')
    print('Windows checks passed. No live TikTok requests or registration changes.')
