#!/usr/bin/env python3
"""Independent RFC9649 no-transform entropy and LZ/cache tiny fixtures."""
import struct, hashlib, json, pathlib, argparse, subprocess, tempfile
class Bits:
 def __init__(self): self.value=[]
 def add(self,n,width):
  assert 0<=n<1<<width
  self.value.extend((n>>i)&1 for i in range(width))
 def data(self):
  v=self.value+[0]*((-len(self.value))%8)
  return bytes(sum(v[i+j]<<j for j in range(8)) for i in range(0,len(v),8))
def simple(b,symbol):
 b.add(1,1);b.add(0,1);b.add(1 if symbol>1 else 0,1);b.add(symbol,8 if symbol>1 else 1)
def binary_tree(b,alphabet,a,z):
 # Two canonical length1 leaves, length-code Huffman symbols0/1.
 assert a<z<alphabet
 b.add(0,1);b.add(0,4)
 for n in (0,0,1,1):b.add(n,3)
 b.add(0,1)
 for i in range(alphabet):b.add(int(i in (a,z)),1)
def make(cache=False,bad=False):
 r,g,bl,a=17,7,103,0;w,h=4,2
 b=Bits();b.add(w-1,14);b.add(h-1,14);b.add(1,1);b.add(0,3);b.add(0,1) # no transform
 b.add(int(cache),1)
 if cache:b.add(1,4)
 b.add(0,1) # one meta group
 if cache:
  slot=((a<<24|r<<16|g<<8|bl)*0x1e35a7bd&0xffffffff)>>31
  binary_tree(b,282,g,280+slot)
 else:binary_tree(b,280,g,258) # backward copy length3
 for n in (r,bl,a):simple(b,n)
 simple(b,1) # distance prefix1 -> neighboring distance code2 -> left
 if cache:
  b.add(0,1)
  for _ in range(7):b.add(1,1)
 else:
  for bit in ([1,1,0,1] if bad else [0,1,0,1]):b.add(bit,1)
 payload=b'\x2f'+b.data();chunk=b'VP8L'+struct.pack('<I',len(payload))+payload+b'\0'*(len(payload)%2)
 raw=b'RIFF'+struct.pack('<I',4+len(chunk))+b'WEBP'+chunk
 return raw,bytes((r,g,bl,a))*8
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=pathlib.Path);p.add_argument('--ffmpeg',type=pathlib.Path);a=p.parse_args();rows=dict(x.split('=',1) for x in a.fixture.read_text().splitlines()) if a.fixture else {}
 result=[]
 with tempfile.TemporaryDirectory() as d:
  for name,use in [('Lz',False),('Cache',True)]:
   raw,rgba=make(use);row=dict(name=name,bytes=len(raw),sha256=sha(raw),rgba_sha256=sha(rgba))
   if a.fixture:assert bytes.fromhex(rows[name])==rgba
   if a.ffmpeg:
    path=pathlib.Path(d)/(name+'.webp');path.write_bytes(raw);actual=subprocess.check_output([str(a.ffmpeg),'-v','error','-i',str(path),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','pipe:1'],timeout=5);assert actual==rgba;row['ffmpeg_exact']=True
   result.append(row)
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
