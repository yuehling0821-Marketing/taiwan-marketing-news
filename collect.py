#!/usr/bin/env python3
"""Google News RSS indexer: public article metadata only; no article-body scraping."""
import datetime as dt, html, json, re, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime

ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'keywords.json').read_text(encoding='utf-8'))
TZ=dt.timezone(dt.timedelta(hours=8)); NOW=dt.datetime.now(TZ)

def contains(text,term):
    # Avoid accidental English substrings: 'AI' in 'Taiwan', 'LINE' in 'online'.
    if re.search(r'[A-Za-z]',term):
        pattern=r'(?<![A-Za-z])'+re.escape(term)+r'(?![A-Za-z])'
        return bool(re.search(pattern,text,re.I))
    return term.casefold() in text.casefold()

def any_term(text,terms):return any(contains(text,t) for t in terms)

def fetch(query):
    params={'q':query+' when:2d','hl':'zh-TW','gl':'TW','ceid':'TW:zh-Hant'}
    url='https://news.google.com/rss/search?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; MarketingNewsDashboard/2.0)'})
    with urllib.request.urlopen(req,timeout=18) as response:
        return ET.fromstring(response.read(2_000_000))

def normalize_title(text):
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',text or ''))).strip()

def topic_for(text):
    scores={topic:sum(1 for term in terms if contains(text,term)) for topic,terms in CFG['topics'].items()}
    best=max(scores,key=scores.get)
    return best if scores[best] else '其他行銷'

def brands_for(text):
    return [name for name,terms in CFG['brands'].items() if any_term(text,terms)]

def score_for(title,source):
    core=sum(1 for t in CFG['core_terms'] if contains(title,t))
    special=sum(1 for t in CFG['special_terms'] if contains(title,t))
    context=sum(1 for t in CFG['context_terms'] if contains(title,t))
    brand=bool(brands_for(title))
    ambiguous=any_term(title,CFG['ambiguous_terms'])
    negative=any_term(title,CFG['negative_terms'])
    # Require a marketing signal; a company name, 'media' or 'AI' alone is not enough.
    relevant=bool(core or special or (brand and context>=1) or ('NCC' in title and context>=1))
    if not relevant:return 0,False
    points=min(10,core*5)+min(8,special*4)+(3 if brand else 0)
    if 'NCC' in title and context:points+=3
    if ambiguous and not (core or special):points-=2
    if negative:points-=7
    return max(0,points),True

def load_previous():
    try:return json.loads((ROOT/'news.json').read_text(encoding='utf-8')).get('articles',[])
    except (OSError,ValueError):return []

def main():
    gathered=[];failures=[];queries=0
    # Source-filtered RSS queries. Limit query fan-out to avoid rate-limiting.
    for source,domain in CFG['sources'].items():
        for term in CFG['search_queries']:
            queries+=1
            try:
                root=fetch(term+' site:'+domain)
                for item in root.findall('./channel/item'):
                    title=normalize_title(item.findtext('title'))
                    url=(item.findtext('link') or '').strip()
                    if not title or not url.startswith('https://'):continue
                    try:published=parsedate_to_datetime(item.findtext('pubDate')).astimezone(TZ)
                    except (TypeError,ValueError):published=NOW
                    score,relevant=score_for(title,source)
                    if not relevant or score<CFG['minimum_score']:continue
                    if NOW-published<=dt.timedelta(hours=CFG['fresh_hours']):score+=2
                    gathered.append({'title':title,'url':url,'source':source,'topic':topic_for(title),'brands':brands_for(title),'score':score,'published':published.isoformat()})
            except Exception as exc:failures.append({'source':source,'query':term,'error':str(exc)[:120]})
            time.sleep(0.15)
    # Re-score previous articles with the NEW rules, so old off-topic news disappears.
    combined=[]
    for row in gathered+load_previous():
        title=row.get('title','');score,relevant=score_for(title,row.get('source',''))
        if not relevant or score<CFG['minimum_score']:continue
        try:published=dt.datetime.fromisoformat(row['published']).astimezone(TZ)
        except (ValueError,KeyError):continue
        if not NOW-dt.timedelta(days=90)<=published<=NOW+dt.timedelta(days=1):continue
        if NOW-published<=dt.timedelta(hours=CFG['fresh_hours']):score+=2
        combined.append({**row,'score':score,'topic':topic_for(title),'brands':brands_for(title)})
    combined.sort(key=lambda x:(x['published'],x['score']),reverse=True)
    seen=set();unique=[]
    for row in combined:
        key=re.sub(r'[\W_]+','',row['title'].casefold())
        if key in seen:continue
        seen.add(key);unique.append(row)
    unique=unique[:1500]
    cutoff=NOW-dt.timedelta(hours=CFG['fresh_hours'])
    recent=[x for x in unique if dt.datetime.fromisoformat(x['published'])>=cutoff]
    recent.sort(key=lambda x:(x['score'],x['published']),reverse=True)
    counts={};top=[]
    for row in recent:
        if counts.get(row['topic'],0)>=CFG['max_per_topic_top']:continue
        top.append(row);counts[row['topic']]=counts.get(row['topic'],0)+1
        if len(top)>=CFG['top_n']:break
    payload={'updated':NOW.isoformat(),'articles':unique,'top10':[x['title'] for x in top],
             'status':{'queries':queries,'successful_queries':queries-len(failures),'new_candidates':len(gathered),'errors':failures[:30]},
             'settings':{'minimum_score':CFG['minimum_score'],'fresh_hours':CFG['fresh_hours']}}
    (ROOT/'news.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f"Queries {queries}, failed {len(failures)}, qualifying {len(unique)}, Top {len(top)}")
    if queries==len(failures):print('WARNING: all live queries failed; previous qualifying news retained.')
if __name__=='__main__':main()
