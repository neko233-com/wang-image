#!/usr/bin/env python3
"""Original tiny static canvas oracle: Fraction Porter-Duff and decimal sRGB."""
import argparse,decimal,fractions,hashlib,json,pathlib
F=fractions.Fraction
D=decimal.Decimal
def half(v):
    return (2*v.numerator+v.denominator)//(2*v.denominator)
with decimal.localcontext() as ctx:
    ctx.prec=60
    def to_linear(c):
        u=D(c)/255
        v=u/D('12.92') if u<=D('0.04045') else ((u+D('0.055'))/D('1.055'))**D('2.4')
        return int((v*65535).to_integral_value(rounding=decimal.ROUND_HALF_UP))
    TABLE=tuple(to_linear(i) for i in range(256))
def from_linear(v):
    return min(range(256),key=lambda i:(abs(TABLE[i]-v),-i))
def over(src,dst,zero,linear):
    sa,da=F(src[3],255),F(dst[3],255)
    a=sa+da*(1-sa)
    if not a:return (0,0,0,0) if zero else dst
    if not sa:return dst
    if sa==1 or not da:return src
    s=tuple(TABLE[x] if linear else x for x in src[:3])
    d=tuple(TABLE[x] if linear else x for x in dst[:3])
    cols=[half((u*sa+v*da*(1-sa))/a) for u,v in zip(s,d)]
    if linear:cols=[from_linear(v) for v in cols]
    return (*cols,half(a*255))
def raster(b):
    assert len(b)%4==0;return [tuple(b[i:i+4]) for i in range(0,len(b),4)]
def paint(base,w,h,raw,rw,rh,x,y,blend,zero,linear):
    out=raster(base);src=raster(raw);touched=[]
    # Independently enumerate destination cells and test source-coordinate membership.
    for dy in range(h):
        for dx in range(w):
            sx,sy=dx-x,dy-y
            if 0<=sx<rw and 0<=sy<rh:
                p=dy*w+dx;q=src[sy*rw+sx]
                out[p]=over(q,out[p],zero,linear) if blend else q
                touched.append((dx,dy))
    rect=(0,0,0,0) if not touched else (min(x for x,y in touched),min(y for x,y in touched),max(x for x,y in touched)-min(x for x,y in touched)+1,max(y for x,y in touched)-min(y for x,y in touched)+1)
    return bytes(v for px in out for v in px),rect,len(touched)
def mk(s):return bytes.fromhex(s)
def h(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--tests',type=pathlib.Path,required=True);a=p.parse_args()
    base=mk('deadbe0010203080223344ff55667700')
    overlay=mk('1234560000ff8080ff0000ff21436580')
    solid=mk('0a141e80')
    raw=mk('01020300abcdef80102030ffff004080deadbe0099aabbff')
    larger=bytes((i*17+9)%256 for i in range(4*4*4))
    cases=[
        ('SourceClipped',3,2,raw,False,0,0,[(raw,3,2,-1,0,0),(overlay,2,2,2,1,0)]),
        ('CodePreserveHidden',2,2,base,False,0,0,[(overlay,2,2,0,0,1),(overlay,2,2,0,0,1)]),
        ('CodeCanonicalHidden',2,2,base,False,1,0,[(overlay,2,2,0,0,1),(overlay,2,2,0,0,1)]),
        ('LinearOver',2,2,base,False,0,1,[(overlay,2,2,0,0,1),(overlay,2,2,0,0,1)]),
        ('AllSidesAndOffscreen',3,3,solid,True,1,1,[(larger,4,4,-1,-1,0),(overlay,2,2,2,2,1),(overlay,2,2,-2147483648,0,0),(overlay,2,2,2147483647,2147483647,1)]),
    ]
    vectors=[];text='import "../src/Image.wang" as Image;\n'
    for name,w,hgt,initial,issolid,zero,linear,stamps in cases:
        cur=initial*(w*hgt) if issolid else initial
        stages=[];used=0
        for raw_,rw,rh,x,y,blend in stamps:
            cur,rect,touched=paint(cur,w,hgt,raw_,rw,rh,x,y,blend,zero,linear);used+=touched
            stages.append(dict(overlay=raw_.hex(),size=[rw,rh],position=[x,y],blend=blend,rect=rect,touched=touched,used=used,pixels=cur.hex(),sha256=h(cur)))
        vectors.append(dict(name=name,width=w,height=hgt,initial=initial.hex(),solid=issolid,zeroPolicy=zero,colorSpace=linear,stages=stages))
        maxpx=max(w*hgt,max(x[1]*x[2] for x in stamps));initial_pixels=(initial*(w*hgt) if issolid else initial).hex();buf=w*hgt*4
        text+=f'@Test fn {name}(){{const init=Crypto.HexDecodeBytes("{initial.hex()}");const c=Image.NewRgba8CompositeCanvas({w},{hgt},init,{str(issolid).lower()},{zero},{linear},{maxpx},{used},{len(stamps)});Assert(c.Ready());const initial=c.Snapshot({buf});Assert(initial.Ok);AssertEq(Crypto.HexEncode(initial.Data),"{initial_pixels}");init[0]=0;AssertEq(Crypto.HexEncode(c.Snapshot({buf}).Data),"{initial_pixels}");'
        for i,st in enumerate(stages):
            rw,rh=st['size'];x,y=st['position'];rx,ry,cw,ch=st['rect'];t=st['touched']
            # Avoid signed32 literal parser overflow; expression is exact.
            xstr='(-2147483647-1)' if x==-2147483648 else str(x)
            text+=f'const raw{i}=Crypto.HexDecodeBytes("{st["overlay"]}");const s{i}=c.Stamp(raw{i},{rw},{rh},{xstr},{y},{st["blend"]});Assert(s{i}.Ok);AssertEq(s{i}.X,{rx});AssertEq(s{i}.Y,{ry});AssertEq(s{i}.Width,{cw});AssertEq(s{i}.Height,{ch});AssertEq(s{i}.Touched,{t});AssertEq(c.PaintedPixels(),{st["used"]});AssertEq(c.StampCount(),{i+1});raw{i}[0]=0;const snap{i}=c.Snapshot({buf});Assert(snap{i}.Ok);AssertEq(Crypto.HexEncode(snap{i}.Data),"{st["pixels"]}");'
            if i==0:text+=f'snap{i}.Data[0]=0;AssertEq(Crypto.HexEncode(c.Snapshot({buf}).Data),"{st["pixels"]}");'
        text+=f'Assert(!c.Stamp(Crypto.HexDecodeBytes("00000000"),1,1,0,0,0).Ok);AssertEq(Crypto.HexEncode(c.Snapshot({buf}).Data),"{cur.hex()}");AssertEq(Crypto.HexEncode(initial.Data),"{initial_pixels}");}}\n'
    text+='''@Test fn RefusalRetryAndClose(){
const c=Image.NewRgba8CompositeCanvas(3,1,Crypto.HexDecodeBytes("deadbe00"),true,0,0,3,3,3);Assert(c.Ready());
const raw=Crypto.HexDecodeBytes("0102030405060708");const a=c.Stamp(raw,2,1,0,0,0);Assert(a.Ok);AssertEq(a.Touched,2);AssertEq(c.PaintedPixels(),2);
Assert(!c.Stamp(raw,2,1,1,0,0).Ok);Assert(!c.Stamp(raw,2,1,1,0,2).Ok);Assert(!c.Stamp(raw,3,1,0,0,0).Ok);Assert(!c.Stamp(raw,16385,1,0,0,0).Ok);
Assert(!c.Snapshot(11).Ok);Assert(!c.Snapshot(16777217).Ok);AssertEq(c.StampCount(),1);AssertEq(Crypto.HexEncode(c.Snapshot(12).Data),"0102030405060708deadbe00");
const b=c.Stamp(raw,2,1,2,0,0);Assert(b.Ok);AssertEq(b.Touched,1);AssertEq(c.PaintedPixels(),3);
const empty=c.Stamp(raw,2,1,3,0,1);Assert(empty.Ok);AssertEq(empty.Touched,0);AssertEq(c.StampCount(),3);Assert(!c.Stamp(raw,2,1,3,0,1).Ok);AssertEq(c.PaintedPixels(),3);
const last=c.Snapshot(12);Assert(last.Ok);AssertEq(Crypto.HexEncode(last.Data),"010203040506070801020304");c.Close();Assert(!c.Ready());Assert(!c.Stamp(raw,2,1,3,0,0).Ok);Assert(!c.Snapshot(12).Ok);AssertEq(Crypto.HexEncode(last.Data),"010203040506070801020304");
}
@Test fn ConstructorLimits(){
const bg=Crypto.HexDecodeBytes("01020300");
Assert(!Image.NewRgba8CompositeCanvas(0,1,bg,true,0,0,1,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(16384,16384,bg,true,0,0,4194304,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,4194305,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,2,0,1,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,2,1,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,1,-1,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,1,2000000001,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,1,0,0).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,1,0,65537).Ready());
Assert(!Image.NewRgba8CompositeCanvas(2,1,bg,false,0,0,2,0,1).Ready());
Assert(!Image.NewRgba8CompositeCanvas(1,1,Bytes.New(0),true,0,0,1,0,1).Ready());
const c=Image.NewRgba8CompositeCanvas(1,1,bg,true,0,0,1,0,1);Assert(c.Ready());Assert(!c.Stamp(bg,1,1,0,0,0).Ok);Assert(c.Stamp(bg,1,1,1,0,0).Ok);AssertEq(c.PaintedPixels(),0);AssertEq(Crypto.HexEncode(c.Snapshot(4).Data),"01020300");
}
'''
    a.tests.write_text(text);a.output.write_text(json.dumps(dict(scope='Original tiny straight alpha RGBA8 clipped source/over, exact per-stamp quantization, no GPU/performance claim',srgb_table_sha256=h(b''.join(x.to_bytes(2,'little') for x in TABLE)),vectors=vectors),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
