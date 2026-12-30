#!/usr/bin/env python3
"""Independent TIFF IFD/strip wire witness and prior reviewed bit-list zlib reference."""
import argparse,ast,struct,hashlib,json,zlib,io,pathlib,subprocess,tempfile
from PIL import Image
D=pathlib.Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
# Reuse only pure prior independent fixed wire functions, not module
# top-level fixture generation. Preserve exact prior source authority.
p=D/"scripts/PngCompressionReference.py"
assert sha(p.read_bytes())=="e238dd0d147e70b0a90a000ceb702a5d09b6bd33af7977c3c6846e19aa1141db"
t=ast.parse(p.read_text())
names={"LBASE","LEX","DBASE","DEX","symbol","fixed"}
nodes=[n for n in t.body if (isinstance(n,ast.FunctionDef) and n.name in names) or (isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id in names for k in n.targets))]
ns={"struct":struct,"zlib":zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),"exec"),ns);fixed=ns["fixed"]
def fixture(w,h,rps,little,predictor,raw):
    order="<" if little else ">";pack=lambda fmt,*v:struct.pack(order+fmt,*v)
    entries={};blocks=[];decoded=[]
    for row in range(0,h,rps):
        q=raw[row*w*4:min(row+rps,h)*w*4]
        if predictor==2:
            q=bytes(((v-q[i-4])%256 if i%(w*4)>=4 else v) for i,v in enumerate(q))
        z,_=fixed(q);assert zlib.decompress(z)==q;blocks.append(z);decoded.append(q)
    count=len(blocks)
    def put(tag,kind,n,value):entries[tag]=pack("HHI",tag,kind,n)+value.ljust(4,b"\x00")
    fixed_end=8+2+13*12+4;tail=bytearray(pack("4H",8,8,8,8));start=fixed_end+len(tail)+(8*count if count>1 else 0)
    payload=bytearray();offsets=[];lengths=[]
    for z in blocks:
        if len(payload)%2:payload.append(0)
        offsets.append(start+len(payload));lengths.append(len(z));payload.extend(z)
    for tag,value in ((256,w),(257,h),(278,rps)):put(tag,4,1,pack("I",value))
    for tag,value in ((259,8),(262,2),(274,1),(277,4),(284,1),(317,predictor),(338,2)):put(tag,3,1,pack("H",value))
    put(258,3,4,pack("I",fixed_end))
    for tag,values in ((273,offsets),(279,lengths)):
        if count==1:put(tag,4,1,pack("I",values[0]))
        else:put(tag,4,count,pack("I",fixed_end+len(tail)));tail.extend(pack(f"{count}I",*values))
    wire=(b"II" if little else b"MM")+pack("HIH",42,8,len(entries))+b"".join(entries[k] for k in sorted(entries))+pack("I",0)+bytes(tail)+payload
    assert all(wire[o:o+n]==z for o,n,z in zip(offsets,lengths,blocks))
    # Independently reconstruct raw samples from each decompressed strip.
    rebuilt=bytearray()
    for raw_strip in decoded:
        for i,v in enumerate(raw_strip):
            rebuilt.append((v+rebuilt[-4])%256 if predictor==2 and i%(w*4)>=4 else v)
    assert rebuilt==raw
    return wire,offsets,lengths,decoded
def main():
    args=argparse.ArgumentParser();args.add_argument("--ffmpeg",required=True,type=pathlib.Path);ff=args.parse_args().ffmpeg
    assert sha(ff.read_bytes())=="591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e"
    raw=bytes.fromhex("ff010200 112233ff 77889980 0a141e01 2d3741fe 50607000 010203ff eee0d080 00112233")
    flat=bytes.fromhex("ab220000")*24
    cases=[("LittlePredictor1",3,3,2,True,1,raw),("BigPredictor2",3,3,2,False,2,raw),("LittlePredictor2Single",8,3,3,True,2,flat),("BigPredictor1Single",1,1,1,False,1,raw[:4]),("OddInterStripPad",2,2,1,False,1,bytes.fromhex("ab220000")*4)]
    lines=['import "../src/Image.wang" as Image;'];refs=[]
    for name,w,h,rps,le,pred,data in cases:
        wire,offsets,lengths,prepared=fixture(w,h,rps,le,pred,data)
        if name=="OddInterStripPad":
            assert lengths[0]%2==1 and offsets[1]==offsets[0]+lengths[0]+1 and wire[offsets[0]+lengths[0]]==0
        pil=Image.open(io.BytesIO(wire));assert pil.size==(w,h) and pil.convert("RGBA").tobytes()==data
        with tempfile.TemporaryDirectory() as temp:
            q=pathlib.Path(temp)/(name+".tiff");q.write_bytes(wire)
            r=subprocess.run([str(ff),"-hide_banner","-loglevel","error","-threads","1","-noautorotate","-i",str(q),"-frames:v","1","-f","rawvideo","-pix_fmt","rgba","pipe:1"],capture_output=True,check=True,timeout=8)
            assert r.stdout==data,(name,r.stdout.hex(),data.hex())
        refs.append(dict(name=name,width=w,height=h,rows=rps,little=le,predictor=pred,wire_bytes=len(wire),wire_sha256=sha(wire),rgba_sha256=sha(data),offsets=offsets,strip_bytes=lengths,prepared_sha256=[sha(x) for x in prepared],pillow_rgba=True,ffmpeg_rgba=True))
        endian=str(le).lower();n=len(lengths)
        lines.append(f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{data.hex()}");const e=Image.EncodeTiffDeflateRgba8(raw,{w},{h},{endian},{rps},{pred},{w*h},{len(wire)},{n},1000000);Assert(e.Ok);AssertEq(e.Width,{w});AssertEq(e.Height,{h});AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");const q=Image.DecodeTiffDeflate(e.Data,{w*h},{len(wire)},{n},100000,1000000);Assert(q.Ok);Assert(q.HasAlpha);Assert(q.OrientationPresent);AssertEq(q.Orientation,1);AssertEq(Crypto.HexEncode(q.Data),"{data.hex()}");Assert(!Image.DecodeTiff(e.Data,{w*h},{len(wire)},{n}).Ok);}}')
    wire,_,_,_=fixture(3,3,2,False,2,raw);n=len(wire)
    work=(178+16)*2
    for size in (24,12):work+=32*size+66560+3*size+2*((9*size+17)//8+6)+32
    lines.append(f'@Test fn CapWorkAndDetached(){{const r=Crypto.HexDecodeBytes("{raw.hex()}");const e=Image.EncodeTiffDeflateRgba8(r,3,3,false,2,2,9,{n},2,{work});Assert(e.Ok);r[0]=0;const q=Image.DecodeTiffDeflate(e.Data,9,{n},2,100000,1000000);Assert(q.Ok);AssertEq(Crypto.HexEncode(q.Data),"{raw.hex()}");const old=Crypto.HexDecodeBytes("{raw.hex()}");const bad=Image.EncodeTiffDeflateRgba8(old,3,3,false,2,2,9,{n-1},2,{work});Assert(!bad.Ok);AssertEq(bad.Data.Len(),0);AssertEq(Image.EncodeTiffDeflateRgba8(old,3,3,false,2,2,9,{n},2,{work-1}).Error,"WorkLimit");AssertEq(Image.EncodeTiffDeflateRgba8(old,3,3,false,2,3,9,{n},2,{work}).Error,"DeflateLimitOrPredictor");AssertEq(Image.EncodeTiffDeflateRgba8(old,3,3,false,2,2,9,209,2,{work}).Error,"OutputLimit");AssertEq(Image.EncodeTiffDeflateRgba8(old,3,3,false,2,2,9,{n},1,{work}).Error,"StripLimit");AssertEq(Image.EncodeTiffDeflateRgba8(old,16384,16384,false,1,2,4194304,33554432,4096,2000000000).Error,"RgbaExtent");}}')
    (D/"tests/TiffDeflateEncode.test.wang").write_text("\n".join(lines)+"\n")
    (D.parent/"reference.json").write_text(json.dumps(refs,sort_keys=True,indent=2)+"\n")
    print(json.dumps(refs))
if __name__=="__main__":main()
