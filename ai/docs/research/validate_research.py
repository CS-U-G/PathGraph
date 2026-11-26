"""Validate local research provenance and navigation without third-party packages."""
from pathlib import Path
import collections,hashlib,json,re
from urllib.parse import unquote

def main():
 root=Path(__file__).resolve().parent
 manifest=json.loads((root/'manifest.json').read_text(encoding='utf8'))
 papers=manifest['papers']; errors=[]
 def check(condition,message):
  if not condition: errors.append(message)
 check(len(papers)==manifest['file_count']==23,'Expected 23 retained PDFs')
 check(len(list(root.rglob('*.pdf')))==23,'Unexpected PDF count on disk')
 keys=[p['key'] for p in papers]
 check(len(set(keys))==len(keys),'Duplicate citation keys')
 bib=(root/'references.bib').read_text(encoding='utf8')
 entries=re.findall(r'@\w+\{([^,]+),\n(.*?)\n\}',bib,re.S)
 check({k for k,_ in entries}==set(keys) and len(entries)==23,'Bibliography coverage differs')
 check(bib.count('{')==bib.count('}'),'Unbalanced BibTeX braces')
 bykey=dict(entries)
 for p in papers:
  path=root/p['path'];check(path.is_file(),f'Missing PDF: {p["path"]}')
  if path.is_file():check(hashlib.sha256(path.read_bytes()).hexdigest()==p['sha256'],f'PDF changed: {p["path"]}')
  check(not (root/p['original']).exists(),f'Original file still in flat folder: {p["original"]}')
  entry=bykey.get(p['key'],'')
  for field,value in [('title',p['title']),('author',p['authors']),('year',str(p['year'])),('file',p['path'])]:
   check(f'{field} = {{{value}}}' in entry,f'BibTeX {field} mismatch: {p["key"]}')
  note=(root/'notes'/f'{p["category"]}.md').read_text(encoding='utf8')
  check(f'id="{p["key"]}"' in note,f'Missing note anchor: {p["key"]}')
 link_count=0
 for md in root.rglob('*.md'):
  for raw in re.findall(r'\[[^\]]*\]\(([^)]+)\)',md.read_text(encoding='utf8')):
   if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',raw):continue
   dest,_,anchor=unquote(raw).partition('#');target=(md.parent/dest).resolve() if dest else md
   link_count+=1;check(target.exists(),f'Broken link in {md.name}: {raw}')
   if anchor and target.is_file() and target.suffix=='.md':
    text=target.read_text(encoding='utf8')
    anchors=set(re.findall(r'<a id="([^"]+)"',text))
    anchors.update(re.sub(r'[^\w\s-]','',h.lower()).replace(' ','-') for h in re.findall(r'^#+ (.+)$',text,re.M))
    check(anchor in anchors,f'Broken anchor in {md.name}: {raw}')
 agents=(root.parents[1]/'AGENTS.md').read_bytes()
 original=agents[:manifest['agents_original_bytes']]
 check(hashlib.sha256(original).hexdigest()==manifest['agents_original_sha256'],'Existing AGENTS instructions changed')
 check(b'## Research knowledge retrieval' in agents,'Research retrieval instructions missing')
 works=collections.Counter(p['doi'] or p['url'] for p in papers)
 check(len(works)==manifest['distinct_works']==22,'Unexpected distinct work count')
 cseal=[p for p in papers if p['doi']=='10.1145/3292500.3330922']
 check(len(cseal)==2 and len({p['sha256'] for p in cseal})==2,'CSEAL editions were not retained separately')
 if errors:
  for error in errors:print('FAIL:',error)
  raise SystemExit(1)
 print(f'PASS: {len(papers)} PDFs unchanged, {len(works)} works, {len(entries)} bibliography entries, {link_count} local links/anchors; original AGENTS instructions preserved.')
if __name__=='__main__':main()
