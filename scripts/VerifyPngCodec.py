#!/usr/bin/env python3
"""Independent tiny PNG fixture checker; optional FFmpeg is test-only."""
import argparse,hashlib,json,pathlib,struct,subprocess,zlib
W,H=7,5
rgba=bytes(v for y in range(H) for x in range(W) for v in ((17+29*x+11*y)%256,(39+7*x+37*y)%256,(101+13*x+23*y)%256,[0,64,128,255][(x+y)%4]))
def paeth(a,b,c):
    p=a+b-c;pa,pb,pc=abs(p-a),abs(p-b),abs(p-c);return a if pa<=pb and pa<=pc else b if pb<=pc else c
def decode(data):
    assert data[:8]==b'\x89PNG\r\n\x1a\n';at=8;parts=[];kinds=[]
    while at<len(data):
        assert len(data)-at>=12;n,t=struct.unpack_from('>I4s',data,at);assert n<=len(data)-at-12
        body=data[at+8:at+8+n];assert zlib.crc32(t+body)&0xffffffff==struct.unpack_from('>I',data,at+8+n)[0];kinds.append(t)
        if t==b'IHDR':assert body==struct.pack('>IIBBBBB',W,H,8,6,0,0,0)
        elif t==b'IDAT':parts.append(body)
        elif t==b'IEND':assert n==0 and at+12==len(data)
        else:raise ValueError(t)
        at+=12+n
    assert kinds[0]==b'IHDR' and kinds[-1]==b'IEND' and len(parts)>=1 and all(t==b'IDAT' for t in kinds[1:-1]);raw=zlib.decompress(b''.join(parts));assert len(raw)==H*(1+W*4)
    prior=bytes(W*4);out=b'';filters=[]
    for y in range(H):
        start=y*(1+W*4);kind=raw[start];assert kind<=4;filters.append(kind);row=bytearray()
        for i,b in enumerate(raw[start+1:start+1+W*4]):
            a=row[i-4] if i>=4 else 0;up=prior[i];c=prior[i-4] if i>=4 else 0;predict=(0,a,up,(a+up)//2,paeth(a,up,c))[kind];row.append((b+predict)%256)
        prior=bytes(row);out+=prior
    return out,filters
p=argparse.ArgumentParser();p.add_argument('stdout',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args();raw=a.stdout.read_bytes();assert len(raw)<8192;rows={}
for line in raw.decode('ascii').splitlines():
    k,v=line.split('=',1);assert k not in rows;rows[k]=bytes.fromhex(v)
assert set(rows)=={'stored','compressed','decoded'} and rows['decoded']==rgba
result=[]
for name in ('stored','compressed'):
    data=rows[name];pixels,filters=decode(data);assert pixels==rgba;assert filters==([0]*5 if name=='stored' else [0,1,2,3,4]);
    if a.ffmpeg:
        q=subprocess.run([str(a.ffmpeg.resolve(strict=True)),'-v','error','-f','image2pipe','-c:v','png','-i','pipe:0','-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],input=data,capture_output=True,check=True,timeout=10);assert not q.stderr and q.stdout==rgba
    result.append(dict(name=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),filters=filters,rgba_sha256=hashlib.sha256(pixels).hexdigest()))
print(json.dumps(dict(format='wang-image-png-stock-interop/1',width=W,height=H,fixtures=result,independent_zlib=True,decoder_ffmpeg=bool(a.ffmpeg)),sort_keys=True))
