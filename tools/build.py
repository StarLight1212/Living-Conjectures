"""Build the portable catalog. Python 3.9+, standard library only."""
from pathlib import Path
from html import escape as esc
from datetime import date
from urllib.parse import quote
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOCS = ROOT / "docs"
STATES = {"open","contested","supported","refuted","retired"}
LABELS = dict(stakes="Why it matters", credit="Prior work",
              gap="What remains open", test="Decisive comparison",
              defeat="What would overturn it", invite="Open request")

def check(cond,msg):
    if not cond:
        raise ValueError(msg)

def unique(pairs):
    d={}
    for k,v in pairs:
        check(k not in d,"Duplicate JSON key: "+k)
        d[k]=v
    return d

def read(path):
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique)

def validate(items,refs):
    check(bool(items),"empty release")
    seen,used,dois,titles=set(),set(),set(),set()
    for key,s in refs.items():
        check(re.fullmatch(r"[1-9][0-9]{0,8}",key),key)
        check(s["authors"].strip() and s["title"].strip() and 1600<=s["year"]<=2100,key)
        doi=s["doi"].lower()
        check(re.fullmatch(r"10\.\d{4,9}/\S+",doi) and doi not in dois,key+" DOI")
        dois.add(doi)
    for r in items:
        k=r["id"]
        check(r["schema"]==2 and re.fullmatch("LC-[0-9]{4,}",k) and k not in seen,k)
        seen.add(k)
        for prop in ("field","topic"):
            check(re.fullmatch("[a-z0-9-]+",r[prop]),k+" "+prop)
        check(r["status"] in STATES and r["review"] in ("editorial","independent"),k+" status")
        if r["status"]!="open" or r["review"]!="editorial":
            check(re.fullmatch(r"https://[^\s]+",r.get("decision","")),k+" missing decision")
        nums=r["sources"]
        check(len(set(nums))==len(nums)>=2 and set(nums)<=refs.keys(),k+" sources")
        used.update(nums)
        check(len(r["contributors"])>0 and all(x.strip() for x in r["contributors"]),k+" credits")
        hist=r["history"]
        check([x["revision"] for x in hist]==list(range(1,r["revision"]+1)) and hist,k+" revisions")
        dates=[date.fromisoformat(x["date"]) for x in hist if x["change"].strip()]
        check(len(dates)==len(hist) and dates==sorted(dates) and hist[-1]["date"]==r["updated"],k+" dates")
        check(len({x["query"] for x in r["searches"]})>=2,k+" searches")
        for x in r["searches"]:
            check(date.fromisoformat(x["date"])<=dates[-1] and x["query"].strip(),k+" search data")
            check(len(x["sample"])<=x["hits"] and all(i.isdigit() for i in x["sample"]),k+" sample")
        check(r["collection"].strip(),k+" collection")
        for lang in ("en",):
            d=r[lang]
            check(set(d)==set(LABELS)|{"area","title","claim"} and all(x.strip() for x in d.values()),k+" "+lang)
            check(d["title"] not in titles,k+" duplicate title")
            titles.add(d["title"])
            idx=set()
            for marker in re.findall(r"\[([0-9, ]+)\]",d["credit"]):
                idx.update(int(x) for x in marker.split(","))
            check(idx==set(range(1,len(nums)+1)),k+" "+lang+" citation numbers")
    check(used==refs.keys(),"Unused source records")

def bibname(n):
    names=n.rsplit(" ",1)
    return names[0]+", "+" ".join(names[1]) if len(names)==2 and names[1].isupper() else "{"+n+"}"

def render(items,refs):
    validate(items,refs)
    result={}
    groups=list(dict.fromkeys(r["collection"] for r in items))
    cats=['# The catalog','[Home](README.md) · [Selection](SELECTION.md) · [Contribute](CONTRIBUTING.md)']
    for g in groups:
        cats.append('## '+g)
        cats.append(chr(10).join(f'- [{r["id"]} · {r["en"]["title"]}](docs/read/{r["id"]}.md)' for r in items if r['collection']==g))
    result['../CATALOG.md']=(chr(10)*2).join(cats)+chr(10)
    def search_url(x):
        return 'https://europepmc.org/search?query='+quote(x["query"],safe="")
    note_text="Search counts describe records returned. A zero count cannot establish priority."
    for lang in ("en",):
        def url(k):
            return k+".html"
        def page(k,title,content):
            script='<script src="filter.js"></script>' if k=="index" else ""
            home=url("index")
            result[url(k)]=f'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Living Conjectures</title><link rel="stylesheet" href="style.css">
<header><a class="brand" href="{home}"><span class="mark">✳</span> Living Conjectures</a><nav><a href="{home}#index">Catalog</a><a href="edition.html">Print edition</a><a class="lang" href="{home}#join">Contribute</a></nav></header>
<main>{content}</main>
<footer><span>Living Conjectures　/　CC BY 4.0</span><a href="catalog.json">JSON</a><a href="references.bib">BibTeX</a></footer>{script}</html>
'''
        rows=[]
        for i,r in enumerate(items):
            d={a:esc(v) for a,v in r[lang].items()}
            k=r["id"]
            status=r["status"].capitalize()
            tags=' '.join([r['topic'],d['credit'],d['test'],*r['sources']]+[refs[x]['authors']+' '+refs[x]['doi'] for x in r['sources']])
            rows.append(f'<a class="row" id="{k}" data-tags="{esc(tags)}" data-group="{esc(r["collection"])}" href="{url(k)}"><span class="num">{k}</span><div><small>{esc(r["collection"])} · {d["area"]} · {r["status"]}</small><h2>{d["title"]}</h2><p>{d["claim"]}</p></div><span class="arrow">↗</span></a>')
            review="Editorial draft" if r["review"]=="editorial" else "Independent review"
            top=f'<a class="back" href="{url("index")}#{k}">← All questions</a><article><small>{k}　/　{d["area"]}　/　{status}</small><h1>{d["title"]}</h1><div class="meta">{review}　·　r{r["revision"]}　·　{r["updated"]}</div><p class="claim">{d["claim"]}</p>'
            if "decision" in r:
                top+=f'<a href="{esc(r["decision"])}">Read decision</a>'
            for prop,label in LABELS.items():
                x=d[prop]
                if prop=="credit":
                    x=re.sub(r"\[([0-9, ]+)\]",lambda m:"["+", ".join(f'<a href="#s{int(n)}">{int(n)}</a>' for n in m[1].split(","))+"]",x)
                top+=f'<section class="{prop}"><h2>{label}</h2><p>{x}</p></section>'
            top+=f'<h2>Cited research</h2><ol>'
            for j,key in enumerate(r["sources"],1):
                s=refs[key]
                top+=f'<li id="s{j}"><a href="https://doi.org/{quote(s["doi"],safe="/")}">{esc(s["title"])}</a> {s["year"]}. <a href="https://pubmed.ncbi.nlm.nih.gov/{key}/">PMID {key}</a><br>{esc(s["authors"])}</li>'
            top+='</ol><details><summary>Prior-work search log</summary><p>'+note_text+'</p>'
            for x in r['searches']:
                top+=f'<p class="meta">{x["date"]} · {x["hits"]:,} hits · <a href="{search_url(x)}">Repeat search</a><br>{esc(x["query"])}</p>'
            top+='</details><p class="meta">Entry credits · '+esc(', '.join(r['contributors']))+'</p>' 
            top+='<details><summary>'+"Revision history"+'</summary>'+''.join(f'<p>{x["date"]}　{esc(x["change"])}</p>' for x in r["history"])+'</details>'
            nxt=items[(i+1)%len(items)]
            top+=f'<a class="next" href="{url(nxt["id"])}">Next →　{esc(nxt[lang]["title"])}</a></article>'
            page(k,d["title"],top)
        hero="Living Conjectures"
        intro=f"What evidence would change your mind? Explore {len(items)} predictions and the findings that could overturn them."
        note="AI-assisted proposals awaiting independent review. Citations credit prior work and imply no endorsement. No clinical guidance."
        join="Bring a result that changes our minds"
        body="We welcome earlier papers, null results and competing explanations from neuroscience, pharmacology, physiology and beyond. Pick an ID. Tell us which prediction changes, cite your source and describe a comparison that separates the models. Submit an issue or a pull request to the repository hosting this catalog. Never post patient records."
        opts=''.join(f'<option>{esc(g)}</option>' for g in groups)
        content=f'''<div class="hero"><div><small>V0.2　 /　 NEUROSCIENCE</small><h1>{hero}</h1><p>{intro}</p></div><img src="signal.svg" alt=""></div>
<div class="bar" id="index"><small>THE COLLECTION / {len(items)}</small><span>{len(refs)} cited papers · Independent review pending</span></div>
<div id="filters" hidden><input id="q" type="search" aria-label="Search title, author or PMID" placeholder="Find a question, author or PMID"><select aria-label="Research collection" id="area"><option value="">All collections</option>{opts}</select><button id="clear">Clear</button><output id="total" aria-live="polite"></output></div><div id="empty" hidden>No matches. Try a broader term.</div>
{''.join(rows)}<div id="join"><h2>{join}</h2><p>{body}</p><p class="meta">{note}</p></div>'''
        page("index","Catalog",content)
        for r in items:
            d=r[lang]
            k=r["id"]
            lines=[f'# {k} · {d["title"]}','[Catalog](../../CATALOG.md) · [Editorial policy](../../GOVERNANCE.md)',
                   f'{d["area"]} · {r["status"]} · {r["review"]} · r{r["revision"]} · {r["updated"]}', '> '+d['claim']]
            if r.get('decision'):
                lines.append('[Decision]('+r['decision']+')')
            for prop,label in LABELS.items():
                lines.extend(['## '+label,d[prop]])
            lines.append('## '+"Cited research")
            for j,key in enumerate(r["sources"],1):
                s=refs[key]
                lines.append(f'{j}. {s["authors"]} ({s["year"]}). [{s["title"]}](https://doi.org/{s["doi"]}) · [PMID {key}](https://pubmed.ncbi.nlm.nih.gov/{key}/)')
            lines+=['## Prior-work search log',note_text]
            for x in r['searches']:
                lines.append(f'- {x["date"]} · [{x["hits"]:,} hits]({search_url(x)}) · '+chr(96)+x['query']+chr(96))
            lines.append('Entry credits · '+', '.join(r['contributors']))
            lines.append('Research proposal only. See [editorial policy](../../GOVERNANCE.md).')
            result['read/'+k+'.md']='\n\n'.join(lines)+'\n'
    for k in ['index']+['LC-%04d'%i for i in range(1,7)]:
        result[k+'.zh.html']=f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0;url={k}.html"><a href="{k}.html">Current English edition</a></html>'
        if k!="index":
            result['read/'+k+'.zh.md']=f'[Read the current English edition of {k}]({k}.md)'
    result["catalog.json"]=json.dumps(dict(schema=2,version="0.2.0",entries=items,sources=refs),ensure_ascii=False,indent=2)+"\n"
    result["references.bib"]="\n".join("@misc{pmid"+k+",\n  author = {"+' and '.join(bibname(n) for n in s['authors'].rstrip('.').split(', '))+"},\n  title = {{"+re.sub(r"([&%_$#])",r"\\\1",s["title"])+"}},\n  year = {"+str(s['year'])+"},\n  doi = {"+s['doi']+"},\n  url = {https://pubmed.ncbi.nlm.nih.gov/"+k+"/}\n}\n" for k,s in refs.items())
    return result

def main():
    items=[]
    for f in sorted((DATA/"entries").glob("*.json")):
        r=read(f)
        check(r["id"]==f.stem,"filename mismatch")
        items.append(r)
    files=render(items,read(DATA/"sources.json"))
    for k,v in files.items():
        p=DOCS/k
        if "--check" in sys.argv:
            check(p.exists() and p.read_text(encoding="utf-8")==v,"stale file "+k)
        else:
            p.parent.mkdir(exist_ok=True)
            p.write_text(v,encoding="utf-8")
    check(not {f.name for f in DOCS.glob("*.html") if f.name!="edition.html"}-files.keys(),"stale page")
    check(not {"read/"+f.name for f in (DOCS/"read").glob("*.md")}-files.keys(),"stale text")
    print(f"{len(items)} entries · {len(files)} outputs")

if __name__=="__main__":
    main()
