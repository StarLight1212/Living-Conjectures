"""Render a self-contained print edition from the generated catalog."""
from pathlib import Path
from html import escape as e
import json,sys,re

root=Path(__file__).resolve().parents[1]
docs=root/"docs"
c=json.loads((docs/"catalog.json").read_text(encoding="utf-8"))
refs=c["sources"]
pages=[]
css="""
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{background:#cbd6d4;color:#112f35;margin:0;font-family:"Helvetica Neue",Arial,sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{width:210mm;height:296.8mm;margin:8mm auto;background:#fcfbf6;padding:15mm 17mm;position:relative;break-after:page}
section:last-child{break-after:auto}
header,footer{font:10pt Menlo,monospace;color:#036762;display:flex;justify-content:space-between}
header{border-bottom:1px solid #bbcbc7;padding-bottom:3mm}
footer{position:absolute;bottom:11mm;left:17mm;right:17mm;font-size:8.5pt}
h1,h2{font-family:Georgia,serif}
h1{font-size:25pt;letter-spacing:-.7pt;line-height:1.15;margin:4mm 0}
h2{font-size:17pt;margin:6mm 0 2mm}
p{font-size:11pt;line-height:1.39;margin:0 0 3.5mm}
b{color:#07665e}a{color:#08645e;text-decoration:none}
.head{color:#a13b1f;font:10pt Menlo,monospace;margin-top:8mm}
.claim{padding:3mm 4mm;background:#e1efeb;border-left:3px solid #067769;color:#083a3d;font:13.5pt/1.31 Georgia,serif;margin:4mm 0 6mm}
.credits{font:9pt/1.5 "Helvetica Neue",sans-serif;border-top:1px solid #c8d7cf;padding-top:3mm}
.cover{background:#062f36;color:#fffaf0;overflow:hidden}
.cover svg{width:155mm;position:absolute;right:-9mm;bottom:4mm}
.cover h1{font-size:67pt;font-weight:normal;letter-spacing:-3pt;line-height:.97;margin-top:24mm}
.cover h2{font-size:27pt;color:#ffab82;letter-spacing:3pt}
.cover header,.cover footer{color:#aeddd1}
.cover p{font-size:12pt;margin-top:8mm}
.cite{font-size:9.1pt;line-height:1.35;padding:2mm 0;border-top:1px solid #ccdad2;margin:0}
.cite span{color:#8a371e}
.toc{font:12pt/1.5 Georgia,serif;display:flex;justify-content:space-between;padding:1.8mm 0;border-top:1px solid #ccd9d4}
.toc a{display:block}.toc span{font:10pt Menlo,monospace}
@media print{section{margin:0}}
"""
def sheet(label,body,lang="en",cover=False):
    n=len(pages)+1
    pages.append(f'<section id="page{n}" lang="{lang}" class="{"cover" if cover else "paper"}"><header><span>✳　LIVING CONJECTURES</span><span>{label}</span></header><div>{body}</div><footer><span>V0.2.0　 /　 NEUROSCIENCE　　 CC BY 4.0</span><span>{n:02d}</span></footer></section>')

entries=c["entries"]
sheet("DECEMBER 2026",f'<h1>Living<br>Conjectures</h1><h2>Neuroscience</h2><p>{len(entries)} questions for experimental science<br>English edition · {c["version"]}</p>'+(docs/"signal.svg").read_text(),cover=True)
sheet("EDITORIAL","""<h1>What would change your mind?</h1>
<p class="claim">We invite scientists to find the weakest link in each argument. A paper we missed, a better control or a failed replication can change the public record.</p>
<h2>Start with the disagreement</h2>
<p>Two episodes may be replayed equally often during waking hours, yet only one returns during sleep. Two patients may report equal relief on day one, yet differ on day fourteen. Two cells may receive the same cumulative signal, yet respond differently to interruptions.</p>
<p>Each question separates a reported observation from a prediction. The numbered citations credit earlier investigators. Each entry names a rival explanation and describes a comparison that could force a revision.</p>
<h2>Reading the tests</h2>
<p>These are proposals awaiting independent review. The clinical comparisons are research questions, not instructions for care. Specify a meaningful effect, precision target and analysis before confirming a claim. A wide interval or an invalid measurement leaves the question open. A small p-value alone cannot establish a mechanism.</p>
<h2>Contribute across fields</h2>
<p>We welcome pharmacologists, clinicians, cell biologists, physiologists, physicists and computational researchers. Use the LC identifier when reporting a prior claim, competing model or replication. Include methods, uncertainty, exclusions and a persistent link. Keep private records out of public submissions.</p>
<p>The companion repository contains the per-entry search logs, metadata and editorial history. AI assisted research and drafting. Citation does not imply endorsement.</p>""")
per=13
start=3+(len(entries)+per-1)//per
for i in range(0,len(entries),per):
    body='<h1>Contents</h1>'
    for j,r in enumerate(entries[i:i+per],i):
        body+=f'<div class="toc"><div><b style="font:9pt Menlo,monospace">{r["id"]} · {e(r["en"]["area"])}</b><a href="#page{start+j}">{e(r["en"]["title"])}</a></div><span>{start+j:02}</span></div>'
    sheet("CATALOG",body)
for i,r in enumerate(entries):
    d=r['en']
    body=f'<div class="head">{e(d["area"])}　/　{e(r["status"])}</div><h1>{e(d["title"])}</h1><p class="claim">{e(d["claim"])}</p>'
    for k,a in [('stakes','Stakes'),('credit','Prior work'),('gap','Open question'),('test','Decisive comparison'),('defeat','Refutation'),('invite','Invitation')]:
        body+=f'<p><b>{a}　</b>{e(d[k])}</p>'
    body+='<div class="credits">'+'　 '.join(f'<a href="https://pubmed.ncbi.nlm.nih.gov/{key}/">[{j}] {e(refs[key]["authors"].split(",")[0])} et al. ({refs[key]["year"]})</a>' for j,key in enumerate(r["sources"],1))+f'　 <a href="#page{3+i//per}">↑ Contents</a></div>'
    sheet(r["id"]+" / r"+str(r["revision"]),body)
keys=list(dict.fromkeys(p for r in entries for p in r["sources"]))
for i in range(0,len(keys),8):
    body='<h2>Cited research</h2>'
    for k in keys[i:i+8]:
        s=refs[k]
        body+=f'<p class="cite"><span>PMID {k}</span>　{e(s["authors"])} ({s["year"]}). <a href="https://doi.org/{e(s["doi"])}">{e(s["title"])}　{e(s["doi"])}</a></p>'
    sheet("SOURCES",body)
result='<!doctype html><html lang="en"><meta charset="utf-8"><title>Living Conjectures · Neuroscience</title><style>'+css+'</style>'+''.join(pages)+'</html>'
f=docs/"edition.html"
if "--check" in sys.argv:
    if not f.exists() or f.read_text()!=result:raise SystemExit("Stale print edition")
else:f.write_text(result,encoding="utf-8")
