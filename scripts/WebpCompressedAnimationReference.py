#!/usr/bin/env python3
"""Independent tiny VP8L bitwire + full-canvas ANMF wire and decoder reference."""
import argparse,hashlib,importlib.util,io,json,pathlib,struct,subprocess,sys,tempfile
sys.dont_write_bytecode=True

def sha(x):return hashlib.sha256(x).hexdigest()
def load(name,expected):
    p=pathlib.Path(__file__).with_name(name+'.py');assert sha(p.read_bytes())==expected
    spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def u24(x):return x.to_bytes(3,'little')
def chunk(tag,p):return tag+struct.pack('<I',len(p))+p+(b'\0' if len(p)%2 else b'')
def mux(w,h,frames,bg,loop,still_encoder):
    alpha=any(p[i]!=255 for p,_ in frames for i in range(3,len(p),4));r,g,b,a=bg
    body=b'WEBP'+chunk(b'VP8X',bytes([18 if alpha else 2,0,0,0])+u24(w-1)+u24(h-1))+chunk(b'ANIM',bytes([b,g,r,a])+struct.pack('<H',loop));stills=[]
    for raw,duration in frames:
        s=still_encoder(w,h,raw);stills.append(s)
        body+=chunk(b'ANMF',bytes(6)+u24(w-1)+u24(h-1)+u24(duration)+b'\x02'+s[12:])
    return b'RIFF'+struct.pack('<I',len(body))+body,stills

def main():
    q=argparse.ArgumentParser();q.add_argument('--test',type=pathlib.Path,required=True);q.add_argument('--reference',type=pathlib.Path,required=True);q.add_argument('--ffmpeg',type=pathlib.Path,required=True);q.add_argument('--webpmux',type=pathlib.Path,required=True);a=q.parse_args();from PIL import Image,features
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e' and sha(a.webpmux.read_bytes())=='d61e710d9dbe6a4898d6012c1ac0847452a385390ac84c2d93064b920b77de89'
    compressed=load('WebpCompressedReference','d14d09012a3d90492cca566709e171f3181dfd4c378dfa23a212b686fab5fd80');literal=load('WebpAnimationEncodeReference','9481f07caa3fd68ba7e55e6ff7d5ac1571bb2047add264e0cdf85b8c3dc72b73')
    encoder=lambda w,h,p:compressed.encode(w,h,p)[0];w,h=8,6;bg=(17,34,51,64)
    opaque=bytes.fromhex('010203ff')*48;repeat=bytes.fromhex('690700ff5edc01ffdeadbe00fffeffff')*12;state=12345;noise=bytearray()
    for _ in range(192):state=(state*1664525+1013904223)&0xffffffff;noise.append((state>>16)&255)
    frames=[(opaque,100),(repeat,0),(bytes(noise),16777215)];replacement=frames[:2]+[(opaque,16777215)]
    wire,stills=mux(w,h,frames,bg,2,encoder);retry,rs=mux(w,h,replacement,bg,2,encoder);old,ls=mux(w,h,frames,bg,2,literal.still)
    one,os=mux(1,1,[(bytes.fromhex('010203ff'),16777215)],bg,65535,encoder)
    work=lambda width,height,capacity,ss:2*capacity+44+sum(300000+384*width*height+2*len(x)+12 for x in ss)
    target=work(w,h,len(wire),stills);onework=work(1,1,len(one),os)
    assert len(wire)==44+sum(len(s)+12 for s in stills) and len(retry)<len(wire)-1 and len(one)==248 and one[20]==2 and wire[20]==18
    assert len(set(map(len,stills)))==3;payloads=[struct.unpack_from('<I',s,16)[0] for s in stills];assert any(n%2 for n in payloads)
    chunks=literal.chunk_spans(wire);assert chunks[:2]==[(b'VP8X',bytes([18,0,0,0])+u24(w-1)+u24(h-1)),(b'ANIM',bytes([51,34,17,64,2,0]))]
    for i,(tag,p) in enumerate(chunks[2:]):
        assert tag==b'ANMF' and p[:16]==bytes(6)+u24(w-1)+u24(h-1)+u24(frames[i][1])+b'\x02' and p[16:]==stills[i][12:]
        if payloads[i]%2:assert p[-1]==0
    external=[]
    with tempfile.TemporaryDirectory(prefix='webp-compressed-animation-') as t:
        d=pathlib.Path(t);path=d/'tiny.webp';path.write_bytes(wire)
        with Image.open(io.BytesIO(wire)) as im:
            assert im.n_frames==3 and im.info['loop']==2
            for i,(pix,duration) in enumerate(frames):
                im.seek(i);raw=im.convert('RGBA').tobytes();assert raw==pix
                external.append(dict(index=i,pillowDuration=im.info.get('duration'),pillowRgbaExact=True))
        for i,(pix,_) in enumerate(frames):
            p=d/f'frame{i}.webp';subprocess.run([str(a.webpmux),'-get','frame',str(i+1),str(path),'-o',str(p)],capture_output=True,check=True,timeout=8)
            assert dict(literal.chunk_spans(p.read_bytes()))[b'VP8L']==dict(literal.chunk_spans(stills[i]))[b'VP8L']
            raw=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(p),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert raw==pix;external[i].update(nestedExact=True,ffmpegRgbaExact=True)
    lines=['import "../src/Image.wang" as Image;','fn Opaque()->bytes{const p=Crypto.HexDecodeBytes("010203ff");const out=Bytes.New(192);for i in 0..192{out[i]=p[i%4];}return out;}','fn Repeat()->bytes{const p=Crypto.HexDecodeBytes("690700ff5edc01ffdeadbe00fffeffff");const out=Bytes.New(192);for i in 0..192{out[i]=p[i%16];}return out;}','fn Noise()->bytes{const out=Bytes.New(192);var state:int64=12345;for i in 0..192{state=(state*1664525+1013904223)%4294967296;out[i]=(state/65536%256) as int32;}return out;}','fn Background()->bytes{return Crypto.HexDecodeBytes("11223340");}']
    lines.append(f'@Test fn MixedExactWire(){{const bg=Background();const a=Image.NewWebpCompressedAnimationWriter(8,6,3,2,bg,48,{len(wire)},{target});Assert(a.Ready());bg[0]=0;const p=Opaque();Assert(a.Append(p,100));p[0]=0;Assert(!a.Finish().Ok);Assert(a.Append(Repeat(),0)&&a.Append(Noise(),16777215));const e=a.Finish();Assert(e.Ok&&e.HasAlpha&&e.Width==8&&e.Height==6&&e.FrameCount==3&&e.LoopCount==2&&e.Data.Len()=={len(wire)});AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");Assert(!a.Finish().Ok);a.Cancel();AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{sha(wire)}");const d=Image.NewWebpAnimation(e.Data,48,e.Data.Len(),3,500000000,2000000000,0);Assert(d.Ready());')
    at=0
    for i,(pix,delay) in enumerate(frames):
        lines.append(f'const f{i}=d.Next();Assert(f{i}.Ok&&!f{i}.Done&&f{i}.AlphaDeclared&&f{i}.Index=={i}&&f{i}.DurationMs=={delay}&&f{i}.StartMs=={at}&&f{i}.LoopCount==2);AssertEq(Crypto.HexEncode(f{i}.BackgroundRgba),"11223340");AssertEq(Crypto.HexEncode(f{i}.Data),"{pix.hex()}");');at+=delay
    lines.append(f'Assert(d.Next().Done);AssertEq(Crypto.HexEncode(f0.Data),"{opaque.hex()}");}}')
    lines.append(f'@Test fn ExactOldLiteralWire(){{const a=Image.NewWebpAnimationWriter(8,6,3,2,Background(),48,{len(old)},10000000);Assert(a.Ready()&&a.Append(Opaque(),100)&&a.Append(Repeat(),0)&&a.Append(Noise(),16777215));const e=a.Finish();Assert(e.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{sha(old)}");}}')
    lines.append(f'fn Retry(cap:int32,work:int64){{const a=Image.NewWebpCompressedAnimationWriter(8,6,3,2,Background(),48,cap,work);Assert(a.Ready());Assert(!a.Append(Bytes.New(191),100)&&!a.Append(Opaque(),-1)&&a.Appended()==0);Assert(a.Append(Opaque(),100)&&a.Append(Repeat(),0));Assert(!a.Append(Noise(),16777215)&&a.Ready()&&a.Appended()==2&&!a.Finish().Ok);Assert(a.Append(Opaque(),16777215));const e=a.Finish();Assert(e.Ok&&e.Data.Len()=={len(retry)});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{sha(retry)}");}}')
    lines.append(f'@Test fn OutputAndWorkRetry(){{Retry({len(wire)-1},10000000);Retry({len(wire)},{target-1});}}')
    lines.append(f'@Test fn OpaqueMaximumAndLimits(){{const p=Crypto.HexDecodeBytes("010203ff");const a=Image.NewWebpCompressedAnimationWriter(1,1,1,65535,Background(),1,{len(one)},{onework});Assert(a.Ready()&&a.Append(p,16777215));const e=a.Finish();Assert(e.Ok&&!e.HasAlpha);AssertEq(Crypto.HexEncode(e.Data),"{one.hex()}");AssertEq(Image.NewWebpCompressedAnimationWriter(1,1,1,65535,Background(),1,{len(one)-1},{onework}).Error(),"OutputLimit");AssertEq(Image.NewWebpCompressedAnimationWriter(1,1,1,65535,Background(),1,{len(one)},{onework-1}).Error(),"WorkLimit");Assert(!Image.NewWebpCompressedAnimationWriter(16384,16384,1,0,Background(),4194304,33554432,2000000000).Ready()&&!Image.NewWebpCompressedAnimationWriter(1,1,257,0,Background(),1,33554432,2000000000).Ready());const c=Image.NewWebpCompressedAnimationWriter(1,1,1,0,Background(),1,248,10000000);Assert(c.Ready());c.Cancel();Assert(!c.Append(p,1)&&!c.Finish().Ok&&c.Appended()==0);}}')
    a.test.write_text('\n'.join(lines)+'\n');reference=dict(libwebp=features.version('webp'),ffmpegSha256=sha(a.ffmpeg.read_bytes()),webpmuxSha256=sha(a.webpmux.read_bytes()),mixed=dict(bytes=len(wire),sha256=sha(wire),stillBytes=list(map(len,stills)),payloads=payloads,literalBytes=len(old),literalSha256=sha(old),work=target,frameSha256=[sha(p) for p,_ in frames],durations=[n for _,n in frames],external=external),retry=dict(bytes=len(retry),sha256=sha(retry),stillBytes=list(map(len,rs))),opaque=dict(bytes=len(one),sha256=sha(one),work=onework));a.reference.write_text(json.dumps(reference,sort_keys=True,indent=2)+'\n');print(json.dumps(reference,sort_keys=True))
if __name__=='__main__':main()
