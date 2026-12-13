"""Exercise the compiled host through its real framing. No registration required."""
import base64, json, os, shutil, struct, subprocess as sub, tempfile, time, unittest
from statistics import median
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get('PRISMRUSH_TEST_TMP',ROOT/'.test-temp'))
SCRATCH.mkdir(exist_ok=True,parents=True)
ORIGIN = 'chrome-extension://memknhdihefpeohojahjhgdiamjfeedb/'

def probe(path):
    return json.loads(sub.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))

def signal(path, x, y):
    # Decode limited-range 10-bit YUV directly; no player tone mapping.
    b = sub.check_output(['ffmpeg','-v','error','-i',str(path),'-vf',f'crop=16:16:{x}:{y}', '-frames:v','1','-pix_fmt','yuv420p10le','-f','rawvideo','-'])
    vals = struct.unpack('<384H',b)
    return tuple(round(sum(c)/len(c),1) for c in (vals[:256],vals[256:320],vals[320:]))

def metrics(path,x=90):
    raw=sub.check_output(['ffmpeg','-v','error','-i',str(path),'-vf',f'crop=16:16:{x}:68,zscale=t=linear:npl=100,format=gbrpf32le','-frames:v','1','-f','rawvideo','-'])
    patch=struct.unpack('<768f',raw)
    g,b,r=[100*median(patch[i:i+256]) for i in [0,256,512]]
    return round(.2627*r+.678*g+.0593*b,2),round(1-min(r,g,b)/max(r,g,b),3)

class Host:
    def __init__(self, path):
        self.folder = Path(path)
        executable = self.folder/'PrismRush.exe'
        shutil.copy2(ROOT/'native/PrismRush.exe',executable)
        (self.folder/'tools.json').write_text(json.dumps({'ffmpeg':shutil.which('ffmpeg'),'ffprobe':shutil.which('ffprobe'),'ytdlp':shutil.which('yt-dlp'),'output':str(self.folder/'only-exports')}),encoding='utf-8')
        self.p = sub.Popen([str(executable),ORIGIN],stdin=sub.PIPE,stdout=sub.PIPE,stderr=sub.PIPE,cwd=path)
    def send(self, **data):
        b=json.dumps(data).encode(); self.p.stdin.write(struct.pack('<I',len(b))+b); self.p.stdin.flush()
    def read(self):
        h=self.p.stdout.read(4)
        if len(h)!=4: raise RuntimeError('host closed: '+self.p.stderr.read().decode(errors='replace'))
        return json.loads(self.p.stdout.read(struct.unpack('<I',h)[0]))
    def load(self,blob,scale=2,brightness=350,saturation=210):
        self.send(type='start',bytes=len(blob),scale=scale,brightness=brightness,saturation=saturation)
        reply=self.read(); assert reply['type']=='ready', reply
        for i in range(0,len(blob),196608):
            end=min(len(blob),i+196608)
            self.send(type='chunk',data=base64.b64encode(blob[i:end]).decode('ascii'))
            ack=self.read(); assert ack=={'type':'ack','received':end},ack
        self.send(type='end')
    def finish(self):
        reply=self.read()
        while reply['type']=='progress': reply=self.read()
        return reply
    def close(self):
        self.p.stdin.close(); self.p.wait(timeout=10);self.p.stdout.close();self.p.stderr.close()

class Native(unittest.TestCase):
    def setUp(self):
        self.assertTrue((ROOT/'native/PrismRush.exe').exists(), 'No native encoder to return the required HDR10 export yet')
        d=tempfile.TemporaryDirectory(dir=SCRATCH,prefix='Prism Rush '); self.addCleanup(d.cleanup)
        self.h=Host(d.name);self.addCleanup(self.h.close)
    def test_hdr(self):
        self.h.load((ROOT/'review/Source.mp4').read_bytes())
        msg=self.h.finish();self.assertEqual(msg['type'],'done',msg)
        path=Path(msg['path']); self.assertEqual(path.parent,self.h.folder/'only-exports')
        m=probe(path); v,a=m['streams']; self.assertEqual(a['codec_name'],'aac')
        self.assertEqual([v[k] for k in ('width','height','pix_fmt','color_primaries','color_transfer','color_space','codec_name')],[540,960,'yuv420p10le','bt2020','smpte2084','bt2020nc','hevc'])
        self.assertEqual(int(v['nb_frames']),48);self.assertAlmostEqual(float(m['format']['duration']),2,delta=.1)
        white=signal(path,360,68);self.assertTrue(680 <= white[0] <= 700,white)
        print('HDR10, white patch YUV:',white,'color patch:',signal(path,90,68))
        shutil.copy2(path,ROOT/'review/Boosted-HDR10.mp4')
    def test_boost(self):
        blob=(ROOT/'review/Source.mp4').read_bytes()
        self.h.load(blob,brightness=100,saturation=100);ref=self.h.finish()['path']
        with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
            h=Host(scratch)
            try:
                h.load(blob);boost=h.finish()['path'];a,b=metrics(ref),metrics(boost);white=metrics(boost,360)
                print('Linear patch luminance (nits), saturation proxy: control',a,'boost',b,'boosted white',white)
                self.assertGreater(b[0],a[0]*2);self.assertGreater(b[1],a[1]+.1)
                self.assertTrue(660<white[0]<740);self.assertLess(white[1],.04)
            finally:h.close()
    def test_delayed_audio(self):
        path=self.h.folder/'delay.mp4';src=str(ROOT/'review/Source.mp4')
        sub.check_call(['ffmpeg','-v','error','-i',src,'-itsoffset','0.25','-i',src,'-map','0:v:0','-map','1:a:0','-c','copy',str(path)])
        self.h.load(path.read_bytes());msg=self.h.finish();self.assertEqual(msg['type'],'done',msg)
        def offset(f):
            v,a=probe(f)['streams'];return float(a['start_time'])-float(v['start_time'])
        self.assertAlmostEqual(offset(path),offset(msg['path']),delta=.05)
    def test_color_tags(self):
        path=self.h.folder/'sdr.mp4'
        sub.check_call(['ffmpeg','-v','error','-i',str(ROOT/'review/Source.mp4'),'-c','copy','-bsf:v','h264_metadata=colour_primaries=5:transfer_characteristics=1:matrix_coefficients=5',str(path)])
        self.assertEqual(probe(path)['streams'][0]['color_primaries'],'bt470bg')
        self.h.load(path.read_bytes());msg=self.h.finish();self.assertEqual(msg['type'],'done',msg)
    def test_p3_not_mislabeled(self):
        path=self.h.folder/'p3.mp4'
        sub.check_call(['ffmpeg','-v','error','-i',str(ROOT/'review/Source.mp4'),'-c','copy','-bsf:v','h264_metadata=colour_primaries=12:transfer_characteristics=13:matrix_coefficients=1',str(path)])
        self.assertEqual(probe(path)['streams'][0]['color_primaries'],'smpte432')
        self.h.load(path.read_bytes());msg=self.h.finish();self.assertEqual(msg['type'],'error',msg)
        self.assertIn('gamut',msg['message'])
    def test_no_double_hdr(self):
        path=self.h.folder/'pq.mp4'
        sub.check_call(['ffmpeg','-v','error','-i',str(ROOT/'review/Source.mp4'),'-c','copy','-bsf:v','h264_metadata=colour_primaries=9:transfer_characteristics=16:matrix_coefficients=9',str(path)])
        self.assertEqual(probe(path)['streams'][0]['color_transfer'],'smpte2084')
        self.h.load(path.read_bytes());msg=self.h.finish();self.assertIn('HDR',msg['message'])
    def test_silent_rotate(self):
        path=self.h.folder/'rotate.mp4'
        sub.check_call(['ffmpeg','-v','error','-display_rotation','90','-i',str(ROOT/'review/Source.mp4'),'-an','-t','0.5','-c:v','copy',str(path)])
        self.h.load(path.read_bytes(),scale=4);msg=self.h.finish();self.assertEqual(msg['type'],'done',msg)
        v,=probe(msg['path'])['streams'];self.assertEqual((v['width'],v['height']),(1920,1080))
    def test_bad_input(self):
        self.h.load(b'not a video'*50); self.assertEqual(self.h.finish()['type'],'error')
    def test_terminate(self):
        import psutil
        self.h.load((ROOT/'review/Source.mp4').read_bytes(),scale=4)
        proc=psutil.Process(self.h.p.pid);child=None
        for i in range(120):
            child=next((c for c in proc.children() if c.name().lower()=='ffmpeg.exe'),None)
            if child:break
            time.sleep(.015)
        self.assertIsNotNone(child)
        self.h.p.kill();self.h.p.wait(timeout=2)
        try:child.wait(timeout=.5)
        except psutil.TimeoutExpired:
            child.wait(timeout=15)
            self.fail('Encoder outlived its native host')
    def test_unknown_field(self):
        self.h.send(type='start',bytes=500,scale=2,brightness=350,saturation=210,path='ignored')
        self.assertEqual(self.h.read()['type'],'error')
        self.assertFalse((self.h.folder/'only-exports').exists())
    def test_invalid_controls(self):
        self.h.send(type='start',bytes=500,scale=8,brightness=999,saturation=210)
        self.assertEqual(self.h.read()['type'],'error')
    def test_oversize(self):
        self.h.send(type='start',bytes=209715201,scale=2,brightness=350,saturation=210)
        self.assertEqual(self.h.read()['type'],'error')
    def test_cancel(self):
        self.h.load((ROOT/'review/Source.mp4').read_bytes(),scale=4);self.h.send(type='cancel')
        msg=self.h.finish();self.assertEqual(msg['type'],'error',msg);self.h.p.wait(timeout=5)
        self.assertFalse(list((self.h.folder/'only-exports').rglob('*.mp4')))
if __name__=='__main__':unittest.main(verbosity=2)
