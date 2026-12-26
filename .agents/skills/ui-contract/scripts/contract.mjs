import {readFileSync} from 'node:fs'
export const {groups}=JSON.parse(readFileSync(new URL('../contract.json',import.meta.url)))
