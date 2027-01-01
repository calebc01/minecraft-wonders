"""Developer tool: run a populated SCRATCH world in the real engine and see how everybody is doing afterwards.

    python tools/alive.py WORLD [TICKS]      (24000 ticks is a day; it writes to the world it is given)
"""
import sys,os,subprocess,threading,queue,re,time,json,socket,tempfile,glob,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from wonders import grow,nbt; from wonders.region import Region
def people(W):
    d=next(p for p in (W+'/dimensions/minecraft/overworld/entities',W+'/entities') if os.path.isdir(p)); out={}
    for f in glob.glob(d+'/*.mca'):
        if os.path.getsize(f)<8192: continue
        r=Region(f)
        for i in r.indices():
            for e in nbt.loads(r.read(i))['Entities'][1][1]:
                k=e['id'][1][10:]
                if k in('villager','pillager','vindicator','evoker','witch','illusioner','breeze','ravager','iron_golem','cat') and 'PersistenceRequired' in e and e['PersistenceRequired'][1]: out[tuple(e['UUID'][1].tolist())]=e
    return out
if __name__=='__main__':
    W=os.path.abspath(sys.argv[1]); W0=os.path.basename(W); ticks=int(sys.argv[2]) if len(sys.argv)>2 else 12000
    if 'scratch' not in W.lower() and 'temp' not in W.lower(): sys.exit('Only for scratch copies.')
    J=json.load(open(W+'/wonders.json'))['runs'][-1]; sites=[s for s in J['sites'] if 'villagers' in s or 'illagers' in s]
    a=people(W); P=lambda e:[float(v) for v in e['Pos'][1][1]]
    mine={u:e for u,e in a.items() if any(abs(P(e)[0]-s['entrance'][0])<200 and abs(P(e)[2]-s['entrance'][2])<200 for s in sites)}
    cells={(int(P(e)[0]//16),int(P(e)[2]//16)) for e in mine.values()}; load={(x+i,z+j) for x,z in cells for i in range(-3,4) for j in range(-3,4)}
    print('before',collections.Counter(e['id'][1][10:] for e in mine.values()),'chunks',len(load))
    tmp=tempfile.mkdtemp(prefix='walive-')
    with socket.socket() as q: q.bind(('127.0.0.1',0)); port=q.getsockname()[1]
    open(tmp+'/server.properties','w').write(f'server-ip=127.0.0.1\nserver-port={port}\nwhite-list=true\nmax-tick-time=-1\npause-when-empty-seconds=-1\nview-distance=3\nsimulation-distance=4\ndifficulty=normal\nregion-file-compression=deflate\n'); open(tmp+'/eula.txt','w').write('eula=true\n')
    p=subprocess.Popen(grow.command(grow._version(W))+['--nogui','--universe',os.path.dirname(W),'--world',W0],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
    L=queue.Queue(); threading.Thread(target=lambda:[L.put(l) for l in p.stdout],daemon=True).start(); log=[]
    def say(x): p.stdin.write(x+'\n'); p.stdin.flush()
    def until(pat,t=150):
        e=time.time()+t; got=[]
        while time.time()<e:
            try: l=L.get(timeout=1)
            except queue.Empty: continue
            got.append(l); log.append(l)
            if re.search(pat,l): return got
        p.kill(); raise SystemExit('timeout '+pat+''.join(got[-15:]))
    until(r'Done \('); say('time set 1000'); [say(f'forceload add {x*16} {z*16}') for x,z in load]
    say('say loaded.'); until('loaded\\.'); time.sleep(6)
    # press the button of every captive's cell
    n=0
    for e in mine.values():
        if 'CustomName' in e and 'Captive' in str(e['CustomName']):
            x,y,z=[int(v//1) for v in P(e)]; n+=1
            for dx,dz in((0,1),(0,-1),(1,0),(-1,0)):
                f={(0,1):'south',(0,-1):'north',(1,0):'east',(-1,0):'west'}[dx,dz]; k=(x+2*dx+dz,y+1,z+2*dz+dx)
                say(f'execute if block {k[0]} {k[1]} {k[2]} stone_button run setblock {k[0]} {k[1]} {k[2]} stone_button[face=wall,facing={f},powered=true]')
                say(f'execute if block {x+dx} {y} {z+dz} iron_door[open=false] run say shut-before'); say(f'execute if block {x+dx} {y} {z+dz} iron_door run setblock {x+dx} {y+2} {z+dz} polished_andesite')
                say(f'execute if block {x+dx} {y} {z+dz} iron_door[open=true] run say opened')
    say('say pressed.'); g=until('pressed\\.'); print('captives',n,'doors shut before',sum('shut-before' in l for l in g),'opened by button',sum('opened' in l for l in g))
    t=time.time(); say(f'tick sprint {ticks}'); until(r'[Ss]print completed',280); print('ran',ticks,'ticks in',round(time.time()-t),'s')
    for l in log:
        if re.search(r'ERROR|WARN|Exception|was slain|died|suffocat',l) and not re.search('offline|Ambiguity|moved',l): print('  LOG',l.strip()[:190])
    say('stop'); p.wait(200)
    b=people(W); c=collections.defaultdict(collections.Counter); bad=[]
    for u,e in mine.items():
        k=e['id'][1][10:]; q=b.get(u); job=e['VillagerData'][1]['profession'][1][10:] if k=='villager' else ''
        c[k]['total']+=1
        if q is None: c[k]['GONE']+=1; bad.append((k,str(e.get('CustomName'))[:40],[round(v) for v in P(e)])); continue
        if q['Health'][1]<e.get('Health',(0,0))[1] or (k=='villager' and q['Health'][1]<20): c[k]['hurt']+=1
        d=sum((s-t)**2 for s,t in zip(P(e),P(q)))**.5; c[k]['moved']+=d>2; c[k]['far(>60)']+=d>60
        if P(q)[1]<P(e)[1]-12: c[k]['fell deep']+=1
        if k=='villager':
            m=q['Brain'][1]['memories'][1]; c[k]['has bed']+='minecraft:home' in m; j=q['VillagerData'][1]['profession'][1][10:]
            if job not in('nitwit','none'): c[k]['workers']+=1; c[k]['has workplace']+='minecraft:job_site' in m; c[k]['kept job']+=j==job
            if 'Offers' in e: c[k]['traders']+=1; c[k]['kept offers']+=len(q.get('Offers',(0,{'Recipes':(0,(0,[]))}))[1]['Recipes'][1][1])==len(e['Offers'][1]['Recipes'][1][1])
            c[k]['named']+='CustomName' in q
        elif k in('pillager','vindicator'): c[k]['armed']+='mainhand' in str(q.get('equipment'))or 'crossbow' in str(q.get('HandItems')) or 'iron_axe' in str(q.get('HandItems'))
    for k,v in c.items(): print(k,dict(v))
    print('lost:',bad[:12]); print('new villagers/golems',collections.Counter(e['id'][1][10:] for u,e in b.items() if u not in a))
