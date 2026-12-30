#!/usr/bin/env python3
"""Maintainer-only real baseline DRI/RST encoder/decoder interoperability; no runtime dependency."""
import argparse, hashlib, json, pathlib, subprocess
W,H=17,9
RGB=bytes(c for y in range(H) for x in range(W) for c in (30+9*x+2*y,40+3*x+13*y,90+5*x-4*y))
def sha(v):return hashlib.sha256(v).hexdigest()
def run(ff,args,data):return subprocess.check_output([str(ff),'-v','error','-threads','1',*args],input=data,timeout=8)
def main():
 p=argparse.ArgumentParser();p.add_argument('--ffmpeg',type=pathlib.Path,required=True);p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--fixture',type=pathlib.Path);p.add_argument('--generate',action='store_true');p.add_argument('--cjpeg',type=pathlib.Path);a=p.parse_args()
 assert a.directory.is_dir();rows=[];forms=['import "../src/Image.wang" as Image;','fn main(){']
 outputs=None if not a.fixture else dict(x.split('=',1) for x in a.fixture.read_text().splitlines())
 for suffix in ('444','420'):
  name='RestartExternal'+suffix;path=a.directory/(name+'.jpg')
  if a.generate:
   assert a.cjpeg is not None;sample='1x1,1x1,1x1' if suffix=='444' else '2x2,1x1,1x1';
   jpg=subprocess.check_output([str(a.cjpeg),'-baseline','-quality','82','-restart','1B','-sample',sample],input=f'P6\n{W} {H}\n255\n'.encode()+RGB,timeout=8);path.write_bytes(jpg)
  else:jpg=path.read_bytes()
  assert len(jpg)<=4096 and jpg[:2]==b'\xff\xd8' and jpg[-2:]==b'\xff\xd9'
  assert b'\xff\xdd\x00\x04\x00\x01' in jpg and b'\xff\xd0' in jpg
  ff=run(a.ffmpeg,['-f','mjpeg','-i','pipe:0','-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],jpg);assert len(ff)==W*H*4 and all(ff[i]==255 for i in range(3,len(ff),4))
  row=dict(name=name,jpeg_sha256=sha(jpg),jpeg_bytes=len(jpg),ffmpeg_rgba_sha256=sha(ff))
  forms.append(f'    const r{suffix}=Image.DecodeJpeg(Crypto.HexDecodeBytes("{jpg.hex()}"),{W*H},4096,16);Assert(r{suffix}.Ok);AssertEq(r{suffix}.Width,{W});AssertEq(r{suffix}.Height,{H});Io.Println("{name}="+Crypto.HexEncode(r{suffix}.Data));')
  if outputs is not None:
   actual=bytes.fromhex(outputs[name]);assert len(actual)==len(ff) and all(actual[i]==255 for i in range(3,len(ff),4));err=[abs(a-b) for i,(a,b) in enumerate(zip(actual,ff)) if i%4!=3];row.update(wang_rgba_sha256=sha(actual),rgb_mae=sum(err)/len(err),rgb_max=max(err))
  rows.append(row)
 if a.generate:(a.directory/'JpegRestartExternalFixture.wang').write_text('\n'.join(forms+['}'])+'\n')
 print(json.dumps(rows,sort_keys=True))
if __name__=='__main__':main()
