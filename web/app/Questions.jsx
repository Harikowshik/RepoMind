import {useState} from 'react'

export default function Questions({api,project,data,pick,history,remember}){
 const [draft,type]=useState('')
 const [key,secret]=useState(''),[model,setModel]=useState('')
 const [busy,wait]=useState(false),[error,fail]=useState('')
 async function submit(q,preview){
   q=q.trim()
   if(!q||busy)return
   wait(true);fail('')
   try{
     const payload=preview?{project,q,online:true,fingerprint:preview.fingerprint,key,model}:{project,q}
     const result=await api('explain',payload)
     remember(h=>[{q,...result,online:!!preview},...h].slice(0,10))
     type('')
   }catch(e){fail(e.message)}finally{wait(false)}
 }
 const latest=history[0]
 return <article className="pad">
 <h2>Ask about {data.label}</h2>
 <p>Local answers use the README, imports and code. Search for a topic or ask for a walkthrough.</p>
 <form className="search" onSubmit={e=>{e.preventDefault();submit(draft)}}>
 <input aria-label="Project question" maxLength={500} required placeholder="How does this project work?" value={draft} onChange={e=>type(e.target.value)}/>
 <button disabled={busy||!draft.trim()}>Ask</button></form>
 <div className="meta">{['Explain this project in detail','How does the pipeline work?','What libraries are used?'].map(x=><button disabled={busy} key={x} onClick={()=>submit(x)}>{x}</button>)}</div>
 <details><summary>{data.ready?'Gemini configured':key&&model?'Gemini credentials entered':'Set up Gemini · optional'}</summary>
 <p>{data.ready?'A server model and key are configured.':'The server needs a Gemini model ID and API key for AI answers. Enter a new key here, or launch Studio with -Gemini.'}</p>
 <div className="flex" style={{flexWrap:'wrap'}}><input aria-label="Gemini model ID" autoComplete="off" placeholder="Gemini model ID" value={model} onChange={e=>setModel(e.target.value)}/>
 <input aria-label="Gemini key" type="password" autoComplete="off" placeholder="Replacement API key" value={key} onChange={e=>secret(e.target.value)}/>
 <button onClick={()=>{secret('');setModel('')}}>Clear</button></div>
 <small>Values stay in this component until you leave Ask or clear them. Only Send to Gemini submits them.</small></details>
 {busy&&<div role="status">Preparing your answer…</div>}{error&&<div role="alert">{error}</div>}
 {latest&&<><h3>{latest.online?'Gemini review':'Local explanation'}</h3>
 <h2>{latest.q}</h2><pre className="answer" style={{maxHeight:'none'}}>{latest.response}</pre>
 {latest.citations&&<p>{latest.citations}</p>}
 {latest.sources.map(r=>r.name?<button key={r.id} className="row" onClick={()=>pick(r.name)}>[{r.id}] {r.label}</button>:<p key={r.id}>[{r.id}] {r.label}</p>)}
 {latest.evidence&&!latest.online&&<details><summary>Review sources and ask Gemini</summary>
 <pre className="answer">{latest.evidence}</pre>
 <p>Two requests send this question and evidence to Google, then include the draft for review. Check for sensitive data and possible API costs.</p>
 <button className="primary" disabled={busy||!(data.ready||(key.trim()&&model.trim()))} onClick={()=>submit(latest.q,latest)}>Send to Gemini</button></details>}</>}
 {history.length>1&&<h3>Earlier questions</h3>}
 {history.slice(1).map((r,i)=><details key={i}><summary>{r.q}</summary><pre className="answer">{r.response}</pre></details>)}
 </article>
}
