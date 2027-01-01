// Persistent account-wide admission budget; client counters are ephemeral.
export const LIMITS=Object.freeze({day:1200,minute:120,client:60});
const reply=(status,reason,retry)=>new Response(JSON.stringify({error:reason}),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store',...(retry?{'Retry-After':String(retry)}:{})}});
export class PublicQuota {
 constructor(state,env){
  this.storage=state.storage;
  this.sql=state.storage.sql;
  this.sql.exec('CREATE TABLE IF NOT EXISTS quota (id INTEGER PRIMARY KEY, day INTEGER NOT NULL, day_used INTEGER NOT NULL, minute INTEGER NOT NULL, minute_used INTEGER NOT NULL)');
  this.clientMinute=-1;this.clients=new Map();
 }
 async fetch(request){
  if(request.method!=='POST')return reply(405,'method');
  let data;try{data=await request.json()}catch{return reply(400,'invalid quota request')}
  const {weight,client}=data??{};
  if(!Number.isInteger(weight)||weight<1||weight>8||typeof client!=='string'||client.length>64)return reply(400,'invalid quota request');
  const now=Date.now(),day=Math.floor(now/86400000),minute=Math.floor(now/60000);
  if(this.clientMinute!==minute){this.clientMinute=minute;this.clients.clear();}
  const used=this.clients.get(client)||0, retryMinute=60-Math.floor(now/1000)%60;
  if(used+weight>LIMITS.client)return reply(429,'client rate limit',retryMinute);
  const result=this.storage.transactionSync(()=>{
   const row=this.sql.exec('SELECT day,day_used,minute,minute_used FROM quota WHERE id=1').toArray()[0];
   const d=row?.day===day?row.day_used:0,m=row?.minute===minute?row.minute_used:0;
   if(d+weight>LIMITS.day)return 'day';
   if(m+weight>LIMITS.minute)return 'minute';
   this.sql.exec('INSERT INTO quota (id,day,day_used,minute,minute_used) VALUES (1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET day=excluded.day,day_used=excluded.day_used,minute=excluded.minute,minute_used=excluded.minute_used',day,d+weight,minute,m+weight);
   return 'ok';
  });
  if(result==='day')return reply(429,'daily public capacity exhausted',86400-Math.floor(now/1000)%86400);
  if(result==='minute')return reply(429,'global rate limit',retryMinute);
  this.clients.set(client,used+weight);
  return new Response(null,{status:204});
 }
}
export async function guard(request,env,weight){
 try{
  const client=(request.headers.get('CF-Connecting-IP')||'unknown').slice(0,64);
  const stub=env.PUBLIC_QUOTA.get(env.PUBLIC_QUOTA.idFromName('global-v1'));
  const response=await stub.fetch('https://quota.internal/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({weight,client})});
  if(response.status===204)return null;
  if(response.status===429)return reply(429,'Public service rate limited',Number(response.headers.get('Retry-After'))||60);
 }catch{}
 return reply(503,'Public quota temporarily unavailable',60);
}

