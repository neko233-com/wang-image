#!/usr/bin/env python3
"""Independent developer-only APNG container oracle, reuse exact PNG bit oracle
in disposable directory so no published source/test is rewritten."""
from pathlib import Path
import hashlib,struct,zlib,random,io,json,contextlib,runpy,tempfile,shutil
from PIL import Image as Pillow
root=Path(__file__).resolve().parent.parent
H=lambda x:hashlib.sha256(x).hexdigest()
with tempfile.TemporaryDirectory(prefix='wang-apng-compression-oracle.') as t:
    t=Path(t);(t/'scripts').mkdir();(t/'tests').mkdir()
    p=t/'scripts/PngCompressionReference.py';shutil.copyfile(root/'scripts/PngCompressionReference.py',p)
    assert H(p.read_bytes())=='e238dd0d147e70b0a90a000ceb702a5d09b6bd33af7977c3c6846e19aa1141db'
    with contextlib.redirect_stdout(io.StringIO()):ref=runpy.run_path(str(p))
png=ref['png'];chunk=ref['chunk']
def rgba(w,h,fn):return bytes(v for y in range(h) for x in range(w) for v in fn(x,y))
w=h=16
flat=rgba(w,h,lambda x,y:(30,180,110,255))
gradient=rgba(w,h,lambda x,y:(x*13,y*15,(x*3+y*5)%256,0 if (x+y)%3==0 else 127 if y%2==0 else 255))
noise=bytearray(random.Random(991).randbytes(w*h*4))
for i in range(0,w*h,7):noise[i*4+3]=0
noise=bytes(noise)
delay=[(1,12),(2,30),(65535,65535)]
def apng(frames,delays,loop):
    still=[png(a,w,h)[0] for a in frames];payload=[p[41:-16] for p in still]
    sig=still[0][:33];out=sig+chunk(b'acTL',struct.pack('>II',len(frames),loop));seq=0
    for i,((num,den),z) in enumerate(zip(delays,payload)):
        out+=chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,num,den,0,0));seq+=1
        if i==0:out+=chunk(b'IDAT',z)
        else:out+=chunk(b'fdAT',struct.pack('>I',seq)+z);seq+=1
    out+=chunk(b'IEND',b'')
    image=Pillow.open(io.BytesIO(out));assert image.size==(w,h) and image.n_frames==len(frames)
    for i,a in enumerate(frames):
        image.seek(i);assert image.convert('RGBA').tobytes()==a,(i,H(image.convert('RGBA').tobytes()),H(a))
    return out,[len(p) for p in payload]
wire,sizes=apng([flat,gradient,noise],delay,4294967295)
retry,rs=apng([flat,gradient,flat],delay,4294967295)
assert len(retry)<len(wire)-1 and len(set(sizes))==3
# Independent exact old stored size: 61+frames*(54+zlib stored scan).
stored=61+3*(54+(w*4+1)*h+11)
print(json.dumps(dict(bytes=len(wire),sha=H(wire),payload_sizes=sizes,retry_bytes=len(retry),retry_sha=H(retry),retry_sizes=rs,stored_bytes=stored,frame_sha=[H(x) for x in [flat,gradient,noise]]),sort_keys=True))
hx=lambda b:f'Crypto.HexDecodeBytes("{b.hex()}")'
s=f'''import "../src/Image.wang" as Image;
import "../src/PngCodec.wang" as PngCodec;
fn Flat()->bytes{{return {hx(flat)};}}
fn Gradient()->bytes{{return {hx(gradient)};}}
fn Noise()->bytes{{return {hx(noise)};}}
fn Digest(b:bytes)->string{{return Crypto.Sha256Hex(Crypto.HexEncode(b));}}
@Test fn ExactVariableTimelineAndOldStored(){{
 const p=Image.NewApngCompressedWriter(16,16,3,4294967295,256,{len(wire)},10000000);Assert(p.Ready());
 const a=Flat();const b=Gradient();const c=Noise();Assert(!p.Append(a,-1,12));AssertEq(p.Appended(),0);Assert(p.Append(a,1,12));a[0]=255;
 AssertEq(p.Finish().Error,"IncompleteFrames");Assert(p.Append(b,2,30));b[0]=255;Assert(p.Append(c,65535,65535));c[0]=255;AssertEq(p.Appended(),3);const e=p.Finish();Assert(e.Ok&&!p.Ready());AssertEq(e.Data.Len(),{len(wire)});AssertEq(Digest(e.Data),"{H(wire)}");AssertEq(e.FrameCount,3);AssertEq(e.LoopCount,4294967295);Assert(!p.Finish().Ok);
 const d=Image.NewApngAnimation(e.Data,256,{len(wire)},3,1000000,10000000);Assert(d.Ready());
 const f=d.Next();Assert(f.Ok&&!f.Done&&f.DelayNumerator==1&&f.DelayDenominator==12);AssertEq(Digest(f.Data),"{H(flat)}");
 const g=d.Next();Assert(g.Ok&&!g.Done&&g.DelayNumerator==2&&g.DelayDenominator==30);AssertEq(Digest(g.Data),"{H(gradient)}");
 const j=d.Next();Assert(j.Ok&&!j.Done&&j.DelayNumerator==65535&&j.DelayDenominator==65535);AssertEq(Digest(j.Data),"{H(noise)}");Assert(d.Next().Done);AssertEq(Digest(f.Data),"{H(flat)}");
 p.Cancel();AssertEq(Digest(e.Data),"{H(wire)}");
 const old=Image.NewApngWriter(16,16,3,4294967295,256,10000,10000000);Assert(old.Ready());Assert(old.Append(Flat(),1,12));Assert(old.Append(Gradient(),2,30));Assert(old.Append(Noise(),65535,65535));const o=old.Finish();Assert(o.Ok);AssertEq(o.Data.Len(),{stored});
}}
@Test fn CapMinusOneRetryAndCancel(){{
 const p=Image.NewApngCompressedWriter(16,16,3,4294967295,256,{len(wire)-1},10000000);Assert(p.Ready());Assert(p.Append(Flat(),1,12));Assert(p.Append(Gradient(),2,30));AssertEq(p.Appended(),2);
 Assert(!p.Append(Noise(),65535,65535));Assert(p.Ready());AssertEq(p.Appended(),2);AssertEq(p.Finish().Error,"IncompleteFrames");Assert(p.Append(Flat(),65535,65535));const r=p.Finish();Assert(r.Ok);AssertEq(r.Data.Len(),{len(retry)});AssertEq(Digest(r.Data),"{H(retry)}");
 const q=Image.NewApngCompressedWriter(16,16,3,0,256,{len(wire)},10000000);Assert(q.Ready());Assert(q.Append(Flat(),1,12));q.Cancel();Assert(!q.Ready());Assert(!q.Append(Gradient(),2,30));AssertEq(q.Finish().Data.Len(),0);
}}
@Test fn WorkGeometryAndExactBounds(){{
 AssertEq(PngCodec.CompressedPngBound(16,16,4096),1235);AssertEq(PngCodec.CompressedPngWorkBound(16,16,65),106073);
 AssertEq(Image.NewApngCompressedWriter(16,16,3,0,256,246,1000000).Error(),"OutputLimit");
 AssertEq(Image.NewApngCompressedWriter(16384,16384,1,0,4194304,100000,1000000).Error(),"PixelLimit");
 AssertEq(Image.NewApngCompressedWriter(16,16,257,0,256,100000,1000000).Error(),"InvalidLimit");
 const q=Image.NewApngCompressedWriter(16,16,1,0,256,4096,114461);Assert(q.Ready());Assert(!q.Append(Flat(),1,12));Assert(q.Ready());AssertEq(q.Appended(),0);AssertEq(q.Finish().Error,"IncompleteFrames");
 const low=Image.NewApngCompressedWriter(16,16,1,0,256,4096,114460);Assert(!low.Ready());AssertEq(low.Error(),"WorkLimit");
 const min=Image.NewApngCompressedWriter(16,16,3,0,256,247,1000000);Assert(min.Ready());Assert(!min.Append(Flat(),1,12));AssertEq(min.Appended(),0);Assert(!min.Append(Flat(),1,0));AssertEq(min.Appended(),0);
}}
'''
(root/'tests/ApngCompression.test.wang').write_text(s)
