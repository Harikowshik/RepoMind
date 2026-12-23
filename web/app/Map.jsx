import {ReactFlow,Controls,Background,Position,MarkerType} from '@xyflow/react'
import {useMemo,useState} from 'react'

export default function MapView({rows,selected,pick}){
 const [scope,scopeTo]=useState('focus')
 const [filter,filterBy]=useState('')
 const graph=useMemo(()=>{
   const all=scope==='all'
   const callers=rows.filter(r=>r.calls.includes(selected?.name))
   const out=Object.keys(selected?.calls||{})
   const columns=all?[]:[callers.filter(r=>r.id!==selected?.name),rows.filter(r=>r.id===selected?.name),rows.filter(r=>out.includes(r.id)&&!callers.includes(r)&&r.id!==selected?.name)]
   if(all){
     const hits=rows.filter(r=>r.id.toLowerCase().includes(filter.toLowerCase()))
     const height=Math.ceil(Math.sqrt(hits.length))
     for(let i=0;i<hits.length;i+=height)columns.push(hits.slice(i,i+height))
   }
   const nodes=columns.flatMap((col,x)=>col.map((r,y)=>({
     id:r.id,position:{x:x*300,y:(y-col.length/2)*90},sourcePosition:Position.Right,targetPosition:Position.Left,
     data:{label:<span title={r.id}><strong>{r.id.split('.').pop()}</strong><small>{r.file}</small></span>},
     style:{width:212,borderRadius:10,border:'1px solid #cbd8e0',background:r.id===selected?.name?'#113832':'white',color:r.id===selected?.name?'white':'#142d38'}
   })))
   const ids=new Set(nodes.map(n=>n.id))
   const edges=rows.filter(r=>ids.has(r.id)).flatMap(r=>r.calls.filter(c=>ids.has(c)).map(c=>({
     id:r.id+'>'+c,source:r.id,target:c,label:all?undefined:'L'+r.sites[c].join(', L'),markerEnd:{type:MarkerType.ArrowClosed,color:'#18977c'},style:{stroke:'#18977c',strokeWidth:1.7}
   })))
   return {nodes,edges}
 },[rows,selected,filter,scope])
 return <article>
 <div className="bar"><strong>Dependency graph</strong><select aria-label="Graph scope" value={scope} onChange={e=>scopeTo(e.target.value)}><option value="focus">Direct connections</option><option value="all">Whole repository</option></select>
 {scope==='all'&&<input placeholder="Filter nodes" value={filter} onChange={e=>filterBy(e.target.value)}/>}</div>
 <div className="flow"><ReactFlow key={scope+filter+selected?.name+rows.length} {...graph} fitView minZoom={0.01} maxZoom={2} fitViewOptions={{maxZoom:1.1}} onlyRenderVisibleElements nodesConnectable={false} nodesDraggable={false} onNodeClick={(_,n)=>pick(n.id)}><Background/><Controls showInteractive={false}/></ReactFlow></div>
 <footer>{graph.nodes.length} symbols · {graph.edges.length} call links · Select a node to inspect its source</footer></article>
}
