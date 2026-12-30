import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import worker from '../src/index.mjs';
const d=new DatabaseSync(new URL('../local-test.db',import.meta.url).pathname,{readOnly:true});
const DB={prepare(sql){assert.match(sql,/^SELECT /);return {bind(...p){return {async all(){return {success:true,results:d.prepare(sql).all(...p)}},async first(){return d.prepare(sql).get(...p)??null;}}}}}};
const env={DB,MCP_TOKEN:'local-only-test-token-123456789012345'};
const rpc=async(method,params)=>{const r=await worker.fetch(new Request('https://test.invalid/mcp',{method:'POST',headers:{Authorization:'Bearer '+env.MCP_TOKEN,'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}),env);assert.equal(r.status,200);return (await r.json()).result;};
const call=async(name,args)=>{let r=await rpc('tools/call',{name,arguments:args});assert.equal(r.isError,false,JSON.stringify(r));return r.structuredContent;};
assert.equal((await rpc('initialize',{protocolVersion:'2025-06-18'})).serverInfo.version,'2.6.0');
const u=await call('search_utterances',{speaker:'若山',query:'資金',limit:10});
assert(u.results.length);for(const r of u.results){assert.equal(r.speaker,'若山 慎司');assert(r.affiliation_source_url&&r.affiliation_source_page&&r.speaker_verification_status);assert(u.report_markdown.includes(r.speaker+'（'+r.affiliation));const f=await call('fetch',{id:r.id});assert(f.text.includes(r.original_excerpt));}
const old=await rpc('tools/call',{name:'fetch',arguments:{id:'utt-2439'}});assert.equal(old.isError,true);
const unknown=await call('search_utterances',{category:'cao_csti_innovation_council',date_from:'2018',limit:20});assert(unknown.results.every(r=>r.speaker_verification_status));
for(const term of ['原型炉','エネルギー増倍率','自己点火条件','所内消費電力','送電端電力','SBIR']){
 const r=await call('search_documents',{category:'official_glossary',query:term,limit:5});
 assert(r.results.length,term);assert.match(r.report_markdown,/公式用語集/);
 for(const g of r.results){assert(g.term&&g.issuer&&g.url);const f=await call('fetch',{id:g.id});if(g.publication_level==='metadata_only'){assert.equal(g.original_excerpt,null);assert.equal(f.original_excerpt,null);}else{assert(g.original_excerpt&&f.text.includes(g.original_excerpt));}}
}
const q=await call('search',{query:'原型炉',limit:10});assert(q.results.some(r=>r.source_type==='glossary_entry'));assert(q.results.length<=10);
const absent=await call('search_documents',{category:'official_glossary',query:'全く存在しない用語123456789'});assert.equal(absent.results.length,0);assert.match(absent.notice,/公式定義が存在しないことを意味しません/);
console.log('PASS: audited speaker attribution, old ID rejected, glossary results, original excerpts, rights guards, no-hit caution');
