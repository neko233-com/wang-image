"""Independent tiny TIFF6 LZW strip fixtures. Developer-only Pillow/libtiff and FFmpeg."""
import argparse, hashlib, io, json, pathlib, random, struct, subprocess, tempfile
from PIL import Image, TiffImagePlugin
def sha(x):return hashlib.sha256(x).hexdigest()
def width_after(n,early=True):
    # Decoder ordinary code count after a clear; first doesn't insert.
    thresholds=(254,766,1790) if early else (255,767,1791)
    return 9+sum(n>=x for x in thresholds)
def pack_codes(codes,early=True):
    bits=[];n=0
    for c in codes:
        w=width_after(n,early);assert 0<=c<1<<w
        bits.append(format(c,f'0{w}b'))
        if c==256:n=0
        elif c!=257:n+=1
    b=''.join(bits);b+='0'*(-len(b)%8)
    return bytes(int(b[i:i+8],2) for i in range(0,len(b),8))
def literal_strip(raw):return pack_codes([256,*raw,257])
def decode_ref(raw):
    # Independent full-string dictionary, not the product prefix-chain representation.
    bits=''.join(format(x,'08b') for x in raw);at=0;n=0;table={};prior=None;out=bytearray();widths=set();clears=0
    while at<len(bits):
        w=width_after(n);widths.add(w);assert at+w<=len(bits)
        c=int(bits[at:at+w],2);at+=w
        if c==256:
            clears+=1;table={i:bytes([i]) for i in range(256)};n=0;prior=None;continue
        assert clears>0
        if c==257:
            assert len(bits)-at<8 and not any(x=='1' for x in bits[at:]);return bytes(out),sorted(widths),clears
        nextCode=258+max(0,n-1)
        assert nextCode<4095
        if c in table:word=table[c]
        else:assert c==nextCode and prior is not None;word=prior+prior[:1]
        if prior is not None:table[nextCode]=prior+word[:1]
        out.extend(word);prior=word;n+=1
    raise AssertionError('missing EOI')
def predict(raw,w,h,samples):
    return bytes((raw[y*w*samples+x]- (raw[y*w*samples+x-samples] if x>=samples else 0))%256 for y in range(h) for x in range(w*samples))
def rgba(raw,samples,photo):
    if samples==1:return b''.join(bytes((v,v,v,255)) for x in raw for v in [255-x if photo==0 else x])
    return b''.join(raw[i:i+samples]+(b'\xff' if samples==3 else b'') for i in range(0,len(raw),samples))
def tiff(w,h,samples,photo,little,rows,predictor,strips):
    e='<' if little else '>';n=len(strips)
    tags={256:(4,[w]),257:(4,[h]),258:(3,[8]*samples),259:(3,[5]),262:(3,[photo]),273:(4,[0]*n),274:(3,[1]),277:(3,[samples]),278:(4,[rows]),279:(4,[len(s) for s in strips]),284:(3,[1]),317:(3,[predictor])}
    if samples==4:tags[338]=(3,[2])
    entries=sorted(tags);end=8+2+12*len(entries)+4;offsets={};buf=bytearray(end)
    for k in entries:
        typ,v=tags[k];size=len(v)*(2 if typ==3 else 4)
        if size>4:offsets[k]=len(buf);buf.extend(bytes(size))
    payload=[]
    for strip in strips:
        if len(buf)%2:buf.append(0)
        payload.append(len(buf));buf.extend(strip)
    tags[273]=(4,payload)
    buf[:8]=struct.pack(e+'2sHI',b'II' if little else b'MM',42,8);struct.pack_into(e+'H',buf,8,len(entries))
    for i,k in enumerate(entries):
        typ,v=tags[k];a=10+12*i;struct.pack_into(e+'HHI',buf,a,k,typ,len(v));data=struct.pack(e+('H' if typ==3 else 'I')*len(v),*v)
        if k in offsets:struct.pack_into(e+'I',buf,a+8,offsets[k]);buf[offsets[k]:offsets[k]+len(data)]=data
        else:buf[a+8:a+8+len(data)]=data
    return bytes(buf)
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',required=True,type=pathlib.Path);p.add_argument('--reference',required=True,type=pathlib.Path);p.add_argument('--ffmpeg',required=True,type=pathlib.Path);a=p.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    assert Image.core.libtiff_version
    cases=[];meta={}
    def add(name,w,h,samples,photo,little,rows,pred,raw,strips):
        expected=rgba(raw,samples,photo);wire=tiff(w,h,samples,photo,little,rows,pred,strips)
        logical=[];stats=[]
        for i,z in enumerate(strips):
            rr=min(rows,h-i*rows);chunk=raw[i*rows*w*samples:(i*rows+rr)*w*samples];decoded,widths,clears=decode_ref(z);assert decoded==(predict(chunk,w,rr,samples) if pred==2 else chunk)
            logical.append(decoded);stats.append(dict(bytes=len(z),sha256=sha(z),widths=widths,clears=clears))
        cases.append((name,w,h,samples,wire,expected,stats))
    kw=pack_codes([256,7,258,259,257]);add('KwKwK',3,2,1,1,True,2,1,bytes([7])*6,[kw])
    raw=bytes((i*61+7)%256 for i in range(36));raw=bytes(0 if i%8==3 else v for i,v in enumerate(raw))
    add('RgbaPredictor',3,3,4,2,False,2,2,raw,[literal_strip(predict(raw[:24],3,2,4)),literal_strip(predict(raw[24:],3,1,4))])
    rng=random.Random(31);stress=bytes(rng.randrange(256) for _ in range(4096));codes=[256,*stress[:3837],256,*stress[3837:],257];full=pack_codes(codes)
    add('EarlyReset',64,64,1,1,True,64,1,stress,[full]);assert decode_ref(full)[1:]==([9,10,11,12],2)
    rng=random.Random(17);real=bytes(rng.randrange(256) for _ in range(73*31*3));im=Image.frombytes('RGB',(73,31),real);f=io.BytesIO();tags=TiffImagePlugin.ImageFileDirectory_v2();tags[317]=2
    im.save(f,format='TIFF',compression='tiff_lzw',tiffinfo=tags);original=f.getvalue();loaded=Image.open(io.BytesIO(original));assert loaded.tobytes()==real and loaded.tag_v2[259]==5 and loaded.tag_v2[317]==2
    rows=loaded.tag_v2[278];offs=loaded.tag_v2[273];sizes=loaded.tag_v2[279];strips=[original[o:o+n] for o,n in zip(offs,sizes)]
    add('LibTiffPredictor',73,31,3,2,True,rows,2,real,strips);meta=dict(original_bytes=len(original),original_sha256=sha(original),libtiff_version=Image.core.libtiff_version,rows=rows,strip_count=len(strips))
    lines=['import "../src/Image.wang" as Image;']
    for name,w,h,samples,wire,expected,stats in cases:
        lines.append(f'fn {name}Wire()->bytes{{return Crypto.HexDecodeBytes("{wire.hex()}");}}')
        lines.append(f'@Test fn {name}(){{const b={name}Wire();const r=Image.DecodeTiffLzw(b,{w*h},32768,8,1000000,8000000);Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.HasAlpha,{str(samples==4).lower()});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(r.Data)),"{sha(expected)}");b[0]=0;AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(r.Data)),"{sha(expected)}");}}')
    malformed=[
        ('NoClear',pack_codes([7,258,259,257]),3,2),
        ('MissingEoi',pack_codes([256,7,258,259]),3,2),
        ('NonzeroPad',kw[:-1]+bytes([kw[-1]|1]),3,2),
        ('TrailingByte',kw+b'\0',3,2),
        ('BadCode',pack_codes([256,7,300,257]),3,2),
        ('OutputShort',literal_strip(bytes(5)),3,2),
        ('OutputLong',literal_strip(bytes(7)),3,2),
        ('WrongLateWidth',pack_codes([256,*stress[:300],257],False),300,1),
        ('NoRequiredClear',pack_codes([256,*stress[:3839],257]),3839,1)]
    lines.append('@Test fn MalformedStripCodeWidthAndExtent(){')
    for name,z,w,h in malformed:
        wire=tiff(w,h,1,1,True,h,1,[z]);lines.append(f'  const r{name}=Image.DecodeTiffLzw(Crypto.HexDecodeBytes("{wire.hex()}"),{w*h},32768,1,1000000,2000000);Assert(!r{name}.Ok);AssertEq(r{name}.Data.Len(),0);')
    lines.append('}')
    lines.append('''@Test fn ScopeAndExactWork(){
 const b=KwKwKWire();const r=Image.DecodeTiffLzw(b,6,32768,1,12,30);Assert(r.Ok);AssertEq(Crypto.HexEncode(r.Data),"070707ff070707ff070707ff070707ff070707ff070707ff");
 AssertEq(Image.DecodeTiffLzw(b,6,32768,1,12,29).Error,"LzwWorkLimit");AssertEq(Image.DecodeTiffLzw(b,6,32768,1,11,30).Error,"LzwStripExtent");Assert(!Image.DecodeTiffLzw(b,5,32768,1,12,30).Ok);
 Assert(!Image.DecodeTiff(b,6,32768,1).Ok&&!Image.DecodeTiffDeflate(b,6,32768,1,12,30).Ok);
 const rgba=Crypto.HexDecodeBytes("010203ff");const raw=Image.EncodeTiffRgba8(rgba,1,1,true,1,1,200,1);Assert(raw.Ok);Assert(!Image.DecodeTiffLzw(raw.Data,1,32768,1,100,200).Ok);
}''')
    result=[]
    with tempfile.TemporaryDirectory(prefix='tiff-lzw-oracle-') as td:
        for name,w,h,samples,wire,expected,stats in cases:
            assert Image.open(io.BytesIO(wire)).convert('RGBA').tobytes()==expected,(name,'Pillow')
            path=pathlib.Path(td)/(name+'.tif');path.write_bytes(wire)
            q=subprocess.run([str(a.ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-threads','1','-noautorotate','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],capture_output=True,timeout=8)
            assert q.returncode==0 and q.stdout==expected,(name,q.returncode,q.stderr)
            result.append(dict(name=name,width=w,height=h,samples=samples,bytes=len(wire),sha256=sha(wire),rgba_sha256=sha(expected),strips=stats,pillow_exact=True,ffmpeg_exact=True))
    a.test.write_text('\n'.join(lines)+'\n');a.reference.write_text(json.dumps(dict(fixtures=result,libtiff=meta,malformed=[name for name,*_ in malformed]),indent=2)+'\n')
if __name__=='__main__':main()
