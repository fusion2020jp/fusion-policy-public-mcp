export const HOLD='投融資情報は網羅性監査中のため公開対象外です（投融資実績が存在しないことを意味しません）。';
const notice='収録済みの公的資金記録です。金額種別・事業用途・確認状況を区別し、重複集計や実支出額への読み替えを行わないでください。原典を確認してください。';
const norm=s=>String(s??'').normalize('NFKC').toLowerCase();
const has=(s,q)=>norm(s).includes(norm(q));
const hits=(s,q)=>norm(q).trim().split(/\s+/).every(t=>has(s,t));
const query=async(db,sql,ps=[])=>{let r=await db.prepare(sql).bind(...ps).all();if(r.success===false)throw Error('database');return r.results};
const result=(rows,extra={})=>({investment_policy_notice:HOLD,funding_notice:notice,results:rows,...extra});
const str=(max=120)=>({type:'string',minLength:1,maxLength:max});
const lim={type:'integer',minimum:1,maximum:20,default:15};
const tool=(name,description,properties)=>({name,description,inputSchema:{type:'object',additionalProperties:false,properties},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}});
export const fundingTools=[
tool('search_public_funding','公的資金採択（補助金、委託、基金等）の検索。金額種別、精度、行政確認状況、事業用途、参加形態、出典を返す。', {query:str(),agency:str(80),organization:str(80),funding_type:str(40),funding_status:str(40),fusion_use_scope:str(80),fiscal_year:str(20),limit:lim}),
tool('get_organization_funding','法人名・法人番号・法人IDから公的資金と参加形態を確認。投融資は公開対象外。',{organization:str(80),organization_type:str(50),limit:lim}),
tool('get_funding_coverage','公的資金の調査対象、収録状況、未調査範囲を確認。',{agency:str(80),coverage_status:str(50)}),
tool('search_glossary','公式用語集検索。公開範囲に従って定義・書誌情報を返す。',{query:str(),limit:lim,date_from:str(10),date_to:str(10)})];
const amountLabels={grant_decision_amount:'交付決定額',proposal_amount:'提案額',grant_cap:'交付上限額',fund_endowment:'基金造成額',actual_disbursement:'実支出額',contract_amount:'契約額',undisclosed:'非公表',selected_project_total:'採択事業総額'};
const rdate=r=>r.selection_decision_date||r.grant_decision_date||r.official_publication_date||r.company_announcement_date||r.source_last_updated_date||null;
async function awards(db){
 const [aa,pp,ee]=await Promise.all([
 query(db,'SELECT a.*,p.funding_agency,p.funding_program,p.fiscal_year,p.call_round,s.official_url,s.source_title,s.issuer,s.sha256,s.terms_url FROM funding_awards a JOIN funding_programs p ON p.program_id=a.program_id JOIN funding_sources s ON s.source_id=a.source_id ORDER BY a.id'),
 query(db,'SELECT p.*,o.organization_name,o.corporate_number FROM funding_participants p JOIN organizations o ON o.organization_id=p.organization_id ORDER BY p.id'),
 query(db,'SELECT e.*,s.official_url FROM funding_events e JOIN funding_sources s ON s.source_id=e.source_id ORDER BY e.id')]);
 return aa.map(a=>({...a,id:a.award_id,fetch_id:a.award_id,title:a.project_name,url:a.official_url,category:'public_funding',source_type:a.source_type,event_type:'funding_award',date:rdate(a),date_type_label:a.selection_decision_date?'採択決定日':a.grant_decision_date?'交付決定日':a.official_publication_date?'公式公表日':a.company_announcement_date?'企業発表日':a.source_last_updated_date?'最終更新日':'未確認',amount_type_label:amountLabels[a.amount_type]||a.amount_type,agency_confirmation_label:a.agency_confirmation_status==='confirmed_by_agency'?'行政・執行団体確認済':a.agency_confirmation_status==='pending_agency_confirmation'?'執行団体公表未確認（企業発表）':'未確認',participants:pp.filter(p=>p.award_id===a.award_id),events:ee.filter(e=>e.award_id===a.award_id),original_excerpt:null,excerpt_status:'structured_facts_not_original_text'}));
}
export async function fundingSearch(db,a={}){
 const rows=(await awards(db)).filter(r=>(!a.query||hits([r.project_name,r.funding_agency,r.funding_program,r.recipient,r.fusion_use_scope,...r.participants.map(p=>[p.organization_name,p.corporate_number].join(' '))].join(' '),a.query))&&(!a.agency||has(r.funding_agency,a.agency))&&(!a.organization||r.participants.some(p=>has(p.organization_name,a.organization)||p.corporate_number===a.organization||p.organization_id===a.organization))&&(!a.funding_type||r.funding_type===a.funding_type)&&(!a.funding_status||r.funding_status===a.funding_status)&&(!a.fusion_use_scope||has(r.fusion_use_scope,a.fusion_use_scope))&&(!a.fiscal_year||has(r.fiscal_year,a.fiscal_year)));
 return result(rows.sort((a,b)=>(a.date||'9999').localeCompare(b.date||'9999')).slice(0,a.limit??15),{total_matches:rows.length});
}
export async function fundingTool(db,name,a){
 if(name==='search_public_funding')return fundingSearch(db,a);
 if(name==='get_funding_coverage')return result((await query(db,'SELECT * FROM funding_coverage ORDER BY id')).filter(r=>(!a.agency||has(r.funding_agency,a.agency))&&(!a.coverage_status||r.coverage_status===a.coverage_status)));
 if(name==='get_organization_funding'){
 const os=(await query(db,'SELECT * FROM organizations ORDER BY organization_name')).filter(r=>(!a.organization||has(r.organization_name,a.organization)||r.corporate_number===a.organization||r.organization_id===a.organization)&&(!a.organization_type||r.organization_type===a.organization_type)).slice(0,a.limit??15);
 const aa=await awards(db);return result(os.map(o=>({...o,id:o.organization_id,awards:aa.filter(r=>r.participants.some(p=>p.organization_id===o.organization_id))})));
 }
 if(name==='get_source_metadata')return result((await query(db,'SELECT * FROM funding_sources ORDER BY id')).filter(r=>(!a.public_id||r.doc_public_id===a.public_id)&&(!a.publication_level||r.publication_level===a.publication_level)&&(!a.query||hits([r.source_id,r.source_title,r.issuer,r.official_url,r.source_type].join(' '),a.query))).slice(0,a.limit??20).map(r=>({...r,id:r.source_id,title:r.source_title,url:r.official_url})));
 if(name==='fetch'){
 if(a.id.startsWith('org-')){let r=await fundingTool(db,'get_organization_funding',{organization:a.id});if(!r.results.length)throw new RangeError('Organization not found');return {...r,...r.results[0],title:r.results[0].organization_name};}
 const r=(await awards(db)).find(r=>r.award_id===a.id);if(!r)throw new RangeError('Funding award not found');
 return {investment_policy_notice:HOLD,funding_notice:notice,...r,metadata:r,text:'構造化された公的資金情報（原文ではありません）。'+JSON.stringify(r)};
 }
}
