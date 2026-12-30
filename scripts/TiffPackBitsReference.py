#!/usr/bin/env python3
"""Independent TIFF PackBits wire generation; existing synthetic TIFF metadata reused."""
import argparse,pathlib,struct,hashlib,json,subprocess,tempfile
from TiffReference import make,W,H
def pack(row,noops=False):
    out=bytearray();at=0
    if noops:out.append(128)
    while at<len(row):
        end=at+1
        while end<len(row) and row[end]==row[at] and end-at<128:end+=1
        if end-at>=2:out.extend((257-(end-at),row[at]));at=end;continue
        start=at;at+=1
        while at<len(row) and at-start<128:
            if at+1<len(row) and row[at]==row[at+1]:break
            at+=1
        out.append(at-start-1);out.extend(row[start:at])
    return bytes(out)
def metadata(little,photo,samples,short):
    wire,_,_=make(little,photo,samples,short_offsets=short);endian='<' if little else '>';n=struct.unpack_from(endian+'H',wire,8)[0]
    entries={struct.unpack_from(endian+'H',wire,10+i*12)[0]:10+i*12 for i in range(n)}
    table=lambda tag:struct.unpack_from(endian+'I',wire,entries[tag]+8)[0]
    form='H' if short else 'I';offsets=struct.unpack_from(endian+form*3,wire,table(273));return bytearray(wire[:offsets[0]]),entries,table(273),table(279),endian,form
def image(little,photo,samples,short,noops=True,override=None):
    raw,entries,offtable,counttable,endian,form=metadata(little,photo,samples,short)
    rows=[];rgba=[]
    for y in range(H):
        row=bytearray()
        for x in range(W):
            v=(y*31+(x//3)*77)%256
            if samples==1:row.append(v);g=255-v if photo==0 else v;rgba.extend([g,g,g,255])
            else:
                r=v;g=v;b=(x*19+y*11)%256;a=0 if x%3==0 else (x*37+y*19)%256
                row.extend([r,g,b] if samples==3 else [r,g,b,a]);rgba.extend([r,g,b,a if samples==4 else 255])
        rows.append(pack(row,noops))
    strips=[b''.join(rows[i:i+2])+(b'\x80' if noops else b'') for i in range(0,H,2)]
    if override is not None:strips[0]=override
    struct.pack_into(endian+'H',raw,entries[259]+8,32773)
    offsets=[];counts=[]
    for strip in strips:
        if len(raw)%2:raw.append(0)
        offsets.append(len(raw));counts.append(len(strip));raw.extend(strip)
    struct.pack_into(endian+form*3,raw,offtable,*offsets);struct.pack_into(endian+form*3,raw,counttable,*counts)
    return bytes(raw),bytes(rgba),strips
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args()
    lines=['import "../src/Image.wang" as Image;'];rows=[];meta=[]
    for name,little,photo,samples,short in [('GrayBe',False,0,1,True),('RgbLe',True,2,3,False),('RgbaBe',False,2,4,False)]:
        w,rgba,_=image(little,photo,samples,short);rows.append((name,w,rgba))
        lines.append(f'@Test fn {name}(){{const r=Image.DecodeTiff(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3);Assert(r.Ok);AssertEq(r.Width,7);AssertEq(r.Height,5);AssertEq(r.HasAlpha,{str(samples==4).lower()});AssertEq(Crypto.HexEncode(r.Data),"{rgba.hex()}");}}')
    _,_,strips=image(True,1,1,False)
    invalid=[('RepeatCrossesRow',bytes([249,42])+strips[0]),('LiteralCrossesRow',bytes([7])+bytes(8)+strips[0]),('TruncatedLiteral',bytes([6,1,2])),('TruncatedRepeat',bytes([250])),('NoOutput',bytes([128,128])),('ExtraOutput',strips[0]+bytes([0,1]))]
    for name,b in invalid:
        w,_,_=image(True,1,1,False,override=b)
        lines.append(f'@Test fn {name}(){{const r=Image.DecodeTiff(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3);Assert(!r.Ok);AssertEq(r.Error,"PackBitsRowExtent");AssertEq(r.Data.Len(),0);}}')
    if a.test:a.test.write_text('\n'.join(lines)+'\n')
    with tempfile.TemporaryDirectory() as d:
        for name,w,rgba in rows:
            if a.ffmpeg:
                q=pathlib.Path(d)/(name+'.tiff');q.write_bytes(w);raw=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(q),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert raw==rgba,name
            meta.append(dict(name=name,bytes=len(w),tiff_sha256=hashlib.sha256(w).hexdigest(),rgba_sha256=hashlib.sha256(rgba).hexdigest()))
    print(json.dumps(meta,sort_keys=True))
if __name__=='__main__':main()
