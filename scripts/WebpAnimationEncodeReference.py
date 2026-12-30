#!/usr/bin/env python3
"""Independent RFC9649 literal-only VP8L/ANMF wire and real pixel oracle."""
import argparse,hashlib,json,pathlib,struct,subprocess,tempfile,io

def chunk(tag,payload):return tag+struct.pack('<I',len(payload))+payload+(b'\0' if len(payload)%2 else b'')
def riff(chunks):return b'RIFF'+struct.pack('<I',len(chunks)+4)+b'WEBP'+chunks
def u24(v):return v.to_bytes(3,'little')
def still(w,h,raw):
    # Independent list-of-bits canonical full literal alphabet. Prefix-tree
    # length-code order per RFC; emit each literal's canonical depth8 MSB first.
    bits=[]
    def field(v,n):bits.extend((v>>i)&1 for i in range(n))
    field(0,3)
    for green in (True,False,False,False):
        field(0,1);field(8,4)
        for i in range(12):field(int(i in (2,11)),3)
        field(0,1);bits.extend([1]*256)
        if green:bits.extend([0]*24)
    field(1,4);assert len(bits)==1223
    for p in range(0,len(raw),4):
        for c in (1,0,2,3):bits.extend((raw[p+c]>>i)&1 for i in range(7,-1,-1))
    payload=bytes([47])+struct.pack('<I',w-1+(h-1)*16384+(1<<28 if any(raw[i]!=255 for i in range(3,len(raw),4)) else 0))+bytes(sum(v<<i for i,v in enumerate(bits[at:at+8])) for at in range(0,len(bits),8))
    assert len(payload)==158+4*w*h;return riff(chunk(b'VP8L',payload))
def make(w,h,frames,bg,loop):
    alpha=any(p[i]!=255 for p,_ in frames for i in range(3,len(p),4));out=chunk(b'VP8X',bytes([18 if alpha else 2,0,0,0])+u24(w-1)+u24(h-1));r,g,b,a=bg;out+=chunk(b'ANIM',bytes([b,g,r,a])+struct.pack('<H',loop));stills=[]
    for raw,duration in frames:
        s=still(w,h,raw);stills.append(s);out+=chunk(b'ANMF',bytes(6)+u24(w-1)+u24(h-1)+u24(duration)+b'\x02'+s[12:])
    return riff(out),stills

def chunk_spans(wire):
    assert wire[:4]==b'RIFF' and wire[8:12]==b'WEBP' and struct.unpack_from('<I',wire,4)[0]==len(wire)-8
    at=12;rows=[]
    while at<len(wire):
        n=struct.unpack_from('<I',wire,at+4)[0];p=wire[at+8:at+8+n];assert len(p)==n
        if n%2:assert wire[at+8+n]==0
        rows.append((wire[at:at+4],p));at+=8+n+n%2
    assert at==len(wire);return rows

def sha(v):return hashlib.sha256(v).hexdigest()
def main():
    q=argparse.ArgumentParser();q.add_argument('--test',type=pathlib.Path,required=True);q.add_argument('--ffmpeg',type=pathlib.Path,required=True);q.add_argument('--webpmux',type=pathlib.Path,required=True);a=q.parse_args();from PIL import Image
    frames=[(bytes.fromhex('ff0000ff112233ff00ff00ff123456ffabcdefffffffffff'),100),(bytes.fromhex('01020300ff8000ff0000ffffaa55ccffffff0080deadbe00'),30),(bytes.fromhex('000000ff11223300102030ffabcdef7f01020304ffffffff'),70)]
    w,h=3,2;assert all(len(p)==w*h*4 for p,_ in frames);bg=(17,34,51,64);wire,stills=make(w,h,frames,bg,2);size=len(wire);still_size=len(stills[0]);work=3*(w*h*4+2*still_size)+2*size
    rows=chunk_spans(wire);assert rows[0][0]==b'VP8X' and rows[0][1][0]==18 and rows[1]==(b'ANIM',bytes([51,34,17,64,2,0])) and len(rows)==5
    for i,(tag,p) in enumerate(rows[2:]):assert tag==b'ANMF' and p[:16]==bytes(6)+u24(w-1)+u24(h-1)+u24(frames[i][1])+b'\x02' and p[16:]==stills[i][12:]
    lines=['import "../src/Image.wang" as Image;'];lines.append(f'@Test fn ExactWireAndPixels(){{const bg=Crypto.HexDecodeBytes("11223340");const a=Image.NewWebpAnimationWriter(3,2,3,2,bg,6,{size},{work});Assert(a.Ready());bg[0]=0;')
    for i,(pixels,duration) in enumerate(frames):
        lines.append(f'const p{i}=Crypto.HexDecodeBytes("{pixels.hex()}");const s{i}=Image.EncodeWebpLosslessRgba8(p{i},3,2,6,{still_size});Assert(s{i}.Ok);AssertEq(Crypto.HexEncode(s{i}.Data),"{stills[i].hex()}");Assert(a.Append(p{i},{duration}));p{i}[0]=0;AssertEq(a.Appended(),{i+1});')
    lines.append(f'const e=a.Finish();Assert(e.Ok&&!a.Ready()&&e.HasAlpha);AssertEq(e.Width,3);AssertEq(e.Height,2);AssertEq(e.FrameCount,3);AssertEq(e.LoopCount,2);AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");Assert(!a.Finish().Ok);const d=Image.NewWebpAnimation(e.Data,6,{size},3,1000000,4000000,0);Assert(d.Ready());')
    at=0
    for i,(pixels,duration) in enumerate(frames):lines.append(f'const f{i}=d.Next();Assert(f{i}.Ok&&!f{i}.Done&&f{i}.AlphaDeclared);AssertEq(f{i}.Index,{i});AssertEq(f{i}.DurationMs,{duration});AssertEq(f{i}.StartMs,{at});AssertEq(f{i}.LoopCount,2);AssertEq(Crypto.HexEncode(f{i}.BackgroundRgba),"11223340");AssertEq(Crypto.HexEncode(f{i}.Data),"{pixels.hex()}");');at+=duration
    lines.append(f'Assert(d.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{frames[0][0].hex()}");a.Cancel();AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");}}')
    # All opaque frame with nonopaque ANIM metadata is independent of frame
    # alpha declaration. Full SOURCE means background doesn't change pixels.
    op=bytes.fromhex('010203ff');single,ss=make(1,1,[(op,16777215)],bg,65535);assert single[20]==2
    lines.append(f'@Test fn OpaqueMetadataAndMaximumDelay(){{const a=Image.NewWebpAnimationWriter(1,1,1,65535,Crypto.HexDecodeBytes("11223340"),1,{len(single)},10000);Assert(a.Ready());Assert(a.Append(Crypto.HexDecodeBytes("{op.hex()}"),16777215));const e=a.Finish();Assert(e.Ok&&!e.HasAlpha);AssertEq(Crypto.HexEncode(e.Data),"{single.hex()}");const d=Image.NewWebpAnimation(e.Data,1,{len(single)},1,1000000,2000000,1);const f=d.Next();Assert(f.Ok&&!f.AlphaDeclared);AssertEq(f.DurationMs,16777215);AssertEq(f.LoopCount,65535);AssertEq(Crypto.HexEncode(f.BackgroundRgba),"11223340");AssertEq(Crypto.HexEncode(f.Data),"010203ff");Assert(d.Next().Done);}}')
    lines.append(f'@Test fn ExactLimitsAndRetryCancel(){{const bg=Crypto.HexDecodeBytes("11223340");AssertEq(Image.NewWebpAnimationWriter(3,2,3,2,bg,6,{size-1},{work}).Error(),"OutputLimit");AssertEq(Image.NewWebpAnimationWriter(3,2,3,2,bg,6,{size},{work-1}).Error(),"WorkLimit");AssertEq(Image.NewWebpAnimationWriter(3,2,3,2,bg,5,{size},{work}).Error(),"PixelLimit");Assert(!Image.NewWebpAnimationWriter(3,2,257,2,bg,6,{size},{work}).Ready());Assert(!Image.NewWebpAnimationWriter(3,2,3,65536,bg,6,{size},{work}).Ready());Assert(!Image.NewWebpAnimationWriter(3,2,3,2,bg.Slice(0,3),6,{size},{work}).Ready());const a=Image.NewWebpAnimationWriter(3,2,3,2,bg,6,{size},{work});const p=Crypto.HexDecodeBytes("{frames[0][0].hex()}");Assert(!a.Append(p,-1));Assert(!a.Append(p,16777216));Assert(!a.Append(p.Slice(0,23),1));AssertEq(a.Appended(),0);AssertEq(a.Finish().Error,"IncompleteFrames");Assert(a.Ready()&&a.Append(p,0));a.Cancel();Assert(!a.Ready()&&!a.Append(p,1));AssertEq(a.Finish().Data.Len(),0);}}')
    with tempfile.TemporaryDirectory() as t:
        d=pathlib.Path(t);path=d/'animation.webp';path.write_bytes(wire)
        with Image.open(io.BytesIO(wire)) as im:
            assert im.n_frames==3 and im.info['loop']==2
            for i,(pix,_) in enumerate(frames):im.seek(i);assert im.convert('RGBA').tobytes()==pix
        for i,(pix,_) in enumerate(frames):
            f=d/f'frame{i}.webp';subprocess.run([str(a.webpmux),'-get','frame',str(i+1),str(path),'-o',str(f)],capture_output=True,check=True,timeout=8)
            # webpmux extraction must retain sole nested VP8L bytes; exact
            # independent complete pixel decode including hidden alpha.
            assert dict(chunk_spans(f.read_bytes()))[b'VP8L']==dict(chunk_spans(stills[i]))[b'VP8L'];raw=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(f),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert raw==pix
    a.test.write_text('\n'.join(lines)+'\n');print(json.dumps(dict(bytes=size,sha256=sha(wire),still_bytes=still_size,frame_sha256=[sha(p) for p,_ in frames],opaque_bytes=len(single),opaque_sha256=sha(single),pillow_full_rgba_exact=True,webpmux_ffmpeg_nested_frames_exact=True,abstract_work=work),sort_keys=True))
if __name__=='__main__':main()
