import {useEffect,useState} from 'react'
import Markdown from 'react-markdown'
import {Send,BookOpen,MessagesSquare} from 'lucide-react'

const suggestions=['Explain this project in detail','How does data flow through the pipeline?','Which files should I read first?']
const safeMarkdown={img:()=>null,a:({children})=><span>{children}</span>}

function questionContext(q,rows,previous){
 const counts=new Map()
 const words=q.toLowerCase().match(/[a-z0-9]{3,}/g)||[]
 for(const row of rows){
   const matches=words.filter(w=>row.file.toLowerCase().includes(w)).length
   counts.set(row.file,Math.max(counts.get(row.file)||0,100*matches+row.calls.length))
 }
 const files=[...counts].sort((a,b)=>b[1]-a[1]).slice(0,6).map(([file])=>file)
 const follow=previous&&/\b(it|this|that|those|these|them|its|more|above|previous|example|elaborate)\b/i.test(q)
 let text=q
 if(follow&&text.length<350)text+='\nEarlier question: '+previous.slice(0,125)
 if(/project|overview|structure|architect|walkthrough|files|pipeline|data flow|end.to.end/i.test(q)&&text.length<440){
   text+='\nArchitecture overview. Relevant indexed paths:'
   for(const file of files)if(text.length+file.length+1<=500)text+=' '+file
 }
 return text
}

function Reply({entry,pick}){
 return <section className="turn">
 <h2>{entry.q}</h2>
 <h3>{entry.online?'Gemini · Project answer':'Local explanation'}</h3>
 {entry.online?<div className="prose"><Markdown skipHtml components={safeMarkdown}>{entry.response}</Markdown></div>:<pre className="answer" style={{maxHeight:'none'}}>{entry.response}</pre>}
 {entry.citations&&<p>{entry.citations}</p>}
 <div className="references">{entry.sources.map(r=>r.name?<button key={r.id} title={r.name} onClick={()=>pick(r.name)}>[{r.id}] {r.label}</button>:<small key={r.id}>[{r.id}] {r.label}</small>)}</div>
 {entry.evidence&&<details><summary>View question and supporting excerpts</summary><pre className="answer">{entry.prompt+'\n\n'+entry.evidence}</pre></details>}
 </section>
}

export default function Questions({api,project,data,pick,history,remember}){
 const [draft,type]=useState('')
 const [key,secret]=useState(''),[model,setModel]=useState('')
 const [mode,setMode]=useState(data.ready?'gemini':'local')
 const [busy,wait]=useState(''),[error,fail]=useState(''),[preview,show]=useState(null)
 const [rows,setRows]=useState([])
 const online=mode==='gemini'
 const ready=data.ready||!!(key.trim()&&model.trim())
 useEffect(()=>{
   let live=true
   api('graph?project='+encodeURIComponent(project)).then(r=>{if(live)setRows(r)}).catch(()=>{})
   return ()=>{live=false}
 },[project])
 async function submit(text,action='ask'){
   const q=text.trim()
   if(!q||busy)return
   wait('Reading project files…');fail('')
   let local
   try{
     let prompt=action==='send'?preview.prompt:online?questionContext(q,rows,history[0]?.q):q
     if(action==='send')local=preview
     else{
       local=await api('explain',{project,q:prompt})
       if(online&&!local.evidence){
         prompt='Project overview. '+q
         if(prompt.length>500)prompt=q
         local=await api('explain',{project,q:prompt})
       }
     }
     local={...local,q,prompt,online:false}
     if(action==='preview'){show(local);return}
     let entry=local
     if(online){
       if(!local.evidence)throw Error('No sources found. Try an indexed file or function name.')
       if(!ready)throw Error('Enter a Gemini model and key, or select Local.')
       wait('Gemini is explaining the project and checking its answer against the sources…')
       const result=await api('explain',{project,q:prompt,online:true,fingerprint:local.fingerprint,key,model})
       if(!result.response.trim())throw Error('Gemini returned an empty answer.')
       entry={...result,q,prompt,online:true}
     }
     remember(h=>[entry,...h].slice(0,10));type('');show(null)
   }catch(e){fail(e.message);if(local?.prompt)show(local)}finally{wait('')}
 }
 return <article className="pad chat">
 <div className="bar"><MessagesSquare/><strong>{data.label}</strong>
 <select aria-label="Answer mode" value={mode} disabled={!!busy} onChange={e=>{setMode(e.target.value);show(null);fail('')}}>
 <option value="gemini">Gemini</option><option value="local">Local only</option></select></div>
 <p>{online?'Ask Gemini sends your question, relevant project paths, README or code excerpts and, for follow-ups, the previous question to Google. A second request reviews the draft. API charges may apply.':'Local mode uses indexed code and documentation. Nothing is sent to Google.'}</p>
 {online&&<details open={!ready||undefined}><summary>{data.ready?'Gemini connected':'Gemini settings'}</summary>
 <div className="flex" style={{flexWrap:'wrap'}}><input aria-label="Gemini model ID" autoComplete="off" placeholder="Gemini model ID" value={model} onChange={e=>setModel(e.target.value)}/>
 <input aria-label="Gemini key" type="password" autoComplete="off" placeholder="API key" value={key} onChange={e=>secret(e.target.value)}/>
 <button onClick={()=>{secret('');setModel('')}}>Clear</button></div>
 <small>Overrides clear when you leave Ask. Credentials are submitted only for a Gemini answer.</small></details>}
 <form onSubmit={e=>{e.preventDefault();submit(draft)}}>
 <textarea aria-label="Project question" maxLength={500} required disabled={!!busy} rows={3} placeholder="Ask how a feature works, where it is implemented, or what to change…" value={draft} onChange={e=>{type(e.target.value);show(null)}} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();submit(draft)}}}/>
 <div className="flex"><button className="primary" disabled={!!busy||!draft.trim()||(online&&!ready)}><Send/>{online?'Ask Gemini':'Ask locally'}</button>
 {online&&<button type="button" disabled={!!busy||!draft.trim()} onClick={()=>submit(draft,'preview')}><BookOpen/>Preview sources</button>}</div></form>
 <div className="meta">{suggestions.map(x=><button disabled={!!busy} key={x} onClick={()=>{type(x);show(null);if(!online)submit(x)}}>{x}</button>)}</div>
 {busy&&<div role="status">{busy}</div>}{error&&<div role="alert">{error}</div>}
 {preview&&!busy&&<><pre className="answer">{preview.prompt+'\n\n'+preview.evidence}</pre>
 <button disabled={!ready} onClick={()=>submit(preview.q,'send')}>Send reviewed sources to Gemini</button>
 <button onClick={()=>{remember(h=>[preview,...h].slice(0,10));show(null)}}>Show local answer</button></>}
 {history.length>0&&<><Reply entry={history[0]} pick={pick}/>
 <button onClick={()=>{remember([]);show(null)}}>Clear conversation</button></>}
 {history.slice(1).map((entry,i)=><details key={i}><summary>{entry.q}</summary><Reply entry={entry} pick={pick}/></details>)}
 </article>
}
