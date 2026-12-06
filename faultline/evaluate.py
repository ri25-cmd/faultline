import os, re, time, base64, json, requests
from .core import render, structured, BINARY_FAMILIES, fingerprint, raster_verify

def available():
    return bool(os.getenv('FAULTLINE_API_KEY')) and bool(os.getenv('FAULTLINE_MODEL'))

def call(g,v,probe='image',model=None):
    if not available():raise RuntimeError('Set FAULTLINE_API_KEY and FAULTLINE_MODEL first.')
    provider=os.getenv('FAULTLINE_PROVIDER','openai'); model=model or os.environ['FAULTLINE_MODEL']; key=os.environ['FAULTLINE_API_KEY'];
    q=g['question']+'\nReturn only the requested answer, no explanation.'
    if probe=='structured':q=structured(g,v)+'\n'+q
    png=render(g,v) if probe=='image' else None
    if png is not None:raster_verify(g,v,png)
    image=base64.b64encode(png).decode() if png is not None else None
    started=time.monotonic(); timeout=float(os.getenv('FAULTLINE_TIMEOUT','45'))
    if provider=='openai':
        url=os.getenv('FAULTLINE_API_URL','https://api.openai.com/v1/chat/completions'); content=[{'type':'text','text':q}]
        if image:content.append({'type':'image_url','image_url':{'url':'data:image/png;base64,'+image}})
        response=requests.post(url,headers={'Authorization':'Bearer '+key},json={'model':model,'messages':[{'role':'user','content':content}]},timeout=timeout); response.raise_for_status(); raw=response.json(); text=raw['choices'][0]['message']['content']
    elif provider=='anthropic':
        url=os.getenv('FAULTLINE_API_URL','https://api.anthropic.com/v1/messages'); content=[{'type':'text','text':q}]
        if image:content.append({'type':'image','source':{'type':'base64','media_type':'image/png','data':image}})
        response=requests.post(url,headers={'x-api-key':key,'anthropic-version':'2023-06-01'},json={'model':model,'max_tokens':512,'messages':[{'role':'user','content':content}]},timeout=timeout);response.raise_for_status();raw=response.json();text=''.join(x.get('text','') for x in raw['content'] if x.get('type')=='text')
    elif provider=='gemini':
        url=os.getenv('FAULTLINE_API_URL',f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent');parts=[{'text':q}]
        if image:parts.append({'inline_data':{'mime_type':'image/png','data':image}})
        response=requests.post(url,headers={'x-goog-api-key':key},json={'contents':[{'parts':parts}]},timeout=timeout);response.raise_for_status();raw=response.json();text=''.join(x.get('text','') for x in raw['candidates'][0]['content']['parts'])
    else:raise ValueError('Unknown provider: '+provider)
    normalized=normalize(text,g['family']);return {'task_id':v['id'],'probe':probe,'model':model,'provider':provider,'response_model':raw.get('model',raw.get('modelVersion')),'response':text,'input_sha256':fingerprint(png) if png is not None else None,'parsed':normalized,'answer':v['answer'],'correct':normalized==v['answer'],'latency_s':round(time.monotonic()-started,3),'timestamp_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'usage':raw.get('usage',raw.get('usageMetadata'))}

def normalize(text,family):
    val=str(text).strip().strip('`* ').rstrip('.').strip().upper()
    if family in BINARY_FAMILIES:return val if val in ('YES','NO') else None
    return str(int(val)) if re.fullmatch(r'-?\d+',val) else None
