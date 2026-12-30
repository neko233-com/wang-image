#!/usr/bin/env python3
"""Independent fixed-code bit-string / sparse latest-position and PNG oracle."""
from pathlib import Path
import hashlib,struct,zlib,json,random,io
from PIL import Image as Pillow
H=lambda b:hashlib.sha256(b).hexdigest()
LBASE=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258]
LEX=[0]*8+[1]*4+[2]*4+[3]*4+[4]*4+[5]*4+[0]
DBASE=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577]
DEX=[0]*4+[e for e in range(1,14) for _ in range(2)]
def symbol(n,bases,extras):
    i=max(i for i,x in enumerate(bases) if x<=n)
    assert n-bases[i] < (1<<extras[i])
    return i,n-bases[i],extras[i]
def fixed(data):
    bits=[1,1,0];history={};matches=[];p=0
    def extra(v,n):bits.extend((v>>i)&1 for i in range(n))
    def canonical(v,n):bits.extend((v>>i)&1 for i in reversed(range(n)))
    def lit(v):
        if v<144:canonical(v+48,8)
        elif v<256:canonical(v-144+400,9)
        elif v<280:canonical(v-256,7)
        else:canonical(v-280+192,8)
    def key(i):return sum(v*(251**(2-j)) for j,v in enumerate(data[i:i+3]))%65536
    while p<len(data):
        old=history.get(key(p),-1) if p+3<=len(data) else -1
        n=0
        if old>=0 and 0<p-old<=32768:
            # Independent slice comparison across increasing lengths;
            # reference only on tiny inputs, no runtime complexity promise.
            for n1 in range(1,min(258,len(data)-p)+1):
                if data[old:old+n1]!=data[p:p+n1]:break
                n=n1
        if n>=3:
            li,l,le=symbol(n,LBASE,LEX);di,d,de=symbol(p-old,DBASE,DEX)
            lit(257+li);extra(l,le);canonical(di,5);extra(d,de);step=n;matches.append((n,p-old))
        else:lit(data[p]);step=1
        for i in range(p,p+step):
            if i+3<=len(data):history[key(i)]=i
        p+=step
    lit(256);bits.extend([0]*((-len(bits))%8))
    out=b'\x78\x01'+bytes(sum(x<<i for i,x in enumerate(bits[j:j+8])) for j in range(0,len(bits),8))+struct.pack('>I',zlib.adler32(data))
    assert zlib.decompress(out)==data
    return out,matches
def paeth(a,b,c):return min((a,b,c),key=lambda x:abs(a+b-c-x))
def filter_rows(raw,w,h):
    row=w*4;filtered=bytearray();kinds=[]
    for y in range(h):
        candidates=[]
        for f in range(5):
            residual=[]
            for x in range(row):
                a=raw[y*row+x-4] if x>=4 else 0;b=raw[(y-1)*row+x] if y else 0;c=raw[(y-1)*row+x-4] if y and x>=4 else 0
                p=[0,a,b,(a+b)//2,paeth(a,b,c)][f];residual.append((raw[y*row+x]-p)%256)
            candidates.append(bytes(residual))
        kind=min(range(5),key=lambda f:sum(min(v,256-v) for v in candidates[f]));kinds.append(kind);filtered.append(kind);filtered.extend(candidates[kind])
    return bytes(filtered),kinds
def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
def png(raw,w,h):
    filtered,kinds=filter_rows(raw,w,h);z,m=fixed(filtered)
    wire=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',z)+chunk(b'IEND',b'')
    assert zlib.decompress(wire[41:-16])==filtered
    im=Pillow.open(io.BytesIO(wire));assert im.size==(w,h) and im.convert("RGBA").tobytes()==raw
    return wire,filtered,kinds,m
def hx(b):return f'Crypto.HexDecodeBytes("{b.hex()}")'
def rgba(w,h,fn):return bytes(v for y in range(h) for x in range(w) for v in fn(x,y))
cases=[
    ('Flat',32,16,rgba(32,16,lambda x,y:(30,180,110,255))),
    ('Gradient',32,16,rgba(32,16,lambda x,y:(x*7,y*13,(x*3+y*5)%256,(x*17+y*11)%256))),
    ('Noise',16,16,bytes(random.Random(71).randbytes(1024))),
    ('Hidden',3,3,rgba(3,3,lambda x,y:(x*97,y*123,(x+y)*61,0 if x==0 else 127 if y==1 else 255))),
]
# Tiny distinct row fixtures chosen to exercise every filter across cohort.
rng=random.Random(812)
for k in range(1000):
    w,h=4,4;raw=rng.randbytes(w*h*4)
    _,_,kinds,_=png(raw,w,h)
    if 3 in kinds and 4 in kinds:
        cases.append(('AllFilters',w,h,raw));break
assert set(f for _,w,h,a in cases for f in filter_rows(a,w,h)[1])==set(range(5))
rows=[];src=['import "../src/Image.wang" as Image;','import "../src/DeflateEncode.wang" as Deflate;','import Zlib;']
for name,w,h,raw in cases:
    wire,filtered,kinds,m=png(raw,w,h);stored=57+(w*4+1)*h+5*(((w*4+1)*h+4095)//4096)+6
    rows.append(dict(name=name,w=w,h=h,bytes=len(wire),storedBytes=stored,wire_sha=H(wire),rgba_sha=H(raw),filters=kinds,filtered_sha=H(filtered),matches=len(m),maxMatch=max((x[0] for x in m),default=0),maxDist=max((x[1] for x in m),default=0)))
    src.append(f'''
@Test fn {name}ExactWireAndPixels(){{
    const rgba={hx(raw)};const p=Image.EncodePngCompressedRgba8(rgba,{w},{h},{w*h},32768,10000000);Assert(p.Ok);AssertEq(p.Data.Len(),{len(wire)});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(p.Data)),"{H(wire)}");
    const old=Image.EncodePngRgba8(rgba,{w},{h},{w*h},32768);Assert(old.Ok);AssertEq(old.Data.Len(),{stored});
    const d=Image.DecodePngRgba8(p.Data,{w*h},32768,10000000);Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),Crypto.HexEncode(rgba));
    const z=Zlib.decode_window(p.Data,41,{len(wire)-57},32768,{len(filtered)},10000000);Assert(z.ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(z.data)),"{H(filtered)}");
    const exact=Image.EncodePngCompressedRgba8(rgba,{w},{h},{w*h},{len(wire)},10000000);Assert(exact.Ok);AssertEq(Crypto.HexEncode(exact.Data),Crypto.HexEncode(p.Data));const short=Image.EncodePngCompressedRgba8(rgba,{w},{h},{w*h},{len(wire)-1},10000000);Assert(!short.Ok&&short.Data.Len()==0);
}}
''')
# Exact endpoint coverage without building a giant input/window fixture.
a=[]
for i,(base,e) in enumerate(zip(LBASE,LEX)):
    end=(LBASE[i+1]-1) if i+1<len(LBASE) else 258
    a.extend([f'AssertEq(Deflate.LengthBase({i+257}),{base});AssertEq(Deflate.LengthExtra({i+257}),{e});AssertEq(Deflate.LengthSymbol({base}),{i+257});AssertEq(Deflate.LengthSymbol({end}),{i+257});'])
for i,(base,e) in enumerate(zip(DBASE,DEX)):
    end=(DBASE[i+1]-1) if i+1<len(DBASE) else 32768
    a.extend([f'AssertEq(Deflate.DistanceBase({i}),{base});AssertEq(Deflate.DistanceExtra({i}),{e});AssertEq(Deflate.DistanceSymbol({base}),{i});AssertEq(Deflate.DistanceSymbol({end}),{i});'])
src.append('@Test fn ExactVirtualCodeBoundaries(){\n'+'\n'.join(a)+'''
AssertEq(Deflate.LengthSymbol(2),-1);AssertEq(Deflate.LengthSymbol(259),-1);AssertEq(Deflate.DistanceSymbol(0),-1);AssertEq(Deflate.DistanceSymbol(32769),-1);AssertEq(Deflate.WorkBound(16793601),-1);AssertEq(Deflate.EncodedBound(16793601),-1);AssertEq(Deflate.WorkBound(16793600),537461760);AssertEq(Deflate.EncodedBound(16793600),18892808);
}
''')
# Independent small byte-level direct fixed encoder checks incl overlap,
# 258 max match plus collision at distinct triplets.
collision=bytearray();seen={}
for i in range(65537):
    v=i.to_bytes(3,'big');k=sum(x*251**(2-j) for j,x in enumerate(v))%65536
    if k in seen and seen[k]!=v:collision=seen[k]+b'\xfa\xfb'+v+b'\xfc\xfd'+seen[k];break
    seen[k]=v
case=[b'',b'abc'*200,bytes(range(256)),bytes(collision)]
checks=[]
for data in case:
    enc,m=fixed(data);checks.append(f'{{const d={hx(data)};const e=Deflate.EncodeZlibFixed(d,{len(enc)},1000000);Assert(e.Ok);AssertEq(Crypto.HexEncode(e.Data),"{enc.hex()}");const short=Deflate.EncodeZlibFixed(d,{len(enc)-1},1000000);Assert(!short.Ok&&short.Data.Len()==0);}}')
src.append('@Test fn DirectFixedOverlapAndCollision(){\n'+'\n'.join(checks)+'''
const d=Crypto.HexDecodeBytes("010203");AssertEq(Deflate.EncodeZlibFixed(d,100,Deflate.WorkBound(3)-1).Error,"WorkLimit");
}
''')
src.append('''
@Test fn PngGeometryBudgetAndOwnership(){
 const rgba=Crypto.HexDecodeBytes("aabbcc00000000ff");const p=Image.EncodePngCompressedRgba8(rgba,2,1,2,1000,1000000);Assert(p.Ok);rgba[0]=0;const d=Image.DecodePngRgba8(p.Data,2,1000,1000000);Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),"aabbcc00000000ff");
 Assert(!Image.EncodePngCompressedRgba8(rgba,2,1,1,1000,1000000).Ok);Assert(!Image.EncodePngCompressedRgba8(rgba,16384,16384,4194304,1000,1000000).Ok);Assert(!Image.EncodePngCompressedRgba8(rgba,2,2,4,1000,1000000).Ok);AssertEq(Image.EncodePngCompressedRgba8(rgba,2,1,2,1000,10).Error,"WorkLimit");
}
''')
root=Path(__file__).resolve().parent.parent
(root/'tests/PngCompression.test.wang').write_text('\n'.join(src))
print(json.dumps(rows,indent=2))
