#!/usr/bin/env python3
"""Independent baseline JPEG marker/Huffman entropy/decoded RGB oracle.
Run only against actually generated Wang fixture stdout on a free hosted runner."""
from pathlib import Path
import hashlib
import json
import math
import struct
import subprocess
import sys
import tempfile

def require(ok,what):
    if not ok:
        raise ValueError(what)

def u16(b,i):
    return struct.unpack_from(">H",b,i)[0]

def huffman(counts,values):
    require(len(counts)==16 and sum(counts)==len(values)==len(set(values)),"canonical table inventory")
    result={};code=0;at=0
    for n,num in enumerate(counts,1):
        for _ in range(num):
            require(code<(1<<n)-1,"forbidden/all ones code")
            result[(n,code)]=values[at];code+=1;at+=1
        code*=2
    return result

def parse(data,w,h,q):
    require(data[:2]==b"\xff\xd8" and data[-2:]==b"\xff\xd9","SOI/EOI")
    i=2;rows=[]
    for marker in (0xe0,0xdb,0xc0,0xc4,0xda):
        require(data[i:i+2]==bytes((255,marker)) and i+4<=len(data),"marker")
        length=u16(data,i+2)
        require(length>=2 and i+2+length<=len(data)-2,"segment extent")
        rows.append(data[i+4:i+2+length]);i+=2+length
    app,dqt,sof,dht,sos=rows
    require(app==b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0","JFIF")
    require(len(dqt)==130 and dqt[0]==0 and dqt[65]==1,"DQT")
    tables=[dqt[1:65],dqt[66:130]]
    require(all(1<=v<=255 for table in tables for v in table),"quant range")
    if q==100:require(all(v==1 for table in tables for v in table),"quality100 quantization")
    require(sof==bytes((8,))+struct.pack(">HH",h,w)+bytes.fromhex("03011100021101031101"),"SOF0 precision/dimensions/components")
    require(sos==bytes.fromhex("03010002110311003f00"),"SOS baseline")
    ht={};pos=0
    for kind in (0,16,1,17):
        require(pos+17<=len(dht) and dht[pos]==kind,"DHT id")
        lengths=dht[pos+1:pos+17];num=sum(lengths)
        require(pos+17+num<=len(dht),"DHT extent")
        values=dht[pos+17:pos+17+num]
        expected=set(range(12)) if kind<16 else {0,240}|{r*16+n for r in range(16) for n in range(1,11)}
        require(set(values)==expected,"DHT symbol scope")
        ht[kind]=huffman(lengths,values);pos+=17+num
    require(pos==len(dht),"DHT exact length")
    entropy=bytearray()
    while i<len(data)-2:
        byte=data[i];i+=1
        if byte==255:
            require(i<len(data)-2 and data[i]==0,"entropy stuffing");i+=1
        entropy.append(byte)
    pos=0
    def bits(n):
        nonlocal pos
        require(pos+n<=len(entropy)*8,"entropy extent")
        out=0
        for _ in range(n):
            out=out*2+((entropy[pos//8]>>(7-pos%8))&1);pos+=1
        return out
    def symbol(table):
        code=0
        for n in range(1,17):
            code=code*2+bits(1)
            if (n,code) in table:return table[n,code]
        raise ValueError("Huffman code")
    def receive(n):
        x=bits(n)
        return x if n==0 or x>=(1<<(n-1)) else x-(1<<n)+1
    mcus=((w+7)//8)*((h+7)//8)
    preds=[0]*3;all_blocks=[]
    for _ in range(mcus):
        for plane in range(3):
            table=0 if plane==0 else 1
            n=symbol(ht[table]);require(0<=n<=11,"DC category")
            preds[plane]+=receive(n);require(-1024<=preds[plane]<=1024,"DC coefficient")
            coeff=[preds[plane]]+[0]*63;p=1
            while p<64:
                k=symbol(ht[16+table])
                if k==0:break
                if k==240:
                    require(p+16<=64,"ZRL overflow");p+=16;continue
                run,n=k>>4,k&15
                require(1<=n<=10 and p+run<64,"AC run/category")
                p+=run;coeff[p]=receive(n);p+=1
            all_blocks.append(coeff)
    pad=len(entropy)*8-pos
    require(0<=pad<=7 and bits(pad)==(1<<pad)-1,"exact final pad")
    return tables,all_blocks

def rgba(w,h,variant):
    if variant<0:return bytes.fromhex("ff00ff00")
    return bytes(c for y in range(h) for x in range(w) for c in (
        (17+71*variant+29*x+11*y)%256,
        (39+43*variant+7*x+37*y)%256,
        (101+19*variant+13*x+23*y)%256,(0,64,128,255)[(x+y+variant)%4]))
def matte(data):
    m=(32,64,96)
    return bytes((data[i+c]*data[i+3]+m[c]*(255-data[i+3])+127)//255
                 for i in range(0,len(data),4) for c in range(3))
def verify(data,w,h,q,variant,ffmpeg,ffprobe):
    tables,blocks=parse(data,w,h,q)
    # Marker/entropy corruption must refuse even when dimensions still inspect.
    for corrupt in (data[:-1],data[:20]+b"\x00\x00"+data[22:]):
        try:parse(corrupt,w,h,q)
        except (ValueError,struct.error,IndexError):pass
        else:raise ValueError("malformed structure accepted")
    with tempfile.TemporaryDirectory(prefix="wang-jpeg-oracle-") as d:
        path=Path(d)/"fixture.jpg";path.write_bytes(data)
        if ffprobe is not None:
            probe=json.loads(subprocess.check_output([str(ffprobe),"-v","error","-select_streams","v:0","-show_streams","-of","json",str(path)],timeout=20))
            s=probe["streams"];require(len(s)==1 and s[0]["codec_name"]=="mjpeg" and (s[0]["width"],s[0]["height"])==(w,h),"independent codec/dimensions")
        decoded=subprocess.check_output([str(ffmpeg),"-v","error","-nostdin","-threads","1","-i",str(path),"-map","0:v:0","-f","rawvideo","-pix_fmt","rgb24","pipe:1"],timeout=20)
    reference=matte(rgba(w,h,variant))
    require(len(decoded)==len(reference)==w*h*3,"pixel extent")
    errors=[abs(x-y) for x,y in zip(decoded,reference)]
    mae=sum(errors)/len(errors);maxerr=max(errors)
    mse=sum(x*x for x in errors)/len(errors)
    if q==100:
        # Explicit lossy/conversion tolerance, not equality masquerading as JPEG.
        require(maxerr<=(3 if variant<0 else 8) and mae<=(2 if variant<0 else 3),"quality100 decoded pixel/orientation")
    return {"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),"decoded_sha256":hashlib.sha256(decoded).hexdigest(),"width":w,"height":h,"quality":q,"blocks":len(blocks),"max_abs_rgb_error":maxerr,"mean_abs_rgb_error":mae,"psnr_db":None if mse==0 else 10*math.log10(255**2/mse)}
def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("fixture_stdout",type=Path);p.add_argument("--ffmpeg",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument("--ffprobe",type=Path);mode.add_argument("--structural-only-metadata",action="store_true")
    x=p.parse_args();path=x.fixture_stdout;require(path.is_file() and 0<path.stat().st_size<65536,"small fixture")
    for exe in (x.ffmpeg,)+( (x.ffprobe,) if x.ffprobe else () ):
        require(exe.is_absolute() and exe.is_file(),"explicit existing oracle executable")
    raw=path.read_bytes();lines=raw.decode("ascii").splitlines();require(len(lines)==5,"fixture outputs")
    cases=((7,5,100,0),(9,9,100,1),(1,1,100,-1),(9,9,90,1),(9,9,1,1))
    results=[verify(bytes.fromhex(line),*args,x.ffmpeg,x.ffprobe) for line,args in zip(lines,cases)]
    require(results[3]["mean_abs_rgb_error"]<results[4]["mean_abs_rgb_error"],"representative high quality vs low")
    def digest(file):
        with file.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
    print(json.dumps({"format":"wang-jpeg-fixture-oracle/1","producer_sha256":hashlib.sha256(raw).hexdigest(),"ffmpeg_sha256":digest(x.ffmpeg),"ffprobe_run":x.ffprobe is not None,"ffprobe_sha256":digest(x.ffprobe) if x.ffprobe else None,"metadata_scope":"structural and ffprobe" if x.ffprobe else "structural only; ffprobe not run","malformed_controls":10,"cases":results},sort_keys=True,allow_nan=False))
if __name__=="__main__":main()
