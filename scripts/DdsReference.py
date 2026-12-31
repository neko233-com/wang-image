#!/usr/bin/env python3
"""Original synthetic DDS container fixtures and separate developer previews."""
import argparse, hashlib, io, json, pathlib, struct, subprocess, tempfile
from PIL import Image, __version__ as pillow_version
sha=lambda b:hashlib.sha256(b).hexdigest()
u32=lambda n:struct.pack('<I',n)
def number(s):return int.from_bytes(s,'little')
def wire(four,w,h,levels,block,dxgi=0,alpha=0,one_count=0):
    n=len(levels)
    # Independent literal header ordering, not product parser offsets.
    flags=0x1|0x2|0x4|0x1000|0x80000|(0x20000 if n>1 else 0)
    caps=0x1000|(0x8|0x400000 if n>1 else 0)
    head=b'DDS '+struct.pack('<7I11I',124,flags,h,w,len(levels[0]),0,n if n>1 else one_count,*([0]*11))
    head+=struct.pack('<II4s5I',32,4,four,0,0,0,0,0)+struct.pack('<5I',caps,0,0,0,0)
    assert len(head)==128
    if four==b'DX10':head+=struct.pack('<5I',dxgi,3,0,1,alpha)
    dims=[(max(1,w>>i),max(1,h>>i)) for i in range(n)]
    assert all(len(payload)==len(range(0,mw,4))*len(range(0,mh,4))*block for payload,(mw,mh) in zip(levels,dims))
    offsets=[len(head)+sum(map(len,levels[:i])) for i in range(n)]
    return head+b''.join(levels),dims,offsets
def bc1(color):return struct.pack('<HHI',color,0,0)
def bc7white():
    # Mode 6, both RGBA endpoints 127 and both endpoint p-bits 1.
    # All selector bits 0 (anchor selector has three bits).
    bits=[(64,7)]+[(127,7)]*8+[(1,1)]*2+[(0,3)]+[(0,4)]*15
    at=0;n=0
    for v,k in bits:n|=v<<at;at+=k
    assert at==128
    return n.to_bytes(16,'little')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ffmpeg',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--tests',type=pathlib.Path,required=True);a=ap.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    red=bc1(0xf800);green=bc1(0x07e0);blue=bc1(0x001f);white=bc1(0xffff)
    # Four visible edge-cropped blocks, then two distinct tiny mip blocks.
    rgb=[(255,0,0,255),(0,255,0,255),(0,0,255,255),(255,255,255,255)]
    odd=b''.join((red,green,blue,white))
    expected=bytes(v for y in range(5) for x in range(7) for v in rgb[(y//4)*2+x//4])
    specs=[('LegacyBc1',b'DXT1',7,5,[odd,blue,green],8,0,-1,expected,0),
           ('LegacyBc2',b'DXT3',4,4,[b'\x88'*8+red],16,0,-1,bytes((255,0,0,136))*16,1),
           ('LegacyBc3',b'DXT5',4,4,[bytes((128,0))+b'\0'*6+green],16,0,-1,bytes((0,255,0,128))*16,0),
           ('Dx10Bc7',b'DX10',4,4,[bc7white()],16,98,1,bytes((255,255,255,255))*16,0)]
    # Exact typed metadata and opaque payload only for these remaining formats.
    for fmt in (71,72,74,75,77,78,80,81,83,84,99):
        block=8 if fmt in (71,72,80,81) else 16
        payload=bytes((fmt+j)%256 for j in range(block))
        specs.append((f'Dxgi{fmt}',b'DX10',1,1,[payload],block,fmt,fmt%5,None,0))
    text='import "../src/Image.wang" as Image;\n'
    rows=[];wires={}
    for name,four,w,h,levels,block,dxgi,alpha,expected,one_count in specs:
        raw,dims,offsets=wire(four,w,h,levels,block,dxgi,max(0,alpha),one_count);wires[name]=raw
        meta=dict(name=name,wire_bytes=len(raw),wire_sha256=sha(raw),fourcc=four.decode(),dxgi=dxgi,alpha=alpha,mips=[])
        text+=f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");'
        for i,(payload,(mw,mh),offset) in enumerate(zip(levels,dims,offsets)):
            meta['mips'].append(dict(w=mw,h=mh,offset=offset,length=len(payload),sha256=sha(payload)))
            text+=f'const m{i}=Image.InspectDds(raw,{i},{len(raw)},{len(levels)});Assert(m{i}.Ok);AssertEq(m{i}.Data.Len(),0);AssertEq(m{i}.Width,{w});AssertEq(m{i}.Height,{h});AssertEq(m{i}.MipLevels,{len(levels)});AssertEq(m{i}.MipIndex,{i});AssertEq(m{i}.MipWidth,{mw});AssertEq(m{i}.MipHeight,{mh});AssertEq(m{i}.Offset,{offset});AssertEq(m{i}.Length,{len(payload)});AssertEq(m{i}.FourCc,{number(four)});AssertEq(m{i}.DxgiFormat,{dxgi});AssertEq(m{i}.AlphaMode,{alpha});AssertEq(m{i}.BlockBytes,{block});'
            text+=f'const r{i}=Image.ReadDdsMip(raw,{i},{len(raw)},{len(levels)},{len(payload)});Assert(r{i}.Ok);AssertEq(Crypto.HexEncode(r{i}.Data),"{payload.hex()}");AssertEq(r{i}.Offset,{offset});'
        text+=f'raw[{offsets[0]}]=255;AssertEq(Crypto.HexEncode(r0.Data),"{levels[0].hex()}");}}\n'
        if expected is not None:
            with Image.open(io.BytesIO(raw)) as im:
                pillow=im.convert('RGBA').tobytes();assert im.size==(w,h);assert pillow==expected,(name,pillow.hex(),expected.hex())
            with tempfile.TemporaryDirectory(prefix='dds-reference-') as tmp:
                path=pathlib.Path(tmp)/'tiny.dds';path.write_bytes(raw)
                p=subprocess.run([str(a.ffmpeg),'-v','error','-threads','1','-i',str(path),'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','-'],capture_output=True,timeout=8)
            meta['preview']=dict(expected_sha256=sha(expected),pillow_exact=True,pillow_bytes=len(pillow),ffmpeg_exit=p.returncode,ffmpeg_bytes=len(p.stdout),ffmpeg_sha256=sha(p.stdout),ffmpeg_exact=p.returncode==0 and p.stdout==expected,ffmpeg_error=p.stderr.decode(errors='replace').replace(str(path),'tiny.dds'))
        rows.append(meta)
    def mutate(raw,p,v):return raw[:p]+u32(v)+raw[p+4:]
    old=wires['LegacyBc1'];dx=wires['Dx10Bc7']
    bad=[b'',old[:127],old[:-1],old+b'\0',dx[:147],dx[:-1],dx+b'\0']
    for p,v in [(0,0),(4,123),(8,0x21007),(12,0),(16,8193),(20,31),(24,1),(28,0),(28,4),(28,15),(32,1),(76,31),(80,0x44),(84,number(b'DXT2')),(84,number(b'DXT4')),(84,number(b'ATI2')),(88,32),(92,1),(96,1),(100,1),(104,1),(108,0x1000),(112,0x200),(116,1),(120,1),(124,1)]:
        bad.append(mutate(old,p,v))
    for p,v in [(128,70),(128,73),(128,76),(128,79),(128,82),(128,94),(128,97),(128,100),(132,2),(132,4),(136,4),(140,0),(140,2),(144,5),(144,8),(144,0xffffffff)]:
        bad.append(mutate(dx,p,v))
    # Correct top header, but one extra 1x1 level (with real payload) is illegal.
    over=mutate(old,28,4)+blue;bad.append(over)
    # Virtual maximum header only: no large payload fabricated.
    virtual=mutate(mutate(mutate(dx[:148],12,8192),16,8192),20,67108864)
    bad.append(virtual)
    text+='fn Refuse(raw:bytes){const r=Image.ReadDdsMip(raw,0,67108864,14,67108864);Assert(!r.Ok);AssertEq(r.Data.Len(),0);const m=Image.InspectDds(raw,0,67108864,14);Assert(!m.Ok);AssertEq(m.Data.Len(),0);}\n'
    text+='@Test fn Refusals(){'+''.join(f'Refuse(Crypto.HexDecodeBytes("{b.hex()}"));' for b in bad)+'}\n'
    text+=f'@Test fn LimitsAndRetry(){{const raw=Crypto.HexDecodeBytes("{old.hex()}");Assert(!Image.InspectDds(raw,-1,{len(old)},3).Ok);Assert(!Image.InspectDds(raw,3,{len(old)},3).Ok);Assert(!Image.InspectDds(raw,0,{len(old)-1},3).Ok);Assert(!Image.InspectDds(raw,0,{len(old)},2).Ok);Assert(!Image.ReadDdsMip(raw,0,{len(old)},3,31).Ok);Assert(!Image.ReadDdsMip(raw,2,{len(old)},3,0).Ok);Assert(!Image.ReadDdsMip(raw,2,{len(old)},3,67108865).Ok);Assert(!Image.InspectDds(raw,0,67108865,3).Ok);Assert(!Image.InspectDds(raw,0,{len(old)},15).Ok);const r=Image.ReadDdsMip(raw,2,{len(old)},3,8);Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"{green.hex()}");}}\n'
    a.tests.write_text(text);a.output.write_text(json.dumps(dict(cases=rows,negative_count=len(bad),virtual_header_only=True,pillow_version=pillow_version),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
