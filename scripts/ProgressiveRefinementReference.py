#!/usr/bin/env python3
"""Original hand-built JPEG refinement streams and developer-only codec oracles."""
import argparse,pathlib,tempfile,subprocess,struct,hashlib,json,re
from ProgressiveReference import run,scans,marker
def entropy(bits):
    bits+='1'*((-len(bits))%8);out=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8));return out.replace(b'\xff',b'\xff\x00')
def scan(ss,se,ah,al,bits):return marker(218,bytes([1,1,0,ss,se,ah*16+al]))+entropy(bits)
def hand(zrl=False):
    # Single 8x8 gray block. DC -3, AC1 +3, further inserted -1
    # (or AC18 +1 via ZRL). All coefficients from independently written
    # entropy codes; no implementation data copied from the Wang decoder.
    quant=marker(219,b'\x00'+bytes([8])*64)
    dc=bytes([0,1])+bytes(15)+bytes([2])
    symbols=[0x00,0x01,0x02,0xf0]
    ac=bytes([16,0,0,len(symbols)])+bytes(13)+bytes(symbols)
    tables=marker(196,dc+ac)
    codes={v:format(i,'03b') for i,v in enumerate(symbols)}
    def frame(mode):return marker(mode,bytes([8])+struct.pack('>HH',8,8)+bytes([1,1,17,0]))
    basebits='000'+codes[2]+'11'
    if zrl:basebits+=codes[0xf0]+codes[1]+'1'
    else:basebits+=codes[1]+'0'
    basebits+=codes[0]
    baseline=b'\xff\xd8'+quant+frame(192)+tables+scan(0,63,0,0,basebits)+b'\xff\xd9'
    firstdc=scan(0,0,0,1,'001')
    firstac=scan(1,63,0,1,codes[1]+'1'+codes[0])
    dcRef=scan(0,0,1,0,'1')
    if zrl:acbits=codes[0xf0]+'1'+codes[1]+'1'+codes[0]
    else:acbits=codes[1]+'0'+'1'+codes[0]
    acref=scan(1,63,1,0,acbits)
    progressive=b'\xff\xd8'+quant+frame(194)+tables+firstdc+firstac+dcRef+acref+b'\xff\xd9'
    return baseline,progressive
def hand_eob(overrun=False):
    quant=marker(219,b'\x00'+bytes([8])*64)
    dc=bytes([0,1])+bytes(15)+bytes([0])
    def tables(symbols):return marker(196,dc+bytes([16,0,0,len(symbols)])+bytes(13)+bytes(symbols))
    def frame(mode):return marker(mode,bytes([8])+struct.pack('>HH',8,16)+bytes([1,1,17,0]))
    basebits='0'+'010'+'11'+'000'
    baseline=b'\xff\xd8'+quant+frame(192)+tables([0,1,2])+scan(0,63,0,0,basebits*2)+b'\xff\xd9'
    firstdc=scan(0,0,0,0,'00');firstac=scan(1,63,0,1,('001'+'1'+'000')*2)
    ref=scan(1,63,1,0,'011'+('1' if overrun else '0')+'11')
    progressive=b'\xff\xd8'+quant+frame(194)+tables([0,1,2,0x10])+firstdc+firstac+ref+b'\xff\xd9'
    return baseline,progressive
def decode(djpeg,b,w,h,tmp):
    q=tmp/'own.jpg';q.write_bytes(b);out=subprocess.check_output([str(djpeg),'-rgb','-dct','int',str(q)],timeout=8);head=out.split(b'\n',3);assert head[:3]==[b'P6',f'{w} {h}'.encode(),b'255'];v=head[3];assert len(v)==w*h*3
    return bytes(c for i in range(0,len(v),3) for c in [*v[i:i+3],255])
def ffdecode(ff,b,w,h,tmp):
    q=tmp/'ownff.jpg';q.write_bytes(b);out=subprocess.check_output([str(ff),'-v','error','-threads','1','-noautorotate','-i',str(q),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8);assert len(out)==w*h*4;return out
def test(name,baseline,prog,ref,w,h):
    return f'@Test fn {name}(){{const b=Image.DecodeJpeg(Crypto.HexDecodeBytes("{baseline.hex()}"),{w*h},8192,128);const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{prog.hex()}"),{w*h},8192,128,32768,65536);Assert(b.Ok);Assert(p.Ok);AssertEq(Crypto.HexEncode(p.Data),Crypto.HexEncode(b.Data));const r=Crypto.HexDecodeBytes("{ref.hex()}");var sum:int64=0;var maximum:int32=0;for i in 0..r.Len(){{var diff=(p.Data[i] as int32)-(r[i] as int32);if(diff<0){{diff=-diff;}}sum+=diff as int64;if(diff>maximum){{maximum=diff;}}}}Assert(maximum<=2);Assert(sum<=r.Len() as int64/4*3);Io.Println("{name} max="+ToString(maximum)+" sum="+ToString(sum)+" rgba="+ToString(r.Len()));}}'
def main():
    p=argparse.ArgumentParser();p.add_argument('--cjpeg',type=pathlib.Path,required=True);p.add_argument('--djpeg',type=pathlib.Path,required=True);p.add_argument('--ffmpeg',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
    lines=['import "../src/Image.wang" as Image;'];data=[]
    with tempfile.TemporaryDirectory() as d:
        t=pathlib.Path(d)
        for name,w,h,color,sample,custom,restart in [('DefaultGray',17,9,False,'','0: 0 0 0 0;\n0: 1 63 0 0;\n',False),('Default444',17,9,True,'1x1,1x1,1x1','0,1,2: 0 0 0 0;\n0: 1 63 0 0;\n1: 1 63 0 0;\n2: 1 63 0 0;\n',False),('Default420Restart',17,9,True,'2x2,1x1,1x1','0,1,2: 0 0 0 0;\n0: 1 63 0 0;\n1: 1 63 0 0;\n2: 1 63 0 0;\n',True)]:
            _,base,prog,ff,center=run(a.cjpeg,a.ffmpeg,a.djpeg,t,name,w,h,color,sample,custom,restart)
            assert decode(a.djpeg,prog,w,h,t)==center and ffdecode(a.ffmpeg,prog,w,h,t)==ff
            lines.append(test(name,base,prog,center,w,h));data.append(dict(name=name,scans=len(scans(prog)),bytes=len(prog),sha256=hashlib.sha256(prog).hexdigest(),djpeg_sha256=hashlib.sha256(center).hexdigest(),ffmpeg_sha256=hashlib.sha256(ff).hexdigest()))
        for name,zrl in [('HandDcAcInsert',False),('HandZrlRefine',True)]:
            base,prog=hand(zrl);w=h=8;center=decode(a.djpeg,base,w,h,t);assert decode(a.djpeg,prog,w,h,t)==center
            ff=ffdecode(a.ffmpeg,base,w,h,t);assert ffdecode(a.ffmpeg,prog,w,h,t)==ff
            lines.append(test(name,base,prog,center,w,h));data.append(dict(name=name,scans=len(scans(prog)),bytes=len(prog),sha256=hashlib.sha256(prog).hexdigest(),djpeg_sha256=hashlib.sha256(center).hexdigest(),ffmpeg_sha256=hashlib.sha256(ff).hexdigest()))
        base,prog=hand_eob();w=16;h=8;center=decode(a.djpeg,base,w,h,t);assert decode(a.djpeg,prog,w,h,t)==center
        ff=ffdecode(a.ffmpeg,base,w,h,t);assert ffdecode(a.ffmpeg,prog,w,h,t)==ff
        lines.append(test('HandRefineEobRun',base,prog,center,w,h));data.append(dict(name='HandRefineEobRun',scans=len(scans(prog)),bytes=len(prog),sha256=hashlib.sha256(prog).hexdigest(),djpeg_sha256=hashlib.sha256(center).hexdigest(),ffmpeg_sha256=hashlib.sha256(ff).hexdigest()))
        _,bad=hand_eob(True);lines.append(f'@Test fn RefineEobRunCrossesScan(){{const r=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{bad.hex()}"),128,8192,16,32768,65536);Assert(!r.Ok);AssertEq(r.Error,"SpectralScanEnd");AssertEq(r.Data.Len(),0);}}')
        _,raw=hand();parts=scans(raw);badorder=bytearray(raw);badorder[parts[0][1]-1]=0x10
        badrelation=bytearray(raw);badrelation[parts[2][1]-1]=0x20
        missing=raw[:parts[-1][0]]+b'\xff\xd9'
        for name,b,err in [('InvalidApproximationOrder',badorder,'InvalidApproximationOrder'),('InvalidApproximationRelation',badrelation,'UnsupportedSpectralScan'),('IncompleteRefinement',missing,'IncompleteSpectralBands')]:
            lines.append(f'@Test fn {name}(){{const r=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{bytes(b).hex()}"),64,8192,16,32768,65536);Assert(!r.Ok);AssertEq(r.Error,"{err}");AssertEq(r.Data.Len(),0);}}')
    a.output.write_text('\n'.join(lines)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
