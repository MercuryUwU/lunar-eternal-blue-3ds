# Tries every step of the guide on its own: starts where the step before ends, with the story flags set, and lets bot.py play it.
# usage: python3 chap.py K N START.st [first [last]] (flags, hex)   needs /tmp/homes.json (guide/follow.py)
import sys,json,subprocess,os,re
K,N,S=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; lo=int(sys.argv[4],16) if len(sys.argv)>4 else 0; hi=int(sys.argv[5],16) if len(sys.argv)>5 else 999
D=os.path.dirname(os.path.abspath(__file__)); L=[h for h in json.load(open('/tmp/homes.json')) if lo<=h[0]<=hi]
if 'ONLY' in os.environ: L=[h for h in L if '%X'%h[0] in os.environ['ONLY'].split()]
for f,m,x,y,u,e in L[K::N]:
    o='/tmp/chap/%X'%f; os.makedirs(o,exist_ok=True)
    try: a=subprocess.run(['python3',D+'/start.py','%X'%u,'%04X'%m,str(x),str(y),o+'/start.st',S],capture_output=True,text=True,timeout=60,env=dict(os.environ,EXTRA=' '.join('%X'%q for q in e))).stdout.strip()
    except subprocess.TimeoutExpired: a='no start'
    try: r=subprocess.run(['python3',D+'/bot.py',o+'/start.st',os.environ.get('SECS','75')],capture_output=True,text=True,timeout=200,env=dict(os.environ,OUT=o,STOP='1')); t=r.stdout.strip().split('\n'); e=r.stderr.strip()[-90:]
    except subprocess.TimeoutExpired: t=['timeout']; e=''
    print('%X %04X %s | %s | %s %s'%(f,m,a,t[0][14:] if t else '',' / '.join(q.strip() for q in t[1:]),e),flush=True)
print('END')
