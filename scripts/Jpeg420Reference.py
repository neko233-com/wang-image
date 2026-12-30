#!/usr/bin/env python3
"""Original tiny independent direct integer DCT/entropy/JPEG wire reference.
ITU-T T.81 Annex K numeric tables (same normative examples as existing 444).
Developer-only djpeg/FFmpeg decode for scoped error measurements."""
from pathlib import Path
import argparse,hashlib,json,math,struct,subprocess,tempfile
D=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
HUFF={'dcY': ['00010501010101010100000000000000', '000102030405060708090a0b'], 'acY': ['0002010303020403050504040000017d', '01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9fa'], 'dcC': ['00030101010101010101010000000000', '000102030405060708090a0b'], 'acC': ['00020102040403040705040400010277', '000102031104052131061241510761711322328108144291a1b1c109233352f0156272d10a162434e125f11718191a262728292a35363738393a434445464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9eaf2f3f4f5f6f7f8f9fa']}
QUANT={'baseY': [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99], 'baseC': [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99]}
B=[[round(16384*(1/math.sqrt(8) if u==0 else math.cos((2*x+1)*u*math.pi/16)/2)) for x in range(8)] for u in range(8)]
ZZ=[]
for diagonal in range(15):
 cells=[(y,diagonal-y) for y in range(max(0,diagonal-7),min(7,diagonal)+1)]
 if diagonal%2==0:cells.reverse()
 ZZ.extend(y*8+x for y,x in cells)
assert len(set(ZZ))==64
clip=lambda x:max(0,min(255,x))
def signed_round(n,d):return (abs(n)+d//2)//d*(1 if n>=0 else -1)
def quant(q):
 scale=5000//q if q<50 else 200-2*q
 return [[max(1,min(255,(x*scale+50)//100)) for x in QUANT[k]] for k in ("baseY","baseC")]
def matte_pixel(raw,x,y,w,matte):
 r,g,b,a=raw[4*(y*w+x):4*(y*w+x)+4]
 return tuple((v*a+m*(255-a)+127)//255 for v,m in zip((r,g,b),matte.to_bytes(3,"big")))
def yuv(pixel):
 r,g,b=pixel
 return tuple(clip(v) for v in ((19595*r+38470*g+7471*b+32768)//65536,(-11059*r-21709*g+32768*b+8421376)//65536,(32768*r-27439*g-5329*b+8421376)//65536))
def fdct(block,q):
 return [signed_round(sum((block[y*8+x]-128)*B[u][x]*B[v][y] for y in range(8) for x in range(8)),q[v*8+u]*268435456) for v in range(8) for u in range(8)]
def idct(c,q):
 return [clip(signed_round(sum(c[v*8+u]*q[v*8+u]*B[u][x]*B[v][y] for v in range(8) for u in range(8)),268435456)+128) for y in range(8) for x in range(8)]
def canonical(name):
 counts,symbols=map(bytes.fromhex,HUFF[name]);pairs={};at=code=0
 for w,n in enumerate(counts,1):
  for _ in range(n):pairs[symbols[at]]=f"{code:0{w}b}";code+=1;at+=1
  code*=2
 assert len(pairs)==len(symbols)
 return pairs
def segment(marker,data):return bytes((255,marker))+struct.pack(">H",len(data)+2)+data
def encode(raw,w,h,q,matte,sampling,sampling_y=None):
 sx=sampling;sy=sampling if sampling_y is None else sampling_y;assert (sx,sy) in ((1,1),(2,1),(2,2));qs=quant(q);width=8*sx;height=8*sy;mcols=(w+width-1)//width;mrows=(h+height-1)//height
 pads=[(mcols*width,mrows*height),(mcols*8,mrows*8),(mcols*8,mrows*8)];planes=[bytearray(a*b) for a,b in pads];predict=[0,0,0];bits=[]
 codes={k:canonical(k) for k in HUFF}
 def amp(v):
  n=abs(v).bit_length();return n,(f"{v if v>=0 else (1<<n)-1+v:0{n}b}" if n else "")
 def write(c,qt,channel,bx,by):
  coef=fdct(c,qt);dc,ac=("dcY","acY") if channel==0 else ("dcC","acC")
  n,s=amp(coef[0]-predict[channel]);bits.extend((codes[dc][n],s));predict[channel]=coef[0]
  zeros=0
  for k in ZZ[1:]:
   value=coef[k]
   if not value:zeros+=1;continue
   while zeros>=16:bits.append(codes[ac][240]);zeros-=16
   n,s=amp(value);bits.extend((codes[ac][zeros*16+n],s));zeros=0
  if zeros:bits.append(codes[ac][0])
  pix=idct(coef,qt);stride=pads[channel][0]
  for y in range(8):planes[channel][(by*8+y)*stride+bx*8:(by*8+y)*stride+bx*8+8]=bytes(pix[y*8:y*8+8])
 for my in range(mrows):
  for mx in range(mcols):
   a=[[yuv(matte_pixel(raw,min(w-1,mx*width+x),min(h-1,my*height+y),w,matte)) for x in range(width)] for y in range(height)]
   for by in range(sy):
    for bx in range(sx):
     write([a[by*8+y][bx*8+x][0] for y in range(8) for x in range(8)],qs[0],0,mx*sx+bx,my*sy+by)
   for ch in (1,2):
    write([(sum(a[y*sy+dy][x*sx+dx][ch] for dy in range(sy) for dx in range(sx))+sx*sy//2)//(sx*sy) for y in range(8) for x in range(8)],qs[1],ch,mx,my)
 out=b"\xff\xd8"+segment(224,bytes.fromhex("4a46494600010100000100010000"))
 out+=segment(219,b"\x00"+bytes(qs[0][k] for k in ZZ)+b"\x01"+bytes(qs[1][k] for k in ZZ))
 out+=segment(192,bytes((8,))+struct.pack(">HH",h,w)+bytes((3,1,sx*16+sy,0,2,17,1,3,17,1)))
 dht=b"".join(bytes((id,))+bytes.fromhex(HUFF[k][0])+bytes.fromhex(HUFF[k][1]) for id,k in ((0,"dcY"),(16,"acY"),(1,"dcC"),(17,"acC")))
 out+=segment(196,dht)+segment(218,bytes.fromhex("03010002110311003f00"))
 bit="".join(bits);bit+="1"*((-len(bit))%8)
 entropy=bytes(int(bit[i:i+8],2) for i in range(0,len(bit),8));out+=entropy.replace(b"\xff",b"\xff\x00")+b"\xff\xd9"
 def chroma(ch,x,y):
  ix=x//sx;iy=y//sy;stride=pads[ch][0];aw=(w+sx-1)//sx;ah=(h+sy-1)//sy
  nx=max(0,min(aw-1,ix+(1 if x%2 else -1)));ny=max(0,min(ah-1,iy+(1 if y%2 else -1)))
  wx=int(sx==2);wy=int(sy==2);pp=lambda xx,yy:planes[ch][yy*stride+xx]
  return ((4-wx)*(4-wy)*pp(ix,iy)+wx*(4-wy)*pp(nx,iy)+(4-wx)*wy*pp(ix,ny)+wx*wy*pp(nx,ny)+8)//16-128
 rgba=bytearray()
 for y in range(h):
  for x in range(w):
   yy=planes[0][y*pads[0][0]+x];u=chroma(1,x,y);v=chroma(2,x,y)
   rgba.extend((clip(yy+signed_round(91881*v,65536)),clip(yy+signed_round(-22554*u-46802*v,65536)),clip(yy+signed_round(116130*u,65536)),255))
 return out,bytes(rgba)
def test_frame(w,h,kind):
 if kind==0:return bytes.fromhex("ff00ff00")
 return bytes(v for y in range(h) for x in range(w) for v in ((17+29*x+11*y)%256,(39+7*x+37*y)%256,(101+13*x+23*y)%256,(0,64,128,255)[(x+y)%4]) if kind==1) if kind==1 else bytes(v for y in range(h) for x in range(w) for v in ((230,15,70,255) if (x//2+y//2)%2 else (20,190,245,128)))
def rgb(raw):return bytes(v for i,v in enumerate(raw) if i%4!=3)
def metric(a,b):
 assert len(a)==len(b);e=[abs(x-y) for x,y in zip(a,b)]
 return dict(max=max(e),mae=sum(e)/len(e))
def measure(a,wire,decoded,w,h,m,sampling):
 with tempfile.TemporaryDirectory() as temp:
  path=Path(temp)/"own.jpg";path.write_bytes(wire)
  ppm=subprocess.check_output([str(a.djpeg),"-rgb","-dct","int",str(path)],timeout=8);header=ppm.split(b"\n",3);assert header[:3]==[b"P6",f"{w} {h}".encode(),b"255"];dj=header[3]
  ff=subprocess.check_output([str(a.ffmpeg),"-v","error","-threads","1","-noautorotate","-i",str(path),"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","pipe:1"],timeout=8)
 return dict(sampling=sampling,wire_bytes=len(wire),wire_sha256=sha(wire),own_rgba_sha256=sha(decoded),djpeg_rgb_sha256=sha(dj),ffmpeg_rgb_sha256=sha(ff),own_vs_matte=metric(rgb(decoded),m),djpeg_vs_matte=metric(dj,m),ffmpeg_vs_matte=metric(ff,m),own_vs_djpeg=metric(rgb(decoded),dj),own_vs_ffmpeg=metric(rgb(decoded),ff))
def main():
 p=argparse.ArgumentParser();p.add_argument("--djpeg",type=Path,required=True);p.add_argument("--ffmpeg",type=Path,required=True);p.add_argument("--422",action="store_true",dest="compare422");a=p.parse_args()
 assert sha(a.djpeg.read_bytes())=="ce7fc5bde3ff94166556fc96245963ed9cf5cfa46532dc2e0ca0c97680322661"
 assert sha(a.ffmpeg.read_bytes())=="591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e"
 if a.compare422:return main422(a)
 lines=['import "../src/Image.wang" as Image;'];refs=[];matte=0x204060
 for name,w,h,q,kind in (("HiddenOne",1,1,100,0),("OddMatte",17,9,90,1),("OddColorEdge",19,17,85,2)):
  raw=test_frame(w,h,kind);m=bytes(v for y in range(h) for x in range(w) for v in matte_pixel(raw,x,y,w,matte))
  records=[]
  for sampling in (1,2):
   wire,decoded=encode(raw,w,h,q,matte,sampling)
   records.append(measure(a,wire,decoded,w,h,m,sampling))
   mcus=((w+8*sampling-1)//(8*sampling))*((h+8*sampling-1)//(8*sampling));fn="EncodeJpegRgb24" if sampling==1 else "EncodeJpeg420Rgb24"
   checks=f'const e{sampling}=Image.{fn}(raw,{w},{h},{q},0x204060,{len(wire)},{mcus});Assert(e{sampling}.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e{sampling}.Data)),"{sha(wire)}");const d{sampling}=Image.DecodeJpeg(e{sampling}.Data,{w*h},{len(wire)},{mcus});Assert(d{sampling}.Ok);AssertEq(d{sampling}.SamplingX,{sampling});AssertEq(d{sampling}.SamplingY,{sampling});AssertEq(d{sampling}.Width,{w});AssertEq(d{sampling}.Height,{h});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(d{sampling}.Data)),"{sha(decoded)}");'
   if sampling==1:checks1=checks
   else:checks2=checks
  refs.append(dict(name=name,width=w,height=h,quality=q,matte_rgb=matte,records=records))
  lines.append(f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");{checks1}{checks2}}}')
 raw=test_frame(17,9,1);wire,_=encode(raw,17,9,90,matte,2);n=len(wire)
 lines.append(f'@Test fn Exact420LimitsAndHiddenMatte(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");const bad=Image.EncodeJpeg420Rgb24(raw,17,9,90,0x204060,{n-1},2);Assert(!bad.Ok);AssertEq(bad.Error,"OutputLimit");AssertEq(bad.Data.Len(),0);AssertEq(Image.EncodeJpeg420Rgb24(raw,17,9,90,0x204060,{n},1).Error,"WorkLimit");AssertEq(Image.EncodeJpeg420Rgb24(raw,65535,65535,90,0x204060,1000,1).Error,"PixelLimit");AssertEq(Image.EncodeJpeg420Rgb24(raw,17,9,90,0x204060,33554433,2).Error,"OutputLimit");AssertEq(Image.EncodeJpeg420Rgb24(raw,17,9,0,0x204060,1000,2).Error,"InvalidQuality");AssertEq(Image.EncodeJpeg420Rgb24(raw,17,9,90,-1,1000,2).Error,"InvalidMatte");AssertEq(Image.EncodeJpeg420Rgb24(raw.Slice(0,raw.Len()-1),17,9,90,0x204060,1000,2).Error,"InvalidFrameLength");const a=Image.EncodeJpeg420Rgb24(Crypto.HexDecodeBytes("ff00ff00"),1,1,100,0x204060,1000,1);const b=Image.EncodeJpeg420Rgb24(Crypto.HexDecodeBytes("00ff0000"),1,1,100,0x204060,1000,1);Assert(a.Ok&&b.Ok);AssertEq(Crypto.HexEncode(a.Data),Crypto.HexEncode(b.Data));}}')
 (D/"tests/Jpeg420.test.wang").write_text("\n".join(lines)+"\n");(D.parent/"reference.json").write_text(json.dumps(refs,sort_keys=True,indent=2)+"\n");print(json.dumps(refs))

def main422(a):
 lines=['import "../src/Image.wang" as Image;'];refs=[];matte=0x204060
 for name,w,h,q,kind in (("HiddenOne422",1,1,100,0),("OddMatte422",17,9,90,1),("OddColorEdge422",19,17,85,2)):
  raw=test_frame(w,h,kind);m=bytes(v for y in range(h) for x in range(w) for v in matte_pixel(raw,x,y,w,matte));records=[]
  for sx,sy,label in ((1,1,"444"),(2,1,"422"),(2,2,"420")):
   wire,decoded=encode(raw,w,h,q,matte,sx,sy);records.append(measure(a,wire,decoded,w,h,m,label))
   if label=="422":
    mcus=((w+15)//16)*((h+7)//8)
    lines.append(f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");const e=Image.EncodeJpeg422Rgb24(raw,{w},{h},{q},0x204060,{len(wire)},{mcus});Assert(e.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{sha(wire)}");const d=Image.DecodeJpeg(e.Data,{w*h},{len(wire)},{mcus});Assert(d.Ok);AssertEq(d.SamplingX,2);AssertEq(d.SamplingY,1);AssertEq(d.Width,{w});AssertEq(d.Height,{h});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(d.Data)),"{sha(decoded)}");}}')
  refs.append(dict(name=name,width=w,height=h,quality=q,matte_rgb=matte,records=records))
 raw=test_frame(17,9,1);wire,_=encode(raw,17,9,90,matte,2,1);n=len(wire)
 lines.append(f'@Test fn Exact422LimitsAndHiddenMatte(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");const bad=Image.EncodeJpeg422Rgb24(raw,17,9,90,0x204060,{n-1},4);Assert(!bad.Ok);AssertEq(bad.Error,"OutputLimit");AssertEq(bad.Data.Len(),0);AssertEq(Image.EncodeJpeg422Rgb24(raw,17,9,90,0x204060,{n},3).Error,"WorkLimit");AssertEq(Image.EncodeJpeg422Rgb24(raw,65535,65535,90,0x204060,1000,1).Error,"PixelLimit");AssertEq(Image.EncodeJpeg422Rgb24(raw,17,9,90,0x204060,33554433,4).Error,"OutputLimit");AssertEq(Image.EncodeJpeg422Rgb24(raw,17,9,0,0x204060,1000,4).Error,"InvalidQuality");AssertEq(Image.EncodeJpeg422Rgb24(raw,17,9,90,-1,1000,4).Error,"InvalidMatte");AssertEq(Image.EncodeJpeg422Rgb24(raw.Slice(0,raw.Len()-1),17,9,90,0x204060,1000,4).Error,"InvalidFrameLength");const a=Image.EncodeJpeg422Rgb24(Crypto.HexDecodeBytes("ff00ff00"),1,1,100,0x204060,1000,1);const b=Image.EncodeJpeg422Rgb24(Crypto.HexDecodeBytes("00ff0000"),1,1,100,0x204060,1000,1);Assert(a.Ok&&b.Ok);AssertEq(Crypto.HexEncode(a.Data),Crypto.HexEncode(b.Data));}}')
 (D/"tests/Jpeg422.test.wang").write_text("\n".join(lines)+"\n");(D.parent/"reference422.json").write_text(json.dumps(refs,sort_keys=True,indent=2)+"\n");print(json.dumps(refs))

if __name__=="__main__":main()
