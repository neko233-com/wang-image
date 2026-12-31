"""Developer-only tiny grayscale TGA reference; no runtime codec."""
import argparse, hashlib, io, json, pathlib, struct, subprocess, tempfile
from PIL import Image
def sha(b):return hashlib.sha256(b).hexdigest()
def header(w,h,kind,desc):return struct.pack('<BBBHHBHHHHBB',0,0,kind,0,0,0,0,0,w,h,8,desc)
footer=bytes(8)+b'TRUEVISION-XFILE.\0'
def rgba(gray):return b''.join(bytes((g,g,g,255)) for g in gray)
def independent_decode(wire):
    w,h,depth,desc=struct.unpack_from('<HHBB',wire,12);kind=wire[2];assert depth==8 and kind in (3,11)
    i=18;pixels=[];packets=[]
    while len(pixels)<w*h:
        n=1;repeat=False
        if kind==11:
            v=wire[i];i+=1;n=(v&127)+1;repeat=bool(v&128);packets.append(n)
        assert n<=w-len(pixels)%w
        if repeat:pixels.extend([wire[i]]*n);i+=1
        else:pixels.extend(wire[i:i+n]);i+=n
    assert len(pixels)==w*h and wire[i:]==footer
    rows=[pixels[j:j+w] for j in range(0,len(pixels),w)]
    if not desc&32:rows.reverse()
    if desc&16:rows=[row[::-1] for row in rows]
    return bytes(v for row in rows for v in row),packets
def main():
    p=argparse.ArgumentParser();p.add_argument('--ffmpeg',required=True,type=pathlib.Path);p.add_argument('--reference',required=True,type=pathlib.Path);p.add_argument('--test',required=True,type=pathlib.Path);a=p.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    top=bytes([0,0,0,127,255,1,1,255,254,253,252,252,0,0]);stress=bytes([17])*129+bytes(range(129))
    # Explicit literal packet choices independent of product greedy implementation.
    configs=[
     ('raw-top',7,2,3,32,top,top),
     ('raw-bottom',7,2,3,0,top,top[7:]+top[:7]),
     ('rle-top',7,2,11,32,top,bytes.fromhex('8200017fff810102fffefd81fc8100')),
     ('rle-bottom-right',7,2,11,16,top,bytes.fromhex('810081fc02fdfeff810101ff7f8200')),
     ('rle-128',129,2,11,32,stress,bytes.fromhex('ff1100117f')+bytes(range(128))+bytes.fromhex('0080'))]
    refs=[]
    with tempfile.TemporaryDirectory(prefix='tga-gray-oracle-') as td:
        for name,w,h,kind,desc,gray,payload in configs:
            wire=header(w,h,kind,desc)+payload+footer;decoded,packets=independent_decode(wire);assert decoded==gray
            exp=rgba(gray);path=pathlib.Path(td)/(name+'.tga');path.write_bytes(wire)
            pillow=None
            if not desc&16:
                assert Image.open(io.BytesIO(wire)).convert('RGBA').tobytes()==exp; pillow=True
            ff=subprocess.run([str(a.ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-threads','1','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],capture_output=True,timeout=8)
            assert ff.returncode==0 and ff.stdout==exp,(name,ff.returncode,ff.stderr,ff.stdout.hex(),exp.hex())
            refs.append(dict(name=name,width=w,height=h,kind=kind,descriptor=desc,bytes=len(wire),wire=wire.hex(),sha256=sha(wire),rgba_sha256=sha(exp),packets=packets,ffmpeg_exact=True,pillow_exact=pillow))
    ref={x['name']:x for x in refs}
    t='''import "../src/Image.wang" as Image;
fn Gray()->bytes{return Crypto.HexDecodeBytes("__GRAY__");}
fn RawTop()->bytes{return Crypto.HexDecodeBytes("__RAW_TOP__");}
fn RleTop()->bytes{return Crypto.HexDecodeBytes("__RLE_TOP__");}
@Test fn ExactRawAndRleGrayDirections(){
    const g=Gray();const a=Image.EncodeTgaGray8(g,7,2,true,false,false,14,__RAW_LEN__);const b=Image.EncodeTgaGray8(g,7,2,false,false,false,14,__RAW_LEN__);const c=Image.EncodeTgaGray8(g,7,2,true,false,true,14,__RLE_LEN__);const d=Image.EncodeTgaGray8(g,7,2,false,true,true,14,__RIGHT_LEN__);
    Assert(a.Ok&&b.Ok&&c.Ok&&d.Ok&&!a.HasAlpha&&!b.HasAlpha&&!c.HasAlpha&&!d.HasAlpha);AssertEq(Crypto.HexEncode(a.Data),"__RAW_TOP__");AssertEq(Crypto.HexEncode(b.Data),"__RAW_BOTTOM__");AssertEq(Crypto.HexEncode(c.Data),"__RLE_TOP__");AssertEq(Crypto.HexEncode(d.Data),"__RLE_RIGHT__");
    g[0]=255;AssertEq(Crypto.HexEncode(a.Data),"__RAW_TOP__");
    const x=Image.DecodeTga(a.Data,14);const y=Image.DecodeTga(b.Data,14);const z=Image.DecodeTga(c.Data,14);const q=Image.DecodeTga(d.Data,14);Assert(x.Ok&&y.Ok&&z.Ok&&q.Ok&&!x.HasAlpha&&!y.HasAlpha&&!z.HasAlpha&&!q.HasAlpha);Assert(x.TopDown&&!y.TopDown&&z.Rle&&q.RightToLeft&&!q.TopDown&&q.Rle);AssertEq(x.Width,7);AssertEq(x.Height,2);
    AssertEq(Crypto.HexEncode(x.Data),"__RGBA__");AssertEq(Crypto.HexEncode(y.Data),"__RGBA__");AssertEq(Crypto.HexEncode(z.Data),"__RGBA__");AssertEq(Crypto.HexEncode(q.Data),"__RGBA__");a.Data[18]=255;AssertEq(Crypto.HexEncode(x.Data),"__RGBA__");
}
@Test fn ExactPacket128AndRowBoundary(){
    const g=Crypto.HexDecodeBytes("__STRESS__");const e=Image.EncodeTgaGray8(g,129,2,true,false,true,258,__STRESS_LEN__);Assert(e.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"__STRESS_SHA__");AssertEq(Crypto.HexEncode(e.Data.Slice(18,23)),"ff1100117f");const x=Image.DecodeTga(e.Data,258);Assert(x.Ok&&x.Rle&&!x.HasAlpha);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(x.Data)),"__STRESS_RGBA_SHA__");
    const cap=Image.EncodeTgaGray8(g,129,2,true,false,true,258,__STRESS_LEN__-1);Assert(!cap.Ok&&cap.Data.Len()==0);
}
@Test fn GrayLayoutExtentAndBudgetRefusals(){
    const r=RawTop();const legacy=Image.DecodeTga(r.Slice(0,r.Len()-26),14);Assert(legacy.Ok);AssertEq(Crypto.HexEncode(legacy.Data),"__RGBA__");
    const x=RawTop();x[16]=16;Assert(!Image.DecodeTga(x,14).Ok);const attr=RawTop();attr[17]=40;Assert(!Image.DecodeTga(attr,14).Ok);const il=RawTop();il[17]=96;Assert(!Image.DecodeTga(il,14).Ok);const cm=RawTop();cm[1]=1;Assert(!Image.DecodeTga(cm,14).Ok);const id=RawTop();id[0]=1;Assert(!Image.DecodeTga(id,14).Ok);const ori=RawTop();ori[8]=1;Assert(!Image.DecodeTga(ori,14).Ok);
    const f=RawTop();f[f.Len()-26]=1;Assert(!Image.DecodeTga(f,14).Ok);const p=RleTop();p[18]=255;Assert(!Image.DecodeTga(p,14).Ok);Assert(!Image.DecodeTga(RleTop().Slice(0,19),14).Ok);Assert(!Image.DecodeTga(r.Slice(0,r.Len()-1),14).Ok);Assert(!Image.DecodeTga(r,13).Ok);
    AssertEq(Image.EncodeTgaGray8(Bytes.New(13),7,2,true,false,true,14,100).Error,"InvalidGrayExtent");Assert(!Image.EncodeTgaGray8(Gray(),7,2,true,false,false,14,__RAW_LEN__-1).Ok);Assert(!Image.EncodeTgaGray8(Gray(),7,2,true,false,true,13,100).Ok);Assert(!Image.EncodeTgaGray8(Gray(),16384,16384,true,false,true,4194304,17825900).Ok);Assert(!Image.EncodeTgaGray8(Gray(),7,2,true,false,true,14,17825901).Ok);
}
'''
    vals={'GRAY':top.hex(),'RAW_TOP':ref['raw-top']['wire'],'RAW_BOTTOM':ref['raw-bottom']['wire'],'RLE_TOP':ref['rle-top']['wire'],'RLE_RIGHT':ref['rle-bottom-right']['wire'],'RAW_LEN':ref['raw-top']['bytes'],'RLE_LEN':ref['rle-top']['bytes'],'RIGHT_LEN':ref['rle-bottom-right']['bytes'],'RGBA':rgba(top).hex(),'STRESS':stress.hex(),'STRESS_LEN':ref['rle-128']['bytes'],'STRESS_SHA':ref['rle-128']['sha256'],'STRESS_RGBA_SHA':ref['rle-128']['rgba_sha256']}
    for k,v in vals.items():t=t.replace('__'+k+'__',str(v))
    assert '__' not in t
    a.test.write_text(t);a.reference.write_text(json.dumps(dict(fixtures=refs),indent=2)+'\n')
if __name__=='__main__':main()
