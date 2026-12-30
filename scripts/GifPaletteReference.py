#!/usr/bin/env python3
"""Independent sparse tuple/weighted split oracle. No Wang implementation imports."""
from pathlib import Path
from collections import defaultdict
import json, hashlib
def pix(raw,threshold,matte):
    return [None if a<threshold else tuple((v*a+m*(255-a)+127)//255 for v,m in zip((r,g,b),matte)) for r,g,b,a in zip(*[iter(raw)]*4)]
def build(frames,size,threshold,matte):
    samples=sum((pix(f,threshold,matte) for f in frames),[])
    bins=defaultdict(list)
    for p in samples:
        if p is not None: bins[tuple(v//8 for v in p)].append(p)
    boxes=[list(sorted(bins))] if bins else []
    def dims(box):return [max(p[c] for p in box)-min(p[c] for p in box) for c in range(3)]
    def weight(box):return sum(len(bins[p]) for p in box)
    reserve=int(threshold>0)
    while len(boxes)<size-reserve and boxes:
        idx=max(range(len(boxes)),key=lambda i:weight(boxes[i])*max(dims(boxes[i])))
        old=boxes[idx];axis=dims(old).index(max(dims(old)))
        if not dims(old)[axis]:break
        cuts=range(min(p[axis] for p in old),max(p[axis] for p in old))
        def split(c):return ([p for p in old if p[axis]<=c],[p for p in old if p[axis]>c])
        l,r=min((split(c) for c in cuts),key=lambda pair:abs(weight(pair[0])-weight(pair[1])))
        boxes[idx]=l;boxes.append(r)
    means=[]
    for box in boxes:
        v=sum((bins[p] for p in box),[]);means.append(tuple((sum(p[c] for p in v)+len(v)//2)//len(v) for c in range(3)))
    palette=([(0,0,0)] if reserve else [])+means
    palette += [means[-1] if means else (0,0,0)]*(size-len(palette))
    return bytes(sum((list(x) for x in palette),[])),len(means),samples.count(None)
def mapping(raw,palette,threshold,matte):
    p=list(zip(*[iter(palette)]*3));out=[];errors=[];rgba=[];hidden=0
    for rgb in pix(raw,threshold,matte):
        if rgb is None:out.append(0);rgba.extend([0,0,0,0]);hidden+=1;continue
        j=min(range(int(threshold>0),len(p)),key=lambda j:sum((a-b)**2 for a,b in zip(rgb,p[j])))
        out.append(j);rgba.extend([*p[j],255]);errors.extend(abs(a-b) for a,b in zip(rgb,p[j]))
    return bytes(out),sum(x*x for x in errors),sum(errors),max(errors,default=0),hidden,bytes(rgba)
def hx(b):return f'Crypto.HexDecodeBytes("{bytes(b).hex()}")'
def raw(*p):return bytes(sum((list(x) for x in p),[]))
matte=(20,40,60)
a=raw((0,0,0,255),(250,1,0,255),(5,4,6,255),(230,2,2,128),(9,200,10,255),(244,77,44,0))
b=raw((0,0,0,255),(242,5,4,255),(4,200,20,255),(1,2,3,20),(12,220,30,255),(7,4,5,255))
def assertions(name,frame,expected,n):
    i,sse,sae,maxerr,hidden,rgba=expected
    return f'Assert({name}.Ok);AssertEq(Crypto.HexEncode({name}.Data),"{i.hex()}");AssertEq({name}.SquaredError,{sse});AssertEq({name}.AbsoluteError,{sae});AssertEq({name}.MaxChannelError,{maxerr});AssertEq({name}.TransparentSamples,{hidden});AssertEq({name}.OpaqueSamples,{n-hidden});'
p,used,h=build([a,b],4,64,matte);am=mapping(a,p,64,matte);bm=mapping(b,p,64,matte)
s=['import "../src/Image.wang" as Image;',f'''
@Test fn MixedGlobalPaletteAndGif(){{
    const matte={hx(matte)};const a={hx(a)};const b={hx(b)};
    const builder=Image.NewGifPaletteBuilder(4,64,matte,12,1000000);Assert(builder.Ready());Assert(builder.Add(a,3,2));Assert(builder.Add(b,3,2));AssertEq(builder.Samples(),12);Assert(!builder.Add(a,3,2));AssertEq(builder.Samples(),12);
    const pal=builder.Build();Assert(pal.Ok&&!builder.Ready());AssertEq(pal.UsedColors,{used});AssertEq(pal.TransparentIndex,0);AssertEq(pal.Samples,12);AssertEq(pal.TransparentSamples,{h});AssertEq(Crypto.HexEncode(pal.Palette),"{p.hex()}");Assert(!builder.Build().Ok);
    const first=Image.MapGifPalette(a,3,2,pal.Palette,64,matte,6,24);{assertions('first',a,am,6)}
    const second=Image.MapGifPalette(b,3,2,pal.Palette,64,matte,6,24);{assertions('second',b,bm,6)}
    const writer=Image.NewGifTransparentIndexedWriter(3,2,2,1,pal.Palette,0,256,10000);Assert(writer.Ready());Assert(writer.Append(first.Data,3));Assert(writer.Append(second.Data,5));const encoded=writer.Finish();Assert(encoded.Ok);
    const d=Image.NewGifAnimation(encoded.Data,6,256,10000,2,0);Assert(d.Ready());const f=d.Next();Assert(f.Ok);AssertEq(Crypto.HexEncode(f.Data),"{am[-1].hex()}");const g=d.Next();Assert(g.Ok);AssertEq(Crypto.HexEncode(g.Data),"{bm[-1].hex()}");Assert(d.Next().Done);builder.Cancel();AssertEq(Crypto.HexEncode(pal.Palette),"{p.hex()}");
}}
''']
v=raw((1,2,3,255),(2,3,4,255),(6,7,4,255),(200,100,30,128),(44,50,90,0))
q,used,h=build([v],8,0,matte);vm=mapping(v,q,0,matte)
s.append(f'''
@Test fn MattePaddingAndDetachedInput(){{
    const matte={hx(matte)};const orig={hx(v)};const a=orig.Slice(0,orig.Len());const builder=Image.NewGifPaletteBuilder(8,0,matte,5,1000000);Assert(builder.Ready());Assert(builder.Add(a,5,1));a[0]=255;matte[0]=255;
    const p=builder.Build();Assert(p.Ok);AssertEq(p.TransparentIndex,-1);AssertEq(p.UsedColors,{used});AssertEq(p.TransparentSamples,0);AssertEq(Crypto.HexEncode(p.Palette),"{q.hex()}");
    const m=Image.MapGifPalette(orig,5,1,p.Palette,0,{hx((20,40,60))},5,45);{assertions('m',v,vm,5)}
}}
''')
s.append('''
@Test fn LimitsTieAndAllTransparent(){
    const matte=Crypto.HexDecodeBytes("000000");const rgba=Crypto.HexDecodeBytes("050000ff00000000");const pal=Crypto.HexDecodeBytes("0000000a0000");
    const tie=Image.MapGifPalette(rgba,2,1,pal,0,matte,2,6);Assert(tie.Ok);AssertEq(Crypto.HexEncode(tie.Data),"0000");AssertEq(tie.SquaredError,25);AssertEq(tie.AbsoluteError,5);AssertEq(tie.MaxChannelError,5);
    AssertEq(Image.MapGifPalette(rgba,2,1,pal,0,matte,2,5).Error,"WorkLimit");AssertEq(Image.MapGifPalette(rgba,2,1,pal,0,matte,1,100).Data.Len(),0);Assert(!Image.NewGifPaletteBuilder(3,0,matte,4,100000).Ready());Assert(!Image.NewGifPaletteBuilder(2,0,matte,4194305,100000).Ready());
    const small=Image.NewGifPaletteBuilder(2,0,matte,2,10);Assert(small.Ready());Assert(small.Add(rgba,2,1));AssertEq(small.Build().Error,"WorkLimit");Assert(small.Ready());small.Cancel();Assert(!small.Ready());
    const h=Image.NewGifPaletteBuilder(4,255,matte,1,1000000);Assert(h.Ready());Assert(h.Add(Crypto.HexDecodeBytes("abcdef00"),1,1));const b=h.Build();Assert(b.Ok);AssertEq(b.UsedColors,0);AssertEq(b.TransparentSamples,1);AssertEq(Crypto.HexEncode(b.Palette),"000000000000000000000000");
    const mapped=Image.MapGifPalette(Crypto.HexDecodeBytes("abcdef00"),1,1,b.Palette,255,matte,1,4);Assert(mapped.Ok);AssertEq(Crypto.HexEncode(mapped.Data),"00");AssertEq(mapped.TransparentSamples,1);AssertEq(mapped.SquaredError,0);
    AssertEq(Image.MapGifPalette(rgba,2,1,Crypto.HexDecodeBytes("0100000a0000"),64,matte,2,100).Error,"TransparentColor");
}
''')
# A 32x8 grid of distinct cells, exact means and zero map error;
# exercises output capacity without a large image.
grid=raw(*[(r*8+1,g*32+2,9,255) for r in range(32) for g in range(8)])
gp,gu,gh=build([grid],256,0,(0,0,0));gm=mapping(grid,gp,0,(0,0,0));assert gu==256 and gm[1]==0
s.append(f'''
@Test fn All256Colors(){{
    const matte=Crypto.HexDecodeBytes("000000");const raw={hx(grid)};const b=Image.NewGifPaletteBuilder(256,0,matte,256,20000000);Assert(b.Ready());Assert(b.Add(raw,32,8));const p=b.Build();Assert(p.Ok);AssertEq(p.UsedColors,256);AssertEq(Crypto.HexEncode(p.Palette),"{gp.hex()}");
    const m=Image.MapGifPalette(raw,32,8,p.Palette,0,matte,256,65792);{assertions('m',grid,gm,256)}
}}
''')
root=Path(__file__).resolve().parent.parent
(root/'tests/GifPalette.test.wang').write_text('\n'.join(s))
print(json.dumps(dict(mixed_palette=p.hex(),mixed=[dict(indices=x[0].hex(),sse=x[1],sae=x[2],max=x[3],hidden=x[4]) for x in (am,bm)],matte_palette=q.hex(),matte=dict(sse=vm[1],sae=vm[2],max=vm[3]),large_palette_sha=hashlib.sha256(gp).hexdigest())))
