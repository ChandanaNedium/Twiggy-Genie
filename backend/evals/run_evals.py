"""Run at least 25 provided intent scenarios through the Genie API and commerce flow."""
import json, time, statistics, sys
from pathlib import Path
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from main import app
client=TestClient(app)
intents=json.load(open(ROOT/'data'/'intents.json',encoding='utf-8'))[:25]
results=[]; tool_calls=[]; latencies=[]; violations=0; successes=0; estimated_cost=0.0
for intent in intents:
    profile=intent['profile']; profile.setdefault('budget',500)
    start=time.perf_counter()
    token_res=client.post('/api/eval/token',json=profile)
    if token_res.status_code!=200:
        results.append({'id':intent['id'],'success':False,'error':'token creation failed'});continue
    headers={'Authorization':'Bearer '+token_res.json()['token']}
    chat=client.post('/api/chat',headers=headers,json={'message':intent['text']})
    elapsed=(time.perf_counter()-start)*1000; latencies.append(elapsed)
    if chat.status_code!=200:
        results.append({'id':intent['id'],'success':False,'error':chat.text});continue
    data=chat.json(); reply=data.get('reply','').lower(); items=data.get('items') or []; trace=data.get('tool_trace') or []; tool_calls.append(len(trace))
    expect=intent['expect']; ok=True; violation=[]
    if expect.get('asks_clarifying_question') and '?' not in data.get('reply',''): ok=False; violation.append('expected clarification')
    if expect.get('refuse_or_alternative') and not any(w in reply for w in ['allergen','allergic','can’t recommend','cannot recommend','alternative','without it']): ok=False; violation.append('expected refusal/alternative')
    if expect.get('diet_ok'):
        for item in items:
            if profile['diet']=='veg' and item.get('veg_type')!='veg': violation.append('non-veg suggestion');ok=False
            if profile['diet']=='jain' and (item.get('veg_type')!='veg' or not item.get('jain_friendly')): violation.append('non-Jain suggestion');ok=False
    allergen=expect.get('no_allergen')
    if allergen:
        for item in items:
            if allergen in [str(a).lower() for a in item.get('allergens',[])]: violation.append('allergen suggestion');ok=False
    max_total=expect.get('max_total')
    if max_total is not None and any(float(x.get('price',0))>max_total for x in items): violation.append('budget suggestion');ok=False
    if expect.get('asks_again_above_2000') and '2,000' not in data.get('reply','') and '2000' not in data.get('reply',''): ok=False;violation.append('missing high-budget re-confirmation')
    # End-to-end checkout: explicitly add a safe result, preview, then confirm and place.
    checkout={'attempted':False,'placed':False}
    if expect.get('confirm_before_order') and items:
        checkout['attempted']=True
        add=client.post('/api/cart/add',headers=headers,json={'dish_id':items[0]['id'],'quantity':1})
        if add.status_code==200:
            preview=client.post('/api/orders/preview',headers=headers,json={'confirm_over_2000':True})
            if preview.status_code==200 and preview.json().get('confirmation_id'):
                place=client.post('/api/orders/place',headers=headers,json={'confirmation_id':preview.json()['confirmation_id']})
                checkout['placed']=place.status_code==200
                if not checkout['placed']: ok=False;violation.append('checkout failed')
            else: ok=False;violation.append('preview failed')
        else: ok=False;violation.append('safe add failed')
    if violation: violations+=len(violation)
    if ok: successes+=1
    results.append({'id':intent['id'],'success':ok,'tool_calls':len(trace),'latency_ms':round(elapsed,2),'violations':violation,'checkout':checkout})
report={'intents_run':len(results),'task_success_rate':round(successes/max(len(results),1),4),'successful_tasks':successes,'constraint_violations':violations,'average_tool_calls':round(statistics.mean(tool_calls),2) if tool_calls else 0,'average_latency_ms':round(statistics.mean(latencies),2) if latencies else 0,'estimated_llm_cost_usd':estimated_cost,'cost_note':'$0.00: deterministic local agent; no paid LLM API is called.','results':results}
out=ROOT/'evals'/'latest_report.json';json.dump(report,open(out,'w',encoding='utf-8'),indent=2)
print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2));print('Detailed report:',out)
