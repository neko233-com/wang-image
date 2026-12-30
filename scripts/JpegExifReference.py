#!/usr/bin/env python3
"""Independent tiny TIFF IFD0 orientation fixtures on original mathematical JPEG reference."""
import importlib.util,struct,pathlib,argparse
p=argparse.ArgumentParser();p.add_argument('--baseline-reference',type=pathlib.Path,required=True);p.add_argument('--test',type=pathlib.Path,required=True);a=p.parse_args()
spec=importlib.util.spec_from_file_location('ref',a.baseline_reference);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw,pixels=m.make(9,5,1,1,3,False);insert=20;assert raw[:2]==b'\xff\xd8' and raw[insert:insert+2]==b'\xff\xdb'
def exif(endian,o,count=1,typ=3,offset=8,repeat=False,present=True):
 b=(b'II' if endian=='<' else b'MM')+struct.pack(endian+'HI',42,offset);b+=struct.pack(endian+'H',2 if repeat else int(present))
 if present:
  e=struct.pack(endian+'HHIH',274,typ,count,o)+b'\0\0';b+=e*(2 if repeat else 1)
 b+=b'\0'*4;v=b'Exif\0\0'+b;return b'\xff\xe1'+struct.pack('>H',len(v)+2)+v
forms=['import "../src/JpegDecode.wang" as Image;']
for name,e,val,present in [('LittleOrientation6',exif('<',6),6,True),('BigOrientation8',exif('>',8),8,True),('NoOrientation',exif('<',1,present=False),0,False)]:
 v=raw[:insert]+e+raw[insert:];forms.append(f'@Test fn {name}(){{const r=Image.DecodeJpeg(Crypto.HexDecodeBytes("{v.hex()}"),45,8192,16);Assert(r.Ok);AssertEq(r.Width,9);AssertEq(r.Height,5);AssertEq(r.ExifOrientationPresent,{str(present).lower()});AssertEq(r.ExifOrientation,{val});AssertEq(Crypto.HexEncode(r.Data),"{pixels.hex()}");}}')
neg=[exif('<',9),exif('<',6,count=2),exif('<',6,typ=4),exif('<',6,offset=0xffffffff),exif('<',6,repeat=True),exif('<',6)+exif('>',8)]
forms.append('@Test fn MalformedOrientationRefuses(){'+''.join(f'Assert(!Image.DecodeJpeg(Crypto.HexDecodeBytes("{(raw[:insert]+e+raw[insert:]).hex()}"),45,8192,16).Ok);' for e in neg)+'}')
a.test.write_text('\n'.join(forms)+'\n')
