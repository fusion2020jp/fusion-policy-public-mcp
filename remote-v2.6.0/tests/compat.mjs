import assert from 'node:assert/strict';
import worker from '../src/index.mjs';

const origin='https://gemini.google.com';
const token='local-only-test-token-123456789012345';
let weights=[], reads=0;
const DB={prepare(sql){reads++;assert.match(sql,/^SELECT /);return {bind(){return {
 async all(){return {success:true,results:[{category:'official_glossary',total_cnt:10,full_cnt:6,meta_cnt:4,indexed_pages:20}]}},
 async first(){return {n:2957}}
}}}}};
const env={PUBLIC_MODE:'1',DB,PUBLIC_QUOTA:{idFromName:n=>n,get:()=>({fetch:async(_url,options)=>{
 weights.push(JSON.parse(options.body).weight);return new Response(null,{status:204});
}})}};
const privateEnv={DB,MCP_TOKEN:token};
const post=(method,params={},id=1)=>({jsonrpc:'2.0',id,method,params});
const send=(body,headers={},path='/mcp',e=env,method='POST')=>worker.fetch(new Request('https://test.invalid'+path,{
 method,headers:{Accept:'application/json, text/event-stream',...(body?{'Content-Type':'application/json'}:{}),...headers},
 ...(body?{body:JSON.stringify(body)}:{})
}),e);
async function result(response,status=200){assert.equal(response.status,status);return (await response.json()).result;}

const oldTools=await result(await send(post('tools/list')));
assert.equal(oldTools.tools.length,10);
for(const version of ['2025-11-25','2025-06-18','2025-03-26','2024-11-05']){
 const h={'MCP-Protocol-Version':version};
 const init=await result(await send(post('initialize',{protocolVersion:version,capabilities:{},clientInfo:{name:'test',version:'1'}}),h));
 assert.equal(init.protocolVersion,version);
 assert.equal(init.serverInfo.version,'2.6.1');
 assert.deepEqual(await result(await send(post('tools/list'),h)),oldTools);
 assert.equal((await send({jsonrpc:'2.0',method:'notifications/initialized'},h)).status,202);
}
assert.equal((await result(await send(post('initialize',{protocolVersion:'future'})))).protocolVersion,'2025-06-18');
assert.equal((await send(post('ping'),{'MCP-Protocol-Version':'unknown'})).status,400);
const gemHeaders={Origin:origin,'MCP-Protocol-Version':'2025-11-25'};
for(const path of ['/mcp','/mcp/gemini']){
 const r=await send(post('initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'Gemini',version:'1'}}),gemHeaders,path);
 assert.equal(r.headers.get('Access-Control-Allow-Origin'),origin);
 assert.equal((await result(r)).protocolVersion,'2025-11-25');
 const list=await result(await send(post('tools/list'),gemHeaders,path));
 assert.deepEqual(list.tools.map(t=>[t.name,t.inputSchema,t.annotations]),oldTools.tools.map(t=>[t.name,t.inputSchema,t.annotations]));
 assert.equal((await send({jsonrpc:'2.0',method:'notifications/initialized'},gemHeaders,path)).status,202);
 assert.equal((await send(null,{Origin:origin},path,env,'GET')).status,405);
 const pre=await send(null,{Origin:origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type, MCP-Protocol-Version, accept'},path,env,'OPTIONS');
 assert.equal(pre.status,204);assert.equal(pre.headers.get('Access-Control-Allow-Origin'),origin);
 assert.match(pre.headers.get('Access-Control-Allow-Headers'),/MCP-Protocol-Version/);
 assert.equal((await send(null,{Origin:origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'Authorization'},path,env,'OPTIONS')).status,403);
 assert.equal((await send(post('ping'),{Origin:'https://evil.invalid'},path)).status,403);
 assert.equal((await send(null,{Origin:'null','Access-Control-Request-Method':'POST'},path,env,'OPTIONS')).status,403);
}
const call=post('tools/call',{name:'list_categories',arguments:{}});
const legacy=await result(await send(call,{Origin:'https://chatgpt.com','MCP-Protocol-Version':'2025-06-18'}));
assert.equal(legacy.isError,false);assert.deepEqual(JSON.parse(legacy.content[0].text),legacy.structuredContent);
const gemini=await result(await send(call,gemHeaders,'/mcp/gemini'));
assert.equal(gemini.isError,false);assert.equal(Object.hasOwn(gemini,'structuredContent'),false);
assert.deepEqual(JSON.parse(gemini.content[0].text),legacy.structuredContent);
assert.equal((await result(await send(post('tools/call',{name:'fetch',arguments:{id:'../private'}}),gemHeaders,'/mcp/gemini'))).isError,true);
assert.equal((await send(post('ping'),{...gemHeaders,Authorization:'Bearer '+token},'/mcp',privateEnv)).status,403);
assert.equal((await send(post('ping'),{},'/mcp',privateEnv)).status,401);
assert.equal((await send(post('ping'),{Authorization:'Bearer '+token},'/mcp',privateEnv)).status,200);
assert.equal((await send(post('ping'),{Authorization:'Bearer '+token},'/mcp/gemini',privateEnv)).status,404);
const before=reads,denied={...env,PUBLIC_QUOTA:{idFromName:x=>x,get:()=>({fetch:async()=>new Response(null,{status:429,headers:{'Retry-After':'5'}})})}};
const blocked=await send(call,gemHeaders,'/mcp/gemini',denied);
assert.equal(blocked.status,429);assert.equal(blocked.headers.get('Access-Control-Allow-Origin'),origin);assert.equal(reads,before);
assert.equal((await send(call,gemHeaders,'/mcp/gemini',{PUBLIC_MODE:'1',DB})).status,503);
assert.ok(weights.includes(4));
const sse=await send(post('ping'),{Accept:'text/event-stream'},'/mcp');
assert.equal(sse.headers.get('Content-Type'),'text/event-stream');
assert.match(await sse.text(),/event: message/);
console.log('PASS: four protocol versions, initialization and discovery, Gemini origin and CORS, text-only endpoint, ChatGPT response parity, private auth, quota, SSE');
