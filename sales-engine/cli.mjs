import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {randomUUID} from 'node:crypto';
import {batch,render,draft} from './core.mjs';
const [mode,input,output]=process.argv.slice(2);
if(!['generate','draft'].includes(mode)||!input||!output)throw Error('Usage: node cli.mjs generate|draft input.json NEW-output-directory');
if(mode==='draft')throw Error('Draft preparation disabled until durable reservation, suppression and preview verification are integrated');
const job=JSON.parse(await readFile(input,'utf8'));
const prospects=batch(job.prospects,job.suppressedEmails??[]);
if(mode==='draft'&&(!Array.isArray(job.approvals)||job.approvals.length!==prospects.length))throw Error('One approval per prospect required');
const files=prospects.map((p,i)=>{
 const id=randomUUID();
 if(mode==='generate')return {id,p,content:render(p)};
 const approval=job.approvals.find(x=>x.email===p.email);
 if(!approval)throw Error('Missing prospect approval');
 return {id,p,content:JSON.stringify(draft(p,{...approval,sender:job.sender,postalAddress:job.postalAddress}),null,2)};
});
const dir=resolve(output);
await mkdir(dir,{recursive:false,mode:0o700});
for(const f of files){
 const name=f.id+(mode==='generate'?'.html':'.json');
 await writeFile(join(dir,name),f.content,{flag:'wx',mode:0o600});
}
await writeFile(join(dir,'manifest.json'),JSON.stringify(files.map(f=>({id:f.id,email:f.p.email,name:f.p.name})),null,2),{flag:'wx',mode:0o600});
console.log('Created '+files.length+' local '+mode+' files. Nothing uploaded or sent.');
