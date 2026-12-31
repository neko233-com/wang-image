#!/usr/bin/env python3
"""Tiny original ICO directory/PNG/DIB independent fixture; developer Pillow only."""
import argparse,struct,zlib,binascii,hashlib,pathlib,json,io
from PIL import Image
P=argparse.ArgumentParser();P.add_argument('--tests',type=pathlib.Path,required=True);P.add_argument('--reference',type=pathlib.Path,required=True);a=P.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
def png_chunk(tag,body):
    return struct.pack('>I',len(body))+tag+body+struct.pack('>I',binascii.crc32(tag+body)&0xffffffff)
def png(w,h,pixels):
    rows=b''.join(b'\0'+bytes(v for p in pixels[y*w:(y+1)*w] for v in p) for y in range(h))
    return b'\x89PNG\r\n\x1a\n'+png_chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+png_chunk(b'IDAT',zlib.compress(rows))+png_chunk(b'IEND',b'')
def dib(w,h,pixels,mask,size_zero=False):
    assert len(pixels)==len(mask)==w*h;xor=b'';and_bytes=b'';stride=((w+31)//32)*4
    for y in reversed(range(h)):
        xor+=b''.join(bytes((b,g,r,a)) for r,g,b,a in pixels[y*w:(y+1)*w])
        row=bytearray(stride)
        for x in range(w):
            if mask[y*w+x]:row[x//8]|=128>>(x%8)
        and_bytes+=row
    return struct.pack('<IiiHHIIiiII',40,w,h*2,1,32,0,0 if size_zero else len(xor),0,0,0,0)+xor+and_bytes
def ico(entries,physical=None):
    # Each item width,height,planes,bpp,colors,payload. Directory and physical
    # order can differ: no duplicate/overlap accepted by Wang.
    if physical is None:physical=list(range(len(entries)))
    pos=6+16*len(entries);locations={};body=b''
    for i in physical:
        locations[i]=pos;body+=entries[i][-1];pos+=len(entries[i][-1])
    return struct.pack('<HHH',0,1,len(entries))+b''.join(struct.pack('<BBBBHHII',w%256,h%256,c,0,planes,bpp,len(raw),locations[i]) for i,(w,h,planes,bpp,c,raw) in enumerate(entries))+body
def rgba(pixels):return bytes(v for p in pixels for v in p)
p0=[(222,173,190,0),(1,2,3,255),(17,29,43,128),(50,60,70,255),(88,99,111,0),(200,100,10,255)]
p1=[(i*17,200-i*7,i*3,(i%4)*85) for i in range(10)]
# Stored nonzero alpha is authoritative even for conflicting mask bits.
a1=[1 if i%3==0 else 0 for i in range(10)]
a2=[1 if i in (0,8,11,16) else 0 for i in range(18)]
p2=[(0,0,0,0) if a2[i] else (23+i*7,92-i*3,17+i*2,0) for i in range(18)]
legacy=[(r,g,b,0 if bit else 255) for (r,g,b,_),bit in zip(p2,a2)]
entries=[(3,2,0,32,0,png(3,2,p0)),(5,2,1,32,0,dib(5,2,p1,a1)),(9,2,1,32,0,dib(9,2,p2,a2,True))]
wire=ico(entries,[2,0,1])
ref={'wire_bytes':len(wire),'wire_sha256':sha(wire),'frames':[]}
with Image.open(io.BytesIO(wire)) as im:
    for i,(name,pix,w,h) in enumerate([('Png',p0,3,2),('StoredAlpha',p1,5,2),('LegacyMask',legacy,9,2)]):
        out=im.ico.getimage((w,h),32).convert('RGBA').tobytes()
        expected=rgba(pix);pillow_expected=expected if i!=2 else rgba(p2)
        assert out==pillow_expected,(name,out.hex(),pillow_expected.hex())
        ref['frames'].append(dict(name=name,rgba_sha256=sha(expected),pillow_exact=out==expected,pillow_sha256=sha(out),pillow_bytes=len(out)))
lines=['import "../src/Image.wang" as Image;',f'fn MultiWire()->bytes{{return Crypto.HexDecodeBytes("{wire.hex()}");}}']
for i,(name,pix,w,h,encoding,stored) in enumerate([('Png',p0,3,2,1,True),('StoredAlpha',p1,5,2,2,True),('LegacyMask',legacy,9,2,2,False)]):
    expected=rgba(pix)
    lines += [f'@Test fn {name}(){{const b=MultiWire();const m=Image.InspectIcoEntry(b,{i},3,b.Len());Assert(m.Ok);AssertEq(m.Count,3);AssertEq(m.Width,{w});AssertEq(m.Height,{h});AssertEq(m.Encoding,{encoding});const r=Image.DecodeIcoEntryRgba8(b,{i},3,b.Len(),{w*h},1000000);Assert(r.Ok);AssertEq(r.Count,3);AssertEq(r.Index,{i});AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.Encoding,{encoding});AssertEq(r.StoredAlpha,{str(stored).lower()});AssertEq(Crypto.HexEncode(r.Data),"{expected.hex()}");b[0]=1;AssertEq(Crypto.HexEncode(r.Data),"{expected.hex()}");}}']
# Metadata-only dimension sentinel, with unknown selected compression unsupported.
unknown=ico([(256,1,1,8,0,b'opaque')])
# Actual tiny 256×1 embedded PNG confirms width-byte zero sentinel and pixel extent.
wide=[(i,0,255-i,(i%4)*85) for i in range(256)]
widewire=ico([(256,1,1,32,0,png(256,1,wide))])
with Image.open(io.BytesIO(widewire)) as im:assert im.convert('RGBA').tobytes()==rgba(wide)
ref['wide']=dict(wire_bytes=len(widewire),wire_sha256=sha(widewire),rgba_sha256=sha(rgba(wide)),pillow_exact=True)
lines += [f'@Test fn DirectorySentinel(){{const u=Crypto.HexDecodeBytes("{unknown.hex()}");const m=Image.InspectIcoEntry(u,0,1,u.Len());Assert(m.Ok);AssertEq(m.Width,256);AssertEq(m.Height,1);AssertEq(m.Encoding,0);Assert(!Image.DecodeIcoEntryRgba8(u,0,1,u.Len(),256,1000000).Ok);const b=Crypto.HexDecodeBytes("{widewire.hex()}");const r=Image.DecodeIcoEntryRgba8(b,0,1,b.Len(),256,1000000);Assert(r.Ok);AssertEq(r.Width,256);AssertEq(Crypto.HexEncode(r.Data),"{rgba(wide).hex()}");}}']
def change(at,fmt,value):
    b=bytearray(wire);struct.pack_into('<'+fmt,b,at,value);return bytes(b)
o0=struct.unpack_from('<I',wire,18)[0];o1=struct.unpack_from('<I',wire,34)[0];o2=struct.unpack_from('<I',wire,50)[0]
bad=[
    change(2,'H',2),change(4,'H',0),change(18,'I',6),change(18,'I',o1),change(14,'I',0xffffffff),
    change(19,'B',255),change(9,'B',1),wire[:-1],
    # DIB mismatched doubled height or unsupported bitfields/bpp.
    change(o1+8,'i',3),change(o1+16,'I',3),change(o1+14,'H',24),change(o1+20,'I',1),
    # Legacy AND=1 and nonzero XOR in bottom-up row corresponding to mask bit index8.
    change(o2+40+9*4+8*4,'B',17),
    # directory size mismatch for selected PNG; stock payload is unchanged
    change(6,'B',4),
]
# First 8 invalid directory tests; DIB invalid index1, legacy index2, PNG mismatch index0.
indices=[0]*8+[1]*4+[2,0]
assert len(bad)==len(indices)
lines += ['@Test fn StrictRefusals(){const b=MultiWire();Assert(!Image.InspectIcoEntry(b,3,3,b.Len()).Ok);Assert(!Image.InspectIcoEntry(b,0,2,b.Len()).Ok);Assert(!Image.InspectIcoEntry(b,0,3,b.Len()-1).Ok);Assert(!Image.DecodeIcoEntryRgba8(b,0,3,b.Len(),5,1000000).Ok);Assert(!Image.DecodeIcoEntryRgba8(b,0,3,b.Len(),6,1).Ok);'+''.join(f'const n{i}=Image.DecodeIcoEntryRgba8(Crypto.HexDecodeBytes("{v.hex()}"),{j},64,32768,65536,1000000);Assert(!n{i}.Ok);AssertEq(n{i}.Data.Len(),0);' for i,(v,j) in enumerate(zip(bad,indices)))+'}']
a.tests.write_text('\n'.join(lines)+'\n');a.reference.write_text(json.dumps(ref,indent=2,sort_keys=True)+'\n');print(json.dumps(ref,sort_keys=True))
