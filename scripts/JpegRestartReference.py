#!/usr/bin/env python3
"""Independent tiny baseline JPEG bitstream and mathematical IDCT reference."""
import math,struct,json,hashlib,pathlib,argparse,subprocess,tempfile

def seg(marker,data):return bytes((255,marker))+struct.pack('>H',len(data)+2)+data
def category(v):return abs(v).bit_length()
def amplitude(v,n):return v if v>=0 else (1<<n)-1+v
def bits(v,n):return '' if n==0 else format(v,f'0{n}b')
def clamp(v):return max(0,min(255,v))
def signed_round(v):return math.floor(v+0.5) if v>=0 else -math.floor(-v+0.5)
def inverse(dc,ac):
 # independent floating orthonormal formula; quantizer8 DC/AC1.
 return [[clamp(signed_round(dc+ac*8/(4*math.sqrt(2))*math.cos((2*x+1)*math.pi/16))+128) for x in range(8)] for y in range(8)]
def make(w,h,sx,sy,components,ac=False,restart=0):
 dc_counts=bytes([0,0,0,12]+[0]*12);ac_counts=bytes([0,0,0,11]+[0]*12)
 dht=bytes([0])+dc_counts+bytes(range(12))+bytes([16])+ac_counts+bytes(range(11))
 dqt=bytes([0])+bytes([8,8]+[1]*62)
 jfif=seg(224,b'JFIF\0'+bytes((1,1,0))+struct.pack('>HHBB',1,1,0,0))
 frame=bytes([8])+struct.pack('>HHB',h,w,components)+bytes(v for i in range(components) for v in (i+1,(sx*16+sy) if i==0 else 17,0))
 scan=bytes([components])+bytes(v for i in range(components) for v in (i+1,0))+bytes((0,63,0))
 cols=(w+8*sx-1)//(8*sx);rows=(h+8*sy-1)//(8*sy);yw=cols*8*sx;yh=rows*8*sy;cw=cols*8;ch=rows*8
 planes=[[0]*(yw*yh),[0]*(cw*ch),[0]*(cw*ch)]
 prev=[0,0,0];stream='';parts=[]
 def flush():
  nonlocal stream
  stream+='1'*((-len(stream))%8);parts.append(bytes(int(stream[i:i+8],2) for i in range(0,len(stream),8)).replace(b'\xff',b'\xff\0'));stream=''
 def block(c,bx,by,value,acv):
  nonlocal stream
  dc=value-prev[c];prev[c]=value;n=category(dc);stream+=bits(n,4)+bits(amplitude(dc,n),n)
  if acv:
   n=category(acv);stream+=bits(n,4)+bits(amplitude(acv,n),n)
  stream+=bits(0,4) # EOB
  aa=inverse(value,acv);stride=yw if c==0 else cw
  for y in range(8):planes[c][(by*8+y)*stride+bx*8:(by*8+y)*stride+bx*8+8]=aa[y]
 for my in range(rows):
  for mx in range(cols):
   mcu=my*cols+mx
   if restart and mcu and mcu%restart==0:
    flush();parts.append(bytes((255,208+(mcu//restart-1)%8)));prev[:]=[0,0,0]
   for by in range(sy):
    for bx in range(sx):block(0,mx*sx+bx,my*sy+by,-30+mx*19+my*7+bx*11+by*5,3 if ac else 0)
   if components==3:
    block(1,mx,my,-18+mx*31+my*9,0);block(2,mx,my,20-mx*23-my*14,0)
 flush();enc=b''.join(parts)
 dri=seg(221,struct.pack('>H',restart)) if restart else b''
 raw=b'\xff\xd8'+jfif+seg(219,dqt)+seg(192,frame)+seg(196,dht)+dri+seg(218,scan)+enc+b'\xff\xd9'
 def chroma(c,x,y):
  # independently evaluate centered bilinear sample position.
  u=(x+0.5)/sx-0.5;v=(y+0.5)/sy-0.5;ix=math.floor(u);iy=math.floor(v);fx=u-ix;fy=v-iy;aw=(w+sx-1)//sx;ah=(h+sy-1)//sy
  def sample(xx,yy):return planes[c][max(0,min(ah-1,yy))*cw+max(0,min(aw-1,xx))]
  return math.floor(sample(ix,iy)*(1-fx)*(1-fy)+sample(ix+1,iy)*fx*(1-fy)+sample(ix,iy+1)*(1-fx)*fy+sample(ix+1,iy+1)*fx*fy+0.5)
 out=bytearray()
 for y in range(h):
  for x in range(w):
   yy=planes[0][y*yw+x];r=g=b=yy
   if components==3:
    u=chroma(1,x,y)-128;v=chroma(2,x,y)-128
    r+=signed_round(1.402*v);g+=signed_round(-0.344136*u-0.714136*v);b+=signed_round(1.772*u)
   out.extend((clamp(r),clamp(g),clamp(b),255))
 return raw,bytes(out)
def fixtures():return [("GrayRestartWrap",73,9,1,1,1,False,1),("ColorRestart420",17,9,2,2,3,False,1),("ColorRestart444",17,9,1,1,3,False,2)]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--ffmpeg",type=pathlib.Path);p.add_argument("--tests",type=pathlib.Path);a=p.parse_args();result=[];forms=['import "../src/JpegDecode.wang" as Image;']
 first=None
 with tempfile.TemporaryDirectory() as d:
  for name,w,h,sx,sy,components,ac,interval in fixtures():
   raw,ref=make(w,h,sx,sy,components,ac,interval);row=dict(name=name,jpeg_bytes=len(raw),jpeg_sha256=sha(raw),rgba_sha256=sha(ref),interval=interval)
   if first is None:first=raw
   forms.append(f'@Test fn {name}(){{const r=Image.DecodeJpeg(Crypto.HexDecodeBytes("{raw.hex()}"),{w*h},8192,64);Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(Crypto.HexEncode(r.Data),"{ref.hex()}");}}')
   if a.ffmpeg:
    path=pathlib.Path(d)/(name+".jpg");path.write_bytes(raw);ff=subprocess.check_output([str(a.ffmpeg),"-v","error","-i",str(path),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba","pipe:1"],timeout=5);assert len(ff)==len(ref);errors=[abs(x-y) for i,(x,y) in enumerate(zip(ff,ref)) if i%4!=3];row.update(ffmpeg_rgb_mae=sum(errors)/len(errors),ffmpeg_rgb_max=max(errors));assert all(ff[i]==255 for i in range(3,len(ff),4))
   result.append(row)
 # Exact negative controls over the first valid restart wrap fixture.
 idx=first.index(bytes((255,208)));dri=first.index(bytes((255,221)));bad=bytearray(first);bad[idx+1]=209;wrong=bytes(bad);bad=bytearray(first);bad[dri+3]=3;wrong_dri=bytes(bad);bad=bytearray(first);assert bad[idx-1]&1;bad[idx-1]&=254;wrong_pad=bytes(bad);dup=first[:dri]+first[dri:dri+6]+first[dri:]
 forms.append('@Test fn RestartMalformedRefuses(){'+''.join(f'Assert(!Image.DecodeJpeg(Crypto.HexDecodeBytes("{v.hex()}"),657,8192,64).Ok);' for v in (wrong,wrong_dri,wrong_pad,dup))+'}')
 if a.tests:a.tests.write_text("\n".join(forms)+"\n")
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
