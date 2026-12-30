#!/usr/bin/env python3
"""Independent tiny RFC9649 spatial groups, including LZ across a tile."""
import argparse, pathlib, hashlib,json,subprocess,tempfile
from WebpTransformReference import init,finish,entropy,simple,flat

def binary(b,alphabet,a,z):
 assert a<z<alphabet
 b.add(0,1);b.add(0,4)
 for n in (0,0,1,1):b.add(n,3)
 b.add(0,1)
 for i in range(alphabet):b.add(int(i in (a,z)),1)

def group(b,color):
 for n in (color[1],color[0],color[2],color[3],0):simple(b,n)

def make(cross=False,bad=False):
 w,h=8,1; a=(17,7,103,0); z=(199,11,65,255)
 b=init(w,h);b.add(0,1);b.add(0,1);b.add(1,1);b.add(0,3) # no transforms/cache, meta block4
 entropy(b,[(0,0,0,255),(0,128 if bad else 1,0,255)],False)
 if bad:return finish(b),b''
 if cross:
  binary(b,280,7,261) # literal7, LZ length prefix5, extra0 =>7
  for n in (17,103,0,1):simple(b,n) # distance prefix1 => neighbor code2, left
 else:group(b,a)
 group(b,z)
 if cross:b.add(0,1);b.add(1,1);b.add(0,1)
 return finish(b),flat([a]*(8 if cross else 4)+([] if cross else [z]*4))
def main():
 p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args()
 rows=[('TwoSpatialGroups',*make()),('LzUsesStartingGroup',*make(True))];bad,_=make(False,True)
 out=['import "../src/WebpDecode.wang" as WebpDecode;']
 for n,w,r in rows:out.append(f'@Test fn {n}(){{const d=WebpDecode.DecodeWebpLossless(Crypto.HexDecodeBytes("{w.hex()}"),8,8192,1000000);Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),"{r.hex()}");}}')
 out.append(f'@Test fn GroupAndWorkCaps(){{const d=WebpDecode.DecodeWebpLossless(Crypto.HexDecodeBytes("{bad.hex()}"),8,8192,1000000);Assert(!d.Ok);AssertEq(d.Error,"MetaGroupLimit");const q=WebpDecode.DecodeWebpLossless(Crypto.HexDecodeBytes("{rows[0][1].hex()}"),8,8192,5000);Assert(!q.Ok);AssertEq(q.Error,"MetaTableWorkLimit");}}')
 if a.test:a.test.write_text('\n'.join(out)+'\n')
 if a.ffmpeg:
  with tempfile.TemporaryDirectory() as temp:
   for n,w,r in rows:
    path=pathlib.Path(temp)/(n+'.webp');path.write_bytes(w)
    got=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert got==r,n
 print(json.dumps([(n,len(w),hashlib.sha256(w).hexdigest(),hashlib.sha256(r).hexdigest()) for n,w,r in rows]))
if __name__=='__main__':main()
