#!/usr/bin/env python3
"""Tiny original synthetic TIFF6 tiles only. Developer reference, never runtime."""
import argparse,struct,zlib,hashlib,json,pathlib,io,tempfile,subprocess
from PIL import Image
P=argparse.ArgumentParser()
P.add_argument('--ffmpeg',required=True)
P.add_argument('--reference',type=pathlib.Path,required=True)
P.add_argument('--tests',type=pathlib.Path,required=True)
a=P.parse_args()
assert hashlib.sha256(pathlib.Path(a.ffmpeg).read_bytes()).hexdigest()=='591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e'
def sha(b):return hashlib.sha256(b).hexdigest()
def make(w,h,c,little,compression,predictor,photo,short=False):
    endian='<' if little else '>'
    pack=lambda fmt,*items:struct.pack(endian+fmt,*items)
    def pix(x,y):
        return bytes((x*17+y*29+q*67 if q!=3 else (x+y)%4*85)%256 for q in range(c))
    def rgba(x,y):
        p=pix(x,y)
        return (bytes([255-p[0] if photo==0 else p[0]])*3+b'\xff') if c==1 else p+(b'\xff' if c==3 else b'')
    expected=b''.join(rgba(x,y) for y in range(h) for x in range(w))
    tiles=[]
    for y0 in range(0,h,16):
        for x0 in range(0,w,16):
            raw=b''.join(pix(x+x0,y+y0) if x+x0<w and y+y0<h else bytes([239,177,113,31][:c]) for y in range(16) for x in range(16))
            if predictor==2:
                raw=bytes((v-(raw[i-c] if i%(16*c)>=c else 0))%256 for i,v in enumerate(raw))
            if short and len(tiles)==0:raw=raw[:-1]
            tiles.append(zlib.compress(raw) if compression==8 else raw)
    tags={256:(4,[w]),257:(4,[h]),258:(3,[8]*c),259:(3,[compression]),262:(3,[photo]),274:(3,[1]),277:(3,[c]),284:(3,[1]),322:(3,[16]),323:(4,[16]),324:(4,[0]*len(tiles)),325:(3,[len(t) for t in tiles])}
    if predictor==2:tags[317]=(3,[2])
    if c==4:tags[338]=(3,[2])
    header=14+12*len(tags)
    metadata=header+sum(len(vals)*(2 if kind==3 else 4) for kind,vals in tags.values() if len(vals)*(2 if kind==3 else 4)>4)
    offsets=[];pos=metadata;payload=b''
    for t in tiles:
        if pos%2:payload+=b'\0';pos+=1
        offsets.append(pos);payload+=t;pos+=len(t)
    tags[324]=(4,offsets)
    table=b'';extra=b'';locations={}
    for tag,(kind,vals) in sorted(tags.items()):
        val=pack(('H' if kind==3 else 'I')*len(vals),*vals)
        locations[tag]=10+len(table)+8 if len(val)<=4 else header+len(extra)
        table+=pack('HHI',tag,kind,len(vals))
        if len(val)<=4:table+=val.ljust(4,b'\0')
        else:table+=pack('I',header+len(extra));extra+=val
    wire=(b'II' if little else b'MM')+pack('HIH',42,8,len(tags))+table+pack('I',0)+extra+payload
    assert len(wire)==pos
    return wire,expected,offsets,tiles,locations
cases=[('RawGray',5,3,1,True,1,1,0),('RawRgb',17,19,3,False,1,1,2),('DeflateRgba',17,19,4,False,8,2,2),('DeflateRgb',17,19,3,True,8,1,2)]
lines=['import "../src/Image.wang" as Image;'];report={}
for name,w,h,c,little,compression,predictor,photo in cases:
    wire,expected,off,tiles,loc=make(w,h,c,little,compression,predictor,photo)
    with Image.open(io.BytesIO(wire)) as im:
        assert im.size==(w,h) and im.convert('RGBA').tobytes()==expected,(name,'Pillow')
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'tiny.tiff';p.write_bytes(wire)
        ff=subprocess.run([a.ffmpeg,'-v','error','-noautorotate','-i',str(p),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'],capture_output=True,timeout=8)
    # Preserve decoder capability/hidden alpha differences; canonical independent
    # struct pixels and Pillow are exact, FFmpeg is separately measured.
    report[name]=dict(wire_bytes=len(wire),wire_sha256=sha(wire),rgba_sha256=sha(expected),offsets=off,counts=list(map(len,tiles)),pillow_exact=True,ffmpeg_exit=ff.returncode,ffmpeg_exact=ff.stdout==expected,ffmpeg_bytes=len(ff.stdout),ffmpeg_sha256=sha(ff.stdout),ffmpeg_error=ff.stderr.decode(errors='replace'))
    call=f'Image.DecodeTiffRawTiles(b,{w*h},32768,{len(tiles)})' if compression==1 else f'Image.DecodeTiffDeflateTiles(b,{w*h},32768,{len(tiles)},1000000,8000000)'
    lines += [f'fn {name}Wire()->bytes{{return Crypto.HexDecodeBytes("{wire.hex()}");}}',f'@Test fn {name}(){{const b={name}Wire();const r={call};Assert(r.Ok);AssertEq(r.Width,{w});AssertEq(r.Height,{h});AssertEq(r.HasAlpha,{str(c==4).lower()});AssertEq(Crypto.HexEncode(r.Data),"{expected.hex()}");b[0]=0;AssertEq(Crypto.HexEncode(r.Data),"{expected.hex()}");}}']
    if name=='DeflateRgba':
        cost=sum(1000000+2*16*16*c+16*16+len(t) for t in tiles)
        negatives=[]
        def mutate(pos,fmt,val):
            b=bytearray(wire);struct.pack_into('>'+fmt,b,pos,val);return bytes(b)
        # strip mix (replace sorted Orientation with RowsPerStrip, still sorted), bad shape, overlap, reversed, undersized table, wrong raw span
        negatives += [mutate(loc[274]-8,'H',278),mutate(loc[322],'H',15),mutate(loc[324],'I',8),mutate(loc[324]+4,'I',off[0]),mutate(loc[324]+4,'I',off[0]+1),mutate(loc[325],'H',len(tiles[0])-1)]
        shortwire,*_=make(w,h,c,little,compression,predictor,photo,True);negatives.append(shortwire)
        lines += ['@Test fn Refusals(){const b=DeflateRgbaWire();'+f'Assert(Image.DecodeTiffDeflateTiles(b,323,32768,4,1000000,{cost}).Ok);AssertEq(Image.DecodeTiffDeflateTiles(b,323,32768,4,1000000,{cost-1}).Error,"DeflateWorkLimit");'+'Assert(!Image.DecodeTiffDeflateTiles(b,322,32768,4,1000000,8000000).Ok);Assert(!Image.DecodeTiffDeflateTiles(b,323,32768,3,1000000,8000000).Ok);Assert(!Image.DecodeTiffDeflateTiles(b,323,b.Len()-1,4,1000000,8000000).Ok);Assert(!Image.DecodeTiffDeflate(b,323,32768,4,1000000,8000000).Ok);Assert(!Image.DecodeTiffRawTiles(b,323,32768,4).Ok);' + ''.join(f'const n{i}=Image.DecodeTiffDeflateTiles(Crypto.HexDecodeBytes("{v.hex()}"),323,32768,4,1000000,8000000);Assert(!n{i}.Ok);AssertEq(n{i}.Data.Len(),0);' for i,v in enumerate(negatives))+'}']
a.tests.write_text('\n'.join(lines)+'\n')
a.reference.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps(report,sort_keys=True))
