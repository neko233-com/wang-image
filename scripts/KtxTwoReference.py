#!/usr/bin/env python3
"""Independent tiny canonical KTX2 struct reference (no external runtime)."""
import argparse,hashlib,json,pathlib,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
MAGIC=bytes.fromhex('ab4b5458203230bb0d0a1a0a')
# Khronos canonical dfdutils Vulkan mapping, explicit descriptors not product formula.
FORMATS={37:(0,1,[(0,8,0),(8,8,1),(16,8,2),(24,8,15)]),43:(0,1,[(0,8,0),(8,8,1),(16,8,2),(24,8,15)])}
for v,block,model,descs in ((131,8,128,[(0,64,0)]),(133,8,128,[(0,64,1)]),(135,16,129,[(0,64,15),(64,64,0)]),(137,16,130,[(0,64,15),(64,64,0)]),(145,16,134,[(0,128,0)]),(147,8,161,[(0,64,2)]),(149,8,161,[(0,64,2),(0,64,15)]),(151,16,161,[(0,64,15),(64,64,2)]),(157,16,162,[(0,128,0)])):
    FORMATS[v]=FORMATS[v+1]=(block,model,descs)
def dfd(v):
    block,model,descs=FORMATS[v];srgb=v==43 or (v>=131 and v%2==0)
    samples=b''.join(struct.pack('<HBB4BII',off,bits-1,ch|(16 if srgb and ch==15 else 0),0,0,0,0,0,0xffffffff if block else 255) for off,bits,ch in descs)
    basic=struct.pack('<IHH4B4B8B',0,2,24+len(samples),model,1,2 if srgb else 1,0,*(3,3,0,0) if block else (0,0,0,0),block or 4,0,0,0,0,0,0,0)+samples
    return struct.pack('<I',len(basic)+4)+basic
def kv(key,value):
    pair=key+b'\0'+value;return struct.pack('<I',len(pair))+pair+b'\0'*(-len(pair)%4)
def build(v,w,h,payloads,meta=b''):
    block=FORMATS[v][0];desc=dfd(v);count=len(payloads);start=80+24*count;metaStart=start+len(desc) if meta else 0
    head=MAGIC+struct.pack('<9I4I2Q',v,1,w,h,0,0,1,count,0,start,len(desc),metaStart,len(meta),0,0);assert len(head)==80
    tail=bytearray(desc+meta);rows=[None]*count
    for i in reversed(range(count)):
        x,y=max(1,w>>i),max(1,h>>i);b=payloads[i];expected=x*y*4 if not block else len(range(0,x,4))*len(range(0,y,4))*block;assert len(b)==expected
        tail+=b'\0'*(- (start+len(tail))%(block or 4));rows[i]=(x,y,start+len(tail),b);tail+=b
    index=b''.join(struct.pack('<3Q',off,len(b),len(b)) for _,_,off,b in rows);return head+index+tail,rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--tests',type=pathlib.Path,required=True);a=ap.parse_args();text='import "../src/Image.wang" as Image;\n';obs=[];wires={}
    for j,v in enumerate(sorted(FORMATS)):
        block=FORMATS[v][0];orient=('rd','ru','')[j%3];meta=kv(b'KTXorientation',orient.encode()+b'\0') if orient else b''
        if v==37:w,h=3,2;ps=[bytes.fromhex('deafbe00ff00128000ff00ffffffffff00f0000102030405'),bytes.fromhex('aabbcc00')];meta+=kv(b'vendor',b'\x00\xff\x80')
        elif v==131:w,h=7,5;ps=[bytes(range(32)),bytes(range(40,48)),bytes(range(80,88))]
        else:w,h=1,1;ps=[bytes((j*17+k)%256 for k in range(block or 4))]
        raw,rows=build(v,w,h,ps,meta);wires[v]=raw;name=f'Vk{v}';record=dict(vk=v,wire_bytes=len(raw),wire_sha256=sha(raw),dfd_sha256=sha(dfd(v)),metadata_bytes=len(meta),mips=[])
        text+=f'@Test fn {name}(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");'
        for i,(mw,mh,off,b) in enumerate(rows):
            record['mips'].append(dict(width=mw,height=mh,offset=off,bytes=len(b),sha256=sha(b)))
            text+=f'const m{i}=Image.InspectKtx2(raw,{i},{len(raw)},{len(rows)},{len(meta)});Assert(m{i}.Ok);AssertEq(m{i}.Data.Len(),0);AssertEq(m{i}.Width,{w});AssertEq(m{i}.Height,{h});AssertEq(m{i}.MipLevels,{len(rows)});AssertEq(m{i}.MipIndex,{i});AssertEq(m{i}.MipWidth,{mw});AssertEq(m{i}.MipHeight,{mh});AssertEq(m{i}.Offset,{off});AssertEq(m{i}.Length,{len(b)});AssertEq(m{i}.VkFormat,{v});AssertEq(m{i}.BlockBytes,{block});AssertEq(m{i}.Orientation,"{orient}");const r{i}=Image.ReadKtx2Mip(raw,{i},{len(raw)},{len(rows)},{len(meta)},{len(b)});Assert(r{i}.Ok);AssertEq(Crypto.HexEncode(r{i}.Data),"{b.hex()}");'
        first=rows[0];text+=f'raw[{first[2]}]={first[3][0]^255};AssertEq(Crypto.HexEncode(r0.Data),"{first[3].hex()}");}}\n';obs.append(record)
    old=wires[131];simple=wires[133];start=80+24*3;bad=[b'',old[:79],old[:-1],old+b'\0']
    def mut(raw,p,n):return raw[:p]+struct.pack('<I',n)+raw[p+4:]
    for p,n in [(0,0),(4,0),(8,0),(12,140),(16,2),(20,0),(20,8193),(24,0),(28,1),(32,1),(36,6),(40,0),(40,15),(44,1),(48,start+4),(52,0),(56,1),(60,65540),(64,1),(68,1),(72,1),(76,1),(84,1),(92,1),(100,1),(80,0),(88,31),(96,33),(104,0),(112,9),(120,7),(start,0),(start+4,1),(start+8,0),(start+12,0),(start+16,0),(start+20,16),(start+24,1),(start+28,0),(start+32,1),(start+36,1),(start+40,0)]:bad.append(mut(old,p,n))
    def withmeta(m):return build(133,1,1,[bytes(8)],m)[0]
    bad += [withmeta(kv(b'KTXorientation',b'rd')),withmeta(kv(b'KTXorientation',b'ld\0')),withmeta(kv(b'KTXorientation',b'rd\0\0')),withmeta(kv(b'KTXother',b'x')),withmeta(kv(b'ktxother',b'x')),withmeta(kv(b'b',b'x')+kv(b'a',b'y')),withmeta(kv(b'a',b'x')+kv(b'a',b'y')),withmeta(kv(b'',b'x')),withmeta(kv(b'\xff',b'x')),withmeta(kv(b'a'*64,b'x')),withmeta(b''.join(kv(f'{i:02}'.encode(),b'') for i in range(65)))]
    pad=bytearray(withmeta(kv(b'a',b'x')));pad[104+len(dfd(133))+7]=1;bad.append(bytes(pad))
    virtual=mut(mut(simple[:104],20,8192),24,8192);bad.append(virtual)
    text+='fn Refuse(raw:bytes){const m=Image.InspectKtx2(raw,0,67108864,14,65536);Assert(!m.Ok);AssertEq(m.Data.Len(),0);const r=Image.ReadKtx2Mip(raw,0,67108864,14,65536,67108864);Assert(!r.Ok);AssertEq(r.Data.Len(),0);}\n@Test fn Refusals(){'+''.join(f'Refuse(Crypto.HexDecodeBytes("{b.hex()}"));' for b in bad)+'}\n'
    metaLen=struct.unpack_from('<I',old,60)[0]
    text+=f'@Test fn LimitsAndRetry(){{const raw=Crypto.HexDecodeBytes("{old.hex()}");Assert(!Image.InspectKtx2(raw,-1,{len(old)},3,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,3,{len(old)},3,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,0,{len(old)-1},3,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,0,{len(old)},2,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,0,67108865,3,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,0,{len(old)},15,{metaLen}).Ok);Assert(!Image.InspectKtx2(raw,0,{len(old)},3,65537).Ok);Assert(!Image.ReadKtx2Mip(raw,0,{len(old)},3,{metaLen},31).Ok);Assert(!Image.ReadKtx2Mip(raw,2,{len(old)},3,{metaLen},0).Ok);Assert(!Image.ReadKtx2Mip(raw,2,{len(old)},3,{metaLen},67108865).Ok);const r=Image.ReadKtx2Mip(raw,2,{len(old)},3,{metaLen},8);Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"{bytes(range(80,88)).hex()}");}}\n'
    assert not a.tests.exists() and not a.output.exists();a.tests.write_text(text);a.output.write_text(json.dumps(dict(cases=obs,negative_count=len(bad),virtual_header_only=True),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
