#!/usr/bin/env python3
"""Compare actual Wang fixture output to independent encoded GIF + pixel oracle."""
import argparse, pathlib, hashlib, json, subprocess, tempfile
from GenerateGifFixtures import make,capacity

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('fixture',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args()
 rows=dict(s.split('=',1) for s in a.fixture.read_text().splitlines());assert set(rows)=={'opaque','interlace','capacity'}
 tests=[('opaque',make('Opaque',version=b'87a')),('interlace',make('Interlace',interlace=True,local=True,transparent=True)),('capacity',capacity())]
 proof=[]
 with tempfile.TemporaryDirectory() as d:
  for name,(raw,rgba,_) in tests:
   if name=='capacity':assert rows[name]==sha(rgba)
   else:assert bytes.fromhex(rows[name])==rgba
   ff=None;hidden=None
   if a.ffmpeg:
    path=pathlib.Path(d)/(name+'.gif');path.write_bytes(raw);actual=subprocess.check_output([str(a.ffmpeg),'-v','error','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=5);assert len(actual)==len(rgba)
    # Different decoders may discard RGB under fully transparent GIF palette
    # indices. Require alpha and visible RGB exact; compare hidden separately.
    for i in range(0,len(rgba),4):
     assert actual[i+3]==rgba[i+3]
     if rgba[i+3]:assert actual[i:i+3]==rgba[i:i+3]
    ff=True;hidden=actual==rgba
   proof.append(dict(name=name,gif_bytes=len(raw),gif_sha256=sha(raw),rgba_sha256=sha(rgba),ffmpeg_visible_rgba=ff,ffmpeg_hidden_rgb_equal=hidden))
 print(json.dumps(dict(format='wang-image-gif-single-interop/1',fixtures=proof),sort_keys=True))
if __name__=='__main__':main()
