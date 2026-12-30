# Where Hiro can stand in a map, from /tmp/cells (tests/cells.py), in steps of 8 map points: spot (r, c) is x = c*8+8, y = r*8+8.
# He is 16 points wide and 8 deep, so a spot needs its own piece and the one to the right. The same rules are in ../info.c (guide).
import struct
# the four quarters of a cell for each kind (upper left, upper right, lower left, lower right): 1 = free, from the game's table at 1F0C6
# 5 to 16 are slopes: pieces in which one can only slide along the slope count as closed
FREE=[15,12,3,10,5,14,11,7,13,8,2,1,4,0,0,0,0,0,14,11,7,13,9,6]+[0]*8
CACHE={}
def walls(k,fly=0):
    """rows, cols, one byte a spot: 1 = blocked"""
    if (k,fly) in CACHE: return CACHE[k,fly]
    try: b=open('/tmp/cells/%02X%02X'%k,'rb').read()
    except OSError: CACHE[k,fly]=None; return None
    br,w,h=struct.unpack('>BHH',b[:5]); c=b[5:5+w*h]; w2,h2=struct.unpack('>HH',b[5+w*h:9+w*h]); o=b[9+w*h:]; q=bytearray(w*h*4)
    for y in range(h):
        for x in range(w):
            a=c[y*w+x]
            if (br or fly) and x<w2 and y<h2 and o[y*w2+x]>=16:
                v=o[y*w2+x]
                if v<28 or fly: a=17 if v>=30 else 0
            f=FREE[a]
            for i in range(4): q[(y*2+(i>>1))*w*2+x*2+(i&1)]=f>>i&1
    W=w*2; r=bytes(not(q[i] and i%W<W-1 and q[i+1]) for i in range(len(q)))
    CACHE[k,fly]=(h*2,W,r); return CACHE[k,fly]
