#!/usr/bin/env python3
"""Original TIFF6 classic stripped synthetic fixtures and raw pixel oracle."""
import argparse,pathlib,struct,hashlib,json,subprocess,tempfile
W,H=7,5

def make(little,photo,samples,orientation=1,short_offsets=False):
 endian='<' if little else '>';p=lambda f,*v:struct.pack(endian+f,*v);rows=2;strips=[];rgba=[]
 for y in range(H):
  row=bytearray()
  for x in range(W):
   if samples==1:
    v=(x*37+y*19)%256;row.append(v);g=255-v if photo==0 else v;rgba.extend((g,g,g,255))
   else:
    r=(x*31+y*7+17)%256;g=(x*13+y*23+29)%256;b=(x*17+y*11+47)%256;a=(x*47+y*53)%256;row.extend((r,g,b) if samples==3 else (r,g,b,a));rgba.extend((r,g,b,a if samples==4 else 255))
  if y%rows==0:strips.append(bytearray())
  strips[-1].extend(row)
 def short(tag,*vals):return (tag,3,len(vals),p('H'*len(vals),*vals))
 def long(tag,*vals):return (tag,4,len(vals),p('I'*len(vals),*vals))
 def rational(tag,a,b):return (tag,5,1,p('II',a,b))
 def string(tag,v):return (tag,2,len(v),v)
 fields=[long(256,W),short(257,H),short(258,*([8]*samples)),short(259,1),short(262,photo),short(266,1),(short if short_offsets else long)(273,*([0]*len(strips))),short(274,orientation),short(277,samples),long(278,rows),(short if short_offsets else long)(279,*map(len,strips)),rational(282,72,1),rational(283,72,1),short(284,1),short(296,2),string(305,b'Wang synthetic fixture\0'),short(339,*([1]*samples))]
 if samples==4:fields.append(short(338,2))
 fields.sort();base=8+2+12*len(fields)+4;blob=bytearray();offsets={}
 for tag,typ,count,value in fields:
  if len(value)>4:
   if (base+len(blob))%2:blob.append(0)
   offsets[tag]=base+len(blob);blob.extend(value)
 stripoffs=[]
 for strip in strips:
  if (base+len(blob))%2:blob.append(0)
  stripoffs.append(base+len(blob));blob.extend(strip)
 replacement=(short if short_offsets else long)(273,*stripoffs)[3];q=offsets[273]-base;blob[q:q+len(replacement)]=replacement
 out=bytearray((b'II' if little else b'MM')+p('HI',42,8)+p('H',len(fields)))
 for tag,typ,count,value in fields:out.extend(p('HHI',tag,typ,count)+(p('I',offsets[tag]) if tag in offsets else value.ljust(4,b'\0')))
 out.extend(p('I',0));out.extend(blob);return bytes(out),bytes(rgba),offsets

def positives():return [('LittleRgb',*make(True,2,3)[:2],1,False),('BigWhiteGray',*make(False,0,1,1,True)[:2],1,False),('LittleRgba',*make(True,2,4)[:2],1,True),('BigOrientation',*make(False,2,3,6)[:2],6,False),('LittleBlackGray',*make(True,1,1)[:2],1,False)]
def negatives():
 w,_,offset=make(True,2,4);n=struct.unpack_from('<H',w,8)[0];tags={struct.unpack_from('<H',w,10+i*12)[0]:10+i*12 for i in range(n)}
 def setval(at,form,val):b=bytearray(w);struct.pack_into('<'+form,b,at,val);return bytes(b)
 return [('Compressed',setval(tags[259]+8,'H',5),'UnsupportedGeometryOrCompression'),('AssociatedAlpha',setval(tags[338]+8,'H',1),'UnsupportedRgbAlpha'),('BadOrientation',setval(tags[274]+8,'H',9),'UnsupportedGeometryOrCompression'),('MultiIfd',setval(10+n*12,'I',8),'UnsupportedMultipleIfd'),('DuplicateTag',setval(tags[257],'H',256),'UnsupportedOrUnsortedTag'),('BadStripCount',setval(tags[279]+4,'I',2),'StripCount'),('StripInMetadata',setval(offset[273],'I',8),'StripMetadataOverlap'),('StripOrder',setval(offset[273]+4,'I',struct.unpack_from('<I',w,offset[273])[0]),'StripExtentOrOrder'),('MetadataOverlap',setval(tags[279]+8,'I',offset[273]),'TagOverlap'),('Truncated',w[:-3],'StripExtentOrOrder'),('BigTiff',setval(2,'H',43),'UnsupportedTiffVersion')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--test',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args();rows=positives();lines=['import "../src/Tiff.wang" as Tiff;']
 for name,w,rgba,ori,alpha in rows:
  lines.append(f'@Test fn {name}(){{const r=Tiff.DecodeTiff(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3);Assert(r.Ok);AssertEq(r.Width,7);AssertEq(r.Height,5);AssertEq(r.Orientation,{ori});Assert(r.OrientationPresent);AssertEq(r.HasAlpha,{str(alpha).lower()});AssertEq(Crypto.HexEncode(r.Data),"{rgba.hex()}");}}')
 for name,w,code in negatives():lines.append(f'@Test fn {name}(){{const r=Tiff.DecodeTiff(Crypto.HexDecodeBytes("{w.hex()}"),35,8192,3);Assert(!r.Ok);AssertEq(r.Error,"{code}");AssertEq(r.Data.Len(),0);}}')
 w=rows[0][1];lines.append(f'@Test fn LimitsAndDetachedOutput(){{const data=Crypto.HexDecodeBytes("{w.hex()}");const r=Tiff.DecodeTiff(data,35,8192,3);Assert(r.Ok);data[0]=0;AssertEq(Crypto.HexEncode(r.Data),"{rows[0][2].hex()}");const raw=Crypto.HexDecodeBytes("{w.hex()}");Assert(!Tiff.DecodeTiff(raw,34,8192,3).Ok);Assert(!Tiff.DecodeTiff(raw,35,raw.Len()-1,3).Ok);Assert(!Tiff.DecodeTiff(raw,35,8192,2).Ok);}}')
 if a.test:a.test.write_text('\n'.join(lines)+'\n')
 result=[]
 with tempfile.TemporaryDirectory() as d:
  for n,w,r,ori,alpha in rows:
   if a.ffmpeg:
    path=pathlib.Path(d)/(n+'.tiff');path.write_bytes(w);actual=subprocess.check_output([str(a.ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert actual==r,n
   result.append(dict(name=n,bytes=len(w),tiff_sha256=hashlib.sha256(w).hexdigest(),rgba_sha256=hashlib.sha256(r).hexdigest()))
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
