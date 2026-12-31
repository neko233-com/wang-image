#!/usr/bin/env python3
"""Original tiny analytic and real libjpeg baseline JPEG/Exif-only reference."""
import argparse,hashlib,importlib.util,io,json,pathlib,struct,subprocess,sys,tempfile
sys.dont_write_bytecode=True

def sha(x):return hashlib.sha256(x).hexdigest()
def segment(marker,body):return bytes((255,marker))+struct.pack('>H',len(body)+2)+body
def ifd(little,entries,offset=8):
    e='<' if little else '>';head=(b'II' if little else b'MM')+struct.pack(e+'HI',42,offset)
    if offset!=8:return segment(225,b'Exif\0\0'+head+bytes(6))
    body=struct.pack(e+'H',len(entries))
    for tag,kind,count,value in entries:body+=struct.pack(e+'HHIH',tag,kind,count,value)+bytes(2)
    return segment(225,b'Exif\0\0'+head+body+bytes(4))
def split(jpeg):
    assert jpeg[:4]==b'\xff\xd8\xff\xe0' and jpeg[4:6]==b'\x00\x10' and jpeg[6:11]==b'JFIF\0' and jpeg[-2:]==b'\xff\xd9'
    return jpeg[:2],jpeg[2:20],jpeg[20:]
def replace(jpeg,app):
    head,old,tail=split(jpeg);return head+app+tail

def decode_djpeg(tool,wire,w,h):
    raw=subprocess.check_output([str(tool),'-rgb','-pnm'],input=wire,timeout=8);header=raw.split(b'\n',3);assert header[:3]==[b'P6',f'{w} {h}'.encode(),b'255'] and len(header[3])==w*h*3
    return header[3]
def decode_ffmpeg(tool,wire,w,h):
    with tempfile.TemporaryDirectory(prefix='exif-jpeg-reference-') as d:
        path=pathlib.Path(d)/'tiny.jpg';path.write_bytes(wire)
        raw=subprocess.check_output([str(tool),'-v','error','-threads','1','-noautorotate','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
    assert len(raw)==w*h*4 and all(raw[i]==255 for i in range(3,len(raw),4));return raw

def rgb(rgba):return bytes(v for i,v in enumerate(rgba) if i%4!=3)
def metric(a,b):
    assert len(a)==len(b);d=[abs(x-y) for x,y in zip(a,b)];return dict(mae=sum(d)/len(d),max=max(d))
def generate(a):
    from PIL import Image
    pins={'cjpeg':'be7dc816fd53f553711d2f3ddfdbc924474d86e8b32c9f5bc5ec9178ac24ec92','djpeg':'ce7fc5bde3ff94166556fc96245963ed9cf5cfa46532dc2e0ca0c97680322661','ffmpeg':'591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'}
    assert all(sha(getattr(a,k).read_bytes())==v for k,v in pins.items())
    prior=pathlib.Path(__file__).with_name('JpegDecodeReference.py');assert sha(prior.read_bytes())=='4ab0624fafd32b7292ba448f49d98ee8a1f3527cbb2ae11688437f049cf29926'
    spec=importlib.util.spec_from_file_location('analytic',prior);analytic=importlib.util.module_from_spec(spec);spec.loader.exec_module(analytic)
    y422,p422=analytic.make(17,5,2,1,3,False);y420,p420=analytic.make(17,9,2,2,3,False);y444,_=analytic.make(9,9,1,1,3,False);gray,_=analytic.make(7,5,1,1,1,True)
    le=ifd(True,[(274,3,1,6),(531,3,1,1)]);be=ifd(False,[(274,3,1,8)]);absent=ifd(True,[])
    cases=[('Analytic422',y422,replace(y422,le),17,5,1,6,p422),('Analytic420',y420,replace(y420,be),17,9,2,8,p420),('NoOrientation',y420,replace(y420,absent),17,9,2,0,p420)]
    for name,w,h,sy,little,orientation,entries in [('Genuine422',17,9,1,False,3,[(274,3,1,3),(531,3,1,1)]),('Genuine420',17,19,2,True,6,[(274,3,1,6)])]:
        pix=bytes(v for y in range(h) for x in range(w) for v in (30+7*x+2*y,40+3*x+7*y,120+5*x-3*y))
        jpeg=subprocess.check_output([str(a.cjpeg),'-baseline','-quality','82','-restart','1B','-sample',f'2x{sy},1x1,1x1'],input=f'P6\n{w} {h}\n255\n'.encode()+pix,timeout=8)
        assert b'\xff\xdd\x00\x04\x00\x01' in jpeg and b'\xff\xd0' in jpeg
        cases.append((name,jpeg,replace(jpeg,ifd(little,entries)),w,h,sy,orientation,None))
    lines=['import "../src/Image.wang" as Image;','fn Verify(j:bytes,e:bytes,w:int32,h:int32,sy:int32,orientation:int32,expected:string){const old=Image.DecodeJpeg(j,w*h,4096,16);const owned=e.Slice(0,e.Len());const x=Image.DecodeJpegExifBaseline(owned,w*h,e.Len(),16);Assert(old.Ok&&x.Ok&&x.Width==w&&x.Height==h&&x.Components==3&&x.SamplingX==2&&x.SamplingY==sy&&x.ExifOrientation==orientation&&x.ExifOrientationPresent==(orientation!=0));AssertEq(Crypto.HexEncode(x.Data),Crypto.HexEncode(old.Data));if(expected!=""){AssertEq(Crypto.HexEncode(x.Data),expected);}Assert(!Image.DecodeJpeg(e,w*h,4096,16).Ok&&!Image.DecodeJpegExifBaseline(j,w*h,4096,16).Ok&&!Image.DecodeJpegExifBaseline(e,w*h-1,4096,16).Ok&&!Image.DecodeJpegExifBaseline(e,w*h,e.Len()-1,16).Ok&&!Image.DecodeJpegExifBaseline(e,w*h,4096,1).Ok);owned[0]=0;AssertEq(Crypto.HexEncode(x.Data),Crypto.HexEncode(old.Data));}']
    probe=['import "./Image.wang" as Image;','fn main(){'];records=[]
    for name,j,e,w,h,sy,o,p in cases:
        # The entire compressed JPEG tail is identical, including DRI/RST and SOS entropy.
        assert e[2:4]==b'\xff\xe1';app_end=4+struct.unpack_from('>H',e,4)[0];assert e[app_end:]==split(j)[2]
        dj0=decode_djpeg(a.djpeg,j,w,h);dj=decode_djpeg(a.djpeg,e,w,h);assert dj==dj0
        ff0=decode_ffmpeg(a.ffmpeg,j,w,h);ff=decode_ffmpeg(a.ffmpeg,e,w,h)
        with Image.open(io.BytesIO(e)) as im:assert im.size==(w,h) and im.getexif().get(274,0)==o;pil=im.convert('RGB').tobytes();assert len(pil)==w*h*3
        records.append(dict(name=name,w=w,h=h,sy=sy,orientation=o,jfifBytes=len(j),exifBytes=len(e),jfifSha256=sha(j),exifSha256=sha(e),identicalTailSha256=sha(split(j)[2]),analyticRgbaSha256=sha(p) if p else None,djpegSameJfif=True,djpegRgb=dj.hex(),ffmpegRgba=ff.hex(),ffmpegVsJfif=metric(rgb(ff),rgb(ff0)),pillowVsDjpeg=metric(pil,dj)))
        lines.append(f'@Test fn {name}(){{Verify(Crypto.HexDecodeBytes("{j.hex()}"),Crypto.HexDecodeBytes("{e.hex()}"),{w},{h},{sy},{o},"{p.hex() if p else ""}");}}')
        probe.append(f'const r{name}=Image.DecodeJpegExifBaseline(Crypto.HexDecodeBytes("{e.hex()}"),{w*h},4096,16);Assert(r{name}.Ok);Io.Println("{name}="+Crypto.HexEncode(r{name}.Data));')
    bad=[('CoSited',ifd(True,[(531,3,1,2)])),('ReservedPosition',ifd(False,[(531,3,1,3)])),('WrongType',ifd(True,[(531,4,1,1)])),('WrongCount',ifd(True,[(531,3,2,1)])),('DuplicatePosition',ifd(False,[(531,3,1,1),(531,3,1,1)])),('BadOffset',ifd(True,[],0xffffffff)),('DuplicateOrientation',ifd(True,[(274,3,1,6),(274,3,1,6)])),('UnknownApp1',segment(225,b'abcdefghijklmn')),('DuplicateApp1',le+be),('NoApp1',b''),('Adobe',le+segment(238,b'Adobe'+bytes(7))),('Icc',le+segment(226,b'ICC_PROFILE\0\x01\x01')),('JfifAndExif',split(y422)[1]+le)]
    lines.append('@Test fn RefusalsAndLegacyPosition(){')
    for name,app in bad:
        data=replace(y422,app);lines.append(f'const r{name}=Image.DecodeJpegExifBaseline(Crypto.HexDecodeBytes("{data.hex()}"),128,4096,16);Assert(!r{name}.Ok&&r{name}.Data.Len()==0);')
    for name,data in [('Exif444',replace(y444,le)),('ExifGray',replace(gray,le))]:lines.append(f'const r{name}=Image.DecodeJpegExifBaseline(Crypto.HexDecodeBytes("{data.hex()}"),128,4096,16);Assert(!r{name}.Ok&&r{name}.Data.Len()==0);')
    legacy=split(y422)[0]+split(y422)[1]+ifd(True,[(531,3,1,2)])+split(y422)[2]
    lines.append(f'const old=Image.DecodeJpeg(Crypto.HexDecodeBytes("{legacy.hex()}"),128,4096,16);Assert(old.Ok);AssertEq(Crypto.HexEncode(old.Data),"{p422.hex()}");const x=Image.DecodeJpegExifBaseline(Crypto.HexDecodeBytes("{cases[0][2].hex()}"),128,4096,1);Assert(!x.Ok&&x.Error=="McuLimit");}}')
    a.test.write_text('\n'.join(lines)+'\n');a.probe.write_text('\n'.join(probe+['}'])+'\n');a.reference.write_text(json.dumps(dict(pins=pins,cases=records),sort_keys=True,indent=2)+'\n');print(json.dumps([dict(name=r['name'],jfifBytes=r['jfifBytes'],exifBytes=r['exifBytes'],tail=r['identicalTailSha256'],ffmpegVsJfif=r['ffmpegVsJfif']) for r in records]))

def measure(a):
    reference=json.loads(a.reference.read_text());source=dict(x.split('=',1) for x in a.probe_output.read_text().splitlines());assert set(source)=={x['name'] for x in reference['cases']}
    rows=[]
    for r in reference['cases']:
        p=bytes.fromhex(source[r['name']]);assert len(p)==r['w']*r['h']*4 and all(p[i]==255 for i in range(3,len(p),4))
        if r['analyticRgbaSha256']:assert sha(p)==r['analyticRgbaSha256']
        rows.append(dict(name=r['name'],wangRgbaSha256=sha(p),djpeg=metric(rgb(p),bytes.fromhex(r['djpegRgb'])),ffmpeg=metric(rgb(p),rgb(bytes.fromhex(r['ffmpegRgba'])))))
    print(json.dumps(rows,sort_keys=True))
if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('--reference',type=pathlib.Path,required=True);q.add_argument('--test',type=pathlib.Path);q.add_argument('--probe',type=pathlib.Path);q.add_argument('--cjpeg',type=pathlib.Path);q.add_argument('--djpeg',type=pathlib.Path);q.add_argument('--ffmpeg',type=pathlib.Path);q.add_argument('--probe-output',type=pathlib.Path);a=q.parse_args()
    if a.probe_output:measure(a)
    else:generate(a)
