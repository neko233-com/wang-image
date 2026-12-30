#!/usr/bin/env python3
"""Maintainer-only external WebP lossless synthetic transform interoperability.
No source asset, user image, network, install or product runtime program.
"""
import argparse,pathlib,hashlib,subprocess,json,tempfile
from WebpTransformReference import fixtures

def sha(x):return hashlib.sha256(x).hexdigest()
def decode(ff,path):return subprocess.check_output([str(ff),'-v','error','-threads','1','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
def sample(w,h,kind):
 palette=[(17,211,73,0),(241,29,5,255),(35,47,199,128),(101,51,112,64)]
 if kind==0:return bytes(v for y in range(h) for x in range(w) for v in palette[(x+2*y)%len(palette)])
 if kind==1:return bytes(v for y in range(h) for x in range(w) for v in ((17+9*x+3*y)%256,(231+2*x+11*y)%256,(29+5*x+17*y)%256,(x*53+y*79)%256))
 return bytes(v for y in range(h) for x in range(w) for v in ((x*37+y*17)%256,(x*13+y*19)%256,(x*11+y*23)%256,255))
def main():
 p=argparse.ArgumentParser();p.add_argument('--ffmpeg',required=True,type=pathlib.Path);p.add_argument('--cwebp',type=pathlib.Path);p.add_argument('--directory',type=pathlib.Path);a=p.parse_args();result=[]
 with tempfile.TemporaryDirectory() as d:
  d=pathlib.Path(d)
  for name,raw,pixels in fixtures():
   path=d/(name+'.webp');path.write_bytes(raw);actual=decode(a.ffmpeg,path);assert actual==pixels,name;result.append(dict(name=name,source='independent normative fixture',bytes=len(raw),webp_sha256=sha(raw),rgba_sha256=sha(actual)))
  # Actual external encoder output for separate current-profile qualification.
  if a.cwebp is not None:
   assert a.directory is not None and a.directory.is_dir();forms=['import "../src/WebpDecode.wang" as WebpDecode;']
   for name,w,h,kind in [('ExternalPalette',7,5,0),('ExternalGradient',17,9,1),('ExternalOpaque',17,9,2)]:
    original=sample(w,h,kind);pam=d/(name+'.pam');pam.write_bytes(f'P7\nWIDTH {w}\nHEIGHT {h}\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n'.encode()+original)
    path=a.directory/(name+'.webp');assert not path.exists();subprocess.run([str(a.cwebp),'-quiet','-lossless','-exact','-z','6',str(pam),'-o',str(path)],check=True,timeout=8)
    raw=path.read_bytes();assert len(raw)<=8192 and raw[:4]==b'RIFF' and raw[8:16]==b'WEBPVP8L';actual=decode(a.ffmpeg,path);assert actual==original,name
    forms.append(f'@Test fn {name}(){{const r=WebpDecode.DecodeWebpLossless(Crypto.HexDecodeBytes("{raw.hex()}"),{w*h},8192,1000000);Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"{original.hex()}");}}')
    result.append(dict(name=name,source='cwebp lossless exact',width=w,height=h,bytes=len(raw),webp_sha256=sha(raw),rgba_sha256=sha(actual)))
   (a.directory/'WebpExternalTransform.test.wang').write_text('\n'.join(forms)+'\n')
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
