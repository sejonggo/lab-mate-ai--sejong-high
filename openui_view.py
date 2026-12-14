"""Convert verified agent results to restricted OpenUI Lang; no LLM-supplied executable UI."""
import json
from html import escape

CDN='https://cdn.jsdelivr.net/npm/@openuidev/browser-bundle@0.2/dist/'

def literal(value):
    return json.dumps(str(value),ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')

def programs(trace):
    accepted=set(trace.get('accepted_ids',[]))
    out=[]
    for c in trace.get('cards',[]):
        materials=c.get('materials',[])
        if not materials or any(r.get('id') not in accepted for r in materials): continue
        names=', '.join(dict.fromkeys(r['name'] for r in materials))
        fields=[c['title'],c.get('status','등록 시료 조건 충족 후보'),c['explanation'],'등록 시료: '+names]
        if c.get('unconfirmed_water'): fields.append('미확인 준비물: '+', '.join(c['unconfirmed_water']))
        out.append('root = Card(['+', '.join('TextContent('+literal(x)+')' for x in fields)+'])')
    return out

def html_document(program, fallback):
    # Do not pass the whole inventory, locations, credentials, or user history to the iframe.
    payload=literal(program)
    safe=escape(fallback)
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="{CDN}openui-styles.css"><style>body{{font-family:system-ui,sans-serif;margin:0;padding:8px;color:#17342f;background:white}} #fallback{{white-space:pre-wrap;line-height:1.5}}</style></head><body><div id="root"></div><div id="fallback">{safe}</div><script src="{CDN}openui-bundle.min.js"></script><script>
(function(){{try{{const ui=window.__OpenUI;if(!ui)return;const root=document.getElementById('root');const fallback=document.getElementById('fallback');const observer=new MutationObserver(()=>{{if(root.textContent.trim())fallback.hidden=true;}});observer.observe(root,{{childList:true,subtree:true,characterData:true}});ui.createRoot(root).render(ui.React.createElement(ui.Renderer,{{response:{payload},library:ui.openuiChatLibrary,onError:()=>{{fallback.hidden=false;}}}}));}}catch(e){{document.getElementById('fallback').hidden=false;}}}})();</script></body></html>'''
