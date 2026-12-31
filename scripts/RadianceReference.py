#!/usr/bin/env python3
"""Original tiny synthetic RGBE RLE and midpoint f32 reference; not runtime."""
import argparse,hashlib,struct,math,json,pathlib,subprocess,tempfile
P=argparse.ArgumentParser();P.add_argument('--ffmpeg',required=True);P.add_argument('--tests',type=pathlib.Path,required=True);P.add_argument('--reference',type=pathlib.Path,required=True);a=P.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(pathlib.Path(a.ffmpeg).read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
def literal(v):
    assert 1<=len(v)<=128;return bytes([len(v)])+bytes(v)
def run(n,v):
    assert 1<=n<=127;return bytes([128+n,v])
def header(w,h,magic=b'#?RADIANCE'):
    return magic+b'\n# original synthetic diagnostic\nFORMAT=32-bit_rle_rgbe\n\n'+f'-Y {h} +X {w}\n'.encode()
def row(w,planes):
    return bytes([2,2,w//256,w%256])+b''.join(planes)
def floats(pixels,midpoint=True):
    return b''.join(struct.pack('<f',math.ldexp(v+(0.5 if midpoint else 0),e-136) if e else 0.0) for r,g,b,e in pixels for v in (r,g,b))
def external(wire,pixels,w,h):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'tiny.hdr';p.write_bytes(wire)
        f=subprocess.run([a.ffmpeg,'-v','error','-i',str(p),'-frames:v','1','-f','rawvideo','-pix_fmt','gbrpf32le','-'],capture_output=True,timeout=8)
    out=f.stdout;rep=dict(exit=f.returncode,bytes=len(out),sha256=sha(out))
    if f.returncode==0 and len(out)==w*h*12:
        # gbrpf32le physical plane sequence G,B,R; interleave independently.
        n=w*h;out=b''.join(out[(c*n+i)*4:(c*n+i+1)*4] for i in range(n) for c in (2,0,1))
        rep.update(interleaved_sha256=sha(out),midpoint_exact=out==floats(pixels),lower_edge_exact=out==floats(pixels,False))
    return rep
p0=[(128,64,32,129),(255,0,17,255),(0,1,255,1),(41,42,43,0),(3,7,15,127),(1,2,3,13),(128,128,128,12),(255,255,255,128)]
p1=[(17,32,64,140)]*8
p2=[(i*9,32,200-i,130) for i in range(8)]
mixed=p0+p1+p2
planes=lambda p:[literal([q[c] for q in p]) for c in range(4)]
wire=header(8,3)+row(8,planes(p0))+row(8,[run(8,v) for v in p1[0]])+row(8,[literal([q[0] for q in p2]),run(8,32),literal([q[2] for q in p2]),run(8,130)])
wide=[(i,33 if i<127 else 44,71 if i<100 else i,129) for i in range(128)]
wire2=header(128,1,b'#?RGBE')+row(128,[literal(range(128)),run(127,33)+literal([44]),run(100,71)+literal(range(100,128)),run(127,129)+run(1,129)])
cases=[('Mixed',8,3,wire,mixed),('PacketBoundary',128,1,wire2,wide)]
lines=['import "../src/Image.wang" as Image;'];ref={}
for name,w,h,body,pix in cases:
    raw=bytes(v for p in pix for v in p);f32=floats(pix)
    ref[name]=dict(wire_bytes=len(body),wire_sha256=sha(body),rgbe_sha256=sha(raw),rgb_f32le_sha256=sha(f32),ffmpeg=external(body,pix,w,h))
    lines += [f'fn {name}Wire()->bytes{{return Crypto.HexDecodeBytes("{body.hex()}");}}',
        f'@Test fn {name}(){{const b={name}Wire();const d=Image.DecodeRadianceRgbe(b,{w*h},b.Len());Assert(d.Ok);AssertEq(d.Width,{w});AssertEq(d.Height,{h});AssertEq(Crypto.HexEncode(d.Data),"{raw.hex()}");b[0]=0;AssertEq(Crypto.HexEncode(d.Data),"{raw.hex()}");const f=Image.RadianceRgbeToRgbF32Le(d.Data,{w},{h},{w*h},{w*h*12});Assert(f.Ok);AssertEq(Crypto.HexEncode(f.Data),"{f32.hex()}");d.Data[0]=0;AssertEq(Crypto.HexEncode(f.Data),"{f32.hex()}");}}']
# Scope and exact malformed packet/header controls, including legacy flat row and mixed scanline.
start=len(header(8,3))
bad=[
    wire[:-1],wire+b'\0',wire.replace(b'-Y 3 +X 8',b'+Y 3 +X 8'),wire.replace(b'FORMAT=32-bit_rle_rgbe',b'FORMAT=32-bit_rle_xyze'),
    wire.replace(b'FORMAT=32-bit_rle_rgbe\n',b'FORMAT=32-bit_rle_rgbe\nEXPOSURE=2\n'),wire.replace(b'FORMAT=32-bit_rle_rgbe\n',b'FORMAT=32-bit_rle_rgbe\nFORMAT=32-bit_rle_rgbe\n'),
    wire[:start]+bytes([1,1,1,1])+wire[start+4:],wire[:start+3]+b'\x09'+wire[start+4:],wire[:start+4]+b'\0'+wire[start+5:],
    wire[:start+4]+bytes([9])+wire[start+5:],wire[:start+4]+bytes([137])+wire[start+5:],
    wire.replace(b'-Y 3 +X 8',b'-Y 16384 +X 16384'), wire.replace(b'-Y 3 +X 8',b'-Y 3 +X 9999999999999'),
    wire.replace(b'# original synthetic diagnostic',b'#'+b'x'*1024),wire.replace(b'FORMAT=32-bit_rle_rgbe\n',b'') 
]
lines += ['@Test fn StrictRefusals(){const b=MixedWire();Assert(!Image.DecodeRadianceRgbe(b,23,b.Len()).Ok);Assert(!Image.DecodeRadianceRgbe(b,24,b.Len()-1).Ok);'+''.join(f'const n{i}=Image.DecodeRadianceRgbe(Crypto.HexDecodeBytes("{v.hex()}"),4194304,32768);Assert(!n{i}.Ok);AssertEq(n{i}.Data.Len(),0);' for i,v in enumerate(bad))+'}']
raw=bytes(v for p in p0 for v in p);fp=floats(p0)
lines += [f'@Test fn NumericAndCap(){{const b=Crypto.HexDecodeBytes("{raw.hex()}");const d=Image.RadianceRgbeToRgbF32Le(b,8,1,8,96);Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),"{fp.hex()}");Assert(!Image.RadianceRgbeToRgbF32Le(b,8,1,8,95).Ok);Assert(!Image.RadianceRgbeToRgbF32Le(b,8,1,7,96).Ok);Assert(!Image.RadianceRgbeToRgbF32Le(b,16384,16384,4194304,50331648).Ok);Assert(!Image.RadianceRgbeToRgbF32Le(b.Slice(0,31),8,1,8,96).Ok);}}']
a.tests.write_text('\n'.join(lines)+'\n');a.reference.write_text(json.dumps(ref,indent=2,sort_keys=True)+'\n');print(json.dumps(ref,sort_keys=True))
