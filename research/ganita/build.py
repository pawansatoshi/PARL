import csv,json,ast,operator as op,html
from fractions import Fraction
from pathlib import Path
def read(n):
 with open(n+'.psv',encoding='utf8') as f:rows=list(csv.DictReader(f,delimiter='|'))
 assert len(rows)==len(set(x['id'] for x in rows)) and all(all(r.values()) and None not in r for r in rows)
 return rows
def calc(x):
 if isinstance(x,ast.Constant) and type(x.value)==int:return Fraction(x.value)
 if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub):return -calc(x.operand)
 if isinstance(x,ast.BinOp):
  a,b=calc(x.left),calc(x.right)
  if isinstance(x.op,ast.Pow) and b.denominator==1 and 0<=b<=10:return a**int(b)
  return {ast.Add:op.add,ast.Sub:op.sub,ast.Mult:op.mul,ast.Div:op.truediv}[type(x.op)](a,b)
 raise ValueError('numbers and arithmetic only')
s=read('sources');f=read('formulas')
links={x['id']:x['url'] for x in s}
for x in f:
 assert x['source'] in links
 v,w=[calc(ast.parse(t,mode='eval').body) for t in x['example'].split('=')]
 if v!=w:raise ValueError(x)
 x['value']=str(v)
for name,rows in [('sources',s),('formulas',f)]:
 with open(name+'.csv','w',encoding='utf-8-sig',newline='') as out:
  writer=csv.DictWriter(out,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
Path('bank.json').write_text(json.dumps(dict(sources=s,formulas=f),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
md="""# गणित ग्रंथकोश · Indian mathematics

**28 December 2026 · 30 references · 50 checked examples**  
[Formula table](formulas.csv) · [Reading list](sources.csv) · [Machine-readable data](bank.json) · [Offline viewer](index.html)

फ़ोन पर नीचे दी गई सूची में किसी ग्रंथ का नाम खोलें। सभी उदाहरण एक साथ खोजने के लिए index.html डाउनलोड करके browser में खोलें। इससे कोई निजी डेटा इंटरनेट पर नहीं जाता। बाहरी पुस्तकें खोलने के लिए इंटरनेट चाहिए।

## पढ़ने के चार रास्ते

- **आर्यभट प्रथम** · A1 में गणितपाद 19–24 में श्रेणियाँ और 32–33 में कुट्टक पढ़ें। A3 अनुवाद और A7 आधुनिक विवेचन है। जैसे 38 को 7 से बाँटने पर 3 और 9 से बाँटने पर 2 बचते हैं।
- **ब्रह्मगुप्त** · B1 और B2 में अध्याय 12 और 18 देखें। B3 के अनुवाद में श्लोक संख्या अलग हो सकती है। 12.21 का क्षेत्रफल सूत्र चक्रीय चतुर्भुज पर लगाएँ। शून्य से भाग को वैध न मानें।
- **भास्कराचार्य** · लीलावती के लिए L1 और L2, बीजगणित के अंग्रेज़ी अनुवाद के लिए B3, चक्रवाल के लिए L7। A5 में उल्लिखित भास्कर प्रथम अलग लेखक हैं।
- **निखिलम्** · N2 में Near Base और Nikhilam खोजें। N1 और N5 में 1965 में प्रकाशित पुस्तक की पृष्ठभूमि है। किसी प्राचीन श्लोक से इसकी सीधी उत्पत्ति का दावा नहीं किया गया है।

## Scope and reuse

A curated index of editions, translations, related studies and teaching materials. Several entries cover the same work. It does not reproduce whole books or claim exhaustive manuscript coverage. Links are research leads and availability may vary. The formulas use modern notation. A locator can indicate a related topic or a derived example, not a verbatim verse or a claim of priority. Source IDs marked M are separate modern computing references.

Run `python3 build.py` from this directory using Python 3.10+ to check both sides of each numerical example with rational arithmetic and regenerate CSV, JSON, HTML and this guide. Edit the two PSV files to extend the collection. Tests check individual examples only. A mathematical identity can require fractions, negative intermediates or expensive constants. Evaluate every step separately before using one in a bounded integer program. The field `example` uses ** for powers.

## स्रोत · Sources

"""
for x in s:md+=f"- **{x['id']}** [{x['title']}]({x['url']}) · {x['kind']} · {x['note']}\n"
md+='\n## उदाहरण · Examples\n\n|ID|विषय|सूत्र|शर्त|उदाहरण|संदर्भ|\n|---|---|---|---|---|---|\n'
for r in f:md+=f"|{r['id']}|{r['topic']}|{r['formula']}|{r['condition']}|`{r['example']}`|[{r['source']}]({links[r['source']]}) {r['locator']}|\n"
Path('README.md').write_text(md,encoding='utf8')
e=html.escape
page="""<!doctype html><html lang="hi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>गणित ग्रंथकोश · PARL</title>
<style>*{box-sizing:border-box}body{margin:0 auto;max-width:1060px;background:#f7f4ea;color:#162e31;font:17px/1.6 system-ui;padding:20px}header{border-top:5px solid #cc601d;padding:1em 0}h1{font-size:clamp(29px,6vw,48px);margin:.2em 0}h2{font-size:18px;margin:.25em 0}input,select{font:inherit;max-width:100%;padding:10px;border:1px solid #78958c;border-radius:8px;background:white}input{width:min(100%,480px)}nav{display:flex;flex-wrap:wrap;gap:8px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px}article{padding:16px;border:1px solid #ced8cf;border-radius:12px;background:#fffefa;overflow-wrap:anywhere}a{color:#006457}code{display:block;color:#873900;margin:.5em 0;font-size:15px}small{color:#5c665d}p{margin:.4em 0}strong{font:22px/1.5 Georgia,serif}footer{padding:2em 0}</style>
<header>PARL · 01 / गणित अध्ययन<h1>गणित ग्रंथकोश</h1>50 जाँचे हुए उदाहरण और 30 स्रोत। सूत्र आधुनिक संकेतों में हैं। ** का अर्थ घात है।</header>
<nav><input type=search id=q placeholder="खोजें · कुट्टक, square, B3…" aria-label="खोजें"><select id=g aria-label="समूह"><option value="">सभी</option><option value=A>आर्यभट</option><option value=B>ब्रह्मगुप्त</option><option value=L>भास्कराचार्य</option><option value=N>निखिलम्</option><option value=M>आधुनिक शोध</option></select><select id=kind aria-label="प्रकार"><option value="">सूत्र और स्रोत</option><option value=f>सूत्र</option><option value=s>स्रोत</option></select></nav><p id=count aria-live=polite></p><main>"""
for x in f+s:
 i=x['id'];src=x.get('source',i)
 page+=f'<article data-g="{i[0]}" data-k="{"f" if "formula" in x else "s"}"><small>{i} · {e(x.get("locator",x.get("kind","")))}</small>'
 if 'formula' in x:page+=f'<h2>{e(x["topic"])}</h2><strong>{e(x["formula"])}</strong><p>{e(x["condition"])}</p><code>{e(x["example"])} ✓</code>'
 else:page+=f'<h2>{e(x["title"])}</h2><p>{e(x["note"])}</p>'
 page+=f'<a href="{e(links[src])}" target="_blank" rel="noopener noreferrer">{src} · स्रोत खोलें ↗</a></article>'
page+="""</main><footer>2026 · पुस्तकें बाहरी लिंक से खुलेंगी। उदाहरणों की जाँच केवल अंकगणित के लिए है।</footer><script>
const by=id=>document.getElementById(id),cards=[...document.querySelectorAll('article')];function filter(){let n=0;for(const c of cards){c.hidden=!(c.dataset.g.startsWith(by('g').value)&&c.dataset.k.startsWith(by('kind').value)&&c.textContent.toLowerCase().includes(by('q').value.trim().toLowerCase()));if(!c.hidden)n++}by('count').textContent=n+' परिणाम'}document.addEventListener('input',filter);filter()</script></html>"""
Path('index.html').write_text(page,encoding='utf8')
print(len(s),len(f),'validated')
