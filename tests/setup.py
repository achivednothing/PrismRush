from pathlib import Path
import subprocess as sub, json, os, winreg
ROOT=Path(__file__).resolve().parents[1]
REG=r'Software\Chromium\NativeMessagingHosts\local.prismrush.encoder'
def registered():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,REG) as k:return winreg.QueryValue(k,'')
    except FileNotFoundError:return None
before=registered()
assert (ROOT/'native/Setup.exe').is_file(), 'No non-mutating setup check available'
check=json.loads(sub.check_output([str(ROOT/'native/Setup.exe'),'--check'],text=True,encoding='utf-8-sig'))
assert check['host']['allowed_origins']==['chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/']
assert check['host']['name']=='local.prismrush.encoder'
assert check['key']==REG
assert Path(check['host']['path']).name=='PrismRush.exe'
for key in ('ffmpeg','ffprobe','ytdlp'):assert Path(check['tools'].get(key,'')).is_file(), 'Missing tool in setup: '+key
assert before==registered(), 'Preflight changed registry'
print('Setup check: encoder binaries, manifest, allowlist and unchanged Brave registry OK')
