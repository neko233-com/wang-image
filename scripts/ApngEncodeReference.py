#!/usr/bin/env python3
"""Independent exact APNG writer reference (maintainer tools only)."""
import argparse,binascii,hashlib,json,pathlib,struct,subprocess,tempfile,zlib

def chunk(tag,payload):return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',binascii.crc32(tag+payload)&0xffffffff)
def stored(w,h,raw):
    scan=b''.join(b'\0'+raw[y*w*4:(y+1)*w*4] for y in range(h));encoded=bytearray(b'\x78\x01')
    for at in range(0,len(scan),4096):
        block=scan[at:at+4096];encoded+=bytes([int(at+len(block)==len(scan))])+struct.pack('<HH',len(block),65535-len(block))+block
    encoded+=struct.pack('>I',zlib.adler32(scan)&0xffffffff);assert zlib.decompress(encoded)==scan;return bytes(encoded)
def make(w,h,frames,loop):
    out=bytearray(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'acTL',struct.pack('>II',len(frames),loop)))
    seq=0
    for i,(pixels,num,den) in enumerate(frames):
        out+=chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,num,den,0,0));seq+=1
        data=stored(w,h,pixels)
        if i==0:out+=chunk(b'IDAT',data)
        else:out+=chunk(b'fdAT',struct.pack('>I',seq)+data);seq+=1
    out+=chunk(b'IEND',b'');return bytes(out)
def validate(w,h,frames,wire,loop):
    pos=8;seq=0;seen=[];assert wire[:8]==b'\x89PNG\r\n\x1a\n'
    while pos<len(wire):
        n=struct.unpack_from('>I',wire,pos)[0];tag=wire[pos+4:pos+8];p=wire[pos+8:pos+8+n];assert len(p)==n and binascii.crc32(tag+p)&0xffffffff==struct.unpack_from('>I',wire,pos+8+n)[0]
        if tag==b'acTL':assert struct.unpack('>II',p)==(len(frames),loop)
        elif tag==b'fcTL':
            i=len(seen);assert struct.unpack('>IIIIIHHBB',p)==(seq,w,h,0,0,frames[i][1],frames[i][2],0,0);seq+=1
        elif tag in (b'IDAT',b'fdAT'):
            i=len(seen)
            if tag==b'fdAT':assert struct.unpack_from('>I',p)[0]==seq;seq+=1;p=p[4:]
            raw=zlib.decompress(p);assert len(raw)==(w*4+1)*h and all(raw[y*(w*4+1)]==0 for y in range(h));seen.append(b''.join(raw[y*(w*4+1)+1:(y+1)*(w*4+1)] for y in range(h)))
        elif tag==b'IEND':assert n==0 and pos+12==len(wire)
        pos+=12+n
    assert seen==[f[0] for f in frames] and pos==len(wire)
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);a=p.parse_args()
    frames=[(bytes.fromhex('ff0000ff1122330000ff00ff12345680abcdef00ffffffff'),1,10),(bytes.fromhex('01020300ff8000ff0000ffffaa55ccffffff0080deadbe00'),3,100),(bytes.fromhex('000000ff11223300102030ffabcdef7f01020304ffffffff'),7,100)]
    w,h=3,2;loop=2;wire=make(w,h,frames,loop);validate(w,h,frames,wire,loop);size=len(wire);pngsize=57+len(stored(w,h,frames[0][0]));cost=len(frames)*(w*h*4+3*pngsize)+2*size
    lines=['import "../src/Image.wang" as Image;']
    lines.append(f'@Test fn ExactTimelineAndWire(){{const a=Image.NewApngWriter(3,2,3,2,6,{size},{cost});Assert(a.Ready());AssertEq(a.Appended(),0);')
    for i,(f,num,den) in enumerate(frames):lines.append(f'const f{i}=Crypto.HexDecodeBytes("{f.hex()}");Assert(a.Append(f{i},{num},{den}));f{i}[0]=0;AssertEq(a.Appended(),{i+1});')
    lines.append(f'const e=a.Finish();Assert(e.Ok&&!a.Ready());AssertEq(e.Width,3);AssertEq(e.Height,2);AssertEq(e.FrameCount,3);AssertEq(e.LoopCount,2);AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");Assert(!a.Finish().Ok);const d=Image.NewApngAnimation(e.Data,6,{size},3,1000000,4000000);Assert(d.Ready());')
    for i,(f,num,den) in enumerate(frames):lines.append(f'const r{i}=d.Next();Assert(r{i}.Ok&&!r{i}.Done);AssertEq(r{i}.Index,{i});AssertEq(r{i}.DelayNumerator,{num});AssertEq(r{i}.DelayDenominator,{den});AssertEq(r{i}.LoopCount,2);AssertEq(Crypto.HexEncode(r{i}.Data),"{f.hex()}");')
    lines.append(f'Assert(d.Next().Done);AssertEq(Crypto.HexEncode(r0.Data),"{frames[0][0].hex()}");a.Cancel();AssertEq(Crypto.HexEncode(e.Data),"{wire.hex()}");}}')
    lines.append(f'@Test fn InvalidNoEffectAndCancel(){{const a=Image.NewApngWriter(3,2,3,4294967295,6,{size},{cost});Assert(a.Ready());const raw=Crypto.HexDecodeBytes("{frames[0][0].hex()}");Assert(!a.Append(raw,1,0));Assert(!a.Append(raw,-1,100));Assert(!a.Append(raw,65536,100));Assert(!a.Append(raw,1,65536));Assert(!a.Append(raw.Slice(0,23),1,1));AssertEq(a.Appended(),0);AssertEq(a.Finish().Error,"IncompleteFrames");Assert(a.Ready());Assert(a.Append(raw,0,65535));AssertEq(a.Appended(),1);a.Cancel();Assert(!a.Ready());AssertEq(a.Error(),"Cancelled");Assert(!a.Append(raw,1,100));Assert(!a.Finish().Ok);AssertEq(a.Finish().Data.Len(),0);}}')
    lines.append(f'@Test fn ExactLimits(){{AssertEq(Image.NewApngWriter(3,2,3,2,6,{size-1},{cost}).Error(),"OutputLimit");AssertEq(Image.NewApngWriter(3,2,3,2,6,{size},{cost-1}).Error(),"WorkLimit");AssertEq(Image.NewApngWriter(3,2,3,2,5,{size},{cost}).Error(),"PixelLimit");Assert(!Image.NewApngWriter(3,2,257,2,6,33554432,2000000000).Ready());Assert(!Image.NewApngWriter(3,2,3,4294967296,6,{size},{cost}).Ready());Assert(!Image.NewApngWriter(16384,16384,256,0,4194304,33554432,2000000000).Ready());}}')
    # Stock encoder's 4096-byte stored-block boundary: filter+4096 samples
    # has exactly two blocks and a final one-byte block. Independent full digest.
    big=bytes((13*i+7)%256 for i in range(4096));bigwire=make(1024,1,[(big,1,100)],0);validate(1024,1,[(big,1,100)],bigwire,0);bighexsha=hashlib.sha256(bigwire).hexdigest()
    lines.append(f'@Test fn StoredBlockBoundary(){{const raw=Bytes.New(4096);for i in 0..raw.Len(){{raw[i]=(13*i+7)%256;}}const a=Image.NewApngWriter(1024,1,1,0,1024,{len(bigwire)},1000000);Assert(a.Ready()&&a.Append(raw,1,100));Assert(!a.Append(raw,1,100));const e=a.Finish();Assert(e.Ok);AssertEq(e.Data.Len(),{len(bigwire)});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"{bighexsha}");const d=Image.NewApngAnimation(e.Data,1024,{len(bigwire)},1,1000000,2000000);Assert(d.Ready());const f=d.Next();Assert(f.Ok);AssertEq(Crypto.HexEncode(f.Data),Crypto.HexEncode(raw));Assert(d.Next().Done);}}')
    with tempfile.TemporaryDirectory() as t:
        f=pathlib.Path(t)/'animation.png';f.write_bytes(wire);raw=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-i',str(f),'-fps_mode','passthrough','-frames:v','3','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert raw==b''.join(x[0] for x in frames)
    a.test.write_text('\n'.join(lines)+'\n');print(json.dumps(dict(bytes=size,sha256=hashlib.sha256(wire).hexdigest(),frames=3,rgba_sha256=hashlib.sha256(raw).hexdigest(),external_full_exact=True,block_boundary_bytes=len(bigwire),block_boundary_sha256=hashlib.sha256(bigwire).hexdigest(),abstract_work=cost),sort_keys=True))
if __name__=='__main__':main()
