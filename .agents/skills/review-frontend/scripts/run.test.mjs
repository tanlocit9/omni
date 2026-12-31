import test from 'node:test'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {readFileSync,mkdirSync,mkdtempSync,writeFileSync,existsSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
const cli=fileURLToPath(new URL('./run.mjs',import.meta.url))
function fixture(t){
  const cwd=mkdtempSync(join(tmpdir(),'ui-test-'))
  t.after(()=>rmSync(cwd,{recursive:true,force:true}))
  const run=(...args)=>spawnSync(process.execPath,[cli,...args],{cwd,encoding:'utf8'})
  const write=(name,s)=>writeFileSync(join(cwd,name),s)
  return {cwd,run,write}
}
test('local config cannot override Omni',t=>{
  const {run,write}=fixture(t)
  write('ui-contract.json','{"rules":{"dropdown":{"searchAbove":7}}}')
  const result=JSON.parse(run('rules','dropdown').stdout)
  assert.deepEqual(Object.keys(result),['dropdown'])
  assert.equal(result.dropdown.searchAbove,10)
  assert.equal(result.dropdown.debounceMs,300)
  assert.equal(run('rules','missing').status,1)
})
test('preview, exclusive write, invalid names',t=>{
  const {run,cwd,write}=fixture(t)
  write('ui-contract.json','{"themes":{"sea":{"accent":"#112233"}}}')
  assert.match(run('theme','sea').stdout,/--accent: #112233/)
  assert.ok(!existsSync(join(cwd,'theme-sea.css')))
  assert.equal(run('theme','sea','--write').status,0)
  assert.equal(run('theme','sea','--write').status,1)
  assert.equal(run('theme','../x','--write').status,1)
})
test('limited audit, ignore local checks and no source disclosure',t=>{
  const {run,cwd,write}=fixture(t)
  mkdirSync(join(cwd,'shared/ui'),{recursive:true})
  write('ui-contract.json','{"checks":{"OLD-01":"Legacy"}}')
  write('shared/ui/a.tsx','fetch("/?token=PRIVATE")\nLegacy maxLength={8}\ncolor: #abc')
  const r=run('audit','shared', '2')
  assert.ok(!r.stdout.includes('PRIVATE'))
  const result=JSON.parse(r.stdout)
  assert.equal(result.files,1)
  assert.equal(result.omitted,2)
  assert.equal(result.counts['OLD-01'],undefined)
  assert.equal(run('audit','..').status,1)
})
test('discovery, duplicate groups, route patterns and redaction',t=>{
  const {run,write}=fixture(t)
  const src='export function Card(){return <article>Shared reusable presentation component</article>}'
  write('a.tsx',src)
  write('b.tsx',src)
  write('c.css','body {--accent: red}')
  write('r.ts','[{path:"/User_List?token=PRIVATE"},{path:"/jobs/:jobId"},{path:"/jobs/:id"}]')
  const d=JSON.parse(run('discover').stdout)
  assert.deepEqual(d.tokens.items,['--accent'])
  assert.equal(d.components,2)
  const report=run('review')
  assert.ok(!report.stdout.includes('PRIVATE'))
  const r=JSON.parse(report.stdout)
  assert.equal(r.duplicates.total,2)
  assert.deepEqual(r.routes.items.map(i=>i[0]),['URL-01','URL-02'])
})
test('install and update two consumers from one source',t=>{
  const {cwd}=fixture(t)
  const installer=fileURLToPath(new URL('./install.mjs',import.meta.url))
  const reports=[]
  for(const name of ['a','b']){
    const root=join(cwd,name)
    mkdirSync(root)
    const install=(...a)=>spawnSync(process.execPath,[installer,root,...a])
    assert.equal(install().status,0)
    const dir=join(root,'.agents/skills/review-frontend')
    const guide=readFileSync(join(dir,'SKILL.md'),'utf8')
    assert.match(guide,/^name: review-frontend$/m)
    for(const [,link] of guide.matchAll(/\]\(([^)]+)\)/g)) assert.ok(existsSync(join(dir,link)),link)
    writeFileSync(join(dir,'contract.json'),'{}')
    assert.equal(install().status,1)
    const update=install('--update')
    assert.equal(update.status,0)
    assert.ok(existsSync(join(JSON.parse(update.stdout).backup,'contract.json')))
    writeFileSync(join(root,'ui-contract.json'),JSON.stringify({rules:{dropdown:{searchAbove:name}}}))
    writeFileSync(join(root,'app.ts'),'const r={path:"/Bad_Path"}')
    const r=spawnSync(process.execPath,[join(dir,'scripts/run.mjs'),'review'],{cwd:root})
    const report=JSON.parse(r.stdout)
    assert.equal(report.routes.total,1)
    assert.ok(!Object.hasOwn(report,"contract"))
    reports.push(report)
  }
  assert.deepEqual(...reports)
})
test('React and Tailwind compare literals with the contract',t=>{
  const {write,run}=fixture(t)
  write('Row.tsx',[
    '<li key={index} className={cn("dark:hover:bg-red-500", ok && "md:px-[13px]")}/>',
    '<div className="text-[#111111]"/>',
    '<li key={row.id} className="text-console-muted p-[12px] bg-[var(--panel)]"/>'
  ].join('\n'))
  const r=JSON.parse(run('review').stdout).audit
  assert.deepEqual(r.counts,{'TW-01':2,'TW-02':1,'REACT-01':1})
  assert.match(r.expected['TW-02'],/12, 16/)
  assert.ok(r.candidates.every(x=>x[2]!==3))
})
