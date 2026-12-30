import sys; from lib import *; from maps import maps
import pickle,time
k,n=int(sys.argv[1]),int(sys.argv[2]); every=int(sys.argv[3]) if len(sys.argv)>3 else 1
import os; os.makedirs('/tmp/sw',exist_ok=True)
if __name__=='__main__':
    todo=[(a,m) for a in range(0x50) for m in range(len(maps(a)))][k::n][::every]
    log=open('/tmp/sw/log%d'%k,'w'); p=P()
    for a,m in todo:
        try:
            p.load('/tmp/f.st'); p.run(5); warp(p,a,m,0x100,0x100,150)
            s=spot(p); d=layers(p)[0][:2]
            if s: p.load('/tmp/f.st'); p.run(5); warp(p,a,m,s[1]*16+8,s[2]*16+8,200)
            im=p.pic(); im.save('/tmp/sw/%02x%02x.png'%(a,m))
            print('%02x%02x'%(a,m),d,s,pos(p),p.ppeek(0x2e6b8,2).hex(),'%X %X'%(p.mpc,p.spc),file=log,flush=True)
        except Exception as e:
            print('%02x%02x'%(a,m),'EXC',repr(e),file=log,flush=True); 
            try: p.close()
            except: pass
            p=P()
    print('done',file=log,flush=True)
