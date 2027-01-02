"""Step 2. Ask the public DOI registries about each unique DOI; raw answers are cached and never re-requested.
Usage: python -I fetch_registry.py <occurrences_raw.json> <raw_dir>
About 2 requests per second at most, retries with backoff on 429/5xx, generic client name, no contact data."""
import sys, os, json, time, hashlib, urllib.request, urllib.parse, urllib.error, datetime
UA = {'User-Agent': 'doi-existence-check/1.0', 'Accept': 'application/json'}
last = [0.0]
def key(d): return hashlib.sha256(d.encode()).hexdigest()[:16]
def get(url):
    for k in range(6):
        w = 0.5 - (time.time() - last[0])
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r: code, body = r.status, r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e: code, body = e.code, e.read().decode('utf-8', 'replace')
        except Exception as e: code, body = 0, type(e).__name__
        if code in (200, 404): break
        if code == 400: break
        time.sleep(2 ** (k + 1))
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try: body = json.loads(body)
    except Exception: body = body[:500]
    return {'http': code, 'checked_at_utc': now, 'body': body}
def main(occ, raw):
    sys.stdout.reconfigure(encoding='utf-8'); os.makedirs(raw, exist_ok=True)
    ds = sorted({o['doi'] for o in json.load(open(occ, encoding='utf-8'))})
    for i, d in enumerate(ds):
        p = os.path.join(raw, key(d) + '.json')
        rec = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'doi': d}
        q = urllib.parse.quote(d, safe='/')
        ok = lambda s: s in rec and rec[s]['http'] in (200, 404)
        if not ok('handle'): rec['handle'] = get('https://doi.org/api/handles/' + q)
        if not ok('crossref'):
            rec['crossref'] = get('https://api.crossref.org/works/' + q)
            b = rec['crossref']['body']
            if isinstance(b, dict) and isinstance(b.get('message'), dict):
                for k in ('reference', 'abstract'): b['message'].pop(k, None)   # long, not needed
                for a in b['message'].get('author', []) or []: a.pop('affiliation', None)
        if rec['crossref']['http'] != 200 and not ok('datacite'): rec['datacite'] = get('https://api.datacite.org/dois/' + q)
        json.dump(rec, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if i % 50 == 0: print(i, d, rec['handle']['http'], rec['crossref']['http'], flush=True)
    print('done', len(ds))
if __name__ == '__main__': main(*sys.argv[1:3])
