import {useState} from 'react'

export default function Overview({info,pick}){
 const [library,select]=useState('')
 if(!info)return <p>Reading project files…</p>
 const entries=Object.entries(info.libraries)
 const max=Math.max(1,...entries.map(([,files])=>files.length))
 return <div className="grid">
 <article className="pad">
 <h2>External imports</h2><p>Files importing each library. Select a bar to see the files.</p>
 {entries.map(([name,files])=><div key={name}>
 <button className="row" style={{background:'linear-gradient(90deg,#dff4ec '+100*files.length/max+'%,transparent 0)',marginTop:5,padding:8}} onClick={()=>select(library===name?'':name)}>{name}<small>{files.length}</small></button>
 {name===library&&files.map(f=><p key={f}>{f}</p>)}</div>)}
 {!entries.length&&<small>No external imports found.</small>}
 <h3>requirements.txt</h3>{info.requirements.map((line,i)=><p key={i}><code>{line}</code></p>)}
 {!info.requirements.length&&<small>No package entries found.</small>}
 </article>
 <article className="pad">
 <h2>Streamlit calls</h2><p>Source order only. Conditions and reruns can change execution order.</p>
 {!info.events.length&&<small>No direct Streamlit calls detected.</small>}
 <div className="scroll">{info.events.map((x,i)=><button className="row" key={i} onClick={()=>pick(x.owner,x.line)}>{x.target}<small>{x.file} · L{x.line}</small></button>)}</div>
 <h3>README · first 48 KB</h3><pre className="answer">{info.readme||'No root README found.'}</pre></article>
 </div>
}
