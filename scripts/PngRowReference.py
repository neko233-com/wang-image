#!/usr/bin/env python3
"""Independent original row-fragment oracle. Reuse exact prior bit-list
encoder in disposable scratch; new stream framing and zlib/Pillow checks."""
from pathlib import Path
import hashlib,struct,zlib,random,io,json,contextlib,runpy,tempfile,shutil,inspect
from PIL import Image as Pillow
root=Path(__file__).resolve().parent.parent
H=lambda x:hashlib.sha256(x).hexdigest()
with tempfile.TemporaryDirectory(prefix='wang-png-row-oracle.') as tmp:
    t=Path(tmp);(t/'scripts').mkdir();(t/'tests').mkdir()
    p=t/'scripts/PngCompressionReference.py';shutil.copyfile(root/'scripts/PngCompressionReference.py',p)
    assert H(p.read_bytes())=='e238dd0d147e70b0a90a000ceb702a5d09b6bd33af7977c3c6846e19aa1141db'
    with contextlib.redirect_stdout(io.StringIO()):ref=runpy.run_path(str(p))
    text=inspect.getsource(ref['fixed'])
# Preserve independent prior canonical-code/greedy bit-list body, replace
# only final flag and final packaging in memory; original file untouched.
assert text.count('def fixed(data):')==1 and text.count('bits=[1,1,0]')==1 and text.count('    lit(256);bits.extend')==1
text=text.replace('def fixed(data):','def fixed_bits(data,final):').replace('bits=[1,1,0]','bits=[int(final),1,0]')
text=text[:text.index('    lit(256);bits.extend')]+'    lit(256);return bits,matches\n'
env=dict(ref);exec(text,env);fixed_bits=env['fixed_bits'];chunk=ref['chunk'];filter_rows=ref['filter_rows']
def pack(bits):return bytes(sum(x<<i for i,x in enumerate(bits[j:j+8])) for j in range(0,len(bits),8))
def row_wire(rows,w):
    h=len(rows);raw=b''.join(rows);filtered,kinds=filter_rows(raw,w,h)
    header=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0));out=[header];payloads=[]
    for i in range(h):
        final=i==h-1;row=filtered[i*(w*4+1):(i+1)*(w*4+1)];bits,_=fixed_bits(row,final)
        if not final:bits.extend([0,0,0])
        bits.extend([0]*((-len(bits))%8));block=pack(bits)
        if not final:block+=b'\x00\x00\xff\xff'
        z=(b'\x78\x01' if i==0 else b'')+block+(struct.pack('>I',zlib.adler32(filtered)) if final else b'')
        payloads.append(z);out.append(chunk(b'IDAT',z))
    out.append(chunk(b'IEND',b''));wire=b''.join(out)
    assert zlib.decompress(b''.join(payloads))==filtered
    im=Pillow.open(io.BytesIO(wire));assert im.size==(w,h) and im.convert('RGBA').tobytes()==raw
    return out,kinds
def row(w,fn):return bytes(v for x in range(w) for v in fn(x))
w=8
a=row(w,lambda x:(17,31,190,0 if x%2 else 255))
b=a
c=random.Random(119).randbytes(w*4)
chunks,kinds=row_wire([a,b,c],w);alt,ak=row_wire([a,b,a],w)
total=sum(map(len,chunks));retry=sum(map(len,alt));assert retry<total-1
one=row(3,lambda x:(x*73,9,x*19,0 if x==1 else 255));single,sk=row_wire([one],3)
def plan(w,h):
    n=4*w+1;non=(9*n+13+7)//8+4;fin=(9*n+10+7)//8
    base=6*4*w+1+32*n+66560+2*n
    return dict(min=47+18*h,worst=51+(h-1)*(12+non)+12+fin,work=45+(h-1)*(base+3*(non+6)+12)+base+3*(fin+6)+12,chunk=fin+18 if h==1 else max(non+14,fin+16))
hx=lambda b:f'Crypto.HexDecodeBytes("{b.hex()}")'
def append_checks(name,i,expected):return f'Assert({name}.Ok&&!{name}.Complete);AssertEq({name}.Row,{i});AssertEq(Crypto.HexEncode({name}.Data),"{expected.hex()}");'
p=plan(w,3);p1=plan(3,1);p4=plan(3840,2160);p8=plan(7680,4320)
src=f'''import "../src/Image.wang" as Image;
import "../src/DeflateEncode.wang" as Deflate;
import Binary;
fn First()->bytes{{return {hx(a)};}}
fn Noise()->bytes{{return {hx(c)};}}
@Test fn ExactDetachedThreeRowsAndCombinedAdler(){{
 const p=Image.NewPngRowWriter(8,3,24,{total},{p['work']});Assert(p.Ready());Assert(!p.Append(0,First()).Ok);Assert(!p.Finish().Ok);
 const head=p.Header();{append_checks('head',-1,chunks[0])}AssertEq(head.TotalBytes,33);Assert(!p.Header().Ok);
 const raw=First();const r0=p.Append(0,raw);{append_checks('r0',0,chunks[1])}AssertEq(p.RowsAccepted(),1);raw[0]=255;
 Assert(!p.Append(0,First()).Ok);Assert(!p.Append(2,First()).Ok);Assert(!p.Append(1,Bytes.New(31)).Ok);AssertEq(p.RowsAccepted(),1);
 const r1=p.Append(1,First());{append_checks('r1',1,chunks[2])}AssertEq(p.RowsAccepted(),2);
 const r2=p.Append(2,Noise());{append_checks('r2',2,chunks[3])}AssertEq(p.RowsAccepted(),3);
 Assert(!p.Append(3,First()).Ok);const end=p.Finish();Assert(end.Ok&&end.Complete&&!p.Ready());AssertEq(Crypto.HexEncode(end.Data),"{chunks[-1].hex()}");AssertEq(end.TotalBytes,{total});AssertEq(p.TotalBytes(),{total});Assert(!p.Finish().Ok);
 const whole=Bytes.New({total});var at:int32=0;Assert(Binary.copy(whole,at,head.Data,0,head.Data.Len()));at+=head.Data.Len();Assert(Binary.copy(whole,at,r0.Data,0,r0.Data.Len()));at+=r0.Data.Len();Assert(Binary.copy(whole,at,r1.Data,0,r1.Data.Len()));at+=r1.Data.Len();Assert(Binary.copy(whole,at,r2.Data,0,r2.Data.Len()));at+=r2.Data.Len();Assert(Binary.copy(whole,at,end.Data,0,end.Data.Len()));at+=end.Data.Len();AssertEq(at,{total});AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(whole)),"{H(b''.join(chunks))}");
 const d=Image.DecodePngRgba8(whole,24,{total},1000000);Assert(d.Ok);AssertEq(Crypto.HexEncode(d.Data),"{(a+b+c).hex()}");p.Cancel();AssertEq(Crypto.HexEncode(r0.Data),"{chunks[1].hex()}");
}}
@Test fn ExactCapRetryAndCancel(){{
 const p=Image.NewPngRowWriter(8,3,24,{total-1},{p['work']});Assert(p.Ready());Assert(p.Header().Ok);Assert(p.Append(0,First()).Ok);Assert(p.Append(1,First()).Ok);
 const used=p.TotalBytes();const bad=p.Append(2,Noise());Assert(!bad.Ok&&bad.Data.Len()==0);AssertEq(p.RowsAccepted(),2);AssertEq(p.TotalBytes(),used);Assert(!p.Finish().Ok);
 const r=p.Append(2,First());{append_checks('r',2,alt[3])}const end=p.Finish();Assert(end.Ok&&end.Complete);AssertEq(end.TotalBytes,{retry});
 const q=Image.NewPngRowWriter(8,3,24,{total},{p['work']});Assert(q.Ready());Assert(q.Header().Ok);const first=q.Append(0,First());Assert(first.Ok);q.Cancel();Assert(!q.Ready());Assert(!q.Append(1,First()).Ok);Assert(!q.Finish().Ok);AssertEq(Crypto.HexEncode(first.Data),"{chunks[1].hex()}");
}}
@Test fn ExactSingleRowHeaderAndFinalBlock(){{
 const q=Image.NewPngRowWriter(3,1,3,{sum(map(len,single))},{p1['work']});Assert(q.Ready());const head=q.Header();{append_checks('head',-1,single[0])}
 const row=q.Append(0,{hx(one)});{append_checks('row',0,single[1])}const end=q.Finish();Assert(end.Ok&&end.Complete);AssertEq(end.TotalBytes,{sum(map(len,single))});AssertEq(Crypto.HexEncode(end.Data),"{single[2].hex()}");
}}
@Test fn Virtual4K8KArithmeticOnly(){{
 const a=Image.PlanPngRows(3840,2160,8294400,{p4['worst']},{p4['work']});Assert(a.Ok);AssertEq(a.Pixels,8294400);AssertEq(a.RowBytes,15360);AssertEq(a.MinimumBytes,{p4['min']});AssertEq(a.WorstBytes,{p4['worst']});AssertEq(a.WorkBound,{p4['work']});AssertEq(a.MaxChunkBytes,{p4['chunk']});
 const b=Image.PlanPngRows(7680,4320,33177600,{p8['worst']},{p8['work']});Assert(b.Ok);AssertEq(b.Pixels,33177600);AssertEq(b.RowBytes,30720);AssertEq(b.MinimumBytes,{p8['min']});AssertEq(b.WorstBytes,{p8['worst']});AssertEq(b.WorkBound,{p8['work']});AssertEq(b.MaxChunkBytes,{p8['chunk']});
 AssertEq(Image.PlanPngRows(7680,4320,33177600,{p8['worst']},{p8['work']-1}).Error,"WorkLimit");AssertEq(Image.PlanPngRows(7680,4320,33177600,{p8['min']-1},{p8['work']}).Error,"OutputLimit");AssertEq(Image.PlanPngRows(7680,4320,33177599,{p8['worst']},{p8['work']}).Error,"PixelLimit");Assert(!Image.PlanPngRows(7681,4320,33177600,167772160,8000000000).Ok);
 AssertEq(Deflate.RowBlockBound(30721,false),34567);AssertEq(Deflate.RowBlockBound(30721,true),34563);AssertEq(Deflate.RowBlockBound(30722,true),-1);
 const low=Image.NewPngRowWriter(8,3,24,{total},{p['work']-1});Assert(!low.Ready());AssertEq(low.Error(),"WorkLimit");const min=Image.NewPngRowWriter(8,3,24,{p['min']},{p['work']});Assert(min.Ready());Assert(min.Header().Ok);Assert(!min.Append(0,First()).Ok);AssertEq(min.RowsAccepted(),0);AssertEq(min.TotalBytes(),33);
}}
'''
(root/'tests/PngRows.test.wang').write_text(src)
print(json.dumps(dict(three_bytes=total,three_sha=H(b''.join(chunks)),chunk_sizes=[len(x) for x in chunks],filters=kinds,retry_bytes=retry,retry_sha=H(b''.join(alt)),single_bytes=sum(map(len,single)),single_sha=H(b''.join(single)),virtual4k=p4,virtual8k=p8),sort_keys=True))
