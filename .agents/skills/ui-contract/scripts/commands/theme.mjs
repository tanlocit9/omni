import {writeFileSync} from 'node:fs'
export default function theme(args,{themes={}}){
  const [name, flag]=args
  if(!name||!/^[a-z][a-z0-9-]*$/.test(name)||args.length>2||(args.length===2&&flag!=='--write'))
    throw Error('theme <lowercase-name> [--write]')
  const palette=Object.hasOwn(themes,name)?themes[name]:
    {canvas:'#101827',panel:'#192538',text:'#f4f8ff',accent:'#81ceff',danger:'#ff9797'}
  const entries=Object.entries(palette)
  if(!entries.length||Array.isArray(palette)||entries.some(([k,v])=>!/^[-a-z][a-z0-9-]*$/.test(k)||typeof v!=='string'||!/^#[a-f0-9]{6}$/i.test(v)))
    throw Error('Expected CSS token names and six-digit hex colors')
  const css='[data-theme="'+name+'"] {\n'+entries.map(([k,v])=>'  --'+k+': '+v+';').join('\n')+'\n}\n'
  if(!flag)return css
  const file='theme-'+name+'.css'
  writeFileSync(file,css,{flag:'wx'})
  return {created:file}
}
