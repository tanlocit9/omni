import {readdirSync,readFileSync,existsSync} from 'node:fs'

try {
  const [name='list', ...args] = process.argv.slice(2)
  const commands = readdirSync(new URL('./commands/',import.meta.url))
    .filter(x=>/^[a-z][a-z0-9-]*\.mjs$/.test(x)).map(x=>x.slice(0,-4)).sort()
  if(name==='list') console.log(commands.join(' '))
  else {
    if(!commands.includes(name)) throw Error('Unknown command. Try list')
    const file='ui-contract.json'
    const config=name==='theme' && existsSync(file)?JSON.parse(readFileSync(file,'utf8')):{}
    if(existsSync(file)&&name!=='theme')console.error('Using bundled Omni rules only. Local rules and checks ignored.')
    const {default:run}=await import('./commands/'+name+'.mjs')
    const result=await run(args,config)
    console.log(typeof result==='string'?result:JSON.stringify(result))
  }
} catch(e) {
  console.error(e.message)
  process.exitCode=1
}
