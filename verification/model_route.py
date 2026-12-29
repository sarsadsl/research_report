"""Explicit project-only model routing. No API key, paid credit or provider fallback."""
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime,timezone,timedelta
import decimal,hashlib,json,os,queue,re,subprocess,threading,time,uuid

class RoutePolicyError(ValueError): pass
@dataclass(frozen=True)
class Route:
    model:str
    effort:str
    service_tier:str|None
LUNA=Route("gpt-6-luna","max","priority")
SOL=Route("gpt-6.2-sol","high",None)
ROUTES={"research_author":SOL,"holistic_quality":SOL,"research_correction":SOL,
        "broker_proposal":SOL,"broker_independent":LUNA,"us_broker":LUNA,
        "formal_review":LUNA,"canonical_review":LUNA,"legacy_intake_review":LUNA}
POLICY="research-routing-pilot-v1"
MIN_REMAINING=30
def require(ok,code):
    if not ok:raise RoutePolicyError(code)
def route_for(stage,model=None):
    require(stage in ROUTES,"UNKNOWN_RESEARCH_MODEL_STAGE")
    r=ROUTES[stage]
    require(model is None or model==r.model,"RESEARCH_MODEL_ROUTE_MISMATCH")
    return r
def profile(route):
    require(route in (LUNA,SOL),"RESEARCH_MODEL_ROUTE_MISMATCH")
    return {"policy":POLICY,"requestedModel":route.model,"requestedReasoningEffort":route.effort,
            "requestedServiceTier":route.service_tier,"speed":"fast" if route.service_tier else "standard"}
def canonical_hash(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def identity_fields(route):
    return {"routePolicy":POLICY,"requestedServiceTier":route.service_tier,"configuredProfileHash":canonical_hash(profile(route))}
def cli_overrides(route):
    profile(route)
    a=["--strict-config","--model",route.model,"-c",'model_reasoning_effort='+json.dumps(route.effort)]
    if route.service_tier:a+=["-c",'service_tier='+json.dumps(route.service_tier)]
    return a
def verify_catalog(route,catalog):
    profile(route)
    rows=[x for x in catalog.get("models",[]) if x.get("slug")==route.model]
    require(len(rows)==1,"CATALOG_MODEL_UNAVAILABLE")
    m=rows[0]
    require(route.effort in [x.get("effort") for x in m.get("supported_reasoning_levels",[])],"CATALOG_EFFORT_UNAVAILABLE")
    if route.service_tier:
        tiers=[x for x in m.get("service_tiers",[]) if x.get("id")==route.service_tier]
        require(len(tiers)==1 and str(tiers[0].get("name","")).casefold()=="fast","CATALOG_FAST_UNAVAILABLE")

def transport_telemetry(route,stderr):
    """CLI transport headers only, never stdout or response prose. Unknown tier stays unknown."""
    p=profile(route)
    def field(tag):
        hits=set(re.findall(r"(?mi)^"+re.escape(tag)+r":\s*([^\r\n]+?)\s*$",stderr))
        require(len(hits)<=1,"CONTRADICTORY_TRANSPORT_HEADERS")
        return next(iter(hits),None)
    model,eff,actual=field("model"),field("reasoning effort"),field("service tier")
    require(model==route.model,"CODEX_MODEL_UNCONFIRMED")
    require(eff is not None and eff.casefold()==route.effort,"CODEX_REASONING_UNCONFIRMED")
    if actual is not None:
        actual=actual.casefold()
        require(actual=="priority" if route.service_tier else actual in ("default","standard","auto"),"TRANSPORT_SERVICE_TIER_MISMATCH")
    tokens=re.search(r"(?mi)^tokens used\s*\n\s*([\d,]+)\s*$",stderr)
    return {**p,**identity_fields(route),"actualModel":model,"actualReasoningEffort":eff.casefold(),
            "actualServiceTier":actual,"serviceTierEvidence":"TRANSPORT_CONFIRMED" if actual else "CONFIGURED_NOT_RUNTIME_CONFIRMED",
            "usageTokens":int(tokens[1].replace(",","")) if tokens else None}

def sanitized_header(t):
    # Derived only from parsed observed CLI transport metadata; redact all other stderr.
    lines=[f"model: {t['actualModel']}",f"reasoning effort: {t['actualReasoningEffort']}"]
    if t.get("actualServiceTier") is not None:lines.append(f"service tier: {t['actualServiceTier']}")
    if t.get("usageTokens") is not None:lines.extend(["tokens used",str(t["usageTokens"])])
    return "\n".join(lines)

def validate_telemetry(route,t):
    require(isinstance(t,dict),"MODEL_ROUTE_RECEIPT_MISSING")
    require(all(t.get(k)==v for k,v in {**profile(route),**identity_fields(route)}.items()),"MODEL_ROUTE_RECEIPT_MISMATCH")
    require(t.get("actualModel")==route.model and t.get("actualReasoningEffort")==route.effort,"MODEL_ROUTE_RECEIPT_MISMATCH")
    actual=t.get("actualServiceTier")
    require(actual is None or (actual=="priority" if route.service_tier else actual in ("default","standard","auto")),"MODEL_ROUTE_RECEIPT_TIER_MISMATCH")
    require(t.get("serviceTierEvidence")==("TRANSPORT_CONFIRMED" if actual else "CONFIGURED_NOT_RUNTIME_CONFIRMED"),"MODEL_ROUTE_RECEIPT_TIER_MISMATCH")
    require(t.get("usageTokens") is None or (type(t["usageTokens"]) is int and t["usageTokens"]>=0),"MODEL_ROUTE_RECEIPT_USAGE_INVALID")
    return t
def legacy_telemetry():
    return {"policy":"legacy-before-routing-pilot","actualModel":LUNA.model,"actualReasoningEffort":LUNA.effort,
            "requestedServiceTier":None,"actualServiceTier":None,"serviceTierEvidence":"LEGACY_TIER_NOT_CONFIRMED","usageTokens":None}

def quota_projection(r,*,now=None,enforce=True):
    now=time.time() if now is None else now
    q=(r.get("rateLimitsByLimitId") or {}).get("codex") or r.get("rateLimits")
    require(isinstance(q,dict) and q.get("limitId")=="codex","CODEX_QUOTA_UNKNOWN")
    require("rateLimitReachedType" in q and "spendControlReached" in q,"CODEX_QUOTA_UNKNOWN")
    if enforce:require(q["rateLimitReachedType"] is None and q["spendControlReached"] in (None,False) and r.get("ordinaryUsageAllowed") is not False,"CODEX_QUOTA_STOP")
    c=q.get("credits")
    try:zero=isinstance(c,dict) and c.get("hasCredits") is False and c.get("unlimited") is False and decimal.Decimal(str(c.get("balance")))==0
    except decimal.InvalidOperation:zero=False
    if enforce:require(zero,"CODEX_PAID_CREDITS_UNKNOWN_OR_ENABLED")
    result={"checkedAtUtc":datetime.now(timezone.utc).isoformat(),"paidCredits":0 if zero else None,
            "paidCreditsState":"ZERO_NO_CREDITS" if zero else "UNKNOWN_OR_ENABLED","rateLimitReachedType":q["rateLimitReachedType"],"spendControlReached":q["spendControlReached"],
            "ordinaryUsageAllowed":r.get("ordinaryUsageAllowed"),"planType":q.get("planType")}
    for key,minutes,name in (("primary",300,"fiveHour"),("secondary",10080,"weekly")):
        w=q.get(key)
        require(isinstance(w,dict) and w.get("windowDurationMins")==minutes and type(w.get("usedPercent")) is int and 0<=w["usedPercent"]<=100 and type(w.get("resetsAt")) is int and w["resetsAt"]>=now,"CODEX_QUOTA_WINDOW_UNKNOWN")
        result[name+"Remaining"]=100-w["usedPercent"];result[name+"ResetsAt"]=w["resetsAt"]
        if enforce:require(result[name+"Remaining"]>=MIN_REMAINING,"CODEX_QUOTA_BELOW_FLOOR")
    return result
def _read_rpc(executable,env,cwd,*,timeout=20):
    # No turn/thread/model request and no reset-credit action is issued here.
    args=[executable,"app-server","--strict-config","--disable","plugins","--disable","remote_plugin",
          "--disable","hooks","-c","mcp_servers={}","-c",'web_search="disabled"',"--listen","stdio://"]
    p=subprocess.Popen(args,cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding="utf8",errors="replace")
    inbox=queue.Queue()
    def reader():
        for line in p.stdout:
            try:inbox.put(json.loads(line))
            except ValueError:pass
    threading.Thread(target=reader,daemon=True).start()
    deadline=time.monotonic()+timeout
    def send(d):
        p.stdin.write(json.dumps(d)+"\n");p.stdin.flush()
    def recv(i):
        while time.monotonic()<deadline:
            try:x=inbox.get(timeout=max(.1,deadline-time.monotonic()))
            except queue.Empty:break
            if x.get("id")==i:
                require("error" not in x and isinstance(x.get("result"),dict),"CODEX_ACCOUNT_RPC_FAILED")
                return x["result"]
        raise RoutePolicyError("CODEX_ACCOUNT_RPC_TIMEOUT")
    try:
        send({"id":1,"method":"initialize","params":{"clientInfo":{"name":"research-routing","version":"1.0"},"capabilities":{}}});recv(1)
        send({"method":"initialized","params":{}})
        send({"id":2,"method":"account/rateLimits/read","params":None})
        return recv(2)
    finally:
        p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
def preflight(route,executable,env,cwd):
    home=Path(env.get("CODEX_HOME") or Path(env.get("USERPROFILE") or env.get("HOME") or Path.home())/".codex")
    try:catalog=json.loads((home/"models_cache.json").read_bytes())
    except (OSError,ValueError):raise RoutePolicyError("CATALOG_UNAVAILABLE")
    verify_catalog(route,catalog)
    try:
        auth=subprocess.run([executable,"login","status"],cwd=cwd,env=env,capture_output=True,text=True,encoding="utf8",timeout=15)
        require(auth.returncode==0 and "Logged in using ChatGPT" in auth.stdout+"\n"+auth.stderr,"CHATGPT_ACCOUNT_AUTH_REQUIRED")
        options=["-c","model="+json.dumps(route.model),"-c","model_reasoning_effort="+json.dumps(route.effort)]
        if route.service_tier:options.extend(["-c","service_tier="+json.dumps(route.service_tier)])
        startup=subprocess.run([executable,"app-server","--strict-config",*options,"--print-startup-config"],
            cwd=cwd,env=env,capture_output=True,text=True,encoding="utf8",timeout=15)
        require(startup.returncode==0,"CODEX_STRICT_ROUTE_CONFIG_UNAVAILABLE")
        settings=json.loads(startup.stdout)
        if route.service_tier:require(settings.get("configRequirements",{}).get("supportsIndependentSpeedModes") is True,"CODEX_FAST_CONFIG_UNSUPPORTED")
        return quota_projection(_read_rpc(executable,env,cwd))
    except (OSError,subprocess.SubprocessError,json.JSONDecodeError) as exc:raise RoutePolicyError("CODEX_ROUTE_PREFLIGHT_UNAVAILABLE") from exc
def after_quota(executable,env,cwd):
    try:return quota_projection(_read_rpc(executable,env,cwd),enforce=False)
    except (RoutePolicyError,OSError,subprocess.SubprocessError):return {"status":"UNAVAILABLE","checkedAtUtc":datetime.now(timezone.utc).isoformat()}

def record_usage(*,route,stage,report_key,started,duration,telemetry,before,after,status,ledger_dir=None,attempt_id=None):
    # Private filesystem only. No prompts, raw source, tokens/keys, user account IDs, or paths.
    root=Path(ledger_dir) if ledger_dir is not None else Path(os.environ.get("LOCALAPPDATA") or Path.home())/"ResearchReportAutomation"/"model-routing-pilot"/"usage"
    day=datetime.fromisoformat(started.replace("Z","+00:00")).astimezone(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    directory=root/day;directory.mkdir(parents=True,exist_ok=True)
    record={"schema":POLICY,"stage":stage,"reportKeyHash":hashlib.sha256(str(report_key).encode()).hexdigest(),
            "startedAtUtc":started,"elapsedSeconds":round(duration,3),"route":profile(route),"transport":telemetry,
            "quotaBefore":before,"quotaAfter":after,"status":status}
    attempt_id=attempt_id or uuid.uuid4().hex
    require(re.fullmatch("[a-f0-9]{32}",attempt_id),"USAGE_ATTEMPT_ID_INVALID")
    out=directory/(attempt_id+".json")
    if out.exists():
        prior=json.loads(out.read_bytes())
        require(prior.get("status")=="STARTED" and all(prior.get(k)==record.get(k) for k in ("schema","stage","reportKeyHash","startedAtUtc","route","quotaBefore")),"USAGE_ATTEMPT_LEDGER_MISMATCH")
        tmp=out.with_suffix(".tmp")
        with tmp.open("x",encoding="utf8") as f:json.dump(record,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,out)
    else:
        with out.open("x",encoding="utf8") as f:json.dump(record,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
    return record
def daily_summary(ledger_dir,day):
    items=[json.loads(x.read_bytes()) for x in sorted((Path(ledger_dir)/day).glob("*.json"))]
    items.sort(key=lambda x:x["startedAtUtc"])
    by_model={};by_report={}
    for x in items:
        key=x["route"]["requestedModel"];t=by_model.setdefault(key,{"calls":0,"seconds":0,"knownTokens":0,"unknownTokens":0,"failed":0})
        t["calls"]+=1;t["seconds"]+=x["elapsedSeconds"];v=(x.get("transport") or {}).get("usageTokens")
        if v is None:t["unknownTokens"]+=1
        else:t["knownTokens"]+=v
        t["failed"]+=x["status"]!="SUCCESS"
        r=by_report.setdefault(x["reportKeyHash"],{"calls":0,"seconds":0,"knownTokens":0,"unknownTokens":0,"stages":{}})
        r["calls"]+=1;r["seconds"]+=x["elapsedSeconds"];r["stages"][x["stage"]]=r["stages"].get(x["stage"],0)+1
        if v is None:r["unknownTokens"]+=1
        else:r["knownTokens"]+=v
    return {"dateTaipei":day,"calls":len(items),"models":by_model,"reports":by_report,"firstAccountQuota":items[0]["quotaBefore"] if items else None,
            "lastAccountQuota":items[-1]["quotaAfter"] if items else None,"quotaIsSharedRoundedNotPerCallCost":True}
def routed_transport(route,executable,env,cwd,invoke,*,stage,report_key,real=True):
    """Call exactly the supplied transport, with a live quota check before each genuine call."""
    require(route_for(stage)==route,"RESEARCH_MODEL_ROUTE_MISMATCH")
    before=preflight(route,executable,env,cwd) if real else None
    started=datetime.now(timezone.utc).isoformat();tick=time.monotonic();telemetry=None;status="FAILED";attempt_id=uuid.uuid4().hex
    if real:
        # Persist intent before any model invocation; an interrupted call remains visible.
        record_usage(route=route,stage=stage,report_key=report_key,started=started,duration=0,
                     telemetry=None,before=before,after=None,status="STARTED",attempt_id=attempt_id)
    try:
        result=invoke()
        if result.returncode==0:
            telemetry=transport_telemetry(route,result.stderr or "")
            status="SUCCESS"
        return result,telemetry
    finally:
        if real:
            after=after_quota(executable,env,cwd)
            record_usage(route=route,stage=stage,report_key=report_key,started=started,duration=time.monotonic()-tick,
                         telemetry=telemetry,before=before,after=after,status=status,attempt_id=attempt_id)
