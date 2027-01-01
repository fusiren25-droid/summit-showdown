"""Reconstruct only pinned approved 1.1.2 runtime from exact release 1.0.5."""
import base64,gzip,hashlib,json,pathlib,sys,zipfile
def sha(data):return hashlib.sha256(data).hexdigest()
def manifest(rows):
    return json.dumps([(n,*rows[n]) for n in sorted(rows)],separators=(',',':'),ensure_ascii=True).encode()
def safe(name):
    return name and not name.startswith('/') and '..' not in pathlib.PurePosixPath(name).parts and '\\' not in name
base_zip,patchdir,site,output=map(pathlib.Path,sys.argv[1:])
assert sha(base_zip.read_bytes())=='37fc737de5b83a82bb3b232e5db54243b60666295617ed05a514159099f1dd47'
chunks=sorted(patchdir.glob('patch-*.bin'))
assert len(chunks)==21
packed=b''.join(p.read_bytes() for p in chunks)
assert len(packed)==3766849 and sha(packed)=='72f42f9a596aa919e88c57111ff5a353ccdc1a35853d61279fcfd3a5fc61276a'
patch=json.loads(gzip.decompress(packed))
assert patch['base_version']=='1.0.5' and patch['version']=='1.1.2'
assert patch['source_commit']=='c9a333d464037199a1ead239a3c0a54e2a62c90c'
assert len(patch['changes'])==111 and patch['removed']==[]
assert all(safe(n) for n in patch['changes'])
site.mkdir(parents=True,exist_ok=False)
old={};new={}
def save(name,data):
    new[name]=(len(data),sha(data))
    path=site/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
with zipfile.ZipFile(base_zip) as z:
    assert len(z.namelist())==len(set(z.namelist()))==1699
    for n in sorted(z.namelist()):
        assert safe(n)
        data=z.read(n)
        old[n]=(len(data),sha(data))
        if n not in patch['changes']:save(n,data)
assert sha(manifest(old))=='907cfbb571c6f7ac71ccf141821c368d14d5016fc88e8f47fadccac4b3bb1c8c'
assert len(old)==1699 and sum(v[0] for v in old.values())==261676551
for n,r in patch['changes'].items():
    data=base64.b64decode(r['data'],validate=True)
    assert len(data)==r['size'] and sha(data)==r['sha256'],n
    save(n,data)
assert len(new)==patch['count']==1795
assert sum(v[0] for v in new.values())==patch['size']==265218723
assert sha(manifest(new))==patch['manifest_sha256']=='ab7e4781b36070b4c110354af05b5ef304159aeb173a2eb9e237f02a0599fa69'
assert 'v1.1.2' in (site/'index.html').read_text()
assert 'v1.1.3' not in (site/'index.html').read_text()
assert len(list(p for p in site.rglob('*') if p.is_file()))==1795
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for name in sorted(new):
        zi=zipfile.ZipInfo(name,date_time=(2027,1,1,0,0,0))
        zi.external_attr=0o100644<<16
        zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,(site/name).read_bytes(),compresslevel=5)
with zipfile.ZipFile(output) as z:
    assert sorted(z.namelist())==sorted(new)
    for name,value in new.items():
        data=z.read(name)
        assert (len(data),sha(data))==value,name
print('Verified exact approved 1.1.2 runtime: 1795 files, 265218723 bytes')
print('Manifest SHA-256',sha(manifest(new)))
print('Archive SHA-256',sha(output.read_bytes()))
