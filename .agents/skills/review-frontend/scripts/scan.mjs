import {lstatSync,readdirSync,readFileSync} from 'node:fs'
import {join,relative,resolve,sep} from 'node:path'

export default function scan(args,visit){
  const [root='.',limit='15']=args
  if(args.length>2||!/^([1-9]|[1-9][0-9]|100)$/.test(limit))throw Error('command [directory] [1..100]')
  const rel=relative('.',root)
  if(rel.split(sep).includes('..')||resolve(rel)!==resolve(root))throw Error('Outside app')
  let dir='.'
  for(const part of rel.split(sep)){
    dir=join(dir,part)
    if(!lstatSync(dir).isDirectory())throw Error('Expected directory without symlinks')
  }
  const report={files:0,oversize:0,limit:Number(limit)}
  function walk(folder){
    for(const entry of readdirSync(folder,{withFileTypes:true})){
      const n=entry.name
      if(n.startsWith('.')||['node_modules','build','dist','coverage','vendor'].includes(n))continue
      const file=join(folder,n)
      if(entry.isDirectory()){walk(file);continue}
      if(!entry.isFile()||!/\.(?:[jt]sx?|css|scss|vue|svelte|html)$/.test(n))continue
      if(lstatSync(file).size>1024*1024){report.oversize++;continue}
      report.files++
      const path=file.split(sep).join('/')
      visit(path,readFileSync(file,'utf8'),Number(limit))
    }
  }
  walk(dir)
  return report
}
