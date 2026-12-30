import {EPC_D1_PUBLICATION_ACTIVATION,EPC_REMOTE_ATOMIC_IMPORT_CONFIRMED} from "./epc-d1-publication.mjs";
const invariant=(condition,code)=>{if(!condition)throw new Error(code)};
const baseTables=new Set(["research_companies","research_financial_actuals","research_monthly_revenue","research_segments","research_forecasts","research_capacity_events","research_catalysts","research_risks","research_signal_rules","research_signal_snapshots","research_sources","research_reports","research_report_sections","research_earnings_quality"]);
const tail=["research_runs","research_package_extensions","research_package_extension_publications"];
// Only trusted, already-checked, generated SQL is accepted. Never accept arbitrary input SQL.
export function prepareEpcAtomicBatch(sql){
 invariant(typeof sql==="string"&&sql.length>0,"EPC_D1_ATOMIC_SQL");
 let chunks=[],buf="",literal=false;
 for(let i=0;i<sql.length;i++){
  const c=sql[i],next=sql[i+1];
  if(!literal&&c==="-"&&next==="-"){while(i+1<sql.length&&sql[i+1]!=="\n")i++;buf+=" ";continue}
  if(c==="'"){buf+=c;if(literal&&next==="'"){buf+=next;i++;continue}literal=!literal;continue}
  if(!literal&&c===";"){if(buf.trim())chunks.push(buf.trim());buf="";continue}
  buf+=c;
 }
 invariant(!literal&&!buf.trim()&&chunks.shift()==="PRAGMA foreign_keys = ON","EPC_D1_ATOMIC_GENERATED_SQL");
 // D1 enables FK enforcement by default; no transaction commands or DDL in this batch.
 invariant(chunks.length>=4&&chunks.length<=100,"EPC_D1_ATOMIC_COUNT");
 const names=chunks.map(s=>{
  const m=/^(INSERT INTO|DELETE FROM) (research_[a-z_]+)\b/.exec(s);
  invariant(m&&(!s.includes("\u0000")),"EPC_D1_ATOMIC_STATEMENT_TYPE");
  invariant(Buffer.byteLength(s,"utf8")<=100000,"EPC_D1_ATOMIC_STATEMENT_SIZE");
  invariant(baseTables.has(m[2])||(m[1]==="INSERT INTO"&&tail.includes(m[2])),"EPC_D1_ATOMIC_TABLE");
  return m[2];
 });
 invariant(tail.every((name,i)=>names[names.length-tail.length+i]===name&&names.filter(n=>n===name).length===1),"EPC_D1_ATOMIC_REQUIRED_TAIL");
 invariant(names.includes("research_reports"),"EPC_D1_ATOMIC_PARENT");
 const body=JSON.stringify({batch:chunks.map(sql=>({sql}))});
 invariant(Buffer.byteLength(body,"utf8")<=1000000,"EPC_D1_ATOMIC_BODY_SIZE");
 return {body,count:chunks.length,maxStatementBytes:Math.max(...chunks.map(s=>Buffer.byteLength(s,"utf8"))),bodyBytes:Buffer.byteLength(body,"utf8")};
}
export function validateEpcAtomicResult(response,count){
 invariant(response?.success===true&&Array.isArray(response.result)&&response.result.length===count&&response.result.every(x=>x?.success===true),"EPC_D1_ATOMIC_RESPONSE_UNCONFIRMED_RECONCILE_BEFORE_RETRY");
}
export function validateEpcAtomicTarget(database,config,env){
 const bindings=config?.d1_databases;
 invariant(Array.isArray(bindings)&&bindings.length===1&&bindings[0].binding==="RESEARCH_DB"&&bindings[0].database_name===database&&bindings[0].database_id===env.D1_DATABASE_ID,"EPC_D1_ATOMIC_TARGET_MISMATCH");
 invariant(/^[0-9a-f]{32}$/i.test(env.CLOUDFLARE_ACCOUNT_ID??"")&&/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(env.D1_DATABASE_ID??"")&&typeof env.CLOUDFLARE_API_TOKEN==="string"&&env.CLOUDFLARE_API_TOKEN.length>0&&(!config.account_id||config.account_id===env.CLOUDFLARE_ACCOUNT_ID),"EPC_D1_ATOMIC_TARGET_CONFIG");
}
// No retry on an ambiguous response. The normal independent exact readback must
// complete before publication, and reconciliation is required before retry.
export async function executeEpcAtomicBatch({sql,database,config,env}){
 invariant(EPC_D1_PUBLICATION_ACTIVATION===true&&EPC_REMOTE_ATOMIC_IMPORT_CONFIRMED===true,"EPC_D1_ATOMIC_FEATURE_OFF");
 validateEpcAtomicTarget(database,config,env);
 const {body,count}=prepareEpcAtomicBatch(sql);
 let response,result;
 try{
  response=await fetch("https://api.cloudflare.com/client/v4/accounts/"+env.CLOUDFLARE_ACCOUNT_ID+"/d1/database/"+env.D1_DATABASE_ID+"/query",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+env.CLOUDFLARE_API_TOKEN},body,redirect:"error",signal:AbortSignal.timeout(30000)});
  invariant(response.ok,"EPC_D1_ATOMIC_HTTP_UNCONFIRMED");
  result=await response.json();
 }catch{throw new Error("EPC_D1_ATOMIC_OUTCOME_UNCONFIRMED_RECONCILE_BEFORE_RETRY")}
 validateEpcAtomicResult(result,count);
}
