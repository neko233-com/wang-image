#!/usr/bin/env python3
"""Original tiny PSD v1 stored merged composite fixtures, no runtime codec."""
import argparse,hashlib,io,json,pathlib,struct,subprocess,tempfile
from PIL import Image
sha=lambda b:hashlib.sha256(b).hexdigest()
u16=lambda n:struct.pack('>H',n)
u32=lambda n:struct.pack('>I',n)
def section(b):return u32(len(b))+b
# Structurally valid unknown image-resource payload and empty layer-info/global-mask sections.
RESOURCE=b'8BIM'+u16(4001)+b'\0\0'+u32(2)+b'ab'
LAYER=u32(0)+u32(0)
def header(w,h,channels,resource=b'',layer=b''):
    return struct.pack('>4sH6sHIIHH',b'8BPS',1,b'\0'*6,channels,h,w,8,1 if channels==1 else 3)+section(b'')+section(resource)+section(layer)
def pixels(planes):
    return b''.join(bytes((a,a,a,255) if len(planes)==1 else (a,b,c,255)) for a,b,c in zip(planes[0],planes[-1] if len(planes)==1 else planes[1],planes[-1]))
def unpack_row(packet):
    out=bytearray();i=0
    while i<len(packet):
        v=struct.unpack('b',packet[i:i+1])[0];i+=1
        if v>=0:
            n=v+1;assert i+n<=len(packet);out+=packet[i:i+n];i+=n
        elif v!=-128:
            assert i<len(packet);out+=packet[i:i+1]*(1-v);i+=1
    return bytes(out)
def raw(w,h,planes,resource=b'',layer=b''):
    assert all(len(p)==w*h for p in planes)
    return header(w,h,len(planes),resource,layer)+u16(0)+b''.join(planes),pixels(planes)
def packed(w,h,channels,rows,resource=b'',layer=b''):
    r=[unpack_row(x) for x in rows];assert len(r)==channels*h and all(len(x)==w for x in r)
    planes=[b''.join(r[i*h:(i+1)*h]) for i in range(channels)]
    return header(w,h,channels,resource,layer)+u16(1)+b''.join(u16(len(x)) for x in rows)+b''.join(rows),pixels(planes)
def lit(x):assert 1<=len(x)<=128;return bytes([len(x)-1])+x
def repeat(n,v):assert 2<=n<=128;return bytes([257-n,v])
def bad_call(v,p=4194304,c=33554432):
    return f'Bad(Crypto.HexDecodeBytes("{v.hex()}"),{p},{c});'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ffmpeg',required=True,type=pathlib.Path);ap.add_argument('--output',required=True,type=pathlib.Path);ap.add_argument('--tests',required=True,type=pathlib.Path);a=ap.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    rgb=(bytes([0,12,255,17,17,17]),bytes([99,2,77,3,3,3]),bytes([255,4,16,88,88,88]))
    rgbrows=[lit(p[:3]) for p in rgb]
    # Planar rather than interleaved row ordering.
    rgbrows=[q for p in rgb for q in (lit(p[:3]),repeat(3,p[3]))]
    gray=bytes([0,0,13,255,99,99,99,7])
    cases=[
        ('RgbRaw',3,2,3,0,*raw(3,2,rgb,RESOURCE,LAYER)),
        ('RgbRle',3,2,3,1,*packed(3,2,3,rgbrows,RESOURCE,LAYER)),
        ('GrayRaw',4,2,1,0,*raw(4,2,(gray,))),
        ('GrayRle',4,2,1,1,*packed(4,2,1,[repeat(2,0)+lit(bytes([13,255])),repeat(3,99)+lit(b'\x07')])),
        ('Boundary',129,2,1,1,*packed(129,2,1,[lit(bytes(range(128)))+lit(b'\xff'),repeat(128,42)+lit(b'\x07')])),
        ('Noop',4,1,1,1,*packed(4,1,1,[b'\x80'+repeat(2,0)+b'\x80'+lit(b'\xfa\xff')+b'\x80'])),
    ]
    results=[]
    for name,w,h,c,compression,wire,expected in cases:
        with Image.open(io.BytesIO(wire)) as im:
            actual=im.convert('RGBA').tobytes();assert im.size==(w,h) and actual==expected,(name,actual.hex(),expected.hex())
        with tempfile.TemporaryDirectory(prefix='wang-psd-reference-') as d:
            p=pathlib.Path(d)/'tiny.psd';p.write_bytes(wire)
            r=subprocess.run([str(a.ffmpeg),'-v','error','-noautorotate','-i',str(p),'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','-'],capture_output=True,timeout=8)
        # FFmpeg support is independently reported, not a substituted pixel oracle.
        results.append(dict(name=name,width=w,height=h,channels=c,compression=compression,bytes=len(wire),wire_sha256=sha(wire),rgba_sha256=sha(expected),pillow_exact=True,ffmpeg_exit=r.returncode,ffmpeg_bytes=len(r.stdout),ffmpeg_sha256=sha(r.stdout),ffmpeg_exact=r.returncode==0 and r.stdout==expected,ffmpeg_error=r.stderr.decode(errors='replace').replace(str(p),'tiny.psd')))
    test='import "../src/Image.wang" as Image;\n'
    test+='fn Bad(data:bytes,p:int64,c:int32){const r=Image.DecodePsdCompositeRgba8(data,p,c);Assert(!r.Ok);AssertEq(r.Data.Len(),0);AssertEq(r.Width,0);AssertEq(r.Height,0);}\n'
    for name,w,h,c,compression,wire,expected in cases:
        test+=f'@Test fn {name}(){{const r=Image.DecodePsdCompositeRgba8(Crypto.HexDecodeBytes("{wire.hex()}"),{w*h},{len(wire)});Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.Channels,{c});AssertEq(r.Compression,{compression});AssertEq(Crypto.HexEncode(r.Data),"{expected.hex()}");}}\n'
    wire=cases[0][-2];rle=cases[1][-2];simple=cases[3][-2];n=40
    def change(b,p,v):return b[:p]+v+b[p+len(v):]
    negatives=[b'',wire[:-1],wire+b'\0',change(wire,0,b'7'),change(wire,4,u16(2)),change(wire,6,b'\1'),change(wire,12,u16(4)),change(wire,24,u16(4)),change(wire,22,u16(16)),change(wire,18,u32(0)),change(wire,18,u32(0xffffffff)),change(wire,26,u32(1)),change(wire,30,u32(0xffffffff)),change(wire,34+len(RESOURCE),u32(0xffffffff)),change(wire,38+len(RESOURCE)+len(LAYER),u16(2)),rle[:-1],rle+b'\x80',change(simple,n,u16(0)),change(simple,n,u16(65535)),simple[:n+2],change(simple,n+4,b'\xfb'),change(simple,n+4,b'\x7f'),change(simple,n+4,b'\x80')]
    test+='@Test fn Reject(){'+''.join(bad_call(v) for v in negatives)+bad_call(wire,5)+bad_call(wire,6,len(wire)-1)+bad_call(wire,0)+bad_call(wire,4194305)+bad_call(wire,6,33554433)+'}\n'
    test+=f'@Test fn Detached(){{var raw=Crypto.HexDecodeBytes("{wire.hex()}");const r=Image.DecodePsdCompositeRgba8(raw,6,{len(wire)});Assert(r.Ok);raw[0]=0;AssertEq(Crypto.HexEncode(r.Data),"{cases[0][-1].hex()}");Assert(!Image.DecodePsdCompositeRgba8(raw,6,{len(wire)}).Ok);}}\n'
    a.tests.write_text(test);a.output.write_text(json.dumps(dict(fixtures=results,negative_count=len(negatives)+5,scope='Independent tiny stored merged composites, opaque metadata sections skipped; no layer rendering or general parity.'),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
