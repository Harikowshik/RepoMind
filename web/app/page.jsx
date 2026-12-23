'use client'
import {useState,useEffect,useRef} from 'react'
import {GitBranch,Box,Search,FolderGit2,Network,ChartColumn,ArrowRight,RefreshCw,Plus,Code2,MessageSquareText,FileCode,ChevronRight,Layers,Copy,Check,X} from 'lucide-react'
import MapView from './Map'
import Overview from './Overview'

const sections=[['Explorer',Code2],['Project',FolderGit2],['Graph',Network],['Changes',GitBranch],['Insights',ChartColumn],['Ask',MessageSquareText]]
const qs=o=>new URLSearchParams(o).toString()
async function api(path,body){
 const r=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 const data=await r.json()
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Request failed. Check the input and try again.')
 return data
}
function Source({symbol:s,line}){
 const source=useRef(null)
 useEffect(()=>{
   const box=source.current
   const row=box.querySelector('pre')?.children[line-s.line]
   box.scrollTop=0
   if(row){row.style.background='#21594f';box.scrollTop=row.getBoundingClientRect().top-box.getBoundingClientRect().top-50}
   return ()=>{if(row)row.style.background=''}
 },[s,line])
 const [copied,copy]=useState(false)
 return <div ref={source} style={{maxHeight:480,overflow:'auto'}}><div className="bar"><FileCode size={17}/><code>{s.file}</code><small>L{s.line}–{s.end}</small>
 <button className="icon" title="Copy source" onClick={async()=>{await navigator.clipboard.writeText(s.code);copy(true);setTimeout(()=>copy(false),1200)}}>{copied?<Check/>:<Copy/>}</button></div>
 <div className="source" style={{maxHeight:"none",overflow:"visible"}}><pre>{s.code.split('\n').map((line,i)=><div key={i}><i>{i+s.line}</i>{line.split(/(#[^\n]*|\b(?:def|async|class|return|for|in|if|else|with|import|from|True|False|None|try|except|raise|not|and|or|while|yield)\b|'[^']*'|"[^"]*")/g).map((part,j)=>j%2?<em key={j} className={/^[#'"]/.test(part)?'literal':''}>{part}</em>:part)}</div>)}</pre></div></div>
}

export default function Page(){
 const [info,overview]=useState(null),[line,highlight]=useState(0)
 const [projects,setProjects]=useState([]),[project,choose]=useState('local'),[data,show]=useState(null)
 const [tab,view]=useState('Explorer'),[repo,url]=useState(''),[busy,progress]=useState(''),[error,fail]=useState('')
 const [draft,type]=useState(''),[q,query]=useState(''),[offset,page]=useState(0),[rows,graph]=useState([])
 const [previous,base]=useState(true),[diff,changes]=useState(null),[reply,answer]=useState(null),[waiting,wait]=useState(false)
 const [open,toggle]=useState(true),[loading,spin]=useState(true),[history,remember]=useState([])
 const request=useRef(0)
 const s=data?.selected
 async function search(text='',name='',id=project,skip=0,target=0){
   const n=++request.current
   fail('');spin(true);answer(null);wait(false)
   try{
     const d=await api('search?'+qs({project:id,q:text,name,offset:skip}))
     if(n!==request.current)return
     show(d);query(text);page(skip);highlight(target)
   }catch(e){if(n===request.current)fail(e.message)}
   finally{if(n===request.current)spin(false)}
 }
 async function switchProject(id){
   choose(id);show(null);type('');query('');remember([]);graph([]);changes(null);view('Explorer')
   sessionStorage.setItem('repo',id)
   await search('','',id)
 }
 useEffect(()=>{api('projects').then(p=>{setProjects(p);switchProject(p.find(x=>x.id===sessionStorage.getItem('repo'))?.id||'local')}).catch(e=>fail(e.message))},[])
 useEffect(()=>{
   let live=true
   if(tab==='Project'){overview(null);api('overview?'+qs({project})).then(r=>live&&overview(r)).catch(e=>fail(e.message))}
   if(tab==='Graph')api('graph?'+qs({project})).then(r=>live&&graph(r)).catch(e=>fail(e.message))
   if(tab==='Changes'){changes(null);api('changes?'+qs({project,previous})).then(r=>live&&changes(r)).catch(e=>fail(e.message))}
   return ()=>{live=false}
 },[project,tab,previous])
 async function index(refresh){
   progress(refresh?'Refreshing…':'Connecting…');fail('')
   try{
     const {job}=await api(refresh?'refresh?'+qs({project}):'import',refresh?{}:{repo})
     for(;;){
       const r=await api('jobs/'+job)
       if(r.status==='error')throw Error(r.message)
       if(r.status==='ready'){
         setProjects(await api('projects'));await switchProject(r.project);url('');toggle(false);break
       }
       progress(r.status+'…');await new Promise(done=>setTimeout(done,900))
     }
   }catch(e){fail(e.message)}finally{progress('')}
 }
 function pick(name,target=0){view('Explorer');search(q,name,project,offset,target)}
 async function ask(online){
   const n=request.current;wait(true);fail('')
   try{
     const r=await api('ask',{project,q,online,fingerprint:data.fingerprint})
     if(n===request.current){answer(r);remember(h=>[{q,r},...h].slice(0,10))}
   }catch(e){if(n===request.current)fail(e.message)}finally{if(n===request.current)wait(false)}
 }
 const link=(name,note)=><button key={name} className="row" onClick={()=>pick(name)}><span>{name}</span><small>{note}</small><ChevronRight/></button>
 return <div className="shell">
 <aside><div className="brand"><span><Layers/></span>RepoMind</div>
 <nav>{sections.map(([label,Icon])=><button key={label} className={tab===label?'active':''} onClick={()=>view(label)}><Icon/>{label}</button>)}</nav>
 <div className="local"><span className="dot"/> Local workspace</div></aside>
 <main><header><FolderGit2/><select aria-label="Repository" value={project} disabled={!!busy} onChange={e=>switchProject(e.target.value)}>{projects.map(p=><option key={p.id} value={p.id}>{p.label}</option>)}</select>
 <button className="icon" title="Refresh index" aria-label="Refresh index" disabled={!!busy} onClick={()=>index(true)}><RefreshCw/></button>
 <button className="primary" onClick={()=>toggle(!open)}>{open?<X/>:<Plus/>}{open?'Close import':'Import repository'}</button></header>
 <div className="body">
 {open&&<form className="import" onSubmit={e=>{e.preventDefault();index(false)}}><label htmlFor="repo">GitHub repository URL</label><div className="flex"><input id="repo" required maxLength={200} disabled={!!busy} value={repo} onChange={e=>url(e.target.value)} placeholder="https://github.com/pallets/flask"/><button className="primary" disabled={!!busy}>Analyze repository <ArrowRight/></button></div><small>Use a trusted Python repository. Git downloads a separate copy.</small></form>}
 {busy&&<div role="status">{busy}</div>}{error&&<div role="alert">{error}</div>}
 <div className="heading"><h1>{tab==='Explorer'?'Code explorer':tab==='Ask'?'Ask RepoMind':tab}</h1><small>{data?.mode}</small></div>
 <form className="search" onSubmit={e=>{e.preventDefault();if(tab!=='Ask')view('Explorer');search(draft.trim())}}><Search/><input aria-label="Search code" maxLength={500} placeholder={tab==='Ask'?'Ask a question about this repository':'Search functions, classes, or keywords…'} value={draft} onChange={e=>type(e.target.value)}/><button disabled={loading}>{loading?'Searching…':tab==='Ask'?'Find sources':'Search'}</button></form>
 {data&&<>
 <div className="meta"><span>{data.files} Python {data.files===1?'file':'files'}</span><span>{data.total} symbols</span><span>{data.edges} call links</span><span>{data.sites} call sites</span><span>{data.ms} ms</span></div>
 {tab==='Project'&&<Overview info={info} pick={pick}/>}
 {tab==='Explorer'&&<div className="grid"><article className="symbols"><div className="bar">Symbols <small>{data.count} found</small></div>
 <div className="scroll">{data.results.map(name=><button title={name} key={name} className={s?.name===name?'selected':''} onClick={()=>pick(name)}><Box/><span>{name.split('.').pop()}<small>{name.split('.').slice(0,-1).join('.')}</small></span></button>)}</div>
 {data.count>60&&<footer><button disabled={!offset} onClick={()=>search(q,'',project,offset-60)}>Previous</button> {offset/60+1} <button disabled={offset+60>=data.count} onClick={()=>search(q,'',project,offset+60)}>Next</button></footer>}</article>
 {s?<article><Source symbol={s} line={line}/><div className="bar"><strong>Connections</strong><button onClick={()=>view('Graph')}><Network/> Open graph</button></div>
 <div className="pad"><h3>Calls</h3>{Object.entries(s.sites).map(([n,ls])=>link(n,'L'+ls.join(', L')))}{!Object.keys(s.calls).length&&<small>None resolved</small>}
 <h3>Change impact</h3>{data.impact.map(x=><div key={x.name}>{link(x.name,'Depth '+x.depth+' via '+x.via)}{x.lines.map((l,i)=><button key={i} onClick={()=>pick(x.name,l)}>L{l}</button>)}</div>)}{!data.impact.length&&<small>No resolved callers</small>}
 <h3>File history</h3>{data.history.map(h=><p key={h}>{h}</p>)}{!data.history.length&&<small>No commits available</small>}</div></article>:<article className="pad">No matching symbols. Try a shorter query.</article>}</div>}
 {tab==='Graph'&&<MapView rows={rows} selected={s} pick={pick}/>}
 {tab==='Changes'&&<article><div className="bar">Compare with<select aria-label="Git baseline" value={String(previous)} onChange={e=>base(e.target.value==='true')}><option value="true">Previous commit</option><option value="false">HEAD</option></select></div><div className="pad">{!diff?'Reading Git…':!diff.available?'Baseline unavailable.':!diff.changes.length?'No indexed definitions changed.':diff.changes.map(x=><div key={x.name}>{link(x.name,x.callers+' callers')}{x.tests.map(t=>link(t,'Suggested test'))}</div>)}</div></article>}
 {tab==='Insights'&&<article className="pad"><h2>Search performance</h2><p>Last 500 submitted searches for this project. Match rate counts nonempty results.</p><div className="cards">{[['Searches',data.stats.queries],['p95 latency',data.stats.p95===null?'—':data.stats.p95+' ms'],['Match rate',data.stats.match===null?'—':data.stats.match+'%'],['Index time',data.indexTime+' s']].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div><h3>Skipped files · {data.skipped.length}</h3>{data.skipped.map(x=><p key={x}>{x}</p>)}</article>}
 {tab==='Ask'&&<article className="pad"><h2>{q||'Find sources first'}</h2>
 {data.evidence?<><details open={!reply}><summary>Review excerpts</summary><pre className="answer">{data.evidence}</pre></details>
 <p>Local review traces calls. Gemini makes two requests to Google. The first sends the question and excerpts. The second includes the draft for review. Check for secrets before sending.</p>
 <div className="flex"><button className="primary" disabled={loading||waiting} onClick={()=>ask(false)}>Local review</button><button disabled={!data.ready||waiting||loading} onClick={()=>ask(true)}>Send to Gemini</button></div>
 {!data.ready&&<small>Gemini is off. Start with -Gemini to enter a model and key locally.</small>}
 {waiting&&<p>Reviewing sources…</p>}{reply&&<><pre className="answer">{reply.response}</pre><small>{reply.citations}</small></>}</>:<p>Search for a symbol or question with matching keywords.</p>}
 {history.length>0&&<h3>Session history</h3>}{history.map(({q,r},i)=><details key={i}><summary>{q}</summary><pre className="answer">{r.response}</pre></details>)}</article>}
 </>}</div></main></div>
}
