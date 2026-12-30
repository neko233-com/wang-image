#!/usr/bin/env python3
"""Independent bounded 7x5 truecolor oracle. FFmpeg optional maintainer-only."""
import argparse, hashlib, json, pathlib, struct, subprocess, tempfile

def sha(b): return hashlib.sha256(b).hexdigest()

def pixel(x,y):
    if x<3: return (50+10*y,84,107,128 if y%2 else 0)
    return ((17+29*x+11*y)%256,(39+7*x+37*y)%256,(101+13*x+23*y)%256,((x+y)%4)*64 if (x+y)%4<3 else 255)

def expected(alpha):
    b=bytearray()
    for y in range(5):
        for x in range(7):
            r,g,bl,a=pixel(x,y)
            if not alpha:
                r,g,bl=[(c*a+m*(255-a)+127)//255 for c,m in zip((r,g,bl),(32,64,96))]
                a=255
            b.extend((r,g,bl,a))
    return bytes(b)

def decode(data):
    did,cmap,typ,origin,length,depth,x,y,w,h,bits,desc=struct.unpack_from('<BBBHHBHHHHBB',data)
    assert (did,cmap,origin,length,depth,x,y,w,h)==(0,0,0,0,0,0,0,7,5)
    assert (typ,bits,desc) in [(2,32,40),(10,32,24),(10,24,48),(2,24,0)]
    stride=bits//8; at=18; pixels=[]; packets=0
    while len(pixels)<35:
        count=1; repeat=False
        if typ==10:
            head=data[at];at+=1;count=(head&127)+1;repeat=bool(head&128);packets+=1
        assert len(pixels)+count<=35
        for i in range(count):
            p=at+(0 if repeat else i*stride)
            blue,green,red=data[p:p+3]
            pixels.append(bytes((red,green,blue,data[p+3] if bits==32 else 255)))
        at+=stride*(1 if repeat else count)
    assert data[at:]==b'\0'*8+b'TRUEVISION-XFILE.\0'
    rows=[pixels[i:i+7] for i in range(0,35,7)]
    if not desc&32: rows.reverse()
    if desc&16: rows=[r[::-1] for r in rows]
    return b''.join(p for r in rows for p in r),typ,bits,desc,packets

def main():
    p=argparse.ArgumentParser();p.add_argument('fixture',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args()
    raws=[bytes.fromhex(s) for s in a.fixture.read_text().splitlines()];assert len(raws)==4
    result=[]
    with tempfile.TemporaryDirectory() as d:
        for i,raw in enumerate(raws):
            data,typ,bits,desc,packets=decode(raw); exp=expected(bits==32);assert data==exp,(i,'independent decode mismatch')
            f=pathlib.Path(d)/f'{i}.tga';f.write_bytes(raw)
            ff=None
            if a.ffmpeg:
                decoded=subprocess.check_output([str(a.ffmpeg),'-v','error','-i',str(f),'-f','rawvideo','-pix_fmt','rgba','-frames:v','1','pipe:1'],timeout=5)
                assert decoded==exp,(i,'FFmpeg decode mismatch')
                ff=True
            result.append(dict(bytes=len(raw),sha256=sha(raw),rgba_sha256=sha(data),type=typ,bits=bits,descriptor=desc,packets=packets,ffmpeg=ff))
    print(json.dumps(dict(format='wang-image-tga-interop/1',width=7,height=5,fixtures=result),sort_keys=True))
if __name__=='__main__': main()
