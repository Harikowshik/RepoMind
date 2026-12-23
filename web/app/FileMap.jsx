import {ReactFlow,Controls,Background,Position} from '@xyflow/react'
import {useMemo,useState} from 'react'

export default function FileMap({rows,pick}){
 const [focus,select]=useState('')
 const files=useMemo(()=>{
   const byId=new Map(rows.map(r=>[r.id,r.file]))
   const map=new Map(rows.map(r=>[r.file,{file:r.file,links:new Map(),symbols:[]}]))
   for(const r of rows){
     const current=map.get(r.file)
     current.symbols.push(r)
     for(const target of r.calls){
       const dest=byId.get(target)
       if(dest===r.file||!dest)continue
       for(const [from,to] of [[current,dest],[map.get(dest),r.file]]){
         if(!from.links.has(to))from.links.set(to,[])
         from.links.get(to).push({source:r.id,target,from:r.file})
       }
     }
   }
   const outgoing=f=>[...f.links.values()].filter(group=>group.some(link=>link.from===f.file)).length
   return [...map.values()].sort((a,b)=>outgoing(b)-outgoing(a)||b.links.size-a.links.size)
 },[rows])
 const hub=files.find(f=>f.file===focus)||files[0]
 if(!hub)return <p className="pad">No indexed files.</p>
 const neighbors=[...hub.links.keys()].sort()
 const half=Math.ceil(neighbors.length/2)
 const nodes=[hub.file,...neighbors].map((file,i)=>{
   const left=i<=half
   const count=left?half:neighbors.length-half
   const index=left?i-1:i-half-1
   return {id:file,position:{x:i?(left?0:660):330,y:i?(index-(count-1)/2)*78:0},
     targetPosition:left?Position.Right:Position.Left,sourcePosition:Position.Right,
     data:{label:<span title={file}><strong>{file.split('/').pop()}</strong><small>{i?hub.links.get(file).length+' call links':neighbors.length+' connected files'}</small></span>},
     style:{width:245,borderRadius:12,padding:12,background:i?'white':'#113832',color:i?'#142d38':'white',border:'1px solid #82b7ab'}}
 })
 const edges=neighbors.map(file=>({id:file,source:hub.file,target:file,type:'straight',style:{stroke:'#21967f',strokeWidth:1.8}}))
 return <><div className="bar"><select style={{maxWidth:'100%',marginLeft:0}} aria-label="Center file" value={hub.file} onChange={e=>select(e.target.value)}>{files.map(f=><option key={f.file}>{f.file}</option>)}</select><small>Select a connected file to recenter</small></div>
 <div className="flow" style={{height:Math.min(820,Math.max(320,half*78+50))}}>
 <ReactFlow key={hub.file+rows.length} nodes={nodes} edges={edges} fitView fitViewOptions={{maxZoom:1.1}} minZoom={0.01} nodesDraggable={false} nodesConnectable={false} onNodeClick={(_,n)=>select(n.id)}><Background/><Controls showInteractive={false}/></ReactFlow></div>
 <footer>Lines group calls between files in either direction. Direct connections shows individual symbols.</footer>
 <div className="pad"><h3>Explore this file</h3>{hub.symbols.slice().sort((a,b)=>b.calls.length-a.calls.length).map(s=><button key={s.id} className="row" onClick={()=>pick(s.id)}>{s.id}<small>{s.calls.length} outgoing links</small></button>)}</div></>
}
