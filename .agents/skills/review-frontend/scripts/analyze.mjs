import {createHash} from 'node:crypto'
import scan from './scan.mjs'
import {groups} from './contract.mjs'

function add(map,key,value){
  if(!map.has(key)) map.set(key,[])
  map.get(key).push(value)
}
const segment=new RegExp(groups.routing.segmentPattern)
export default function analyze(args,mode){
  const names=new Map(), bodies=new Map(), paths=new Map(), tokens=new Set()
  const findings=[]
  let components=0, declarations=0, dynamic=0
  const stats=scan(args,(file,text)=>{
    if(/\.(?:spec|test|stories)\./.test(file))return
    const component=/\.(jsx|tsx|vue|svelte)$/.test(file)
    if(component){
      const body=text.trim().replaceAll('\r\n','\n')
      if(body.length>=groups.duplicates.minimumChars)
        add(bodies,createHash('sha256').update(body).digest('hex'),file)
    }
    text.split('\n').forEach((line,index)=>{
      if(/^\s*(?:\/\/|\/\*|\*)/.test(line))return
      const loc=[file,index+1]
      for(const m of line.matchAll(/(--[\w-]+)\s*:/g))tokens.add(m[1])
      if(component)for(const m of line.matchAll(/\b(?:function|class|const)\s+([A-Z][a-zA-Z0-9]*)\b/g)){
        add(names,m[1],loc)
        components++
      }
      for(const m of line.matchAll(/\bpath\s*[:=]\s*\{?\s*(["'\x60])([^"'\x60]*)\1/g)){
        const raw=m[2]
        if(raw.includes('$'+'{')){dynamic++;continue}
        declarations++
        const path=raw.split(/[?#]/)[0]
        const parts=path.split('/')
        if(parts.some(p=>p && !/^[:*]/.test(p) && !segment.test(p)))
          findings.push(['URL-01',...loc])
        if(path.startsWith('/'))add(paths,path.replace(/:[^/]+/g,':id').replace(/\/$/,''),loc)
      }
    })
  })
  const take=list=>({total:list.length,items:list.slice(0,stats.limit)})
  const repeats=(map,id)=>[...map.values()].filter(v=>v.length>1).map(v=>[id,v.length,v.slice(0,4)])
  if(mode==='routes')return {...stats,declarations,dynamic,...take([...findings,...repeats(paths,'URL-02')])}
  if(mode==='duplicates')return {...stats,...take([...repeats(bodies,'DUP-01'),...repeats(names,'DUP-02')])}
  return {...stats,components,declarations,dynamic,tokens:take([...tokens].sort()),sample:take([...names.keys()].sort())}
}
