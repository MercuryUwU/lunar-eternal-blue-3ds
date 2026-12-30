# Saves what one can walk on in every map (the collision cells), for ../guide/make.py.
# usage: python3 cells.py K N   (part K of N); writes /tmp/cells/AAMM for ../guide/walls.py:
# the layer with the walls (columns, rows, one byte a cell), then the other one, which may hold bridges
import sys, os; from lib import *; from maps import maps
k,n=int(sys.argv[1]),int(sys.argv[2]); os.makedirs('/tmp/cells',exist_ok=True)
p=P()
for a,m in [(a,m) for a in range(0x50) for m in range(len(maps(a)))][k::n]:
    try:
        p.load('/tmp/f.st'); p.run(5); warp(p,a,m,0x100,0x100,150)
        got=p.ppeek(0x2e6b8,2); la,lb=layers(p); (w,h,c),(w2,h2,c2)=(la,lb) if p.ppeek(0x2e482,1)[0]&0x80 else (lb,la); br=p.ppeek(0x2e7c2,1)[0]
        if got!=bytes((a,m)) or not c: print('%02x%02x'%(a,m),'is',got.hex(),w,h); continue
        open('/tmp/cells/%02X%02X'%(a,m),'wb').write(struct.pack('>BHH',br and bool(c2),w,h)+bytes(c[i*2]>>3 for i in range(w*h))+struct.pack('>HH',w2,h2)+bytes(c2[i*2]>>3 for i in range(w2*h2 if c2 else 0)))
    except Exception as e:
        print('%02x%02x'%(a,m),'EXC',repr(e)[:80])
        try: p.close()
        except Exception: pass
        p=P()
