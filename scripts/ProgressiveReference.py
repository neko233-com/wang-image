#!/usr/bin/env python3
"""Independent synthetic JPEG spectral scan fixture and real cjpeg/FFmpeg oracle.
Developer-only binaries never linked by the Wang decoder."""
import argparse,pathlib,tempfile,subprocess,struct,hashlib,json
def marker(m,p):return b'\xff'+bytes([m])+struct.pack('>H',len(p)+2)+p
def handmade(run):
    width,height=17,8
    sof=bytes([8])+struct.pack('>HH',height,width)+bytes([1,1,17,0])
    def huff(tag,symbol):return bytes([tag,1])+bytes(15)+bytes([symbol])
    tables=huff(0,0)+huff(16,0x10 if run==3 else 0x20)
    dc=marker(218,bytes([1,1,0,0,0,0]))+bytes([0x1f])
    ac=marker(218,bytes([1,1,0,1,63,0]))+bytes([0x7f if run==3 else 0x1f])
    return b'\xff\xd8'+marker(219,b'\x00'+bytes([1])*64)+marker(194,sof)+marker(196,tables)+dc+ac+b'\xff\xd9'
def scans(b):
    cur=2; out=[]
    while cur<len(b):
        assert b[cur]==255
        start=cur;m=b[cur+1];cur+=2
        if m==217:break
        n=struct.unpack_from('>H',b,cur)[0];end=cur+n;assert n>=2
        if m==218:
            out.append((start,end))
            cur=end
            while cur<len(b)-1:
                if b[cur]==255 and b[cur+1]!=0:
                    if 208<=b[cur+1]<=215:cur+=2;continue
                    break
                cur+=2 if b[cur]==255 else 1
        else:cur=end
    return out
def run(cjpeg,ffmpeg,djpeg,tmp,name,w,h,color,sample,custom,restart):
    fmt=b'P6' if color else b'P5';pixels=bytes((x*17+y*11+c*41)%256 for y in range(h) for x in range(w) for c in range(3 if color else 1))
    p=tmp/(name+'.pnm');p.write_bytes(fmt+b' %d %d 255\n'%(w,h)+pixels)
    common=[str(cjpeg),'-quality','87','-dct','int']+(['-sample',sample] if color else ['-grayscale'])+(['-restart','1B'] if restart else [])
    base=subprocess.check_output([*common,str(p)],timeout=8)
    script=tmp/(name+'.scans');script.write_text(custom)
    progressive=subprocess.check_output([*common,'-scans',str(script),str(p)],timeout=8)
    default=subprocess.check_output([*common,'-progressive',str(p)],timeout=8)
    dest=tmp/(name+'.jpg');dest.write_bytes(progressive)
    rgba=subprocess.check_output([str(ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(dest),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
    assert len(rgba)==w*h*4
    prior=tmp/(name+'.baseline.jpg');prior.write_bytes(base)
    baseline_rgba=subprocess.check_output([str(ffmpeg),'-v','error','-threads','1','-noautorotate','-i',str(prior),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=8)
    assert rgba==baseline_rgba
    def decode_jpeg(path):
        ppm=subprocess.check_output([str(djpeg),'-rgb','-dct','int',str(path)],timeout=8)
        head=ppm.split(b'\n',3);assert head[:3]==[b'P6',f'{w} {h}'.encode(),b'255']
        pixels=head[3];assert len(pixels)==w*h*3
        return bytes(c for at in range(0,len(pixels),3) for c in [*pixels[at:at+3],255])
    centered=decode_jpeg(dest);assert centered==decode_jpeg(prior)
    return progressive,base,default,rgba,centered
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--cjpeg',type=pathlib.Path,required=True);ap.add_argument('--ffmpeg',type=pathlib.Path,required=True);ap.add_argument('--djpeg',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);args=ap.parse_args()
    lines=['import "../src/Image.wang" as Image;']
    rec=[]
    with tempfile.TemporaryDirectory() as d:
        t=pathlib.Path(d)
        for name,w,h,color,sample,custom,restart in [('Gray',17,9,False,'','0: 0 0 0 0;\n0: 1 5 0 0;\n0: 6 63 0 0;\n',False),('Color444',17,9,True,'1x1,1x1,1x1','0,1,2: 0 0 0 0;\n0: 1 5 0 0;\n0: 6 63 0 0;\n1: 1 63 0 0;\n2: 1 63 0 0;\n',False),('Color420Restart',17,9,True,'2x2,1x1,1x1','0,1,2: 0 0 0 0;\n0: 1 63 0 0;\n1: 1 63 0 0;\n2: 1 63 0 0;\n',True)]:
            prog,base,default,rgba,centered=run(args.cjpeg,args.ffmpeg,args.djpeg,t,name,w,h,color,sample,custom,restart);segs=scans(prog)
            assert all(prog[end-1]==0 for _,end in segs)
            rec.append(dict(name=name,bytes=len(prog),scans=len(segs),progressive_sha256=hashlib.sha256(prog).hexdigest(),baseline_sha256=hashlib.sha256(base).hexdigest(),ffmpeg_sha256=hashlib.sha256(rgba).hexdigest(),djpeg_sha256=hashlib.sha256(centered).hexdigest(),both_baseline_equal=True))
            lines.append(f'@Test fn {name}(){{const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{prog.hex()}"),{w*h},8192,128,32768,65536);const b=Image.DecodeJpeg(Crypto.HexDecodeBytes("{base.hex()}"),{w*h},8192,128);Assert(p.Ok);Assert(b.Ok);AssertEq(p.Width,{w});AssertEq(p.Height,{h});AssertEq(Crypto.HexEncode(p.Data),Crypto.HexEncode(b.Data));const r=Crypto.HexDecodeBytes("{centered.hex()}");var sum:int64=0;var maximum:int32=0;for i in 0..r.Len(){{const a=p.Data[i] as int32;const z=r[i] as int32;var diff=a-z;if(diff<0){{diff=-diff;}}sum+=diff as int64;if(diff>maximum){{maximum=diff;}}}}Assert(maximum<=2);Assert(sum<=r.Len() as int64/4*3);Io.Println("{name} max="+ToString(maximum)+" sum="+ToString(sum)+" rgba="+ToString(r.Len()));}}')
            # Valid default successive streams now have an independent positive
            # suite; retain the refusal case as an explicitly malformed relation.
            invalid=bytearray(default);invalid[scans(default)[0][1]-1]=0x20
            lines.append(f'@Test fn {name}InvalidApproximationRefused(){{const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{invalid.hex()}"),{w*h},8192,128,32768,65536);Assert(!p.Ok);AssertEq(p.Error,"UnsupportedSpectralScan");AssertEq(p.Data.Len(),0);}}')
            if name=='Gray':
                missing=prog[:segs[-1][0]]+b'\xff\xd9';dup=bytearray(prog);dup[segs[-1][1]-3]=1
                for n,buf,err in [('MissingBand',missing,'IncompleteSpectralBands'),('DuplicateBand',bytes(dup),'DuplicateSpectralBand'),('PartialEoi',prog[:-1],'SpectralScanEnd')]:
                    lines.append(f'@Test fn {n}(){{const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{buf.hex()}"),153,8192,128,32768,65536);Assert(!p.Ok);AssertEq(p.Error,"{err}");AssertEq(p.Data.Len(),0);}}')
    raw=handmade(3);bad=handmade(4)
    lines.append(f'@Test fn ExactEobRun(){{const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{raw.hex()}"),136,8192,16,32768,65536);Assert(p.Ok);AssertEq(p.Width,17);AssertEq(p.Height,8);for i in 0..136{{AssertEq(p.Data[i*4],128);AssertEq(p.Data[i*4+1],128);AssertEq(p.Data[i*4+2],128);AssertEq(p.Data[i*4+3],255);}}}}')
    lines.append(f'@Test fn EobRunCrossesScan(){{const p=Image.DecodeJpegProgressive(Crypto.HexDecodeBytes("{bad.hex()}"),136,8192,16,32768,65536);Assert(!p.Ok);AssertEq(p.Error,"SpectralScanEnd");AssertEq(p.Data.Len(),0);}}')
    lines.append(f'@Test fn Limits(){{const raw=Crypto.HexDecodeBytes("{raw.hex()}");Assert(!Image.DecodeJpegProgressive(raw,135,8192,16,32768,65536).Ok);Assert(!Image.DecodeJpegProgressive(raw,136,8192,2,32768,65536).Ok);Assert(!Image.DecodeJpegProgressive(raw,136,8192,16,383,65536).Ok);Assert(!Image.DecodeJpegProgressive(raw,136,8192,16,32768,1).Ok);}}')
    args.output.write_text('\n'.join(lines)+'\n');print(json.dumps(rec,sort_keys=True))
if __name__=='__main__':main()
