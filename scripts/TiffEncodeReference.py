#!/usr/bin/env python3
"""Independent original TIFF wire witness. Developer-only decoder checks."""
import struct, hashlib, json, pathlib, subprocess, io, tempfile, argparse
from PIL import Image
D=pathlib.Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser();args.add_argument("--ffmpeg",type=pathlib.Path,required=True);FF=args.parse_args().ffmpeg
def sha(b): return hashlib.sha256(b).hexdigest()
def fixture(w,h,rps,le,raw):
    order="<" if le else ">"
    n=(h+rps-1)//rps; pack=lambda fmt,*v:struct.pack(order+fmt,*v)
    entries={}
    def put(tag,kind,num,value): entries[tag]=pack("HHI",tag,kind,num)+value.ljust(4,b"\x00")
    # Independent dict layout sorted by tag; explicit IFD extent.
    fixed=8+2+12*12+4
    bits=pack("4H",8,8,8,8)
    tail=bytearray(bits)
    rows=[min(rps,h-y) for y in range(0,h,rps)]
    lengths=[row*w*4 for row in rows]
    pos=fixed+len(bits)+(8*n if n>1 else 0)
    offsets=[]
    for length in lengths: offsets.append(pos);pos+=length
    for tag,value in ((256,w),(257,h),(278,rps)): put(tag,4,1,pack("I",value))
    for tag,value in ((259,1),(262,2),(274,1),(277,4),(284,1),(338,2)): put(tag,3,1,pack("H",value))
    put(258,3,4,pack("I",fixed))
    for tag,values in ((273,offsets),(279,lengths)):
        if n==1: put(tag,4,1,pack("I",values[0]))
        else:
            put(tag,4,n,pack("I",fixed+len(tail)))
            tail.extend(pack(f"{n}I",*values))
    return (b"II" if le else b"MM")+pack("HIH",42,8,len(entries))+b"".join(entries[k] for k in sorted(entries))+pack("I",0)+bytes(tail)+raw
RAW=bytes.fromhex("ff010200 112233ff 77889980 0a141e01 2d3741fe 50607000 010203ff eee0d080 00112233")
cases=[("LittleMulti",3,3,2,True,RAW),("BigMulti",3,3,2,False,RAW),("LittleSingle",3,3,3,True,RAW),("BigSingle",1,1,1,False,RAW[:4])]
lines=['import "../src/Image.wang" as Image;'];refs=[]
for name,w,h,rps,le,raw in cases:
    wire=fixture(w,h,rps,le,raw)
    pil=Image.open(io.BytesIO(wire));assert pil.size==(w,h) and pil.convert("RGBA").tobytes()==raw
    assert sha(FF.read_bytes())=="591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e"
    with tempfile.TemporaryDirectory() as temp:
        q=pathlib.Path(temp)/(name+".tiff");q.write_bytes(wire)
        r=subprocess.run([str(FF),"-hide_banner","-loglevel","error","-threads","1","-noautorotate","-i",str(q),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba","pipe:1"],capture_output=True,check=True,timeout=8)
    assert r.stdout==raw,(name,r.stdout.hex(),raw.hex())
    refs.append(dict(name=name,width=w,height=h,rows=rps,little=le,wire_bytes=len(wire),wire_sha256=sha(wire),rgba_sha256=sha(raw),pillow_rgba=True,ffmpeg_rgba=True))
    endian=str(le).lower();n=(h+rps-1)//rps
    lines.append(f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");const e=Image.EncodeTiffRgba8(raw,{w},{h},{endian},{rps},{w*h},{len(wire)},{n});Assert(e.Ok);AssertEq(e.Width,{w});AssertEq(e.Height,{h});AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");const d=Image.DecodeTiff(e.Data,{w*h},{len(wire)},{n});Assert(d.Ok);Assert(d.HasAlpha);Assert(d.OrientationPresent);AssertEq(d.Orientation,1);AssertEq(d.Photometric,2);AssertEq(Crypto.HexEncode(d.Data),"{raw.hex()}");}}')
lines.append(f'@Test fn LimitsAndDetached(){{const raw=Crypto.HexDecodeBytes("{RAW.hex()}");const e=Image.EncodeTiffRgba8(raw,3,3,true,2,9,218,2);Assert(e.Ok);raw[0]=0;AssertEq(e.Data[182],255);const bad=Image.EncodeTiffRgba8(raw,3,3,true,2,9,217,2);Assert(!bad.Ok);AssertEq(bad.Error,"OutputLimit");AssertEq(bad.Data.Len(),0);AssertEq(Image.EncodeTiffRgba8(raw,3,3,false,2,9,218,1).Error,"StripLimit");AssertEq(Image.EncodeTiffRgba8(raw,3,3,false,0,9,218,2).Error,"InvalidLimitOrGeometry");AssertEq(Image.EncodeTiffRgba8(raw,3,3,false,4,9,218,2).Error,"InvalidLimitOrGeometry");AssertEq(Image.EncodeTiffRgba8(raw,3,3,false,2,8,218,2).Error,"RgbaExtent");AssertEq(Image.EncodeTiffRgba8(raw,16384,16384,false,1,4194304,33554432,4096).Error,"RgbaExtent");AssertEq(Image.EncodeTiffRgba8(raw.Slice(0,35),3,3,false,2,9,218,2).Error,"RgbaExtent");}}')
(D/"tests/TiffEncode.test.wang").write_text("\n".join(lines)+"\n")
(D.parent/"reference.json").write_text(json.dumps(refs,sort_keys=True,indent=2)+"\n")
print(json.dumps(refs))
