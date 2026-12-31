#!/usr/bin/env python3
"""Independent small RFC9649 fixed-tree bitwire and complete RGBA oracle."""
import argparse,hashlib,io,json,pathlib,struct,subprocess,tempfile

def sha(x):return hashlib.sha256(x).hexdigest()
def chunk(tag,p):return tag+struct.pack('<I',len(p))+p+(b'\0' if len(p)%2 else b'')
def prefix_table():
    # Enumeration by contiguous integer intervals, not the product formula.
    spans=[1]*4+[2**(1+i//2) for i in range(36)]
    start=1;result=[]
    for width in spans:
        result.append((start,start+width-1,width.bit_length()-1));start+=width
    return result
PREFIX=prefix_table()
def prefix(x):return next((i,x-lo,e) for i,(lo,hi,e) in enumerate(PREFIX) if lo<=x<=hi)
def canonical(lengths):
    ordered=sorted((n,i) for i,n in enumerate(lengths) if n)
    start=0;prev=0;codes={}
    for n,i in ordered:
        start<<=n-prev;assert start<1<<n;codes[i]=(start,n);start+=1;prev=n
    assert start==1<<prev;return codes

def hashword(p):return ((int.from_bytes(p,'little')*506832829)&0xffffffff)>>16

def encode(w,h,raw):
    bits=[];pixels=[raw[i:i+4] for i in range(0,len(raw),4)];assert len(pixels)==w*h
    def field(v,n):bits.extend((v>>i)&1 for i in range(n))
    def codebook_emit(c,i):
        v,n=c[i];bits.extend((v>>j)&1 for j in reversed(range(n)))
    order=[17,18,0,1,2,3,4,5,16,6,7,8,9,10,11,12,13,14,15]
    def tree(lengths):
        actual=sorted(set(lengths));assert len(actual)==2
        ll=[int(i in actual) for i in range(19)];n=max(order.index(i) for i in actual)+1
        field(0,1);field(n-4,4)
        for s in order[:n]:field(ll[s],3)
        field(0,1);c=canonical(ll)
        for v in lengths:codebook_emit(c,v)
        return canonical(lengths)
    field(0,3);g=tree([8]*232+[9]*48)
    def literal_tree():
        # The reference has only 8 in the actual alphabet but an unused zero
        # is included in the code-length tree to remain complete.
        field(0,1);field(8,4)
        for s in order[:12]:field(int(s in (0,8)),3)
        field(0,1);bits.extend([1]*256);return canonical([8]*256)
    r,b,a=[literal_tree() for _ in range(3)];d=tree([5]*24+[6]*16);assert len(bits)==1298
    seen={};at=0;matches=[];collision=0;literal=0
    while at<len(pixels):
        prior=seen.get(hashword(pixels[at]),-1);n=0
        if 0<=prior<at and at-prior<=32768:
            if pixels[prior]!=pixels[at]:collision+=1
            while n<min(4096,len(pixels)-at) and pixels[prior+n]==pixels[at+n]:n+=1
        if n>=3:
            dist=at-prior;ls,lv,le=prefix(n);ds,dv,de=prefix(dist+120)
            codebook_emit(g,256+ls);field(lv,le);codebook_emit(d,ds);field(dv,de);matches.append([at,n,dist])
        else:
            n=1;rr,gg,bb,aa=pixels[at];codebook_emit(g,gg);codebook_emit(r,rr);codebook_emit(b,bb);codebook_emit(a,aa);literal+=1
        for k in range(at,at+n):seen[hashword(pixels[k])]=k
        at+=n
    encoded=bytes(sum(v<<i for i,v in enumerate(bits[j:j+8])) for j in range(0,len(bits),8))
    alpha=any(p[3]!=255 for p in pixels);payload=b'/' + struct.pack('<I',(w-1)|((h-1)<<14)|(alpha<<28))+encoded
    body=b'WEBP'+chunk(b'VP8L',payload);wire=b'RIFF'+struct.pack('<I',len(body))+body
    assert len(bits)<=1298+33*w*h;assert len(wire)==20+len(payload)+len(payload)%2
    return wire,dict(bits=len(bits),matches=matches,literals=literal,collisions=collision,payload=len(payload))

def main():
    q=argparse.ArgumentParser();q.add_argument('--test',type=pathlib.Path,required=True);q.add_argument('--reference',type=pathlib.Path,required=True);q.add_argument('--ffmpeg',type=pathlib.Path,required=True);v=q.parse_args();from PIL import Image,features
    assert sha(v.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    # Deliberate hash collision of distinct complete RGBA values.
    slots={};pair=None
    for i in range(4096):
        p=struct.pack('<I',0xff000000+i*271);k=hashword(p)
        if k in slots:pair=(slots[k],p);break
        slots[k]=p
    assert pair is not None and pair[0]!=pair[1] and hashword(pair[0])==hashword(pair[1])
    pattern=(pair[0]+pair[1]+bytes.fromhex('deadbe00')+bytes.fromhex('fffeffff'))*12
    state=12345;noise=bytearray()
    for _ in range(17*9*4):
        state=(state*1664525+1013904223)&0xffffffff;noise.append((state>>16)&255)
    cases=[('Hidden',1,1,bytes.fromhex('deadbe00'),'Crypto.HexDecodeBytes("deadbe00")'),('Repeat',8,6,pattern,'RepeatPattern()'),('LongRun',65,65,bytes.fromhex('4523ab00')*(65*65),'LongRunRaw()'),('Noise',17,9,bytes(noise),'NoiseRaw()')]
    code=['import "../src/Image.wang" as Image;','import "../src/WebpPrefix.wang" as Prefix;',f'fn RepeatPattern()->bytes{{const p=Crypto.HexDecodeBytes("{pattern[:16].hex()}");const out=Bytes.New(192);for i in 0..192{{out[i]=p[i%16];}}return out;}}','fn LongRunRaw()->bytes{const out=Bytes.New(16900);const p=Crypto.HexDecodeBytes("4523ab00");for i in 0..out.Len(){out[i]=p[i%4];}return out;}','fn NoiseRaw()->bytes{const out=Bytes.New(612);var state:int64=12345;for i in 0..out.Len(){state=(state*1664525+1013904223)%4294967296;out[i]=(state/65536%256) as int32;}return out;}','fn Verify(raw:bytes,w:int32,h:int32,n:int32,golden:string){const pixels=(w as int64)*(h as int64);const work=300000+384*pixels;const x=Image.EncodeWebpCompressedRgba8(raw,w,h,pixels,n,work);Assert(x.Ok&&x.Data.Len()==n&&x.Width==w&&x.Height==h);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(x.Data)),golden);const y=Image.DecodeWebpLossless(x.Data,pixels,n,500000000);Assert(y.Ok&&y.Width==w&&y.Height==h);AssertEq(Crypto.HexEncode(y.Data),Crypto.HexEncode(raw));Assert(!Image.EncodeWebpCompressedRgba8(raw,w,h,pixels,n-1,work).Ok&&!Image.EncodeWebpCompressedRgba8(raw,w,h,pixels,n,work-1).Ok);const old=Image.EncodeWebpLosslessRgba8(raw,w,h,pixels,178+4*w*h);Assert(old.Ok&&old.Data.Len()==178+4*w*h);const copy=raw.Slice(0,raw.Len());copy[0]=(copy[0]+1)%256;AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(x.Data)),golden);}', '@Test fn PrefixBounds(){AssertEq(Prefix.Symbol(1),0);AssertEq(Prefix.Symbol(4),3);AssertEq(Prefix.Symbol(5),4);AssertEq(Prefix.Symbol(4096),23);AssertEq(Prefix.Base(23),3073);AssertEq(Prefix.Extra(23),10);AssertEq(Prefix.Symbol(32888),30);AssertEq(Prefix.Base(30),32769);AssertEq(Prefix.Extra(30),14);AssertEq(Prefix.Symbol(0),-1);AssertEq(Prefix.Symbol(1048577),-1);}']
    records=[]
    for name,w,h,raw,expr in cases:
        wire,stats=encode(w,h,raw)
        assert Image.open(io.BytesIO(wire)).convert('RGBA').tobytes()==raw
        with tempfile.TemporaryDirectory(prefix='webp-reference-') as d:
            p=pathlib.Path(d)/'tiny.webp';p.write_bytes(wire)
            a=subprocess.run([str(v.ffmpeg),'-v','error','-i',str(p),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'],capture_output=True,timeout=10);assert a.returncode==0 and a.stdout==raw,(name,a.stderr)
        records.append(dict(name=name,width=w,height=h,rawSha256=sha(raw),wireSha256=sha(wire),bytes=len(wire),literalBytes=178+len(raw),stats=stats,pillow=True,ffmpeg=True))
        code.append(f'@Test fn {name}(){{Verify({expr},{w},{h},{len(wire)},"{sha(wire)}");}}')
    assert records[1]['stats']['collisions']>0 and records[1]['stats']['matches'];assert records[3]['stats']['literals']==17*9 and records[3]['bytes']>records[3]['literalBytes'];assert any(x[1]==4096 for x in records[2]['stats']['matches'])
    code.append('@Test fn RefusalAndAlpha(){const raw=Crypto.HexDecodeBytes("deadbe00");const x=Image.EncodeWebpCompressedRgba8(raw,1,1,1,1024,300384);Assert(x.Ok&&x.HasAlpha);raw[0]=0;const y=Image.DecodeWebpLossless(x.Data,1,1024,500000000);Assert(y.Ok&&y.HasAlpha);AssertEq(Crypto.HexEncode(y.Data),"deadbe00");const z=Image.EncodeWebpCompressedRgba8(Crypto.HexDecodeBytes("deadbeff"),1,1,1,1024,300384);Assert(z.Ok&&!z.HasAlpha);Assert(!Image.EncodeWebpCompressedRgba8(raw,0,1,1,1024,300384).Ok&&!Image.EncodeWebpCompressedRgba8(raw,16384,16384,4194304,1024,2000000000).Ok&&!Image.EncodeWebpCompressedRgba8(raw,1,1,4194305,1024,300384).Ok&&!Image.EncodeWebpCompressedRgba8(raw,1,1,1,33554433,300384).Ok&&!Image.EncodeWebpCompressedRgba8(raw,1,1,1,1024,2000000001).Ok);}')
    v.test.write_text('\n'.join(code)+'\n');v.reference.write_text(json.dumps(dict(libwebp=features.version('webp'),ffmpegSha256=sha(v.ffmpeg.read_bytes()),cases=records,collision=[p.hex() for p in pair]),sort_keys=True,indent=2)+'\n');print(json.dumps(records))
if __name__=='__main__':main()
