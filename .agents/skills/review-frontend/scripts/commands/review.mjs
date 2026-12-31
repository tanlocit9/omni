import audit from './audit.mjs'
import analyze from '../analyze.mjs'
import {groups} from '../contract.mjs'
export default function review(args){
  const routes=analyze(args,'routes')
  const duplicates=analyze(args,'duplicates')
  for(const section of [routes,duplicates]){
    section.expected=Object.fromEntries(section.items.map(([id])=>[id,groups.checks[id]]))
  }
  return {audit:audit(args),routes,duplicates}
}
