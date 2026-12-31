#!/usr/bin/env python3
"""Original tiny OpenEXR scanline channel-bit reference (no runtime dependency)."""
import argparse,hashlib,json,pathlib,struct,subprocess,tempfile,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
u32=lambda n:struct.pack('<I',n)
attr=lambda n,t,v:n.encode()+b'\0'+t.encode()+b'\0'+u32(len(v))+v
def channels(sample,alpha=False):
    names='ABGR' if alpha else 'BGR'
    return b''.join(c.encode()+b'\0'+struct.pack('<iB3xii',sample,0,1,1) for c in names)+b'\0'
def attributes(w,h,sample,alpha,compression):
    window=struct.pack('<iiii',0,0,w-1,h-1)
    return [('channels','chlist',channels(sample,alpha)),('compression','compression',bytes([compression])),
            ('dataWindow','box2i',window),('displayWindow','box2i',window),('lineOrder','lineOrder',b'\0'),
            ('pixelAspectRatio','float',struct.pack('<f',1)),('screenWindowCenter','v2f',struct.pack('<ff',0,0)),
            ('screenWindowWidth','float',struct.pack('<f',1))]
def shuffled_zip(raw):
    evenodd=raw[::2]+raw[1::2]
    delta=bytes([evenodd[0]])+bytes((b-a+128)&255 for a,b in zip(evenodd,evenodd[1:]))
    return zlib.compress(delta,9)
def header(attrs,version=2):
    return struct.pack('<II',20000630,version)+b''.join(attr(*a) for a in attrs)+b'\0'
def build(w,h,sample,alpha,compression,pixels,attrs=None,version=2):
    n=4 if alpha else 3;word=sample*2;assert len(pixels)==w*h and all(len(p)==n and all(len(v)==word for v in p) for p in pixels)
    order=[3,2,1,0] if alpha else [2,1,0]
    if attrs is None:attrs=attributes(w,h,sample,alpha,compression)
    head=header(attrs,version);block=16 if compression==3 else 1
    blobs=[];meta=[]
    for y in range(0,h,block):
        rows=min(block,h-y)
        raw=b''.join(pixels[row*w+x][c] for row in range(y,y+rows) for c in order for x in range(w))
        payload=raw
        if compression in (2,3):
            z=shuffled_zip(raw)
            if len(z)<len(raw):payload=z
        blobs.append(struct.pack('<iI',y,len(payload))+payload)
        meta.append(dict(y=y,rows=rows,raw=len(raw),stored=len(payload),compressed=len(payload)<len(raw)))
    at=len(head)+len(blobs)*8;offsets=[]
    for blob in blobs:offsets.append(at);at+=len(blob)
    wire=head+b''.join(struct.pack('<Q',x) for x in offsets)+b''.join(blobs)
    expected=b''.join(v for p in pixels for v in p)
    return wire,expected,meta,len(head),offsets
def elems(values,sample):
    return [tuple(struct.pack('<e' if sample==1 else '<f',v) for v in p) for p in values]
def planar_float(pixels,sample,alpha):
    order=[1,2,0,3] if alpha else [1,2,0]
    return b''.join(struct.pack('<f',struct.unpack('<e' if sample==1 else '<f',p[c])[0]) for c in order for p in pixels)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ffmpeg',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--tests',type=pathlib.Path,required=True);a=ap.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    hraw=elems([(0,.5,4),(-.25,2,1),(1,0,.125),(3,.25,0),(-2,8,1),(.0625,1,2)],1)
    fraw=elems([(1,.5,2,0),(4,-.25,0,.75),(0,1,8,1),(2,3,.125,.5)],2)
    zipdata=elems([(1,.5,2)]*48+[(.5,1.25,2.5),(-2.25,4.5,.125),(6.5,-.75,.875)],1)
    zips=elems([(1,2,.5,.25)]*32+[(.25,.5,1,0)]*32,2)
    special=[tuple(struct.pack('<H',x) for x in (0x8000,0x0001,0x7c00,0x7e02)),tuple(struct.pack('<H',x) for x in (0xfc00,0x03ff,0x7d55,0x8001))]
    attrs=attributes(3,2,1,False,0);attrs=[attrs[1],attrs[0],*attrs[2:],('comments','string',b'original synthetic')]
    specs=[('HalfRaw',3,2,1,False,0,hraw,attrs,True),('FloatRaw',2,2,2,True,0,fraw,None,True),
           ('ZipFullAndStoredTail',3,17,1,False,3,zipdata,None,True),('Zips',32,2,2,True,2,zips,None,True),
           ('SpecialBits',2,1,1,True,0,special,None,False)]
    rows=[];text='import "../src/Image.wang" as Image;\n'
    wires={};metas={};max_chunk_work=1000000
    for name,w,h,sample,alpha,compression,pix,attributes_,numeric in specs:
        wire,bits,meta,table,offsets=build(w,h,sample,alpha,compression,pix,attributes_);channels_count=4 if alpha else 3
        wires[name]=wire;metas[name]=(table,offsets,meta)
        if name=='ZipFullAndStoredTail':assert [r['compressed'] for r in meta]==[True,False],meta
        if name=='Zips':assert all(r['compressed'] for r in meta)
        work=len(wire)+sum(2*r['raw']+r['stored']+(r['raw']+max_chunk_work if r['compressed'] else 0) for r in meta)
        with tempfile.TemporaryDirectory(prefix='wang-exr-reference-') as tmp:
            path=pathlib.Path(tmp)/'tiny.exr';path.write_bytes(wire)
            r=subprocess.run([str(a.ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(path),'-frames:v','1','-pix_fmt','gbrapf32le' if alpha else 'gbrpf32le','-f','rawvideo','-'],capture_output=True,timeout=8)
        expected=planar_float(pix,sample,alpha) if numeric else b''
        rows.append(dict(name=name,w=w,h=h,channels=channels_count,sample=sample,compression=compression,bytes=len(wire),wire_sha256=sha(wire),bits_sha256=sha(bits),table=table,offsets=offsets,chunks=meta,work=work,ffmpeg_exit=r.returncode,ffmpeg_bytes=len(r.stdout),ffmpeg_sha256=sha(r.stdout),ffmpeg_expected_float_sha256=sha(expected) if numeric else None,ffmpeg_numeric_exact=(r.returncode==0 and r.stdout==expected) if numeric else None,ffmpeg_error=r.stderr.decode(errors='replace').replace(str(path),'tiny.exr')))
        text+=f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{wire.hex()}");const r=Image.DecodeOpenExrChannelBits(raw,{w*h},{len(wire)},{len(bits)},{len(meta)},{max_chunk_work},{work});Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.Channels,{channels_count});AssertEq(r.SampleType,{sample});AssertEq(r.Compression,{compression});AssertEq(Crypto.HexEncode(r.Data),"{bits.hex()}");raw[0]=0;AssertEq(Crypto.HexEncode(r.Data),"{bits.hex()}");}}\n'
    wire=wires['HalfRaw'];zipwire=wires['ZipFullAndStoredTail'];table,offsets,meta=metas['HalfRaw'];zt,zo,zm=metas['ZipFullAndStoredTail']
    def mutate(b,p,v):return b[:p]+v+b[p+len(v):]
    def attr_variant(index,kind,val):
        aa=attributes(3,2,1,False,0);name=aa[index][0];aa[index]=(name,kind,val);return build(3,2,1,False,0,hraw,aa)[0]
    ch=channels(1);bad=[]
    bad.extend([b'',wire[:-1],wire+b'\0',mutate(wire,0,u32(0)),mutate(wire,4,u32(0x202)),mutate(wire,4,u32(3)),
       build(3,2,1,False,0,hraw,attributes(3,2,1,False,0)+[('channels','chlist',ch)])[0],
       build(3,2,1,False,0,hraw,attributes(3,2,1,False,0)+[('tiles','tiledesc',b'x')])[0],
       attr_variant(0,'chlist',mutate(ch,0,b'R')),attr_variant(0,'chlist',mutate(ch,2,u32(2))),
       attr_variant(0,'chlist',mutate(ch,7,b'\1')),attr_variant(0,'chlist',mutate(ch,10,u32(2))),
       attr_variant(0,'chlist',ch[:-1]),attr_variant(1,'compression',b'\1'),
       attr_variant(2,'box2i',struct.pack('<iiii',1,0,3,1)),attr_variant(3,'box2i',struct.pack('<iiii',0,0,3,1)),
       attr_variant(4,'lineOrder',b'\1'),attr_variant(5,'float',struct.pack('<f',2)),
       attr_variant(6,'v2f',struct.pack('<ff',0,1)),attr_variant(7,'float',struct.pack('<f',0)),
       mutate(wire,table+4,u32(1)),mutate(wire,table,u32(offsets[0]+1)),mutate(wire,table+8,u32(offsets[0])),
       mutate(wire,offsets[0],u32(1)),mutate(wire,offsets[0]+4,u32(0)),mutate(wire,offsets[0]+4,u32(17)),
       mutate(zipwire,zo[0]+8,b'\0'),mutate(zipwire,zo[1]+4,u32(zm[1]['raw']+1)),
       mutate(wire,wire.index(b'comments\0string\0')+len(b'comments\0string\0'),u32(0xffffffff))])
    text+='fn Refuse(raw:bytes,p:int64,i:int32,o:int32,c:int32,k:int64,t:int64){const r=Image.DecodeOpenExrChannelBits(raw,p,i,o,c,k,t);Assert(!r.Ok);AssertEq(r.Data.Len(),0);}\n'
    text+='@Test fn Refusals(){'+''.join(f'Refuse(Crypto.HexDecodeBytes("{x.hex()}"),4194304,33554432,67108864,16384,1000000,2000000000);' for x in bad)+'}\n'
    hwork=rows[0]['work'];zwork=rows[2]['work']
    text+=f'@Test fn LimitsAndRetry(){{const raw=Crypto.HexDecodeBytes("{wire.hex()}");Refuse(raw,5,{len(wire)},36,2,1000000,{hwork});Refuse(raw,6,{len(wire)-1},36,2,1000000,{hwork});Refuse(raw,6,{len(wire)},35,2,1000000,{hwork});Refuse(raw,6,{len(wire)},36,1,1000000,{hwork});Refuse(raw,6,{len(wire)},36,2,1000000,{hwork-1});Assert(Image.DecodeOpenExrChannelBits(raw,6,{len(wire)},36,2,1000000,{hwork}).Ok);const z=Crypto.HexDecodeBytes("{zipwire.hex()}");Refuse(z,51,{len(zipwire)},306,2,1000000,{zwork-1});Refuse(z,51,{len(zipwire)},306,2,1,{zwork});Assert(Image.DecodeOpenExrChannelBits(z,51,{len(zipwire)},306,2,1000000,{zwork}).Ok);}}\n'
    a.tests.write_text(text);a.output.write_text(json.dumps(dict(scope='Original tiny exact channel bits; separate developer FFmpeg float conversion observations, no colour or alpha conversion in product',fixtures=rows,malformed=len(bad)),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
