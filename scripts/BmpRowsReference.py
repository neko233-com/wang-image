"""Developer-only tiny synthetic BMP row reference; no runtime external decoder."""
import argparse, hashlib, io, json, pathlib, struct, subprocess, tempfile
from PIL import Image
def sha(x):return hashlib.sha256(x).hexdigest()
def bmp(w,h,raw):
    assert len(raw)==4*w*h
    n=len(raw);header=struct.pack('<2sIHHI',b'BM',122+n,0,0,122)
    header+=struct.pack('<IiiHHIIiiII',108,w,-h,1,32,3,n,0,0,0,0)
    header+=struct.pack('<5I',0xff0000,0xff00,0xff,0xff000000,0x73524742)+bytes(48)
    return header+b''.join(bytes((b,g,r,a)) for r,g,b,a in zip(*[iter(raw)]*4))
def main():
    p=argparse.ArgumentParser();p.add_argument('--ffmpeg',required=True,type=pathlib.Path);p.add_argument('--reference',required=True,type=pathlib.Path);p.add_argument('--test',required=True,type=pathlib.Path);a=p.parse_args()
    assert sha(a.ffmpeg.read_bytes())=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
    raw=bytes.fromhex('1122330044668840aabbccff10203080010203fffe807f00')
    one=bytes.fromhex('deadbe00')
    refs=[]
    for w,h,b in [(3,2,raw),(1,1,one)]:
        wire=bmp(w,h,b)
        assert Image.open(io.BytesIO(wire)).convert('RGBA').tobytes()==b
        with tempfile.TemporaryDirectory(prefix='bmp-row-oracle-') as td:
            path=pathlib.Path(td)/'tiny.bmp';path.write_bytes(wire)
            q=subprocess.run([str(a.ffmpeg),'-nostdin','-hide_banner','-loglevel','error','-threads','1','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],capture_output=True,timeout=8)
            assert q.returncode==0,(q.returncode,q.stderr)
            # The pinned FFmpeg BMP decoder treats this all-zero-alpha 1x1 as opaque.
            # Preserve the distinct normative V4 wire/Pillow RGBA expectations.
            external_expected=b if (w,h)!=(1,1) else bytes.fromhex("deadbeff")
            assert q.stdout==external_expected,(q.stdout.hex(),external_expected.hex())
        refs.append(dict(width=w,height=h,rgba=b.hex(),header=wire[:122].hex(),rows=[wire[122+i*w*4:122+(i+1)*w*4].hex() for i in range(h)],bytes=len(wire),sha256=sha(wire),pillow_exact=True,ffmpeg_exact=q.stdout==b,ffmpeg_rgba=q.stdout.hex(),ffmpeg_exact_policy_fixture=True))
    v,o=refs
    t=f'''import "../src/Image.wang" as Image;
import Binary;
fn Raw()->bytes{{return Crypto.HexDecodeBytes("{raw.hex()}");}}
@Test fn ExactThreeByTwoDetached(){{
    const p=Image.NewBmpRowWriter(3,2,6,146);Assert(p.Ready());Assert(!p.Append(0,Bytes.New(12)).Ok);Assert(!p.Finish().Ok);
    const head=p.Header();Assert(head.Ok&&!head.Complete);AssertEq(head.Row,-1);AssertEq(head.TotalBytes,122);AssertEq(Crypto.HexEncode(head.Data),"{v['header']}");Assert(!p.Header().Ok);
    const raw=Raw();const first=raw.Slice(0,12);const a=p.Append(0,first);Assert(a.Ok&&!a.Complete);AssertEq(a.Row,0);AssertEq(a.TotalBytes,134);AssertEq(Crypto.HexEncode(a.Data),"{v['rows'][0]}");first[0]=255;
    Assert(!p.Append(0,first).Ok);Assert(!p.Append(2,first).Ok);Assert(!p.Append(1,Bytes.New(11)).Ok);AssertEq(p.RowsAccepted(),1);AssertEq(p.TotalBytes(),134);Assert(!p.Finish().Ok);
    const b=p.Append(1,raw.Slice(12,24));Assert(b.Ok&&!b.Complete);AssertEq(b.Row,1);AssertEq(b.TotalBytes,146);AssertEq(Crypto.HexEncode(b.Data),"{v['rows'][1]}");Assert(!p.Append(2,first).Ok);
    const end=p.Finish();Assert(end.Ok&&end.Complete&&!p.Ready());AssertEq(end.Data.Len(),0);AssertEq(end.TotalBytes,146);AssertEq(p.TotalBytes(),146);Assert(!p.Finish().Ok);
    const wire=Bytes.New(146);Assert(Binary.copy(wire,0,head.Data,0,122));Assert(Binary.copy(wire,122,a.Data,0,12));Assert(Binary.copy(wire,134,b.Data,0,12));AssertEq(Crypto.Sha256Hex(Crypto.HexEncode(wire)),"{v['sha256']}");
    const d=Image.DecodeBmp(wire,6);Assert(d.Ok&&d.HasAlpha&&d.TopDown);AssertEq(Crypto.HexEncode(d.Data),"{raw.hex()}");const old=Image.EncodeBmpRgba32(Raw(),3,2,true,6,146);Assert(old.Ok);AssertEq(Crypto.HexEncode(old.Data),Crypto.HexEncode(wire));p.Cancel();AssertEq(Crypto.HexEncode(a.Data),"{v['rows'][0]}");
}}
@Test fn ExactSingleRowAndCancel(){{
    const p=Image.NewBmpRowWriter(1,1,1,126);Assert(p.Ready());const head=p.Header();Assert(head.Ok);AssertEq(Crypto.HexEncode(head.Data),"{o['header']}");
    const row=p.Append(0,Crypto.HexDecodeBytes("{one.hex()}"));Assert(row.Ok);AssertEq(Crypto.HexEncode(row.Data),"{o['rows'][0]}");const end=p.Finish();Assert(end.Ok&&end.Complete);AssertEq(end.TotalBytes,126);
    const c=Image.NewBmpRowWriter(3,2,6,146);Assert(c.Ready());Assert(c.Header().Ok);const r=c.Append(0,Raw().Slice(0,12));Assert(r.Ok);c.Cancel();Assert(!c.Ready());AssertEq(c.Error(),"Cancelled");Assert(!c.Append(1,Bytes.New(12)).Ok);Assert(!c.Finish().Ok);AssertEq(Crypto.HexEncode(r.Data),"{v['rows'][0]}");
}}
@Test fn Virtual4K8KArithmeticOnly(){{
    const a=Image.PlanBmpRows(3840,2160,8294400,33177722);Assert(a.Ok);AssertEq(a.Pixels,8294400);AssertEq(a.RowBytes,15360);AssertEq(a.FileBytes,33177722);AssertEq(a.MaxChunkBytes,15360);
    const b=Image.PlanBmpRows(7680,4320,33177600,132710522);Assert(b.Ok);AssertEq(b.Pixels,33177600);AssertEq(b.RowBytes,30720);AssertEq(b.FileBytes,132710522);AssertEq(b.MaxChunkBytes,30720);
    AssertEq(Image.PlanBmpRows(7680,4320,33177600,132710521).Error,"OutputLimit");AssertEq(Image.PlanBmpRows(7680,4320,33177599,132710522).Error,"PixelLimit");Assert(!Image.PlanBmpRows(7681,4320,33177600,132710522).Ok);Assert(!Image.PlanBmpRows(7680,4321,33177600,132710522).Ok);Assert(!Image.PlanBmpRows(1,1,33177601,132710522).Ok);Assert(!Image.PlanBmpRows(1,1,1,132710523).Ok);Assert(!Image.PlanBmpRows(0,1,1,126).Ok);
    const low=Image.NewBmpRowWriter(3,2,6,145);Assert(!low.Ready());AssertEq(low.Error(),"OutputLimit");Assert(!low.Header().Ok);AssertEq(low.TotalBytes(),0);const p=Image.PlanBmpRows(1,1,1,126);Assert(p.Ok);AssertEq(p.MaxChunkBytes,122);
}}
'''
    a.test.write_text(t);a.reference.write_text(json.dumps(dict(fixtures=refs,virtual=[dict(width=w,height=h,pixels=w*h,row_bytes=w*4,file_bytes=122+4*w*h,max_chunk=max(122,w*4)) for w,h in [(3840,2160),(7680,4320)]]),indent=2)+'\n')
if __name__=='__main__':main()
