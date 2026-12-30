#!/usr/bin/env python3
"""Independent TIFF8 horizontal differencing synthetic fixtures and decoder comparison."""
import argparse,pathlib,struct,hashlib,json,subprocess,tempfile,zlib
from TiffReference import W,H

def image(little,photo,samples,predictor=2,compression=8,width=W,height=H):
    e='<' if little else '>';p=lambda f,*v:struct.pack(e+f,*v);strips=[];rgba=bytearray();raw_rows=[]
    for y in range(height):
        raw=bytearray()
        for x in range(width):
            r=(x*193+y*71+251)%256;g=(x*23+y*97+13)%256;b=(x*101+y*37+197)%256;a=(x*127+y*83)%256
            if samples==1:raw.append(r);v=255-r if photo==0 else r;rgba.extend((v,v,v,255))
            else:raw.extend((r,g,b) if samples==3 else (r,g,b,a));rgba.extend((r,g,b,a if samples==4 else 255))
        raw_rows.append(raw);diff=bytes(v if k<samples or predictor!=2 else (v-raw[k-samples])%256 for k,v in enumerate(raw))
        if y%2==0:strips.append(bytearray())
        strips[-1].extend(diff)
    encoded=[zlib.compress(bytes(b),9) if compression==8 else bytes(b) for b in strips];count=len(encoded)
    def short(tag,*vals):return (tag,3,len(vals),p('H'*len(vals),*vals))
    def long(tag,*vals):return (tag,4,len(vals),p('I'*len(vals),*vals))
    fields=[long(256,width),long(257,height),short(258,*([8]*samples)),short(259,compression),short(262,photo),long(273,*([0]*count)),short(274,1),short(277,samples),long(278,2),long(279,*map(len,encoded)),short(284,1),short(317,predictor)]
    if samples==4:fields.append(short(338,2))
    fields.sort();base=8+2+12*len(fields)+4;blob=bytearray();offsets={}
    for tag,typ,n,value in fields:
        if len(value)>4:
            if (base+len(blob))%2:blob.append(0)
            offsets[tag]=base+len(blob);blob.extend(value)
    stripoffs=[]
    for b in encoded:
        if (base+len(blob))%2:blob.append(0)
        stripoffs.append(base+len(blob));blob.extend(b)
    if count>1:
        at=offsets[273]-base;blob[at:at+4*count]=p('I'*count,*stripoffs)
    else:fields=[long(273,*stripoffs) if x[0]==273 else x for x in fields]
    out=bytearray((b'II' if little else b'MM')+p('HIH',42,8,len(fields)))
    for tag,typ,n,v in fields:out.extend(p('HHI',tag,typ,n)+(p('I',offsets[tag]) if tag in offsets else v.ljust(4,b'\0')))
    out.extend(p('I',0));out.extend(blob);return bytes(out),bytes(rgba)

def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);a=p.parse_args()
    rows=[];lines=['import "../src/Image.wang" as Image;']
    for name,little,photo,samples,w,h in [('GrayBe',False,0,1,7,5),('RgbLe',True,2,3,7,5),('RgbaBe',False,2,4,7,5),('OnePixelRow',True,2,4,1,3)]:
        wire,raw=image(little,photo,samples,width=w,height=h);rows.append((name,wire,raw));lines.append(f'@Test fn {name}(){{const r=Image.DecodeTiffDeflate(Crypto.HexDecodeBytes("{wire.hex()}"),{w*h},8192,3,1000000,4000000);Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.HasAlpha,{str(samples==4).lower()});AssertEq(Crypto.HexEncode(r.Data),"{raw.hex()}");}}')
    bad,_=image(True,2,4,predictor=3);raw,_=image(True,2,4,predictor=2,compression=1);wire,rgba=rows[2][1:];rows1,_=image(True,2,4,predictor=1)
    # Exact aggregate boundary: derive all strip byte lengths from directory,
    # then use same count/work units independently of product. Predictor2
    # adds precisely 140 extra sample units on this 7x5 RGBA fixture.
    n=struct.unpack_from('>H',wire,8)[0];tags={struct.unpack_from('>H',wire,10+12*i)[0]:10+12*i for i in range(n)};at=struct.unpack_from('>I',wire,tags[279]+8)[0];c=struct.unpack_from('>III',wire,at);exact=3*1000000+2*35*4+35+sum(c)
    lines.append(f'@Test fn WorkAndScope(){{const raw=Crypto.HexDecodeBytes("{wire.hex()}");const good=Image.DecodeTiffDeflate(raw,35,8192,3,1000000,{exact});Assert(good.Ok);AssertEq(Crypto.HexEncode(good.Data),"{rgba.hex()}");AssertEq(Image.DecodeTiffDeflate(raw,35,8192,3,1000000,{exact-1}).Error,"DeflateWorkLimit");AssertEq(Image.DecodeTiffDeflate(Crypto.HexDecodeBytes("{bad.hex()}"),35,8192,3,1000000,4000000).Error,"UnsupportedLayout");AssertEq(Image.DecodeTiff(Crypto.HexDecodeBytes("{raw.hex()}"),35,8192,3).Error,"UnsupportedLayout");AssertEq(Image.DecodeTiff(raw,35,8192,3).Error,"UnsupportedLayout");Assert(Image.DecodeTiffDeflate(Crypto.HexDecodeBytes("{rows1.hex()}"),35,8192,3,1000000,4000000).Ok);}}')
    result=[]
    with tempfile.TemporaryDirectory() as d:
        for name,w,rgba in rows:
            q=pathlib.Path(d)/(name+'.tif');q.write_bytes(w);decoded=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(q),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert decoded==rgba,name
            result.append(dict(name=name,bytes=len(w),sha256=hashlib.sha256(w).hexdigest(),rgba_sha256=hashlib.sha256(rgba).hexdigest()))
    a.test.write_text('\n'.join(lines)+'\n');print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
