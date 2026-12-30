#!/usr/bin/env python3
"""Developer-only real lossless WebP encoder/mux and independent canvas oracle."""
import argparse,binascii,hashlib,json,pathlib,struct,subprocess,tempfile,zlib,math
W,H=5,3
def png(w,h,rgba):
 def chunk(t,p):return struct.pack('>I',len(p))+t+p+struct.pack('>I',binascii.crc32(t+p)&0xffffffff)
 raw=b''.join(b'\0'+rgba[y*w*4:(y+1)*w*4] for y in range(h))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
def frames():
 a=bytearray()
 for y in range(H):
  for x in range(W):
   if (x,y)==(2,0):a.extend((0,0,255,255))
   elif (x,y)==(3,0):a.extend((7,19,43,0))
   else:a.extend(((x*31+y*17)%256,(x*13+y*23)%256,(x*29+y*19)%256,255))
 return [(0,0,5,3,100,0,0,bytes(a)),(2,0,2,1,30,1,1,bytes.fromhex('ff000080deadbe00')),(0,2,3,1,70,0,0,bytes.fromhex('0011220000ff00ff112233ff')),(4,2,1,1,20,0,0,bytes.fromhex('abcdef7f'))]
def lin(v):
 q=v/255
 return round((q/12.92 if q<=0.04045 else ((q+0.055)/1.055)**2.4)*65535)
LUT=[lin(i) for i in range(256)]
def inv(v):return min(range(256),key=lambda i:(abs(LUT[i]-v),-i))
def blend(s,d,linear=False,canonical=True):
 sa=s[3];da=d[3]
 if sa==255 or da==0 and sa>0:return s
 if sa==0:return (0,0,0,0) if da==0 and canonical else d
 a=sa*255;b=da*(255-sa);den=a+b
 vals=[]
 for i in range(3):
  u,v=(LUT[s[i]],LUT[d[i]]) if linear else (s[i],d[i]);q=(u*a+v*b+den//2)//den;vals.append(inv(q) if linear else q)
 return (*vals,(den+127)//255)
def reference(fs,bg=(0,0,0,0),linear=False):
 c=[bg]*(W*H);out=[];prior=None
 for x,y,w,h,duration,dispose,over,raw in fs:
  if prior:
   px,py,pw,ph,pd=prior
   if pd:
    for yy in range(ph):
     for xx in range(pw):c[(py+yy)*W+px+xx]=bg
  for yy in range(h):
   for xx in range(w):
    at=(yy*w+xx)*4;s=tuple(raw[at:at+4]);idx=(y+yy)*W+x+xx
    c[idx]=blend(s,c[idx],linear) if over else s
  out.append(bytes(z for pixel in c for z in pixel));prior=(x,y,w,h,dispose)
 return out
def encode(cwebp,webpmux,tmp,fs,bg):
 cmd=[str(webpmux)]
 for i,(x,y,w,h,duration,dispose,over,rgba) in enumerate(fs):
  src=tmp/f's{i}.png';dst=tmp/f's{i}.webp';src.write_bytes(png(w,h,rgba));subprocess.run([str(cwebp),'-quiet','-lossless','-exact','-m','6',str(src),'-o',str(dst)],check=True,timeout=8)
  cmd+=['-frame',str(dst),f'+{duration}+{x}+{y}+{dispose}'+('+b' if over else '-b')]
 dest=tmp/'animation.webp';cmd+=['-loop','2','-bgcolor',f'{bg[3]},{bg[0]},{bg[1]},{bg[2]}','-o',str(dest)];subprocess.run(cmd,check=True,capture_output=True,timeout=8);return dest.read_bytes()
def chunk_spans(b):
 out=[];at=12
 while at<len(b):
  tag=b[at:at+4];n=struct.unpack_from('<I',b,at+4)[0];out.append((tag,at,n));at+=8+n+n%2
 assert at==len(b);return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--cwebp',type=pathlib.Path,required=True);p.add_argument('--webpmux',type=pathlib.Path,required=True);p.add_argument('--test',type=pathlib.Path,required=True);a=p.parse_args()
 from PIL import Image
 import io
 fs=frames();refs=reference(fs);linear=reference(fs,linear=True)
 with tempfile.TemporaryDirectory() as tmp:
  q=pathlib.Path(tmp);wire=encode(a.cwebp,a.webpmux,q,fs,(0,0,0,0))
  bg=(17,34,51,64);other=encode(a.cwebp,a.webpmux,q,fs,bg);other_refs=reference(fs,bg)
  with Image.open(io.BytesIO(wire)) as im:
   assert im.n_frames==len(fs) and im.size==(W,H)
   actual=[]
   for i in range(im.n_frames):im.seek(i);actual.append(im.convert('RGBA').tobytes())
  with Image.open(io.BytesIO(other)) as im:
   assert im.n_frames==len(fs);other_actual=[]
   for i in range(im.n_frames):im.seek(i);other_actual.append(im.convert('RGBA').tobytes())
 def visible_equal(a,b):return all(x==y for i,(x,y) in enumerate(zip(a,b)) if i%4==3 or b[i//4*4+3]!=0)
 # Pin the exact observed libwebp compositor policy, not a tolerance and
 # not a changed expected Wang pixel: its integer approximation is 1 lower
 # in two channels, and it retains the hidden destination when both zero.
 # It also ignores ANIM background on this disposal (viewer policy allowed).
 external=[bytearray(f) for f in refs];external[1][8]=127;external[1][10]=126;external[1][12:16]=bytes.fromhex('07132b00')
 external_bg=[bytearray(f) for f in other_refs];external_bg[1][8]=127;external_bg[1][10]=126;external_bg[1][12:16]=bytes.fromhex('07132b00')
 for f in external_bg[2:]:f[8:16]=bytes(8)
 assert actual==list(map(bytes,external)) and other_actual==list(map(bytes,external_bg))
 spans=chunk_spans(wire);assert spans[0][0]==b'VP8X' and spans[1][0]==b'ANIM' and all(t==b'ANMF' for t,_,_ in spans[2:]) and len(spans)==6
 lines=['import "../src/Image.wang" as Webp;']
 def call(raw,space=0):return f'Webp.NewWebpAnimation(Crypto.HexDecodeBytes("{raw.hex()}"),15,8192,8,1000000,10000000,{space})'
 for name,raw,expected,space in [('CodeValueTimeline',wire,refs,0),('LinearTimeline',wire,linear,1),('ExplicitBackground',other,other_refs,0)]:
  lines.append(f'@Test fn {name}(){{const a={call(raw,space)};Assert(a.Ready());')
  time=0
  for i,(frame,pixels) in enumerate(zip(fs,expected)):
   lines.append(f'const f{i}=a.Next();Assert(f{i}.Ok&&!f{i}.Done);AssertEq(f{i}.Width,5);AssertEq(f{i}.Height,3);AssertEq(f{i}.Index,{i});AssertEq(f{i}.DurationMs,{frame[4]});AssertEq(f{i}.StartMs,{time});AssertEq(f{i}.LoopCount,2);AssertEq(Crypto.HexEncode(f{i}.Data),"{pixels.hex()}");')
   time+=frame[4]
  lines.append(f'Assert(a.Next().Done);Assert(a.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{expected[0].hex()}");a.Close();Assert(!a.Next().Ok);}}')
 first=spans[2][1];bad=bytearray(wire);bad[first+8:first+11]=b'\xff\xff\xff'
 badflag=bytearray(wire);badflag[20]|=4
 badsize=bytearray(wire);badsize[4]^=1
 badcodec=bytearray(wire);badcodec[first+24:first+28]=b'VP8 '
 for name,b,err in [('Rectangle',bad,'FrameRectangleOrFlags'),('Vp8xFlags',badflag,'UnsupportedVp8x'),('RiffExtent',badsize,'RiffExtent'),('NestedCodec',badcodec,'UnsupportedFrameCodec')]:
  lines.append(f'@Test fn {name}(){{const a={call(bytes(b))};Assert(!a.Ready());AssertEq(a.Error(),"{err}");Assert(!a.Next().Ok);}}')
 noalpha=bytearray(wire);noalpha[20]=2
 lines.append(f'@Test fn UndeclaredAlpha(){{const a={call(bytes(noalpha))};Assert(a.Ready());Assert(!a.Next().Ok);AssertEq(a.Error(),"UndeclaredFrameAlpha");}}')
 lines.append(f'@Test fn LimitsAndDetachedSource(){{const raw=Crypto.HexDecodeBytes("{wire.hex()}");Assert(!Webp.NewWebpAnimation(raw,14,8192,8,1000000,10000000,0).Ready());Assert(!Webp.NewWebpAnimation(raw,15,8192,3,1000000,10000000,0).Ready());Assert(!Webp.NewWebpAnimation(raw,15,8192,8,1000000,3999999,0).Ready());const a=Webp.NewWebpAnimation(raw,15,8192,8,1000000,10000000,0);Assert(a.Ready());raw[0]=0;AssertEq(Crypto.HexEncode(a.Next().Data),"{refs[0].hex()}");}}')
 a.test.write_text('\n'.join(lines)+'\n')
 print(json.dumps(dict(bytes=len(wire),sha256=hashlib.sha256(wire).hexdigest(),reference_sha256=[hashlib.sha256(x).hexdigest() for x in refs],linear_sha256=[hashlib.sha256(x).hexdigest() for x in linear],external_visible_alpha_exact=all(visible_equal(x,y) for x,y in zip(actual,refs)),external_exact_policy_fixture=True,external_full_rgba_exact=actual==refs,explicit_bg_visible_exact=all(visible_equal(x,y) for x,y in zip(other_actual,other_refs)),explicit_bg_full_exact=other_actual==other_refs),sort_keys=True))
if __name__=='__main__':main()
