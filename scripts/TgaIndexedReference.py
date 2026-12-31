"""Developer-only tiny explicit indexed TGA reference, no runtime codec."""
import argparse, hashlib, io, json, pathlib, struct, subprocess, tempfile
from PIL import Image
def sha(b):return hashlib.sha256(b).hexdigest()
footer=bytes(8)+b'TRUEVISION-XFILE.\0'
def header(w,h,kind,desc,count):return struct.pack('<BBBHHBHHHHBB',0,1,kind,0,count,24,0,0,w,h,8,desc)
def bgr(rgb):return b''.join(bytes((b,g,r)) for r,g,b in zip(*[iter(rgb)]*3))
def rgba(indices,rgb):return b''.join(rgb[i*3:i*3+3]+b'\xff' for i in indices)
def independent_decode(wire):
    ident,cmap,kind,first,colors,bits,x,y,w,h,depth,desc=struct.unpack_from('<BBBHHBHHHHBB',wire)
    assert (ident,cmap,first,bits,x,y,depth)==(0,1,0,24,0,0,8) and kind in (1,9) and 1<=colors<=256
    rgb=bgr(wire[18:18+3*colors]);i=18+3*colors;pixels=[];packets=[]
    while len(pixels)<w*h:
        n=1;repeat=False
        if kind==9:
            v=wire[i];i+=1;n=(v&127)+1;repeat=bool(v&128);packets.append(n)
        assert n<=w-len(pixels)%w
        if repeat:pixels.extend([wire[i]]*n);i+=1
        else:pixels.extend(wire[i:i+n]);i+=n
    assert len(pixels)==w*h and wire[i:]==footer and all(i<colors for i in pixels)
    rows=[pixels[j:j+w] for j in range(0,len(pixels),w)]
    if not desc&32:rows.reverse()
    if desc&16:rows=[row[::-1] for row in rows]
    return bytes(v for row in rows for v in row),rgb,packets
def main():
    p=argparse.ArgumentParser();p.add_argument('--ffmpeg',required=True,type=pathlib.Path);p.add_argument('--reference',required=True,type=pathlib.Path);p.add_argument('--test',required=True,type=pathlib.Path);a=p.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    # Duplicate RGB entries intentionally preserve distinct caller indices.
    pal=bytes.fromhex('112233445566112233aabbcc');top=bytes([0,0,0,1,3,2,2,3,1,0,2,2,0,0])
    pal256=bytes(v for i in range(256) for v in (i,255-i,(i*37)%256));stress=bytes([255])*129+bytes(range(128))+bytes([255])
    # Explicit literal packet choices, independent of product greedy code.
    configs=[
      ('raw-top',7,2,1,32,top,pal,top),
      ('raw-bottom',7,2,1,0,top,pal,top[7:]+top[:7]),
      ('rle-top',7,2,9,32,top,pal,bytes.fromhex('820001010381020203010081028100')),
      ('rle-bottom-right',7,2,9,16,top,pal,bytes.fromhex('810081020200010381020103018200')),
      ('rle-128',129,2,9,32,stress,pal256,bytes.fromhex('ffff00ff7f')+bytes(range(128))+bytes.fromhex('00ff')),
      ('single',1,1,1,32,bytes(1),bytes.fromhex('123456'),bytes(1))]
    refs=[]
    with tempfile.TemporaryDirectory(prefix='tga-index-oracle-') as td:
        for name,w,h,kind,desc,indices,rgb,payload in configs:
            wire=header(w,h,kind,desc,len(rgb)//3)+bgr(rgb)+payload+footer
            q,col,packets=independent_decode(wire);assert q==indices and col==rgb
            exp=rgba(indices,rgb);path=pathlib.Path(td)/(name+'.tga');path.write_bytes(wire)
            pillow=None
            if not desc&16:
                assert Image.open(io.BytesIO(wire)).convert('RGBA').tobytes()==exp; pillow=True
            ff=subprocess.run([str(a.ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-threads','1','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],capture_output=True,timeout=8)
            assert ff.returncode==0 and ff.stdout==exp,(name,ff.returncode,ff.stderr,ff.stdout.hex(),exp.hex())
            refs.append(dict(name=name,width=w,height=h,kind=kind,descriptor=desc,palette_entries=len(rgb)//3,bytes=len(wire),wire=wire.hex(),sha256=sha(wire),rgba_sha256=sha(exp),packets=packets,ffmpeg_exact=True,pillow_exact=pillow))
    ref={x['name']:x for x in refs}
    t='''import "../src/Image.wang" as Image;
fn Indices()->bytes{return Crypto.HexDecodeBytes("__INDICES__");}
fn Palette()->bytes{return Crypto.HexDecodeBytes("__PAL__");}
fn RawTop()->bytes{return Crypto.HexDecodeBytes("__RAW_TOP__");}
fn RleTop()->bytes{return Crypto.HexDecodeBytes("__RLE_TOP__");}
@Test fn ExactIndexedRawAndRleDirections(){
    const g=Indices();const p=Palette();const a=Image.EncodeTgaIndexed8(g,p,7,2,true,false,false,14,__RAW_LEN__);const b=Image.EncodeTgaIndexed8(g,p,7,2,false,false,false,14,__RAW_LEN__);const c=Image.EncodeTgaIndexed8(g,p,7,2,true,false,true,14,__RLE_LEN__);const d=Image.EncodeTgaIndexed8(g,p,7,2,false,true,true,14,__RIGHT_LEN__);
    Assert(a.Ok&&b.Ok&&c.Ok&&d.Ok&&!a.HasAlpha&&!b.HasAlpha&&!c.HasAlpha&&!d.HasAlpha);AssertEq(Crypto.HexEncode(a.Data),"__RAW_TOP__");AssertEq(Crypto.HexEncode(b.Data),"__RAW_BOTTOM__");AssertEq(Crypto.HexEncode(c.Data),"__RLE_TOP__");AssertEq(Crypto.HexEncode(d.Data),"__RLE_RIGHT__");
    g[0]=255;p[0]=255;AssertEq(Crypto.HexEncode(a.Data),"__RAW_TOP__");
    const x=Image.DecodeTga(a.Data,14);const y=Image.DecodeTga(b.Data,14);const z=Image.DecodeTga(c.Data,14);const q=Image.DecodeTga(d.Data,14);Assert(x.Ok&&y.Ok&&z.Ok&&q.Ok&&!x.HasAlpha&&!y.HasAlpha&&!z.HasAlpha&&!q.HasAlpha);Assert(x.TopDown&&!y.TopDown&&z.Rle&&q.RightToLeft&&!q.TopDown&&q.Rle);AssertEq(x.Width,7);AssertEq(x.Height,2);
    AssertEq(Crypto.HexEncode(x.Data),"__RGBA__");AssertEq(Crypto.HexEncode(y.Data),"__RGBA__");AssertEq(Crypto.HexEncode(z.Data),"__RGBA__");AssertEq(Crypto.HexEncode(q.Data),"__RGBA__");a.Data[18]=255;AssertEq(Crypto.HexEncode(x.Data),"__RGBA__");
}
@Test fn ExactPalette256Index255AndPackets128(){
    const g=Crypto.HexDecodeBytes("__STRESS__");const p=Crypto.HexDecodeBytes("__PAL256__");const e=Image.EncodeTgaIndexed8(g,p,129,2,true,false,true,258,__STRESS_LEN__);Assert(e.Ok);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(e.Data)),"__STRESS_SHA__");AssertEq(Crypto.HexEncode(e.Data.Slice(786,791)),"ffff00ff7f");AssertEq(e.Data[5],0);AssertEq(e.Data[6],1);const x=Image.DecodeTga(e.Data,258);Assert(x.Ok&&x.Rle&&!x.HasAlpha);AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(x.Data)),"__STRESS_RGBA_SHA__");
    const cap=Image.EncodeTgaIndexed8(g,p,129,2,true,false,true,258,__STRESS_LEN__-1);Assert(!cap.Ok&&cap.Data.Len()==0);
    const one=Image.EncodeTgaIndexed8(Bytes.New(1),Crypto.HexDecodeBytes("123456"),1,1,true,false,false,1,48);Assert(one.Ok);AssertEq(Crypto.HexEncode(one.Data),"__SINGLE__");AssertEq(Crypto.HexEncode(Image.DecodeTga(one.Data,1).Data),"123456ff");
}
@Test fn ExactPaletteAndIndexRefusals(){
    const r=RawTop();const legacy=Image.DecodeTga(r.Slice(0,r.Len()-26),14);Assert(legacy.Ok);AssertEq(Crypto.HexEncode(legacy.Data),"__RGBA__");
    const positions:[int32]=[0,1,3,7,8,16,17];for i in 0..positions.Len(){const bad=RawTop();const at=positions[i];bad[at]=(bad[at]+1)%256;Assert(!Image.DecodeTga(bad,14).Ok);}
    const empty=RawTop();empty[5]=0;Assert(!Image.DecodeTga(empty,14).Ok);const many=RawTop();many[5]=1;many[6]=1;Assert(!Image.DecodeTga(many,14).Ok);Assert(!Image.DecodeTga(r.Slice(0,29),14).Ok);const bad=RawTop();bad[30]=4;Assert(!Image.DecodeTga(bad,14).Ok);
    const p=RleTop();p[31]=4;Assert(!Image.DecodeTga(p,14).Ok);const raw=RleTop();raw[33]=4;Assert(!Image.DecodeTga(raw,14).Ok);const packet=RleTop();packet[30]=255;Assert(!Image.DecodeTga(packet,14).Ok);Assert(!Image.DecodeTga(RleTop().Slice(0,31),14).Ok);
    const f=RawTop();f[f.Len()-26]=1;Assert(!Image.DecodeTga(f,14).Ok);Assert(!Image.DecodeTga(r.Slice(0,r.Len()-1),14).Ok);Assert(!Image.DecodeTga(r,13).Ok);
    AssertEq(Image.EncodeTgaIndexed8(Bytes.New(13),Palette(),7,2,true,false,true,14,100).Error,"InvalidIndexExtent");AssertEq(Image.EncodeTgaIndexed8(Indices(),Bytes.New(0),7,2,true,false,true,14,100).Error,"InvalidPaletteExtent");Assert(!Image.EncodeTgaIndexed8(Indices(),Bytes.New(769),7,2,true,false,true,14,100).Ok);Assert(!Image.EncodeTgaIndexed8(Indices(),Bytes.New(4),7,2,true,false,true,14,100).Ok);
    const g=Indices();g[0]=4;AssertEq(Image.EncodeTgaIndexed8(g,Palette(),7,2,true,false,true,14,100).Error,"InvalidPaletteIndex");Assert(!Image.EncodeTgaIndexed8(Indices(),Palette(),7,2,true,false,false,14,__RAW_LEN__-1).Ok);Assert(!Image.EncodeTgaIndexed8(Indices(),Palette(),7,2,true,false,true,13,100).Ok);Assert(!Image.EncodeTgaIndexed8(Indices(),Palette(),16384,16384,true,false,true,4194304,17825900).Ok);Assert(!Image.EncodeTgaIndexed8(Indices(),Palette(),7,2,true,false,true,14,17825901).Ok);
}
'''
    vals={'INDICES':top.hex(),'PAL':pal.hex(),'PAL256':pal256.hex(),'RAW_TOP':ref['raw-top']['wire'],'RAW_BOTTOM':ref['raw-bottom']['wire'],'RLE_TOP':ref['rle-top']['wire'],'RLE_RIGHT':ref['rle-bottom-right']['wire'],'RAW_LEN':ref['raw-top']['bytes'],'RLE_LEN':ref['rle-top']['bytes'],'RIGHT_LEN':ref['rle-bottom-right']['bytes'],'RGBA':rgba(top,pal).hex(),'STRESS':stress.hex(),'STRESS_LEN':ref['rle-128']['bytes'],'STRESS_SHA':ref['rle-128']['sha256'],'STRESS_RGBA_SHA':ref['rle-128']['rgba_sha256'],'SINGLE':ref['single']['wire']}
    for k,v in vals.items():t=t.replace('__'+k+'__',str(v))
    assert '__' not in t
    a.test.write_text(t);a.reference.write_text(json.dumps(dict(fixtures=refs),indent=2)+'\n')
if __name__=='__main__':main()
