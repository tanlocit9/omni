import {groups} from '../contract.mjs'
export default function rules(names){
  if(!names.length)return Object.keys(groups)
  return Object.fromEntries(names.map(key=>{
    if(!Object.hasOwn(groups,key))throw Error('Unknown rule group '+key)
    return [key,groups[key]]
  }))
}
