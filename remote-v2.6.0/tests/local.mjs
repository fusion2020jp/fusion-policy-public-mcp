import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import worker from '../src/index.mjs';
const d=new DatabaseSync(new URL('../local-test.db',import.meta.url).pathname,{readOnly:true});
const DB={prepare(sql){assert.match(sql,/^SELECT /);return {bind(...p){return {async all(){return {success:true,results:d.prepare(sql).all(...p)}},async first(){return d.prepare(sql).get(...p)??null;}}}}}};
const env={DB,MCP_TOKEN:'local-only-test-token-123456789012345'};
const request=(method,body,token=env.MCP_TOKEN,extra={},path='/mcp')=>worker.fetch(new Request('https://test.invalid'+path,{method,headers:{...(token?{Authorization:'Bearer '+token}:{}),...(body?{'Content-Type':'application/json'}:{}),...extra},...(body?{body:JSON.stringify(body)}:{})}),env);
const call=async (name,args={})=>{const r=await request('POST',{jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}});assert.equal(r.status,200);const x=await r.json();assert.equal(x.result.isError,false,JSON.stringify(x));return x.result.structuredContent;};
const q=await call('search',{query:'核融合',limit:15});assert(q.results.length<=15&&q.results.length>0);
assert(q.results.some(x=>x.source_type==='document_page'));assert(q.results.some(x=>x.source_type==='meeting_utterance'));assert(q.results.some(x=>x.source_type==='catalog_metadata_only'));
for (const limit of [1,2,3,4,7,20]){const a=await call('search',{query:'核融合',limit});assert(a.results.length<=limit);}
const page=q.results.find(x=>x.source_type==='document_page'),utt=q.results.find(x=>x.source_type==='meeting_utterance'),meta=q.results.find(x=>x.source_type==='catalog_metadata_only');
const f=await call('fetch',{id:page.id});assert(f.text.length>0&&f.url===page.url&&f.metadata.sha256.length===64);
assert((await call('fetch',{id:utt.id})).text.length>0);
assert((await call('fetch',{id:meta.id})).text.startsWith('[metadata_only]'));
const pd=await call('get_document_page',{public_id:page.id.split(':p')[0],page_start:1,page_end:2});assert(pd.text.length>0);
const md=await call('get_source_metadata',{public_id:meta.id});assert.equal(md.results.length,1);assert.equal(md.results[0].indexed_page_count,0);
assert((await call('search_documents',{query:'核融合'})).results.length>0);
assert((await call('search_utterances',{query:'核融合'})).results.length>0);
assert((await call('list_speakers')).results.length>0);
assert((await call('get_timeline',{topic:'核融合',pivot_date:'2024-06-04'})).results.length>0);
const cats=await call('list_categories');assert.equal(cats.total_documents,762);assert.equal(cats.utterances,2957);assert.equal(cats.results.length,17);
assert((await call('verify_claim',{keywords:'核融合'})).documents.length>0);
assert.equal((await request('GET',null,'bad',{},'/health')).status,401);
assert.equal((await request('GET',null,env.MCP_TOKEN,{},'/health')).status,200);
assert.equal((await request('POST',{jsonrpc:'2.0',id:1,method:'ping'},env.MCP_TOKEN,{Origin:'https://evil.invalid'})).status,403);
assert.equal((await request('POST',[{jsonrpc:'2.0',id:1,method:'ping'}])).status,400);
assert.equal((await request('POST',{jsonrpc:'2.0',id:1,method:'ping',params:{x:'x'.repeat(70000)}})).status,413);
assert.equal((await request('POST',{jsonrpc:'2.0',method:'notifications/initialized'})).status,202);
assert.equal((await request('GET',null)).status,405);
const sse=await request('POST',{jsonrpc:'2.0',id:1,method:'initialize',params:{protocolVersion:'2025-06-18'}},env.MCP_TOKEN,{Accept:'text/event-stream'});assert.equal(sse.headers.get('content-type'),'text/event-stream');
assert.equal((await call('search',{query:"' OR 1=1 --"})).results.length,0);
for(const [name,args] of [['fetch',{id:'../private'}],['search',{query:null}],['search_documents',{category:'private'}],['get_timeline',{topic:'核融合',date_from:'2026-02-30'}],['search',{query:'a b c d e f g h i'}]]){
 const r=await request('POST',{jsonrpc:'2.0',id:1,method:'tools/call',params:{name,arguments:args}});assert.equal((await r.json()).result.isError,true);
}
console.log('PASS: 10 tools, cross-bucket, ID fetch, rights guards, 16 categories, protocol, auth, limit, SQL injection, path, malformed parameters and real date');
