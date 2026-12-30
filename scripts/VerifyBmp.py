#!/usr/bin/env python3
"""Independent exact BMP fixture oracle. Optional real FFmpeg decoder is test-only."""
import argparse, hashlib, json, pathlib, struct, subprocess
W,H=7,5
RGBA=bytes(v for y in range(H) for x in range(W) for v in ((17+29*x+11*y)%256,(39+7*x+37*y)%256,(101+13*x+23*y)%256,[0,64,128,255][(x+y)%4]))
MATTE=(32,64,96)
RGB=bytes(v for i in range(0,len(RGBA),4) for v in tuple((RGBA[i+j]*RGBA[i+3]+MATTE[j]*(255-RGBA[i+3])+127)//255 for j in range(3))+(255,))
def canonical(alpha,top):
    step=4 if alpha else 3;stride=(W*step+3)&~3;dib=108 if alpha else 40;off=14+dib;total=off+stride*H
    out=struct.pack('<2sIHHI',b'BM',total,0,0,off)+struct.pack('<IiiHHIIiiII',dib,W,-H if top else H,1,step*8,3 if alpha else 0,stride*H,0,0,0,0)
    if alpha:out+=struct.pack('<IIIII',0xff0000,0xff00,0xff,0xff000000,0x73524742)+bytes(48)
    pixels=RGBA if alpha else RGB
    for y in (range(H) if top else reversed(range(H))):
        row=b''.join(bytes((pixels[i+2],pixels[i+1],pixels[i],pixels[i+3]) if alpha else (pixels[i+2],pixels[i+1],pixels[i])) for i in range(y*W*4,(y+1)*W*4,4));out+=row+bytes(stride-len(row))
    assert len(out)==total;return out
p=argparse.ArgumentParser();p.add_argument('stdout',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args()
raw=a.stdout.read_bytes();assert len(raw)<8192;lines=raw.decode('ascii').splitlines();assert len(lines)==4
inputs={}
for line in lines:
    k,v=line.split('=',1);assert k not in inputs;inputs[k]=bytes.fromhex(v)
expected={'rgbBottom':(False,False),'rgbTop':(False,True),'rgbaBottom':(True,False),'rgbaTop':(True,True)};assert inputs.keys()==expected.keys()
rows=[]
for name,(alpha,top) in expected.items():
    data=inputs[name];assert data==canonical(alpha,top),name
    pixels=RGBA if alpha else RGB
    if a.ffmpeg:
        exe=a.ffmpeg.resolve(strict=True);assert exe.is_file()
        # Input and output exclusively pipe-bound, synthetic fixture only.
        q=subprocess.run([str(exe),'-v','error','-f','image2pipe','-c:v','bmp','-i','pipe:0','-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],input=data,capture_output=True,check=True,timeout=10)
        assert not q.stderr and q.stdout==pixels,(name,len(q.stdout),len(pixels))
    rows.append(dict(name=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),rgba_sha256=hashlib.sha256(pixels).hexdigest()))
print(json.dumps(dict(format='wang-image-bmp-interop/1',width=W,height=H,independent_exact_bytes=True,decoder_ffmpeg=bool(a.ffmpeg),fixtures=rows),sort_keys=True))
