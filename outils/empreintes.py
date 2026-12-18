"""Empreintes de toutes les versions d'origine des scénarios (historique git de editeur.html).
À lancer APRÈS avoir commité un changement de SCENARIOS_DEFAUT, puis commiter le résultat :
    python3 outils/empreintes.py
Sert à reconnaître, dans le tableau Google, un scénario jamais modifié par un formateur :
il est alors remplacé par la version d'origine la plus récente. Il faut tout l'historique git (pas --depth)."""
import subprocess,json
from playwright.sync_api import sync_playwright
import os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g=lambda *a:subprocess.run(['git','-C',R,*a],capture_output=True,text=True,check=True).stdout
cs=g('log','--reverse','--format=%h','--','editeur.html').split()
src={c:g('show',c+':editeur.html') for c in cs}
SIG=r'''
window.__sig=(o0)=>{const o=Object.assign({},o0);['format','version','savedAt','mailTo'].forEach(k=>delete o[k]);const c=(v)=>{if(Array.isArray(v)){const a=v.map(c).filter(x=>x!==undefined);return a.length?a:undefined}
 if(v&&typeof v==='object'){const r={};let n=0;Object.keys(v).sort().forEach(k=>{const x=c(v[k]);if(x!==undefined){r[k]=x;n++}});return n?r:undefined}
 return v===''||v==null||v===false||v===0?undefined:typeof v==='number'?String(v):v};
 const s=JSON.stringify(c(o))||'';let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return(h>>>0).toString(36)+'.'+s.length.toString(36)}'''
out={};cur={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'))
    x=b.new_context();pg=x.new_page();box={'h':''}
    x.route('**/*',lambda r:r.fulfill(body=box['h'],content_type='text/html; charset=utf-8') if 'e.html' in r.request.url else r.abort())
    def run(c,store):
        box['h']=src[c].replace('<head>','<head><script>localStorage.clear();'+('localStorage.setItem("im60_editeur_v3",%s);'%json.dumps(store).replace('</','<\\/') if store else '')+SIG+'</script>',1)
        pg.goto('http://x.test/e.html',wait_until='domcontentloaded')
        return pg.evaluate('''()=>({raw:SCENARIOS_DEFAUT.map(s=>[s.id,__sig(s)]),lib:lib.map(s=>[s.id,__sig(s)]).concat(lib.map(s=>{try{const e=exportScenario(s);return[s.id,__sig(e)]}catch(_){return[s.id,__sig(s)]}})),js:JSON.stringify({lib,curId})})''')
    seen=set()
    for i,c in enumerate(cs):
        try:r=run(c,None)
        except Exception as e: print(c,'ERR',str(e)[:90]);continue
        ids=[a for a,_ in r['raw']]
        for a,s in r['raw']+r['lib']: out.setdefault(a,{}).setdefault(s,c)
        js=r['js']
        for d in cs[i+1:]:
            q=run(d,js)
            js=q['js']
            for a,s in q['lib']:
                if a in ids: out.setdefault(a,{}).setdefault(s,c+'>'+d)
        if c==cs[-1]: cur=dict(r['raw']);cl=dict(r['lib'])
S=sorted({x for v in out.values() for x in v})
for f in ('index.html','editeur.html'):
    q=os.path.join(R,f);t=open(q,encoding='utf-8').read()
    t,n=re.subn(r'/\*ORIG\*/`[^`]*`',lambda m:'/*ORIG*/`'+' '.join(S)+'`',t);assert n==1,(f,n)
    open(q,'w',encoding='utf-8').write(t)
print(len(S),'empreintes écrites dans index.html et editeur.html')
