#!/usr/bin/env python3
"""Independent tiny owned RGBA transform/resample mathematical oracle."""
from fractions import Fraction
from decimal import Decimal, localcontext, ROUND_HALF_UP
P=bytes.fromhex('ff0000ff0000ff0000ff0080ffffffff')
P3=bytes.fromhex('01020304 11121314 21222324 31323334 41424344 51525354')
def px(p,w,x,y):return p[4*(y*w+x):4*(y*w+x)+4]
def round_fraction(x):return (2*x.numerator+x.denominator)//(2*x.denominator)
def linear(c):
 with localcontext() as ctx:
  ctx.prec=40;v=Decimal(c)/255
  v=v/Decimal('12.92') if v<=Decimal('0.04045') else ((v+Decimal('0.055'))/Decimal('1.055'))**Decimal('2.4')
  return int((v*65535).to_integral_value(rounding=ROUND_HALF_UP))
L=[linear(c) for c in range(256)]
def interpolate(p,w,h,dw,dh,mode):
 out=bytearray()
 for y in range(dh):
  for x in range(dw):
   qx=max(0,min((w-1)*65536,int(Fraction((2*x+1)*w*32768,dw))-32768))
   qy=max(0,min((h-1)*65536,int(Fraction((2*y+1)*h*32768,dh))-32768))
   if mode==0:out.extend(px(p,w,(qx+32768)//65536,(qy+32768)//65536));continue
   xx=qx//65536;yy=qy//65536;fx=Fraction(qx%65536,65536);fy=Fraction(qy%65536,65536)
   points=[(px(p,w,xx,yy),(1-fx)*(1-fy)),(px(p,w,min(xx+1,w-1),yy),fx*(1-fy)),(px(p,w,xx,min(yy+1,h-1)),(1-fx)*fy),(px(p,w,min(xx+1,w-1),min(yy+1,h-1)),fx*fy)]
   a=sum(c[3]*f for c,f in points);oa=round_fraction(a)
   if oa==0:out.extend((0,0,0,0));continue
   for i in range(3):
    v=round_fraction(sum((L[c[i]] if mode==2 else c[i])*c[3]*f for c,f in points)/a)
    if mode==2:v=min(range(256),key=lambda z:(abs(L[z]-v),-z))
    out.append(v)
   out.append(oa)
 return bytes(out)
def orient(p,w,h,turns,flipx,flipy):
 rows=[[px(p,w,x,y) for x in range(w)] for y in range(h)]
 for _ in range(turns):rows=[list(row) for row in zip(*rows[::-1])]
 if flipx:rows=[r[::-1] for r in rows]
 if flipy:rows=rows[::-1]
 return b''.join(v for r in rows for v in r)
if __name__=='__main__':
 print('nearest',interpolate(P,2,2,3,3,0).hex())
 for mode in (1,2):print('mode',mode,interpolate(P,2,2,1,1,mode).hex(),interpolate(P,2,2,3,3,mode).hex())
 for turns in range(4):print('orientation',turns,orient(P3,3,2,turns,True,False).hex())
