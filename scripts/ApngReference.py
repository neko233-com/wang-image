#!/usr/bin/env python3
"""Independent synthetic APNG wire and straight-alpha integer compositor."""
import argparse,binascii,hashlib,json,pathlib,struct,subprocess,tempfile,zlib
def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',binascii.crc32(tag+data)&0xffffffff)
def pngraw(w,h,b):return zlib.compress(b''.join(b'\0'+b[y*w*4:(y+1)*w*4] for y in range(h)))
W,H=3,2
FRAMES=[(0,0,3,2,1,10,0,0,bytes.fromhex('0000ffff0102030000ff00ff112233ff445566ff778899ff')),(0,0,2,1,3,0,2,1,bytes.fromhex('ff000080abcdef00')),(1,1,1,1,0,7,1,0,bytes.fromhex('deadbe00')),(2,0,1,1,4,9,0,0,bytes.fromhex('010203ff'))]
def make(frames=FRAMES,count=None,loop=2,badseq=False,unknown=False,broken=False,excluded=False):
    s=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,6,0,0,0))+chunk(b'acTL',struct.pack('>II',len(frames) if count is None else count,loop))
    q=0
    if excluded:s+=chunk(b'IDAT',pngraw(W,H,FRAMES[0][-1]))
    for i,(x,y,w,h,num,den,dispose,blend,rgba) in enumerate(frames):
        s+=chunk(b'fcTL',struct.pack('>IIIIIHHBB',q,w,h,x,y,num,den,dispose,blend));q+=1
        compressed=pngraw(w,h,rgba)
        if broken and i==len(frames)-1:compressed=b'\x00'*len(compressed)
        parts=[compressed[:3],compressed[3:]]
        for part in parts:
            if i==0 and not excluded:s+=chunk(b'IDAT',part)
            else:s+=chunk(b'fdAT',struct.pack('>I',q+(1 if badseq and i==1 else 0))+part);q+=1
        if unknown and i==0:s+=chunk(b'tEXt',b'not supported')
    return s+chunk(b'IEND',b'')
def reference(frames):
    canvas=[(0,0,0,0)]*(W*H);out=[];prior=None
    for i,(x,y,w,h,num,den,dispose,blend,rgba) in enumerate(frames):
        if prior:
            px,py,pw,ph,pd,saved=prior
            if pd in (1,2):
                for j in range(ph):
                    for k in range(pw):canvas[(py+j)*W+px+k]=(0,0,0,0) if pd==1 else saved[j*pw+k]
        saved=[canvas[(y+j)*W+x+k] for j in range(h) for k in range(w)]
        for j in range(h):
            for k in range(w):
                p=(j*w+k)*4;src=tuple(rgba[p:p+4]);dst=canvas[(y+j)*W+x+k]
                if blend==0:mix=src
                elif src[3]==0:mix=dst
                else:
                    a,b=src[3],dst[3];alpha=a*255+b*(255-a)
                    mix=tuple((src[c]*a*255+dst[c]*b*(255-a)+alpha//2)//alpha for c in range(3))+((alpha+127)//255,)
                canvas[(y+j)*W+x+k]=mix
        out.append(bytes(c for p in canvas for c in p));prior=(x,y,w,h,1 if i==0 and dispose==2 else dispose,saved)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args();valid=make();expected=reference(FRAMES)
    lines=['import "../src/Apng.wang" as Apng;']
    call=lambda b:f'Apng.NewApngAnimation(Crypto.HexDecodeBytes("{b.hex()}"),6,8192,8,2000000,10000000)'
    lines.append('@Test fn Timeline(){const a='+call(valid)+';Assert(a.Ready());')
    for i,(frame,raw) in enumerate(zip(FRAMES,expected)):
        lines.append(f'const f{i}=a.Next();Assert(f{i}.Ok&&!f{i}.Done);AssertEq(f{i}.Index,{i});AssertEq(f{i}.Width,3);AssertEq(f{i}.Height,2);AssertEq(f{i}.DelayNumerator,{frame[4]});AssertEq(f{i}.DelayDenominator,{frame[5] or 100});AssertEq(f{i}.LoopCount,2);AssertEq(Crypto.HexEncode(f{i}.Data),"{raw.hex()}");')
    lines.append(f'Assert(a.Next().Done);Assert(a.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{expected[0].hex()}");a.Close();Assert(!a.Next().Ok);}}')
    # First PREVIOUS is treated as BACKGROUND; exact second frame sees transparent canvas.
    first=list(FRAMES);f=list(first[0]);f[6]=2;first[0]=tuple(f);first=first[:2];firstRaw=make(first);ref=reference(first)
    lines.append('@Test fn FirstPreviousAndEmptyDelay(){const a='+call(firstRaw)+';Assert(a.Ready());Assert(a.Next().Ok);const f=a.Next();Assert(f.Ok);AssertEq(Crypto.HexEncode(f.Data),"'+ref[1].hex()+'");AssertEq(f.DelayDenominator,100);Assert(a.Next().Done);}')
    crc=bytearray(valid);crc[29]^=1
    rect=list(FRAMES);f=list(rect[1]);f[0]=3;rect[1]=tuple(f)
    invalid=[('Crc',bytes(crc),'ChunkCrc'),('Sequence',make(badseq=True),'FdatOrderOrSequence'),('Rectangle',make(rect),'FrameRectangleOrMode'),('Count',make(count=5),'IendOrFrameCount'),('Unknown',make(unknown=True),'UnsupportedChunk'),('Excluded',make(excluded=True),'IdatOrder'),('Trailer',valid+b'\0','IendOrFrameCount')]
    for name,wire,code in invalid:
        spec=call(wire) if name!='Count' else call(wire).replace('10000000)', '11000000)')
        lines.append(f'@Test fn {name}(){{const a={spec};Assert(!a.Ready());AssertEq(a.Error(),"{code}");Assert(!a.Next().Ok);}}')
    broken=make(broken=True);lines.append(f'@Test fn LateRasterFailure(){{const a={call(broken)};Assert(a.Ready());const f=a.Next();Assert(f.Ok);Assert(a.Next().Ok);Assert(a.Next().Ok);Assert(!a.Next().Ok);Assert(!a.Next().Ok);AssertEq(Crypto.HexEncode(f.Data),"{expected[0].hex()}");}}')
    lines.append(f'@Test fn WorkAndDetachedSource(){{const raw=Crypto.HexDecodeBytes("{valid.hex()}");Assert(!Apng.NewApngAnimation(raw,5,8192,8,2000000,10000000).Ready());Assert(!Apng.NewApngAnimation(raw,6,8192,3,2000000,10000000).Ready());Assert(!Apng.NewApngAnimation(raw,6,8192,8,2000000,7999999).Ready());const a=Apng.NewApngAnimation(raw,6,8192,8,2000000,10000000);Assert(a.Ready());raw[0]=0;const f=a.Next();Assert(f.Ok);AssertEq(Crypto.HexEncode(f.Data),"{expected[0].hex()}");}}')
    if a.test:a.test.write_text('\n'.join(lines)+'\n')
    result=dict(bytes=len(valid),sha256=hashlib.sha256(valid).hexdigest(),reference_sha256=[hashlib.sha256(x).hexdigest() for x in expected])
    if a.ffmpeg:
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/'synthetic.apng';path.write_bytes(valid)
            actual=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(path),'-frames:v','4','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
            assert len(actual)==W*H*4*4;flat=b''.join(expected);assert all(actual[i]==flat[i] for i in range(len(flat)) if i%4==3 or flat[i//4*4+3]!=0)
            result['ffmpeg_visible_alpha_exact']=True;result['ffmpeg_raw_sha256']=hashlib.sha256(actual).hexdigest();result['hidden_exact']=actual==flat
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
