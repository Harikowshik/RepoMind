// Explicit live check. Run only with a RepoMind checkout as the local project.
import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome'})
try{
 const page=await browser.newPage()
 page.setDefaultTimeout(100000)
 await page.goto('http://127.0.0.1:8782')
 await page.locator('.source').waitFor()
 assert.equal(await page.locator('header option:checked').innerText(),'RepoMind')
 await page.getByRole('button',{name:'Ask',exact:true}).click()
 assert.equal(await page.getByLabel('Answer mode').inputValue(),'gemini')
 await page.getByLabel('Project question').fill('How does clone_command validate a repository URL? Explain with a short example.')
 await page.getByText('Preview sources',{exact:true}).click()
 const preview=await page.locator('article pre').first().innerText()
 assert(preview.includes('repomind/import_repo.py'))
 assert(!/AQ\.[\w-]{30,}|AIza[\w-]{30,}|ghp_[\w-]{20,}|BEGIN PRIVATE KEY/.test(preview))
 await page.getByText('Ask Gemini',{exact:true}).click()
 await page.locator('.prose,main [role=alert]').first().waitFor()
 if(await page.locator('main [role=alert]').count()) throw Error(await page.locator('main [role=alert]').innerText())
 const reply=await page.locator('.prose').innerText()
 assert(reply.length>100&&reply.toLowerCase().includes('github'))
 console.log('Gemini responded:',reply.length,'characters,',await page.locator('.references button').count(),'source links')
}finally{await browser.close()}
