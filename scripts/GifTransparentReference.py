#!/usr/bin/env python3
"""Independent full-canvas binary-transparent GIF89a disposal2 reference."""
import argparse,pathlib,hashlib,json,tempfile,subprocess,io
from GifEncodeReference import make,rgba

def transparent(w,h,palette,frames,loop,index):
    # Reuse independent existing indexed reference's exact LZW bytes. Parse
    # container extents to replace only explicit transparency metadata.
    original,_=make(w,h,palette,frames,loop);out=bytearray(original);out[11]=index;at=13+len(palette)+19
    for i,_ in enumerate(frames):
        assert out[at:at+4]==b'\x21\xf9\x04\x04' and out[at+7]==0 and out[at+8]==44;out[at+3]=9;out[at+6]=index
        at+=19
        while True:
            n=out[at];at+=1
            if n==0:break
            at+=n
    assert at==len(out)-1 and out[at]==59;return bytes(out)
def expected(palette,indices,index,opaque_background=False):
    return b''.join((b'\0\0\0'+bytes([255 if opaque_background else 0])) if x==index else palette[x*3:x*3+3]+b'\xff' for x in indices)
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);a=p.parse_args();from PIL import Image
    # Index0 is opaque black and index2 is transparent black, so alpha must
    # follow explicit index identity rather than RGB matching.
    palette=bytes.fromhex('000000ff000000000000ff00');frames=[(bytes([0,1,2,3,0,2]),10),(bytes([2,2,3,1,2,0]),3),(bytes([2,2,2,2,2,2]),7)];index=2
    wire=transparent(3,2,palette,frames,2,index);size=len(wire);refs=[expected(palette,x[0],index) for x in frames]
    lines=['import "../src/Image.wang" as Image;'];lines.append(f'@Test fn ExactTransparentTimeline(){{const palette=Crypto.HexDecodeBytes("{palette.hex()}");const a=Image.NewGifTransparentIndexedWriter(3,2,3,2,palette,2,{size},10000);Assert(a.Ready());palette[0]=255;')
    for i,(raw,delay) in enumerate(frames):lines.append(f'const p{i}=Crypto.HexDecodeBytes("{raw.hex()}");Assert(a.Append(p{i},{delay}));p{i}[0]=1;AssertEq(a.Appended(),{i+1});')
    lines.append(f'const e=a.Finish();Assert(e.Ok&&!a.Ready());AssertEq(e.Width,3);AssertEq(e.Height,2);AssertEq(e.FrameCount,3);AssertEq(e.LoopCount,2);AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");const d=Image.NewGifAnimation(e.Data,6,{size},10000,3,0);Assert(d.Ready());')
    at=0
    for i,(_,delay) in enumerate(frames):lines.append(f'const f{i}=d.Next();Assert(f{i}.Ok&&!f{i}.Done);AssertEq(f{i}.Index,{i});AssertEq(f{i}.DelayCs,{delay});AssertEq(f{i}.StartCs,{at});AssertEq(f{i}.LoopCount,2);AssertEq(Crypto.HexEncode(f{i}.Data),"{refs[i].hex()}");');at+=delay
    lines.append(f'Assert(d.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{refs[0].hex()}");a.Cancel();AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");const opaque=Image.NewGifAnimation(e.Data,6,{size},10000,3,1);const b=opaque.Next();Assert(b.Ok);AssertEq(Crypto.HexEncode(b.Data),"{expected(palette,frames[0][0],index,True).hex()}");}}')
    lines.append(f'@Test fn CanonicalPaletteAndRetry(){{const p=Crypto.HexDecodeBytes("{palette.hex()}");const a=Image.NewGifTransparentIndexedWriter(3,2,3,2,p,2,{size},10000);const f=Crypto.HexDecodeBytes("{frames[0][0].hex()}");Assert(a.Ready());AssertEq(Image.NewGifTransparentIndexedWriter(3,2,3,2,p,-1,{size},10000).Error(),"TransparentIndex");AssertEq(Image.NewGifTransparentIndexedWriter(3,2,3,2,p,4,{size},10000).Error(),"TransparentIndex");AssertEq(Image.NewGifTransparentIndexedWriter(3,2,3,2,p,1,{size},10000).Error(),"TransparentColor");Assert(!a.Append(f,-1));Assert(!a.Append(f.Slice(0,5),1));Assert(!a.Append(Crypto.HexDecodeBytes("000102030104"),1));AssertEq(a.Appended(),0);AssertEq(a.Finish().Error,"IncompleteFrames");Assert(a.Append(f,10));a.Cancel();Assert(!a.Ready()&&!a.Append(f,1));AssertEq(a.Finish().Data.Len(),0);const b=Image.NewGifTransparentIndexedWriter(3,2,3,2,p,2,{size-1},10000);Assert(b.Ready()&&b.Append(f,10));Assert(b.Append(Crypto.HexDecodeBytes("{frames[1][0].hex()}"),3));Assert(!b.Append(Crypto.HexDecodeBytes("{frames[2][0].hex()}"),7));AssertEq(b.Appended(),2);Assert(!b.Finish().Ok);}}')
    two_palette=bytes.fromhex('000000ff0000');two_frames=[(bytes([0,0]),0),(bytes([1,0]),65535)];two_wire=transparent(2,1,two_palette,two_frames,65535,0)
    lines.append(f'@Test fn TwoColorAndMaximumDelay(){{const p=Crypto.HexDecodeBytes("{two_palette.hex()}");const a=Image.NewGifTransparentIndexedWriter(2,1,2,65535,p,0,{len(two_wire)},10000);Assert(a.Ready());Assert(a.Append(Crypto.HexDecodeBytes("0000"),0));Assert(a.Append(Crypto.HexDecodeBytes("0100"),65535));const e=a.Finish();Assert(e.Ok);AssertEq(Crypto.HexEncode(e.Data),"{two_wire.hex()}");const d=Image.NewGifAnimation(e.Data,2,{len(two_wire)},10000,2,0);const first=d.Next();Assert(first.Ok&&first.DelayCs==0&&first.LoopCount==65535);AssertEq(Crypto.HexEncode(first.Data),"0000000000000000");const last=d.Next();Assert(last.Ok&&last.DelayCs==65535);AssertEq(Crypto.HexEncode(last.Data),"ff0000ff00000000");Assert(d.Next().Done);}}')
    with Image.open(io.BytesIO(wire)) as im:
        assert im.n_frames==3 and im.info['loop']==2;actual=[]
        for i in range(im.n_frames):im.seek(i);actual.append(im.convert('RGBA').tobytes())
    with tempfile.TemporaryDirectory() as tmp:
        f=pathlib.Path(tmp)/'transparent.gif';f.write_bytes(wire);raw=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(f),'-fps_mode','passthrough','-frames:v','3','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
    def visible(a,b):return len(a)==len(b) and all(x==y for i,(x,y) in enumerate(zip(a,b)) if i%4==3 or b[i//4*4+3]!=0)
    assert all(visible(x,y) for x,y in zip(actual,refs)) and visible(raw,b''.join(refs));a.test.write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(bytes=size,sha256=hashlib.sha256(wire).hexdigest(),rgba_sha256=hashlib.sha256(b''.join(refs)).hexdigest(),pillow_visible_alpha_exact=True,ffmpeg_visible_alpha_exact=True,pillow_complete_exact=actual==refs,ffmpeg_complete_exact=raw==b''.join(refs),pillow_hidden_differences=sum(x!=y for x,y in zip(b''.join(actual),b''.join(refs))),ffmpeg_hidden_differences=sum(x!=y for x,y in zip(raw,b''.join(refs)))),sort_keys=True))
if __name__=='__main__':main()
