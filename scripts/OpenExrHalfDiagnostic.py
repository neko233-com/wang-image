#!/usr/bin/env python3
"""Developer-only narrow HALF diagnostic from exact already tested wire literals."""
import argparse,hashlib,json,math,pathlib,re,struct,subprocess,tempfile,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
def parse(wire):
    assert struct.unpack_from('<II',wire)==(20000630,2);at=8;attrs={}
    while wire[at]:
        e=wire.index(0,at);name=wire[at:e].decode();at=e+1;e=wire.index(0,at);kind=wire[at:e].decode();at=e+1
        n=struct.unpack_from('<I',wire,at)[0];at+=4;assert name not in attrs and at+n<=len(wire)
        attrs[name]=(kind,wire[at:at+n]);at+=n
    at+=1;assert attrs['channels'][1]==b'B\0'+struct.pack('<iB3xii',1,0,1,1)+b'G\0'+struct.pack('<iB3xii',1,0,1,1)+b'R\0'+struct.pack('<iB3xii',1,0,1,1)+b'\0'
    x0,y0,x1,y1=struct.unpack('<4i',attrs['dataWindow'][1]);w=x1-x0+1;h=y1-y0+1;assert x0==y0==0
    comp=attrs['compression'][1][0];block=16 if comp==3 else 1;count=(h+block-1)//block;offsets=struct.unpack_from('<'+'Q'*count,wire,at);at+=count*8
    planes=[bytearray() for _ in range(3)];chunks=[]
    for y,offset in zip(range(0,h,block),offsets):
        assert offset==at;row,n=struct.unpack_from('<iI',wire,at);assert row==y;at+=8;payload=wire[at:at+n];at+=n
        rows=min(block,h-y);exact=w*rows*6
        if n<exact:
            assert comp==3;r=zlib.decompress(payload);assert len(r)==exact
            restored=bytearray([r[0]])
            for v in r[1:]:restored.append((restored[-1]+v-128)&255)
            split=(exact+1)//2;raw=bytes(v for pair in zip(restored[:split],restored[split:]) for v in pair)
        else:assert n==exact;raw=payload
        assert len(raw)==exact
        for yy in range(rows):
            row=raw[yy*w*6:(yy+1)*w*6]
            for cc in range(3):planes[cc]+=row[cc*w*2:(cc+1)*w*2]
        chunks.append(dict(y=y,rows=rows,stored=n,raw=exact,raw_sha256=sha(raw)))
    assert at==len(wire)
    rgb=b''.join(planes[c][i*2:i*2+2] for i in range(w*h) for c in (2,1,0))
    return w,h,planes,rgb,chunks
def ieee_half_float_word(u):
    sign=(u>>15)<<31;e=(u>>10)&31;f=u&1023
    assert e!=31 # finite only
    if e:return sign|((e+112)<<23)|(f<<13)
    if not f:return sign
    p=f.bit_length()-1
    return sign|((p+103)<<23)|((f-(1<<p))<<(23-p))
def words(b):return list(struct.unpack('<'+'I'*(len(b)//4),b))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--ffmpeg',type=pathlib.Path,required=True);ap.add_argument('--root',type=pathlib.Path,required=True);ap.add_argument('--out',type=pathlib.Path,required=True);a=ap.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    r=a.root;ref=(r/'reference.json').read_bytes();test=(r/'integration/tests/OpenExr.test.wang').read_bytes();assert sha(ref)=='c7262de89a301e16018e9f3c20134128aa5d5c2d27da676315c64a934d498a78' and sha(test)=='b1d1940b5219efb5f0432586e8326096a2101592e8b44e75523d95aaf8de661c'
    a.out.mkdir();prior={x['name']:x for x in json.loads(ref)['fixtures']};result=[]
    for name in ('HalfRaw','ZipFullAndStoredTail'):
        wire=bytes.fromhex(re.search(rb'@Test fn '+name.encode()+rb'\(\)\{const raw=Crypto.HexDecodeBytes\("([a-f0-9]+)"\)',test)[1].decode())
        old=prior[name];assert sha(wire)==old['wire_sha256']
        w,h,planes,rgb,chunks=parse(wire);assert sha(rgb)==old['bits_sha256']
        # FFmpeg GBR order versus stored BGR. Independent manual integer
        # IEEE754 reconstruction cross-checked against Python struct half.
        half=b''.join(planes[c] for c in (1,0,2));fp=bytearray()
        for (u,) in struct.iter_unpack('<H',half):
            manual=struct.pack('<I',ieee_half_float_word(u));builtin=struct.pack('<f',struct.unpack('<e',struct.pack('<H',u))[0]);assert manual==builtin;fp+=manual
        fp=bytes(fp);assert sha(fp)==old['ffmpeg_expected_float_sha256']
        with tempfile.TemporaryDirectory(prefix='wang-exr-half-diag-') as tmp:
            src=pathlib.Path(tmp)/'tiny.exr';src.write_bytes(wire)
            commands=[('float32',['-pix_fmt','gbrpf32le']),('native',[])]
            observed={}
            for label,flags in commands:
                args=[str(a.ffmpeg),'-v','info','-threads','1','-noautorotate','-i',str(src),'-frames:v','1',*flags,'-f','rawvideo','-']
                q=subprocess.run(args,capture_output=True,timeout=8);err=q.stderr.decode(errors='replace').replace(str(src),'tiny.exr')
                (a.out/(name+'-'+label+'.out')).write_bytes(q.stdout);(a.out/(name+'-'+label+'.err')).write_text(err)
                info=[x.strip() for x in err.splitlines() if 'Stream #' in x and 'Video:' in x]
                obs=dict(exit=q.returncode,bytes=len(q.stdout),sha256=sha(q.stdout),info=info)
                if label=='float32' and len(q.stdout)==len(fp):
                    actual=words(q.stdout);want=words(fp);diff=[]
                    for i,(x,y) in enumerate(zip(actual,want)):
                        if x!=y:
                            plane,idx=divmod(i,w*h);diff.append(dict(channel='GBR'[plane],x=idx%w,y=idx//w,expected_bits=f'{y:08x}',actual_bits=f'{x:08x}',expected=struct.unpack('<f',struct.pack('<I',y))[0],actual=struct.unpack('<f',struct.pack('<I',x))[0]))
                    obs.update(exact=not diff,diff=diff)
                    assert sha(q.stdout)==old['ffmpeg_sha256'] # exact prior observation repeat of tiny discrepancy only
                if label=='native':
                    obs.update(exact_half=q.stdout==half,exact_float=q.stdout==fp)
                    if len(q.stdout)==len(half):
                        obs['words_le16']=[x[0] for x in struct.iter_unpack('<H',q.stdout)]
                observed[label]=obs
        result.append(dict(name=name,w=w,h=h,wire_sha256=sha(wire),decoded_raw_bits_sha256=sha(rgb),manual_expected_planar_float_sha256=sha(fp),expected_half_planar_sha256=sha(half),chunks=chunks,observed=observed))
    (a.out/'Diagnostic.json').write_text(json.dumps(dict(scope='Two prior exact finite HALF files only, independent wire parse/predictor and IEEE754 integer conversion, FFmpeg native and explicit float output observations; no product execution or corrected codec claim',fixtures=result),indent=2,sort_keys=True)+'\n')
    print(sha((a.out/'Diagnostic.json').read_bytes()))
if __name__=='__main__':main()
