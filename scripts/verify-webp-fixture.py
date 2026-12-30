"""Future free hosted oracle: actual Wang fixture stdout file + pinned ffmpeg.
Do not confuse this with a source compile or pass without actual bytes.
Usage: python3 verify-webp-fixture.py wang-output.hex /absolute/path/ffmpeg
"""
import pathlib
import struct
import subprocess
import sys
import tempfile


def expected():
    out = bytearray()
    for y in range(5):
        for x in range(7):
            out += bytes(((x*29+y*71+11)%256, (x*97+y*13+23)%256,
                          (x*53+y*47+37)%256, ((x+y)%4)*85))
    return bytes(out)


def check_layout(data, rgba):
    assert len(data)==318
    assert data[:4]==b'RIFF' and data[8:16]==b'WEBPVP8L'
    assert struct.unpack_from('<I',data,4)==(len(data)-8,)
    assert struct.unpack_from('<I',data,16)==(len(data)-20,)
    assert data[20]==0x2f
    assert struct.unpack_from('<I',data,21)==(6+4*16384+(1<<28),)
    # Independent explicit prefix and canonical symbol interpretation.
    bit=25*8
    def read(n):
        nonlocal bit
        assert bit+n<=len(data)*8
        v=sum(((data[(bit+i)//8] >> ((bit+i)%8))&1)<<i for i in range(n))
        bit+=n
        return v
    assert read(3)==0
    for green in [True,False,False,False]:
        assert read(1)==0 and read(4)+4==12
        assert [read(3) for _ in range(12)]==[0,0,1,0,0,0,0,0,0,0,0,1]
        assert read(1)==0
        assert [read(1) for _ in range(256)]==[1]*256
        if green: assert read(24)==0
    assert read(4)==1 and bit==25*8+1223
    out=bytearray()
    for i in range(35):
        codes=[]
        for channel in range(4):
            value=0
            for j in range(8): value=value*2+read(1)
            codes.append(value)
        out += bytes((codes[1],codes[0],codes[2],codes[3]))
    assert bytes(out)==rgba
    assert bit==len(data)*8-1 and read(1)==0


def main():
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    path,ffmpeg=map(pathlib.Path,sys.argv[1:])
    if not ffmpeg.is_absolute() or not ffmpeg.is_file(): raise ValueError('exact oracle executable required')
    if not path.is_file() or path.is_symlink() or path.stat().st_size>700:
        raise ValueError("expected bounded regular fixture")
    raw=path.read_bytes()
    if len(raw)>700: raise ValueError('unexpected fixture length')
    data=bytes.fromhex(raw.decode('ascii').strip())
    rgba=expected();assert any(rgba[i+3]==0 and any(rgba[i:i+3]) for i in range(0,len(rgba),4))
    check_layout(data,rgba)
    with tempfile.TemporaryDirectory(prefix='wang-webp-oracle-') as tmp:
        image=pathlib.Path(tmp)/'fixture.webp';image.write_bytes(data)
        actual=subprocess.run([str(ffmpeg),'-hide_banner','-loglevel','error','-nostdin','-i',str(image),'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'],capture_output=True,check=True,timeout=20).stdout
        assert actual==rgba, 'Independent decoder changed RGBA (including hidden RGB)'
    print('VP8L exact layout + independent decoded 35 RGBA pixels including alpha0 PASS')

if __name__=='__main__': main()
