#!/usr/bin/env python3
"""Original tiny KTX1 direct-payload oracle. No runtime external dependency."""
import argparse,hashlib,json,pathlib,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
MAGIC=bytes.fromhex('ab4b5458203131bb0d0a1a0a')
def words(endian,*n):return struct.pack(endian+str(len(n))+'I',*n)
def entry(endian,key,value):
    b=key+b'\0'+value;return words(endian,len(b))+b+b'\0'*(-len(b)%4)
def build(endian,w,h,internal,base,block,payloads,metadata=b''):
    raw=block==0
    head=MAGIC+words(endian,0x04030201,0x1401 if raw else 0,1,0x1908 if raw else 0,internal,base,w,h,0,0,1,len(payloads),len(metadata))
    assert len(head)==64
    result=head+metadata;rows=[]
    for i,payload in enumerate(payloads):
        mw=max(1,w>>i);mh=max(1,h>>i)
        expected=mw*mh*4 if raw else len(range(0,mw,4))*len(range(0,mh,4))*block
        assert len(payload)==expected and expected%4==0
        result+=words(endian,expected);rows.append((mw,mh,len(result),payload));result+=payload
    return result,rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--tests',type=pathlib.Path,required=True);a=ap.parse_args()
    rgb=[0x83f0,0x8c4c,0x9274,0x9275]
    rgba8=[0x83f1,0x8c4d,0x9276,0x9277]
    rgba16=[0x83f2,0x83f3,0x8c4e,0x8c4f,0x9278,0x9279,0x8e8c,0x8e8d,0x93b0,0x93d0]
    specs=[];wires={}
    for j,kind in enumerate(rgb+rgba8+rgba16):
        end='<' if j%2==0 else '>';base=0x1907 if kind in rgb else 0x1908;block=16 if kind in rgba16 else 8
        orient=['S=r,T=d','S=r,T=u',''][j%3];kv=entry(end,b'KTXorientation',orient.encode()+(b'\0' if j%2 else b'')) if orient else b''
        if j==0:
            # Exact odd 7×5 ->3×2 ->1×1 and engine-compatible orientation value 22 bytes.
            w,h=7,5;payloads=[bytes(range(32)),bytes(range(40,48)),bytes(range(80,88))]
        else:w,h=1,1;payloads=[bytes((j*17+k)%255 for k in range(block))]
        raw,rows=build(end,w,h,kind,base,block,payloads,kv);specs.append((f'Compressed{kind:X}',end,w,h,kind,base,block,orient,len(kv),raw,rows))
    for j,(kind,end) in enumerate(((0x8058,'<'),(0x8c43,'>'))):
        ori='S=r,T=u' if j else '';kv=entry(end,b'vendor',b'\x00\xff\x80')+ (entry(end,b'KTXorientation',ori.encode()+b'\0') if ori else b'')
        pixels=bytes.fromhex('deafbe00ff00128000ff00ffffffffff00f0000102030405')
        raw,rows=build(end,3,2,kind,0x1908,0,[pixels,bytes.fromhex('aabbcc00')],kv)
        specs.append((f'Raw{kind:X}',end,3,2,kind,0x1908,0,ori,len(kv),raw,rows))
    text='import "../src/Image.wang" as Image;\n';obs=[]
    for name,end,w,h,kind,base,block,orientation,kv,raw,rows in specs:
        wires[name]=raw;meta=dict(name=name,wire_bytes=len(raw),wire_sha256=sha(raw),little=end=='<',internal=kind,base=base,block=block,orientation=orientation,metadata_bytes=kv,mips=[])
        text+=f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");'
        for i,(mw,mh,offset,payload) in enumerate(rows):
            meta['mips'].append(dict(w=mw,h=mh,offset=offset,bytes=len(payload),sha256=sha(payload)))
            text+=f'const m{i}=Image.InspectKtx1(raw,{i},{len(raw)},{len(rows)},{kv});Assert(m{i}.Ok);AssertEq(m{i}.Data.Len(),0);AssertEq(m{i}.Width,{w});AssertEq(m{i}.Height,{h});AssertEq(m{i}.MipLevels,{len(rows)});AssertEq(m{i}.MipIndex,{i});AssertEq(m{i}.MipWidth,{mw});AssertEq(m{i}.MipHeight,{mh});AssertEq(m{i}.Offset,{offset});AssertEq(m{i}.Length,{len(payload)});AssertEq(m{i}.GlType,{0x1401 if block==0 else 0});AssertEq(m{i}.GlTypeSize,1);AssertEq(m{i}.GlFormat,{0x1908 if block==0 else 0});AssertEq(m{i}.GlInternalFormat,{kind});AssertEq(m{i}.GlBaseInternalFormat,{base});AssertEq(m{i}.BlockBytes,{block});Assert(m{i}.LittleEndian=={str(end=="<").lower()});AssertEq(m{i}.Orientation,"{orientation}");'
            text+=f'const r{i}=Image.ReadKtx1Mip(raw,{i},{len(raw)},{len(rows)},{kv},{len(payload)});Assert(r{i}.Ok);AssertEq(r{i}.Offset,{offset});AssertEq(Crypto.HexEncode(r{i}.Data),"{payload.hex()}");'
        first=rows[0];text+=f'raw[{first[2]}]={first[3][0]^255};AssertEq(Crypto.HexEncode(r0.Data),"{first[3].hex()}");}}\n'
        obs.append(meta)
    old=wires['Compressed83F0'];base_payload=[bytes(range(8))]
    def mut(raw,p,n,end='<'):return raw[:p]+words(end,n)+raw[p+4:]
    def withkv(kv):return build('<',1,1,0x83f1,0x1908,8,base_payload,kv)[0]
    bad=[b'',old[:63],old[:-1],old+b'\0']
    for p,n in [(0,0),(4,0),(8,0),(12,0),(16,0x1401),(20,2),(24,0x1908),(28,0x93b1),(32,0x1908),(36,0),(36,8193),(40,0),(44,1),(48,1),(52,6),(56,0),(56,15),(60,0xffffffff),(60,27),(64,0xffffffff),(92,31),(128,9)]:
        bad.append(mut(old,p,n))
    bad += [withkv(entry('<',b'KTXorientation',b'S=l,T=d')),withkv(entry('<',b'KTXorientation',b'S=r,T=d\x01')),withkv(entry('<',b'KTXorientation',b'S=r,T=d\0\0')),withkv(entry('<',b'KTXother',b'x')),withkv(entry('<',b'ktxother',b'x')),withkv(entry('<',b'a',b'1')+entry('<',b'a',b'2')),withkv(entry('<',b'',b'x')),withkv(entry('<',b'\xff',b'x')),withkv(entry('<',b'a'*64,b'x')),withkv(b''.join(entry('<',str(i).encode(),b'') for i in range(65))),withkv(words('<',4)+b'abcd')]
    pad=withkv(entry('<',b'a',b'x'));bad.append(pad[:71]+b'\x01'+pad[72:])
    over=mut(old,56,4)+words('<',8)+bytes(8);bad.append(over)
    virtual=mut(mut(old[:64],36,8192),40,8192);virtual=mut(virtual,60,0)+words('<',33554432);bad.append(virtual)
    text+='fn Refuse(raw:bytes){const r=Image.ReadKtx1Mip(raw,0,67108864,14,65536,67108864);Assert(!r.Ok);AssertEq(r.Data.Len(),0);const m=Image.InspectKtx1(raw,0,67108864,14,65536);Assert(!m.Ok);AssertEq(m.Data.Len(),0);}\n'
    text+='@Test fn Refusals(){'+''.join(f'Refuse(Crypto.HexDecodeBytes("{b.hex()}"));' for b in bad)+'}\n'
    text+=f'@Test fn LimitsAndRetry(){{const raw=Crypto.HexDecodeBytes("{old.hex()}");Assert(!Image.InspectKtx1(raw,-1,{len(old)},3,28).Ok);Assert(!Image.InspectKtx1(raw,3,{len(old)},3,28).Ok);Assert(!Image.InspectKtx1(raw,0,{len(old)-1},3,28).Ok);Assert(!Image.InspectKtx1(raw,0,{len(old)},2,28).Ok);Assert(!Image.InspectKtx1(raw,0,{len(old)},3,27).Ok);Assert(!Image.InspectKtx1(raw,0,67108865,3,28).Ok);Assert(!Image.InspectKtx1(raw,0,{len(old)},15,28).Ok);Assert(!Image.InspectKtx1(raw,0,{len(old)},3,65537).Ok);Assert(!Image.ReadKtx1Mip(raw,0,{len(old)},3,28,31).Ok);Assert(!Image.ReadKtx1Mip(raw,2,{len(old)},3,28,0).Ok);Assert(!Image.ReadKtx1Mip(raw,2,{len(old)},3,28,67108865).Ok);const r=Image.ReadKtx1Mip(raw,2,{len(old)},3,28,8);Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"{bytes(range(80,88)).hex()}");}}\n'
    a.tests.write_text(text);a.output.write_text(json.dumps(dict(cases=obs,negative_count=len(bad),virtual_header_only=True),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
