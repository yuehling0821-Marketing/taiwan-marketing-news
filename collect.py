import json,urllib.request,urllib.parse,xml.etree.ElementTree as ET,datetime,html,re
from pathlib import Path
from email.utils import parsedate_to_datetime
TZ=datetime.timezone(datetime.timedelta(hours=8)); now=datetime.datetime.now(TZ)
sites={'UDN':'udn.com','中時':'chinatimes.com','ETtoday':'ettoday.net','中央社':'cna.com.tw','工商時報':'ctee.com.tw','經濟日報':'money.udn.com','自由時報':'ltn.com.tw'}
terms=['廣告 行銷','品牌 行銷','數位廣告','社群 KOL','AI 行銷','電商 零售']
def classify(t):
 for cat,keys in [('AI/MarTech',['AI','人工智慧','MarTech']),('社群/KOL',['KOL','網紅','社群']),('電商零售',['電商','零售']),('數位廣告',['數位廣告','投放']),('品牌行銷',['品牌','行銷','廣告'])]:
  if any(k.lower() in t.lower() for k in keys):return cat
 return '其他'
p=Path('news.json')
try: old=json.loads(p.read_text()).get('articles',[])
except Exception:old=[]
rows=[];errors=[]
for name,domain in sites.items():
 for term in terms:
  try:
   q=term+' site:'+domain+' when:2d'
   url='https://news.google.com/rss/search?'+urllib.parse.urlencode({'q':q,'hl':'zh-TW','gl':'TW','ceid':'TW:zh-Hant'})
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
   with urllib.request.urlopen(req,timeout=15) as r:feed=ET.fromstring(r.read())
   for item in feed.findall('./channel/item'):
    title=html.unescape(re.sub('<[^>]+>','',item.findtext('title') or ''))
    link=item.findtext('link') or ''
    if not title or not link.startswith('https://'):continue
    try:dt=parsedate_to_datetime(item.findtext('pubDate')).astimezone(TZ).isoformat()
    except Exception:dt=now.isoformat()
    rows.append({'title':title,'url':link,'source':name,'topic':classify(title),'published':dt})
  except Exception as e:errors.append(name+': '+str(e)[:80])
seen=set();result=[]
for x in sorted(rows+old,key=lambda x:x['published'],reverse=True):
 key=re.sub(r'\s+','',x['title']).lower()
 if key not in seen and x['published']>=(now-datetime.timedelta(days=90)).isoformat():seen.add(key);result.append(x)
p.write_text(json.dumps({'updated':now.isoformat(),'articles':result[:1200],'errors':errors[:30],'fetched':len(rows)},ensure_ascii=False,indent=2),encoding='utf-8')
print('Fetched',len(rows),'total',len(result),'failed queries',len(errors))
