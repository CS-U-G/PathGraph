"""Query OSV for installed public Python dependencies; no source or secrets sent."""
import importlib.metadata
import json
from pathlib import Path
import urllib.request

packages = sorted({(d.metadata['Name'], d.version) for d in importlib.metadata.distributions() if d.metadata['Name'].lower() != 'pathgraph-ai'})
payload = {'queries': [{'package': {'name': name, 'ecosystem': 'PyPI'}, 'version': version} for name, version in packages]}
request = urllib.request.Request('https://api.osv.dev/v1/querybatch', data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(request, timeout=45) as response:
    data = json.load(response)
result = {'source': 'https://api.osv.dev/v1/querybatch', 'packages_checked': len(packages), 'findings': [{'package': name, 'version': version, 'vulns': entry['vulns']} for (name, version), entry in zip(packages, data['results']) if entry.get('vulns')]}
for finding in result['findings']:
    for vuln in finding['vulns']:
        with urllib.request.urlopen('https://api.osv.dev/v1/vulns/' + vuln['id'], timeout=30) as response:
            detail = json.load(response)
        vuln.update({key: detail.get(key) for key in ('summary', 'aliases', 'affected', 'withdrawn')})
Path(__file__).with_name('dependencies.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
