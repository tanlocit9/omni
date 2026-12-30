import scan from '../scan.mjs'
import {groups} from '../contract.mjs'

const tests = [
  ['TOK-01',line=>groups.tokens.colors==='semantic' && !/^\s*--/.test(line)&&/\b(?:color|background|border|fill|stroke)[\w-]*\s*:\s*['"]?\s*(?:#[a-f\d]{3,8}\b|rgba?\()/i.test(line)],
  ['URL-08',line=>/[?&](?:password|token|access_token|api_key)=/i.test(line)],
  ['LEN-01',line=>/\bmaxlength\s*=\s*["'{]?\d/i.test(line)],
  ['ARC-01',(line,path)=>/(^|\/)shared\/ui\//.test(path)&&/\bfetch\s*\(/.test(line)],
  ['REACT-01',line=>groups.react.stableKeys && /\bkey\s*=\s*\{\s*(?:i|idx|index|Math\.random\(\))\s*\}/.test(line)]
]
const color = /\b(?:bg|text|border|ring|fill|stroke|outline|shadow|from|to|via)-(?:\[(?:#[\da-f]{3,8}|(?:rgb|hsl|oklch)a?\([^\]]+\))\]|(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-(?:50|[1-9]00|950)\b)/gi
const space = /\b(?:[pm][trblxyse]?|gap(?:-[xy])?|space-[xy])-\[(\d+(?:\.\d+)?)px\]/g

export default function audit(args){
  const report={counts:{},candidates:[],omitted:0}
  const stats=scan(args,(path,source,limit)=>{
    if(/\.(?:spec|stories|test)\./.test(path))return
    source.split('\n').forEach((line,i)=>{
      if(/^\s*(?:\/\/|\/\*|\*)/.test(line))return
      function add(id,value){
        report.counts[id]=(report.counts[id]??0)+1
        if(report.candidates.length>=limit){report.omitted++;return}
        const entry=[id,path,i+1]
        if(value)entry.push(value)
        report.candidates.push(entry)
      }
      for(const [id,test] of tests)if(test(line,path))add(id)
      if(groups.tailwind.semanticColors)
        for(const m of line.matchAll(color))add('TW-01',m[0].slice(0,60))
      for(const m of line.matchAll(space))
        if(!groups.tailwind.spacingPx.includes(Number(m[1])))add('TW-02',m[0])
    })
  })
  const expected=Object.fromEntries(Object.keys(report.counts).map(id=>[
    id,id==='TW-02'?'Spacing in px: '+groups.tailwind.spacingPx.join(', '):groups.checks[id]
  ]))
  return {...stats,...report,expected}
}
