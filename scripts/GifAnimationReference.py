#!/usr/bin/env python3
"""Independent tiny GIF animation raster and exact frame timeline."""
import struct,pathlib,argparse,json,hashlib,subprocess,tempfile
PAL=[(10,20,30),(230,20,10),(5,50,240),(20,220,60)]
W,H=7,5
FRAMES=[(1,1,3,2,2,3,[1,1,1,1,1,1]),(2,0,3,3,3,7,[2,0,2,2,2,0,0,2,2]),(0,2,3,2,1,11,[3,3,0,3,0,3])]
def le(*x):return struct.pack('<'+'H'*len(x),*x)
def lzw(values):
 codes=[n for v in values for n in (4,v)]+[5];bits=[(c>>j)&1 for c in codes for j in range(3)];bits+=[0]*((-len(bits))%8);raw=bytes(sum(bits[i+j]<<j for j in range(8)) for i in range(0,len(bits),8));return bytes([2,len(raw)])+raw+b'\0'
def make():
 data=b'GIF89a'+le(W,H)+bytes([0x81,0,0])+bytes(v for p in PAL for v in p)+b'\x21\xff\x0bNETSCAPE2.0\x03\x01'+le(2)+b'\0'
 for x,y,w,h,disp,delay,pix in FRAMES:data+=b'\x21\xf9\x04'+bytes([disp*4+1])+le(delay)+b'\0\0\x2c'+le(x,y,w,h)+b'\0'+lzw(pix)
 return data+b'\x3b'
def render(mode):
 bg=(0,0,0,0) if mode==0 else (*PAL[0],255);canvas=[bg]*(W*H);old=None;out=[]
 for x,y,w,h,disp,delay,pix in FRAMES:
  if old:
   xx,yy,ww,hh,d,backup=old
   if d in (2,3):
    for j in range(hh):
     for i in range(ww):canvas[(yy+j)*W+xx+i]=bg if d==2 else backup[j*ww+i]
  backup=[canvas[(y+j)*W+x+i] for j in range(h) for i in range(w)]
  for j in range(h):
   for i in range(w):
    c=pix[j*w+i]
    if c:canvas[(y+j)*W+x+i]=(*PAL[c],255)
  out.append(bytes(v for c in canvas for v in c));old=(x,y,w,h,disp,backup)
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args();raw=make();hexraw=raw.hex();lines=['import "../src/Gif.wang" as Gif;'];rows=[]
 for mode in (0,1):
  imgs=render(mode);lines.append(f'@Test fn BackgroundMode{mode}(){{const a=Gif.NewGifAnimation(Crypto.HexDecodeBytes("{hexraw}"),35,4096,100000,3,{mode});Assert(a.Ready());')
  for i,(img,start,delay) in enumerate(zip(imgs,(0,3,10),(3,7,11))):lines.append(f'const f{i}=a.Next();Assert(f{i}.Ok&&!f{i}.Done);AssertEq(f{i}.Index,{i});AssertEq(f{i}.StartCs,{start} as int64);AssertEq(f{i}.DelayCs,{delay});AssertEq(f{i}.LoopCount,2);AssertEq(Crypto.HexEncode(f{i}.Data),"{img.hex()}");')
  lines.append(f'Assert(a.Next().Done);Assert(a.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{imgs[0].hex()}");}}');rows.extend(hashlib.sha256(x).hexdigest() for x in imgs)
 lines.append(f'@Test fn LimitsAndOldStill(){{const wire=Crypto.HexDecodeBytes("{hexraw}");Assert(!Gif.DecodeGif(wire,35,4096,100000).Ok);const a=Gif.NewGifAnimation(wire,35,4096,100000,1,0);Assert(a.Next().Ok);Assert(!a.Next().Ok);Assert(!a.Ready());const b=Gif.NewGifAnimation(wire,35,4096,100000,3,0);b.Close();Assert(!b.Next().Ok);const c=Gif.NewGifAnimation(wire,34,4096,100000,3,0);Assert(!c.Ready());}}')
 if a.test:a.test.write_text('\n'.join(lines)+'\n')
 result=dict(gif_bytes=len(raw),gif_sha256=hashlib.sha256(raw).hexdigest(),rgba_sha256=rows)
 if a.ffmpeg:
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d)/'animation.gif';path.write_bytes(raw)
   got=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-ignore_loop','1','-i',str(path),'-frames:v','3','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
   assert len(got)==W*H*4*3
   frames=[got[i*W*H*4:(i+1)*W*H*4] for i in range(3)]
   # Compare alpha and visible RGB separately; GIF background/hidden RGB
   # policy is explicit in the Wang cursor, not assumed from another decoder.
   result['ffmpeg']=[dict(sha256=hashlib.sha256(g).hexdigest(),alpha_matches=[g[3::4]==r[3::4] for r in (render(0)[i],render(1)[i])],visible_matches=[all(g[j:j+3]==r[j:j+3] for j in range(0,len(g),4) if g[j+3] and r[j+3]) for r in (render(0)[i],render(1)[i])]) for i,g in enumerate(frames)]
 print(json.dumps(result))
if __name__=='__main__':main()
