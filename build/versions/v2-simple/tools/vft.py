"""Bitmap font (.vft): 65536 index entries {u16 width,u16 csize,u32 offset} then one zlib blob per glyph, 30 px high, 4-bit."""
import struct,zlib
import numpy as np
H=30
class Font:
    def __init__(s,path):
        s.b=open(path,'rb').read(); z=zlib.decompressobj(); s.idx=bytearray(z.decompress(s.b[24:])); s.data=z.unused_data
        s.new={}; s.hdr=struct.unpack_from('<4I',s.b,8)
    def e(s,c): return struct.unpack_from('<HHI',s.idx,8*c)
    def raw(s,c):
        w,n,o=s.e(c); return (w,zlib.decompress(s.data[o:o+n])) if n else None
    def glyph(s,c):
        g=s.raw(c)
        if not g: return None
        w,r=g; a=np.frombuffer(r,'u1'); a=np.stack([a>>4,a&15],-1).reshape(-1); n=len(a)//H; return w,r[0],a[:n*H].reshape(H,n)   # rows packed without padding
