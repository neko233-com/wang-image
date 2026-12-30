#!/usr/bin/env python3
"""Developer-only TIFF8 zlib strip fixtures, independent expected RGBA."""
import argparse,pathlib,struct,hashlib,json,subprocess,tempfile,zlib
from TiffReference import make,W,H

def image(little,photo,samples,short,mode='normal'):
    w,rgba,offset=make(little,photo,samples,short_offsets=short);e='<' if little else '>';form='H' if short else 'I'
    n=struct.unpack_from(e+'H',w,8)[0];tags={struct.unpack_from(e+'H',w,10+i*12)[0]:10+i*12 for i in range(n)}
    offs=struct.unpack_from(e+form*3,w,offset[273]);sizes=struct.unpack_from(e+form*3,w,offset[279]);out=bytearray(w[:offs[0]])
    raw=[w[p:p+n] for p,n in zip(offs,sizes)];strips=[]
    for i,b in enumerate(raw):
        # Three different independently generated DEFLATE block selections.
        if i==0:
            co=zlib.compressobj(0);encoded=co.compress(b)+co.flush()
        elif i==1:
            co=zlib.compressobj(6,zlib.DEFLATED,15,8,zlib.Z_FIXED);encoded=co.compress(b)+co.flush()
        else:encoded=zlib.compress(b,9)
        assert zlib.decompress(encoded)==b;strips.append(encoded)
    if mode=='adler':strips[1]=strips[1][:-1]+bytes([strips[1][-1]^1])
    elif mode=='truncated':strips[0]=strips[0][:-1]
    elif mode=='trailing':strips[0]+=b'\x00'
    elif mode=='concatenated':strips[0]+=zlib.compress(b'')
    elif mode=='short':strips[0]=zlib.compress(raw[0][:-1])
    elif mode=='long':strips[0]=zlib.compress(raw[0]+b'\0')
    elif mode=='dictionary':
        co=zlib.compressobj(zdict=b'abc');strips[0]=co.compress(raw[0])+co.flush()
    new_offsets=[];new_sizes=[]
    for b in strips:
        if len(out)%2:out.append(0)
        new_offsets.append(len(out));new_sizes.append(len(b));out.extend(b)
    struct.pack_into(e+'H',out,tags[259]+8,8)
    struct.pack_into(e+form*3,out,offset[273],*new_offsets);struct.pack_into(e+form*3,out,offset[279],*new_sizes)
    if mode=='unsupported32946':struct.pack_into(e+'H',out,tags[259]+8,32946)
    if mode=='stripOverlap':struct.pack_into(e+form,out,offset[273]+struct.calcsize(form),new_offsets[0])
    return bytes(out),rgba

def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);a=p.parse_args()
    lines=['import "../src/Image.wang" as Image;'];positive=[]
    def call(w,work=1000000,total=4000000):return f'Image.DecodeTiffDeflate(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3,{work},{total})'
    for name,little,photo,samples,short in [('GrayBe',False,0,1,True),('RgbLe',True,2,3,False),('RgbaBe',False,2,4,False)]:
        w,rgba=image(little,photo,samples,short);positive.append((name,w,rgba));lines.append(f'@Test fn {name}(){{const r={call(w)};Assert(r.Ok);AssertEq(r.Width,7);AssertEq(r.Height,5);AssertEq(r.HasAlpha,{str(samples==4).lower()});AssertEq(r.Orientation,1);AssertEq(Crypto.HexEncode(r.Data),"{rgba.hex()}");}}')
    for name,mode in [('LateAdler','adler'),('Truncation','truncated'),('Trailing','trailing'),('Concat','concatenated'),('ShortOutput','short'),('LongOutput','long'),('Dictionary','dictionary'),('OtherCompression','unsupported32946'),('Overlap','stripOverlap')]:
        w,_=image(True,2,4,False,mode);error='UnsupportedGeometryOrCompression' if mode=='unsupported32946' else ('StripExtentOrOrder' if mode=='stripOverlap' else 'DeflateStripExtent');lines.append(f'@Test fn {name}(){{const r={call(w)};Assert(!r.Ok);AssertEq(r.Error,"{error}");AssertEq(r.Data.Len(),0);}}')
    w,rgba=positive[-1][1:];old=make(True,2,4)[0];lines.append(f'@Test fn ScopeAndWork(){{const raw=Crypto.HexDecodeBytes("{w.hex()}");const good=Image.DecodeTiffDeflate(raw,35,8192,3,1000000,4000000);Assert(good.Ok);raw[0]=0;AssertEq(Crypto.HexEncode(good.Data),"{rgba.hex()}");AssertEq({call(w,1000000,3000000)}.Error,"DeflateWorkLimit");AssertEq({call(w,1,4000000)}.Error,"DeflateStripExtent");AssertEq(Image.DecodeTiff(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3).Error,"UnsupportedGeometryOrCompression");AssertEq({call(old)}.Error,"UnsupportedGeometryOrCompression");}}')
    with tempfile.TemporaryDirectory() as tmp:
        result=[]
        for name,w,rgba in positive:
            q=pathlib.Path(tmp)/(name+'.tif');q.write_bytes(w);decoded=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(q),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert decoded==rgba,name
            result.append(dict(name=name,bytes=len(w),sha256=hashlib.sha256(w).hexdigest(),rgba_sha256=hashlib.sha256(rgba).hexdigest()))
    a.test.write_text('\n'.join(lines)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
