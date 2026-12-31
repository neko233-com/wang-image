#!/usr/bin/env python3
"""Independent original tiny QOI1.0 tuple grammar oracle. Developer-only."""
import argparse,pathlib,hashlib,struct,json,tempfile,subprocess,io
from PIL import Image
P=argparse.ArgumentParser();P.add_argument('--ffmpeg',required=True);P.add_argument('--tests',type=pathlib.Path,required=True);P.add_argument('--reference',type=pathlib.Path,required=True);a=P.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(pathlib.Path(a.ffmpeg).read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
END=b'\0'*7+b'\1'
def head(w,h,c,s):return struct.pack('>4sIIBB',b'qoif',w,h,c,s)
def index(p):return sum(v*k for v,k in zip(p,(3,5,7,11)))%64
def diff(a,b):return ((a-b+128)&255)-128
def encode(w,h,c,s,pixels):
    assert len(pixels)==w*h
    table=[(0,0,0,0)]*64;prev=(0,0,0,255);out=bytearray();ops=[];i=0
    while i<len(pixels):
        p=pixels[i];assert c==4 or p[3]==255
        n=1
        if p==prev:
            while n<62 and i+n<len(pixels) and pixels[i+n]==p:n+=1
            chunk=bytes([0xc0+n-1]);kind='run'
        elif table[index(p)]==p:chunk=bytes([index(p)]);kind='index'
        elif p[3]!=prev[3]:chunk=b'\xff'+bytes(p);kind='rgba'
        else:
            r,g,b=[diff(x,y) for x,y in zip(p[:3],prev[:3])]
            if all(-2<=d<=1 for d in (r,g,b)):chunk=bytes([0x40|((r+2)<<4)|((g+2)<<2)|(b+2)]);kind='diff'
            elif -32<=g<=31 and -8<=r-g<=7 and -8<=b-g<=7:chunk=bytes([0x80|(g+32),((r-g+8)<<4)|(b-g+8)]);kind='luma'
            else:chunk=b'\xfe'+bytes(p[:3]);kind='rgb'
        out+=chunk;ops.append(kind)
        if p!=prev:table[index(p)]=p
        prev=p;i+=n
    return head(w,h,c,s)+out+END,ops
def decode(wire):
    magic,w,h,c,s=struct.unpack('>4sIIBB',wire[:14]);assert magic==b'qoif' and wire[-8:]==END
    table=[(0,0,0,0)]*64;prev=(0,0,0,255);out=[];at=14
    while len(out)<w*h:
        k=wire[at];at+=1;n=1
        if k==255:p=tuple(wire[at:at+4]);at+=4
        elif k==254:p=tuple(wire[at:at+3])+(prev[3],);at+=3
        elif k>=192:p=prev;n=(k&63)+1
        elif k>=128:
            t=wire[at];at+=1;g=(k&63)-32;p=tuple((v+d)&255 for v,d in zip(prev[:3],(g+(t>>4)-8,g,g+(t&15)-8)))+(prev[3],)
        elif k>=64:p=tuple((v+((k>>shift)&3)-2)&255 for v,shift in zip(prev[:3],(4,2,0)))+(prev[3],)
        else:p=table[k]
        assert len(p)==4 and len(out)+n<=w*h and (c==4 or p[3]==255)
        out.extend([p]*n);table[index(p)]=prev=p
    assert at==len(wire)-8
    return out
def external(wire,raw,pillow_expected=None):
    with Image.open(io.BytesIO(wire)) as im:pillow=im.convert('RGBA').tobytes()
    assert pillow==(raw if pillow_expected is None else pillow_expected)
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'tiny.qoi';p.write_bytes(wire)
        f=subprocess.run([a.ffmpeg,'-v','error','-i',str(p),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'],capture_output=True,timeout=8)
    assert f.returncode==0 and f.stdout==raw,(f.returncode,len(f.stdout),f.stderr)
    return dict(pillow_exact=pillow==raw,pillow_sha256=sha(pillow),ffmpeg_exact=True,ffmpeg_sha256=sha(f.stdout))
black=(0,0,0,255);zero=(0,0,0,0);hidden=(10,20,30,0)
# Hand-constructed independent normative opcodes, including a zero-initialized
# index, initial run split 62+1, hidden alpha, wrapping DIFF/LUMA and cache hit.
manual_pixels=[black]*63+[zero]*3+[hidden,(255,0,255,0),(0,255,0,0),(5,1,253,0),hidden]
manual=head(len(manual_pixels),1,4,1)+bytes.fromhex('fdc000c1ff0a141e00feff00ff77a2b314')+END
assert decode(manual)==manual_pixels
# Deliberate collision in index 20, then old color is not an index hit until
# restored, plus both alpha changes and opaque initial history.
seq=manual_pixels+[(74,20,30,0),hidden,(0,0,0,255),black,(1,1,1,255),(2,5,3,255)]+[(2,5,3,255)]*64
opaque=[black]*63+[(255,255,255,255),(0,0,0,255),(40,30,20,255),(41,31,21,255),(40,30,20,255),(200,20,80,255)]
cases=[('FullGrammar',len(seq),1,4,1,seq),('Opaque',len(opaque),1,3,0,opaque)]
lines=['import "../src/Image.wang" as Image;'];ref={}
for name,w,h,c,s,pixels in cases:
    wire,ops=encode(w,h,c,s,pixels);assert decode(wire)==pixels
    raw=bytes(v for p in pixels for v in p);report=external(wire,raw)
    if name=='FullGrammar':assert set(ops)=={'run','index','diff','luma','rgb','rgba'}
    ref[name]=dict(wire_bytes=len(wire),raw_bytes=len(raw),wire_sha256=sha(wire),rgba_sha256=sha(raw),ops=ops,**report)
    lines += [f'fn {name}Raw()->bytes{{return Crypto.HexDecodeBytes("{raw.hex()}");}}',
      f'@Test fn {name}(){{const raw={name}Raw();const q=Image.EncodeQoiRgba8(raw,{w},{h},{c},{s},{w*h},{len(wire)});Assert(q.Ok);AssertEq(q.Channels,{c});AssertEq(q.ColorSpace,{s});AssertEq(Crypto.HexEncode(q.Data),"{wire.hex()}");Assert(!Image.EncodeQoiRgba8(raw,{w},{h},{c},{s},{w*h},{len(wire)-1}).Ok);raw[0]=123;AssertEq(Crypto.HexEncode(q.Data),"{wire.hex()}");const r=Image.DecodeQoiRgba8(q.Data,{w*h},q.Data.Len());Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.Channels,{c});AssertEq(r.ColorSpace,{s});AssertEq(Crypto.HexEncode(r.Data),"{raw.hex()}");q.Data[0]=0;AssertEq(Crypto.HexEncode(r.Data),"{raw.hex()}");}}']
cache_wire=head(3,1,4,0)+bytes.fromhex('c00035')+END
cache_pixels=[black,zero,black];assert decode(cache_wire)==cache_pixels
cache_raw=bytes(v for p in cache_pixels for v in p);pillow_cache=bytes(v for p in [black,zero,zero] for v in p)
ref['InitialRunCache']=dict(wire_bytes=len(cache_wire),wire_sha256=sha(cache_wire),rgba_sha256=sha(cache_raw),pillow_expected_hex=pillow_cache.hex(),**external(cache_wire,cache_raw,pillow_cache))
lines += [f'@Test fn InitialRunCache(){{const b=Crypto.HexDecodeBytes("{cache_wire.hex()}");const d=Image.DecodeQoiRgba8(b,3,b.Len());Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),"{cache_raw.hex()}");}}']
raw=bytes(v for p in manual_pixels for v in p);ref['Manual']=dict(wire_bytes=len(manual),wire_sha256=sha(manual),rgba_sha256=sha(raw),**external(manual,raw))
lines += [f'@Test fn Handcrafted(){{const b=Crypto.HexDecodeBytes("{manual.hex()}");const r=Image.DecodeQoiRgba8(b,{len(manual_pixels)},b.Len());Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"{raw.hex()}");Assert(!Image.DecodeQoiRgba8(b,{len(manual_pixels)-1},b.Len()).Ok);Assert(!Image.DecodeQoiRgba8(b,{len(manual_pixels)},b.Len()-1).Ok);}}']
bad=[manual[:-1],manual+b'\0',manual[:14]+b'\xfd'+END,head(1,1,4,0)+b'\xc1'+END,
     head(1,1,4,0)+b'\xfe\x01\x02'+END,head(1,1,4,0)+b'\xff\x01\x02\x03'+END,
     head(1,1,4,0)+b'\x80'+END,head(1,1,4,0)+b'\xc0\xc0'+END,
     head(2,1,4,0)+b'\x00\x00'+END,head(1,1,3,0)+b'\x00'+END,
     head(16384,16384,4,0)+b'\xc0'+END,head(0,1,4,0)+b'\xc0'+END,
     head(1,1,2,0)+b'\xc0'+END,head(1,1,4,2)+b'\xc0'+END]
lines+=['@Test fn Refusals(){'+''.join(f'const q{i}=Image.DecodeQoiRgba8(Crypto.HexDecodeBytes("{v.hex()}"),4194304,32768);Assert(!q{i}.Ok);AssertEq(q{i}.Data.Len(),0);' for i,v in enumerate(bad))+'const p=Crypto.HexDecodeBytes("deadbe00");Assert(!Image.EncodeQoiRgba8(p,1,1,3,0,1,32).Ok);Assert(!Image.EncodeQoiRgba8(p,16384,16384,4,0,4194304,33554432).Ok);Assert(!Image.EncodeQoiRgba8(p,1,1,4,2,1,32).Ok);Assert(!Image.EncodeQoiRgba8(p,1,1,4,0,1,22).Ok);}']
a.tests.write_text('\n'.join(lines)+'\n');a.reference.write_text(json.dumps(ref,indent=2,sort_keys=True)+'\n');print(json.dumps(ref,sort_keys=True))
