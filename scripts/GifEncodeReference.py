#!/usr/bin/env python3
"""Independent GIF89a indexed encoder reference and real decoder checks."""
import argparse,hashlib,json,pathlib,struct,subprocess,tempfile,io

def codes(indices,minbits):
    clear=1<<minbits;eoi=clear+1;d={bytes([i]):i for i in range(clear)};n=clear+2;out=[clear];prefix=bytes([indices[0]])
    for s in indices[1:]:
        ext=prefix+bytes([s])
        if ext in d:prefix=ext;continue
        out.append(d[prefix])
        if n<4096:d[ext]=n;n+=1
        else:out.append(clear);d={bytes([i]):i for i in range(clear)};n=clear+2
        prefix=bytes([s])
    out.extend((d[prefix],eoi));return out

def pack_decoder_width(seq,minbits):
    # Independent packing derives widths from decoder state, not the encoder's
    # dictionary size: after clear, each data code except the first adds one.
    cl=1<<minbits;eoi=cl+1;width=minbits+1;n=cl+2;prior=False;acc=0;bits=0;raw=bytearray();counts={};clears=0
    for c in seq:
        assert 0<=c<1<<width;counts[width]=counts.get(width,0)+1;acc|=c<<bits;bits+=width
        while bits>=8:raw.append(acc&255);bits-=8;acc>>=8
        if c==cl:width=minbits+1;n=cl+2;prior=False;clears+=1
        elif c==eoi:break
        else:
            if prior and n<4096:n+=1
            if width<12 and n==1<<width:width+=1
            prior=True
    if bits:raw.append(acc)
    return bytes(raw),counts,clears

def make(w,h,palette,frames,loop):
    entries=len(palette)//3;bits=(entries-1).bit_length();assert entries==1<<bits and bits<=8;minbits=max(2,bits)
    out=bytearray(b'GIF89a'+struct.pack('<HHBBB',w,h,128+112+bits-1,0,0)+palette+b'\x21\xff\x0bNETSCAPE2.0\x03\x01'+struct.pack('<H',loop)+b'\0');stats=[]
    for indices,delay in frames:
        assert len(indices)==w*h and max(indices)<entries;raw,widths,clears=pack_decoder_width(codes(indices,minbits),minbits);stats.append(dict(width_counts=widths,clears=clears,compressed_bytes=len(raw)))
        out+=b'\x21\xf9\x04\x04'+struct.pack('<H',delay)+b'\0\0'+b'\x2c'+struct.pack('<HHHHB',0,0,w,h,0)+bytes([minbits])
        for at in range(0,len(raw),255):b=raw[at:at+255];out+=bytes([len(b)])+b
        out+=b'\0'
    out+=b'\x3b';return bytes(out),stats

def rgba(palette,indices):return b''.join(palette[i*3:i*3+3]+b'\xff' for i in indices)
def raw_sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);a=p.parse_args();from PIL import Image
    palette=bytes.fromhex('000000ff000000ff000000ff');frames=[(bytes([0,1,2,3,1,0]),10),(bytes([3,2,1,0,2,1]),3),(bytes([1,1,1,1,1,1]),7)]
    w,h=3,2;wire,stats=make(w,h,palette,frames,2);size=len(wire);expected=[rgba(palette,x[0]) for x in frames]
    lines=['import "../src/Image.wang" as Image;'];lines.append(f'@Test fn ExactThreeFrames(){{const palette=Crypto.HexDecodeBytes("{palette.hex()}");const a=Image.NewGifIndexedWriter(3,2,3,2,palette,{size},10000);Assert(a.Ready());palette[0]=255;')
    for i,(f,delay) in enumerate(frames):lines.append(f'const f{i}=Crypto.HexDecodeBytes("{f.hex()}");Assert(a.Append(f{i},{delay}));f{i}[0]=3;AssertEq(a.Appended(),{i+1});')
    lines.append(f'const e=a.Finish();Assert(e.Ok&&!a.Ready());AssertEq(e.Width,3);AssertEq(e.Height,2);AssertEq(e.FrameCount,3);AssertEq(e.LoopCount,2);AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");Assert(!a.Finish().Ok);const d=Image.NewGifAnimation(e.Data,6,{size},10000,3,0);Assert(d.Ready());')
    at=0
    for i,(_,delay) in enumerate(frames):lines.append(f'const r{i}=d.Next();Assert(r{i}.Ok&&!r{i}.Done);AssertEq(r{i}.Index,{i});AssertEq(r{i}.DelayCs,{delay});AssertEq(r{i}.StartCs,{at});AssertEq(r{i}.LoopCount,2);AssertEq(Crypto.HexEncode(r{i}.Data),"{expected[i].hex()}");');at+=delay
    lines.append(f'Assert(d.Next().Done);AssertEq(Crypto.HexEncode(r0.Data),"{expected[0].hex()}");a.Cancel();AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");}}')
    # 2-entry palette still uses GIF LZW minimum 2; chained dictionary reduces
    # runs across 1000 symbols, multiple widths, not literal-only clear spam.
    two_palette=bytes.fromhex('102030aabbcc');two=bytes((i//13)%2 for i in range(1000));twowire,twostats=make(40,25,two_palette,[(two,1)],0);assert max(twostats[0]['width_counts'])>=5 and twostats[0]['compressed_bytes']<1000
    lines.append(f'@Test fn TwoColorRunDictionary(){{const raw=Bytes.New(1000);for i in 0..raw.Len(){{raw[i]=(i/13)%2;}}const a=Image.NewGifIndexedWriter(40,25,1,0,Crypto.HexDecodeBytes("{two_palette.hex()}"),{len(twowire)},100000);Assert(a.Ready()&&a.Append(raw,1));const e=a.Finish();Assert(e.Ok);AssertEq(e.Data.Len(),{len(twowire)});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{raw_sha(twowire)}");const d=Image.NewGifAnimation(e.Data,1000,{len(twowire)},100000,1,0);Assert(d.Ready());const f=d.Next();Assert(f.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(f.Data)),"{raw_sha(rgba(two_palette,two))}");Assert(d.Next().Done);}}')
    # 8192 pixels pressure width 9..12 and repeated dictionary reset. LCG high
    # byte avoids lower-bit periodicity. A deliberately tiny (<16KiB) wire.
    pal256=bytes(v for i in range(256) for v in (i,(i*29)%256,(i*53)%256));state=123456789;stress=bytearray()
    for i in range(8192):state=(state*1664525+1013904223)%4294967296;stress.append(state//16777216)
    bigwire,bigstats=make(128,64,pal256,[(bytes(stress),2)],1);assert set(bigstats[0]['width_counts'])=={9,10,11,12} and bigstats[0]['clears']>=3 and len(bigwire)<16384
    lines.append(f'@Test fn WidthAndFullReset(){{const palette=Bytes.New(768);for i in 0..256{{palette[i*3]=i;palette[i*3+1]=i*29%256;palette[i*3+2]=i*53%256;}}const raw=Bytes.New(8192);var s:int64=123456789;for i in 0..raw.Len(){{s=(s*1664525+1013904223)%4294967296;raw[i]=(s/16777216) as int32;}}const a=Image.NewGifIndexedWriter(128,64,1,1,palette,{len(bigwire)},1000000);Assert(a.Ready()&&a.Append(raw,2));const e=a.Finish();Assert(e.Ok);AssertEq(e.Data.Len(),{len(bigwire)});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{raw_sha(bigwire)}");const d=Image.NewGifAnimation(e.Data,8192,{len(bigwire)},1000000,1,0);Assert(d.Ready());const f=d.Next();Assert(f.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(f.Data)),"{raw_sha(rgba(pal256,stress))}");Assert(d.Next().Done);}}')
    # Output at cap-1 cannot append final full frame; retryable and no partial.
    lines.append(f'@Test fn LimitsRetryAndCancel(){{const p=Crypto.HexDecodeBytes("{palette.hex()}");const f=Crypto.HexDecodeBytes("{frames[0][0].hex()}");const a=Image.NewGifIndexedWriter(3,2,3,2,p,{size},10000);Assert(a.Ready());Assert(!a.Append(f,-1));Assert(!a.Append(f,65536));Assert(!a.Append(f.Slice(0,5),1));Assert(!a.Append(Crypto.HexDecodeBytes("000102030104"),1));AssertEq(a.Appended(),0);AssertEq(a.Finish().Error,"IncompleteFrames");Assert(a.Ready()&&a.Append(f,10));a.Cancel();Assert(!a.Ready()&&!a.Append(f,1));AssertEq(a.Finish().Data.Len(),0);const b=Image.NewGifIndexedWriter(3,2,3,2,p,{size-1},10000);Assert(b.Ready()&&b.Append(f,10));Assert(b.Append(Crypto.HexDecodeBytes("{frames[1][0].hex()}"),3));Assert(!b.Append(Crypto.HexDecodeBytes("{frames[2][0].hex()}"),7));AssertEq(b.Appended(),2);Assert(!b.Finish().Ok);Assert(!Image.NewGifIndexedWriter(3,2,3,2,p,{size},1).Ready());Assert(!Image.NewGifIndexedWriter(3,2,3,2,p.Slice(0,9),{size},10000).Ready());Assert(!Image.NewGifIndexedWriter(3,2,257,2,p,{size},10000).Ready());}}')
    for stream,ex,loop in [(wire,expected,2),(twowire,[rgba(two_palette,two)],0),(bigwire,[rgba(pal256,stress)],1)]:
        with Image.open(io.BytesIO(stream)) as im:
            assert im.n_frames==len(ex) and im.info['loop']==loop
            for i,f in enumerate(ex):im.seek(i);assert im.convert('RGBA').tobytes()==f
        with tempfile.TemporaryDirectory() as t:
            f=pathlib.Path(t)/'image.gif';f.write_bytes(stream);decoded=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(f),'-fps_mode','passthrough','-frames:v',str(len(ex)),'-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert decoded==b''.join(ex)
    a.test.write_text('\n'.join(lines)+'\n');print(json.dumps(dict(three_frame_bytes=size,three_frame_sha256=raw_sha(wire),two_color_bytes=len(twowire),two_color_stats=twostats,big_bytes=len(bigwire),big_sha256=raw_sha(bigwire),big_stats=bigstats,pillow_ffmpeg_full_rgba_exact=True),sort_keys=True))
if __name__=='__main__':main()
