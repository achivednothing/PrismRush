"""Run the shipping selector against synthetic metadata; never request a media URL."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
from native import SCRATCH


def check(selector):
    def fmt(key, size, **kwargs):
        return dict({'format_id':key, 'width':size, 'height':size*2,
                     'ext':'mp4', 'vcodec':'h264', 'acodec':'aac',
                     'url':'https://example.invalid/'+key+'.mp4'}, **kwargs)

    avc=fmt('h264_720p_1234567-0',720)
    hevc=fmt('bytevc1_1080p_6543210-1',1080,vcodec='h265')
    legacy=fmt('play',540)
    rejects=[fmt('download',2160), fmt('h264_2160p_4343',2160,format_note='UnTeSted, WATERMARKED'),
             fmt('bytevc1_1440p_84848',1440,acodec='none'), fmt('audio',1440,vcodec='none'),
             fmt('h264_1080p_345',1080,url='http://example.invalid/file.mp4'),
             fmt('h264_2160p_567',2160,filesize=209715201), fmt('play_extra',2160)]
    cases=[([legacy],legacy), ([avc],avc), ([hevc,avc,legacy,*rejects],hevc), (rejects,None)]
    with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
        data=Path(tmp)/'synthetic.info.json'
        for choices,expected in cases:
            data.write_text(json.dumps({'id':'1234567890123456789','title':'Fixture',
                'extractor':'tiktok','extractor_key':'TikTok','formats':choices}),encoding='utf-8')
            args=['yt-dlp','--ignore-config','--no-plugin-dirs','--no-cache-dir','--simulate',
                  '--no-check-formats','--load-info-json',str(data),'--format-sort-force','-S','res',
                  '-f',selector,'--print','%(format_id)s']
            result=sp.run(args,cwd=tmp,capture_output=True,text=True,timeout=30)
            if expected:
                assert result.returncode==0 and result.stdout.strip()==expected['format_id'],(result.stdout,result.stderr)
            else:
                assert result.returncode!=0 and 'Requested format is not available' in result.stderr,result.stderr
    print('Playback: legacy, H.264, highest resolution and rejection cases passed')


if __name__=='__main__':
    import sys
    check(sys.argv[1])
