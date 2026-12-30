#!/usr/bin/env python3
"""Independent GIF LZW compressor and tiny fixture generator (maintainer only)."""
import struct, pathlib, hashlib, json
D=pathlib.Path(__file__).resolve().parent.parent
PAL=bytes((17,39,101, 51,97,203, 117,31,83, 223,181,7))
def indices():
 return [((x//2)+(y*2)+(x*y)%3)%4 for y in range(5) for x in range(7)]
def pack_codes(codes,minimum=2):
 clear=1<<minimum;eoi=clear+1;next_code=clear+2;bits=minimum+1;prior=False
 out=bytearray();acc=0;n=0
 for code in codes:
  assert code<(1<<bits)
  acc|=code<<n;n+=bits
  while n>=8:out.append(acc&255);acc>>=8;n-=8
  if code==clear:next_code=clear+2;bits=minimum+1;prior=False
  elif code!=eoi:
   if prior and next_code<4096:
    next_code+=1
    if next_code==(1<<bits) and bits<12:bits+=1
   prior=True
 if n:out.append(acc&255)
 return bytes(out)
def lzw(seq):
 # Independent encoder with actual sequence dictionary, including KwKwK.
 table={(i,):i for i in range(4)};next_code=6;codes=[4];w=()
 for v in seq:
  c=w+(v,)
  if c in table:w=c
  else:
   codes.append(table[w]);table[c]=next_code;next_code+=1;w=(v,)
 codes.append(table[w]);codes.append(5)
 return pack_codes(codes),codes
def make(name,interlace=False,local=False,transparent=False,version=b'89a'):
 seq=indices()
 if interlace:seq=[v for row in [0,4,2,1,3] for v in seq[row*7:(row+1)*7]]
 payload,codes=lzw(seq)
 head=b'GIF'+version+struct.pack('<HHBBB',7,5,0x81 if not local else 0,0,0)
 if not local:head+=PAL
 if transparent:head+=b'\x21\xf9\x04\x05\x03\x00\x02\x00'
 image=b'\x2c'+struct.pack('<HHHHB',0,0,7,5,(0x40 if interlace else 0)|(0x81 if local else 0))
 if local:image+=PAL
 # deliberately split subblocks across code boundaries
 blocks=b''.join(bytes([len(payload[i:i+3])])+payload[i:i+3] for i in range(0,len(payload),3))+b'\0'
 raw=head+image+b'\x02'+blocks+b'\x3b'
 rgba=bytes(c for idx in indices() for c in (*PAL[idx*3:idx*3+3],0 if transparent and idx==2 else 255))
 return raw,rgba,codes
def capacity():
 w,h=65,65;n=w*h
 palette=bytes(c for i in range(256) for c in (i,(i*37)%256,(i*71)%256))
 seq=[(i*67+i//w*29)%256 for i in range(n)]
 codes=[256]+seq[:4100]+[256]+seq[4100:]+[257];payload=pack_codes(codes,8)
 raw=b'GIF87a'+struct.pack('<HHBBB',w,h,0x87,0,0)+palette+b'\x2c'+struct.pack('<HHHHB',0,0,w,h,0)+b'\x08'+b''.join(bytes([len(payload[i:i+255])])+payload[i:i+255] for i in range(0,len(payload),255))+b'\0\x3b'
 rgba=bytes(c for i in seq for c in (*palette[i*3:i*3+3],255))
 return raw,rgba,codes

def explicit(codes,w=7):
 payload=pack_codes(codes)
 return b'GIF87a'+struct.pack('<HHBBB',w,1,0x81,0,0)+PAL+b'\x2c'+struct.pack('<HHHHB',0,0,w,1,0)+b'\2'+bytes([len(payload)])+payload+b'\0\x3b'

if __name__=='__main__':
 for name,kw in [('Opaque',dict(version=b'87a')),('Interlace',dict(interlace=True,local=True,transparent=True))]:
  raw,rgba,codes=make(name,**kw);print(name,raw.hex(),rgba.hex(),codes)
 raw,rgba,_=capacity();print('Capacity',len(raw),hashlib.sha256(raw).hexdigest(),hashlib.sha256(rgba).hexdigest())
 print('KwKwK',explicit([4,0,6,7,0,5]).hex())
 print('Reset',explicit([4,0,6,4,0,6,0,5]).hex())
 raw,_,_=make('Opaque',version=b'87a');print('MultiImage',(raw[:-1]+raw[25:]).hex())
