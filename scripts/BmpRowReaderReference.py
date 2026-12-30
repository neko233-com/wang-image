"""Developer-only independent exact BMP header/row fixture. No large allocation."""
import argparse, hashlib, json, pathlib, struct
def sha(b):return hashlib.sha256(b).hexdigest()
def header(w,h):
    payload=4*w*h
    return struct.pack('<2sIHHI',b'BM',122+payload,0,0,122)+struct.pack('<IiiHHIIiiII',108,w,-h,1,32,3,payload,0,0,0,0)+struct.pack('<5I',0xff0000,0xff00,0xff,0xff000000,0x73524742)+bytes(48)
def bgra(raw):
    return b''.join(bytes((b,g,r,a)) for r,g,b,a in zip(*[iter(raw)]*4))
def main():
    p=argparse.ArgumentParser();p.add_argument('--test',required=True,type=pathlib.Path);p.add_argument('--reference',required=True,type=pathlib.Path);a=p.parse_args()
    raw=bytes.fromhex('1122330044668840aabbccff10203080010203fffe807f00');one=bytes.fromhex('deadbe00')
    h=header(3,2);q=header(1,1);row0=bgra(raw[:12]);row1=bgra(raw[12:]);r1=bgra(one)
    # Match the previously actual independently decoded v0.16.0 tiny wires.
    assert sha(h+row0+row1)=='01519d4660718df68f496f3ffe55f4872cd47f10dc3d4e95b0e5a2df3d6d7e26'
    assert sha(q+r1)=='5c77be562f53268e8bbb3ea487a532468cf9790134ba5d7196119a5826242398'
    v4=header(3840,2160);v8=header(7680,4320);assert len(v4)==len(v8)==122
    t='''import "../src/Image.wang" as Image;
import Binary;
fn Header()->bytes{return Crypto.HexDecodeBytes("HEAD");}
fn Single()->bytes{return Crypto.HexDecodeBytes("SINGLE");}
@Test fn ExactDetachedReadRows(){
    const h=Header();const p=Image.NewBmpRowReader(h,146,6,146);Assert(p.Ready());AssertEq(p.Width(),3);AssertEq(p.Height(),2);AssertEq(p.RowBytes(),12);AssertEq(p.TotalBytes(),122);h[0]=0;
    Assert(!p.Finish().Ok);Assert(!p.Read(1,Bytes.New(12)).Ok);Assert(!p.Read(0,Bytes.New(11)).Ok);AssertEq(p.RowsAccepted(),0);
    const raw=Crypto.HexDecodeBytes("ROW0");const x=p.Read(0,raw);Assert(x.Ok&&!x.Complete);AssertEq(x.Row,0);AssertEq(x.TotalBytes,134);raw[0]=255;AssertEq(Crypto.HexEncode(x.Data),"RGBA0");
    Assert(!p.Read(0,raw).Ok);Assert(!p.Read(2,raw).Ok);Assert(!p.Read(1,Bytes.New(13)).Ok);Assert(!p.Finish().Ok);AssertEq(p.RowsAccepted(),1);AssertEq(p.TotalBytes(),134);
    const y=p.Read(1,Crypto.HexDecodeBytes("ROW1"));Assert(y.Ok&&!y.Complete);AssertEq(y.Row,1);AssertEq(y.TotalBytes,146);AssertEq(Crypto.HexEncode(y.Data),"RGBA1");Assert(!p.Read(2,raw).Ok);
    const end=p.Finish();Assert(end.Ok&&end.Complete&&!p.Ready());AssertEq(end.Data.Len(),0);AssertEq(end.TotalBytes,146);Assert(!p.Finish().Ok);p.Cancel();AssertEq(Crypto.HexEncode(x.Data),"RGBA0");
}
@Test fn WriterReaderAndCancel(){
    const w=Image.NewBmpRowWriter(1,1,1,126);const head=w.Header();Assert(head.Ok);AssertEq(Crypto.HexEncode(head.Data),"SINGLE");
    const src=Crypto.HexDecodeBytes("ONE");const row=w.Append(0,src);Assert(row.Ok);AssertEq(Crypto.HexEncode(row.Data),"ONEROW");Assert(w.Finish().Ok);
    const r=Image.NewBmpRowReader(head.Data,126,1,126);Assert(r.Ready());const x=r.Read(0,row.Data);Assert(x.Ok);AssertEq(Crypto.HexEncode(x.Data),"ONE");Assert(r.Finish().Ok);
    const p=Image.NewBmpRowReader(Header(),146,6,146);const a=p.Read(0,Crypto.HexDecodeBytes("ROW0"));Assert(a.Ok);p.Cancel();Assert(!p.Ready());AssertEq(p.Error(),"Cancelled");Assert(!p.Read(1,Bytes.New(12)).Ok);Assert(!p.Finish().Ok);AssertEq(Crypto.HexEncode(a.Data),"RGBA0");
}
@Test fn ExactHeaderRefusalsAndLegacyZeroSize(){
    const h=Header();Assert(!Image.NewBmpRowReader(h.Slice(0,121),146,6,146).Ready());Assert(!Image.NewBmpRowReader(Bytes.New(123),146,6,146).Ready());
    Assert(!Image.NewBmpRowReader(h,145,6,146).Ready());Assert(!Image.NewBmpRowReader(h,147,6,147).Ready());Assert(!Image.NewBmpRowReader(h,146,6,145).Ready());Assert(!Image.NewBmpRowReader(h,146,5,146).Ready());
    const positions:[int32]=[0,6,10,14,18,22,26,28,30,34,46,50,54,58,62,66,70,74,121];
    for i in 0..positions.Len(){const bad=Header();const at=positions[i];bad[at]=(bad[at]+1)%256;Assert(!Image.NewBmpRowReader(bad,146,6,146).Ready());}
    const bottom=Header();bottom[22]=2;bottom[23]=0;bottom[24]=0;bottom[25]=0;AssertEq(Image.NewBmpRowReader(bottom,146,6,146).Error(),"UnsupportedRowProfile");
    const zero=Header();zero[34]=0;Assert(!Image.NewBmpRowReader(zero,146,6,146).Ready());
    const whole=Bytes.New(146);Assert(Binary.copy(whole,0,zero,0,122));Assert(Binary.copy(whole,122,Crypto.HexDecodeBytes("ROW0"),0,12));Assert(Binary.copy(whole,134,Crypto.HexDecodeBytes("ROW1"),0,12));
    const old=Image.DecodeBmp(whole,6);Assert(old.Ok&&old.HasAlpha&&old.TopDown);AssertEq(Crypto.HexEncode(old.Data),"RGBA0RGBA1");
}
@Test fn Virtual4K8KHeaderOnly(){
    const a=Image.NewBmpRowReader(Crypto.HexDecodeBytes("V4"),33177722,8294400,33177722);Assert(a.Ready());AssertEq(a.Width(),3840);AssertEq(a.Height(),2160);AssertEq(a.RowBytes(),15360);AssertEq(a.TotalBytes(),122);Assert(!a.Finish().Ok);
    const h=Crypto.HexDecodeBytes("V8");const b=Image.NewBmpRowReader(h,132710522,33177600,132710522);Assert(b.Ready());AssertEq(b.Width(),7680);AssertEq(b.Height(),4320);AssertEq(b.RowBytes(),30720);AssertEq(b.TotalBytes(),122);Assert(!b.Finish().Ok);
    Assert(!Image.NewBmpRowReader(h,132710522,33177599,132710522).Ready());Assert(!Image.NewBmpRowReader(h,132710522,33177600,132710521).Ready());Assert(!Image.NewBmpRowReader(h,132710522,33177601,132710522).Ready());Assert(!Image.NewBmpRowReader(h,132710522,33177600,132710523).Ready());
    const huge=Header();huge[22]=0;huge[23]=0;huge[24]=0;huge[25]=128;Assert(!Image.NewBmpRowReader(huge,146,6,146).Ready());const wide=Header();wide[18]=255;wide[19]=255;wide[20]=255;wide[21]=127;Assert(!Image.NewBmpRowReader(wide,146,6,146).Ready());
    b.Cancel();Assert(!b.Ready());AssertEq(b.RowsAccepted(),0);AssertEq(b.TotalBytes(),122);
}
'''
    # Longest key first; placeholders are uppercase and distinct from APIs.
    vals={'HEAD':h.hex(),'SINGLE':q.hex(),'ROW0':row0.hex(),'ROW1':row1.hex(),'RGBA0':raw[:12].hex(),'RGBA1':raw[12:].hex(),'ONE':one.hex(),'ONEROW':r1.hex(),'V4':v4.hex(),'V8':v8.hex()}
    for k in sorted(vals,key=len,reverse=True):t=t.replace(k,vals[k])
    a.test.write_text(t)
    a.reference.write_text(json.dumps(dict(tiny=[dict(width=3,height=2,header=h.hex(),rows=[row0.hex(),row1.hex()],rgba=raw.hex(),sha256=sha(h+row0+row1)),dict(width=1,height=1,header=q.hex(),rows=[r1.hex()],rgba=one.hex(),sha256=sha(q+r1))],virtual=[dict(width=w,height=h,header=header(w,h).hex(),bytes=122+4*w*h,row=4*w) for w,h in [(3840,2160),(7680,4320)]]),indent=2)+'\n')
if __name__=='__main__':main()
