// Optional integration check for a loaded Ultimate RAG Engine snapshot.
import { chromium } from 'playwright'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:'chrome'})
try {
 const page=await browser.newPage()
 page.setDefaultTimeout(10000)
 await page.goto('http://127.0.0.1:8780')
 await page.locator('.source').waitFor()
 await page.getByLabel('Repository',{exact:true}).selectOption({label:'Harikowshik/ultimate-rag-engine'})
 await page.getByText('29 Python files').waitFor()
 await page.getByRole('button',{name:'Graph',exact:true}).click()
 await page.getByLabel('Graph scope').selectOption('sequence')
 const choose=page.getByLabel('Caller',{exact:true})
 const calls=page.locator('article .flex .row')
 for(const [method,start,count] of [['ingest_documents',1,7],['query',8,9]]){
   await choose.selectOption('rag_engine.pipeline.RAGPipeline.'+method)
   const rows=await calls.allTextContents()
   const stages=rows.filter(r=>!r.includes('VectorDatabase.clear')).map(r=>r.match(/step(\d+)/)?.[1]).filter(Boolean).map(Number)
   assert.deepEqual(stages,Array.from({length:count},(_,i)=>start+i))
   console.log(method,stages)
 }
 await choose.selectOption('rag_engine.step12_contextual_compression.compression_pipeline.ContextualCompressionPipeline.run')
 assert.equal(await calls.count(),5)
 await choose.selectOption('rag_engine.pipeline.RAGPipeline.query')
 await page.getByRole('button',{name:'L259',exact:true}).click()
 await page.waitForFunction(()=>document.querySelector('.source pre div[style]')?.innerText.includes('self.compression_pipeline.run'))
 console.log('Verified compression calls and source navigation')
} finally {await browser.close()}
