import json
import re
import unittest
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from tools.build import DATA, DOCS, ROOT, read, validate, render, unique

class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.ids=set()

    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key=="id":
                self.ids.add(value)
            if key in ("src","href"):
                self.links.append(value)

class Catalog(unittest.TestCase):
    def setUp(self):
        self.items=[read(p) for p in sorted((DATA/"entries").glob("*.json"))]
        self.refs=read(DATA/"sources.json")

    def test_generated_snapshot(self):
        for name,text in render(self.items,self.refs).items():
            self.assertEqual((DOCS/name).read_text(encoding="utf-8"),text,name)

    def test_missing_comparison(self):
        self.items[0]["en"]["test"]=""
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_no_uncredited_source(self):
        self.items[0]["en"]["credit"]="Missing sources"
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_no_unsupported_upgrade(self):
        self.items[0]["status"]="supported"
        self.items[0].pop("decision",None)
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_unique_ids(self):
        self.items.append(deepcopy(self.items[0]))
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_no_missing_revisions(self):
        self.items[0]["revision"]+=1
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            unique([("same",1),("same",2)])

    def test_local_links(self):
        pages={}
        for f in DOCS.glob("*.html"):
            p=LinkParser()
            p.feed(f.read_text(encoding="utf-8"))
            pages[f]=p
        for f,p in pages.items():
            for href in p.links:
                u=urlsplit(href)
                if u.scheme:
                    self.assertEqual(u.scheme,"https")
                    continue
                target=(f.parent/u.path).resolve() if u.path else f
                self.assertTrue(target.is_file(),href)
                if u.fragment:
                    self.assertIn(u.fragment,pages[target].ids)

    def test_markdown(self):
        for f in ROOT.rglob("*.md"):
            if ".git" in f.parts:
                continue
            for link in re.findall(r"\]\(([^)]+)\)",f.read_text(encoding="utf-8")):
                if not urlsplit(link).scheme:
                    self.assertTrue((f.parent/urlsplit(link).path).exists(),link)

    def test_index_coverage(self):
        for ext in (".html",):
            index=(DOCS/("index"+ext)).read_text(encoding="utf-8")
            for item in self.items:
                self.assertIn(item["id"]+ext,index)

    def test_extensible_id(self):
        item=deepcopy(self.items[0])
        item.update(id="LC-999999",field="pharmacology")
        for lang in ("en",):
            item[lang]["title"]+=" *"
        self.assertIn("LC-999999.html",render(self.items+[item],self.refs))

    def test_search_required(self):
        self.items[-1]["searches"]=self.items[-1]["searches"][:1]
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_search_identifiers(self):
        self.items[-1]["searches"][0]["sample"]=["invalid"]
        with self.assertRaises(ValueError):
            validate(self.items,self.refs)

    def test_public_paths(self):
        for i in range(1,7):
            key=f"LC-{i:04d}"
            self.assertIn(key+".html",(DOCS/(key+".zh.html")).read_text())

    def test_no_untranslated_entries(self):
        for entry in self.items:
            self.assertIsNone(re.search(r"[一-鿿]",json.dumps(entry["en"],ensure_ascii=False)))
