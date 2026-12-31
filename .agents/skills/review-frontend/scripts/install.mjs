import {cpSync,writeFileSync,mkdirSync,lstatSync,renameSync,mkdtempSync,readFileSync,realpathSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
const source=realpathSync(fileURLToPath(new URL('../',import.meta.url)))
const [target,flag,...extra]=process.argv.slice(2)
if(!target||extra.length||(flag&&flag!=='--update'))throw Error('install.mjs <existing repo directory> [--update]')
let dir=realpathSync(target)
if(dir===source||dir.startsWith(source+'/'))throw Error('Invalid target')
for(const part of ['.agents','skills']){
  dir=join(dir,part)
  if(!lstatSync(dir,{throwIfNoEntry:false}))mkdirSync(dir)
  if(!lstatSync(dir).isDirectory())throw Error('Expected real directory')
}
const dest=resolve(dir,'review-frontend')
const old=lstatSync(dest,{throwIfNoEntry:false})
if(dest===source||source.startsWith(dest+'/'))throw Error('Cannot replace source')
if(old&&(!old.isDirectory()||flag!=='--update'||!/^name: review-frontend$/m.test(readFileSync(join(dest,'SKILL.md'),'utf8'))))
  throw Error('Expected existing review-frontend and --update')
const staging=mkdtempSync(join(dir,'.ui-stage-'))
// External installs carry the portable scanner guide without Omni-only links.
const guide=readFileSync(join(source,'references','ui-contract.md'),'utf8')
  .replaceAll('](','](references/')
writeFileSync(join(staging,'SKILL.md'),[
  '---','name: review-frontend',
  'description: Review React and Tailwind UI contracts and run the bundled scanner.',
  '---','',guide
].join('\n'))
for(const file of ['contract.json','scripts','references'])
  cpSync(join(source,file),join(staging,file),{recursive:true})
const backup=old?join(mkdtempSync(join(dir,'../.ui-backup-')),'previous'):null
if(old)renameSync(dest,backup)
try{renameSync(staging,dest)}catch(e){if(old)renameSync(backup,dest);throw e}
console.log(JSON.stringify({dest,backup}))
