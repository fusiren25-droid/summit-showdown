"""Reconstruct only the pinned, approved 1.0.5 runtime from the archived 1.0.4 ZIP."""
import base64
import gzip
import hashlib
import json
import pathlib
import sys
import zipfile

def sha(data):
    return hashlib.sha256(data).hexdigest()

base_zip, old_manifest, patch_file, site, output = map(pathlib.Path, sys.argv[1:])
assert sha(base_zip.read_bytes()) == '6f54631b44e0c5852fd17d00ab102dabce661fa6c68298f0b8dc48d20385bc32'
assert sha(patch_file.read_bytes()) == '909922a85bf159e98d13f20534ae0ef02a53fb86b256948886151e5e59a241c4'
patch = json.loads(gzip.decompress(patch_file.read_bytes()))
assert patch['base_version']=='1.0.4' and patch['version']=='1.0.5'
assert patch['source_commit']=='e75154dd3534d462a4c726c7742d2360acd3b0b8'
rows = json.loads(old_manifest.read_text())
old = {r[0]:(r[1],r[2]) for r in rows}
assert len(old)==len(rows)==1699
assert set(patch['changes'])=={'index.html','skill33-motion-data.js','skill33-motion.js','skill35-motion-data.js','skill35-ultimate.js'}
assert all(name and not name.startswith('/') and '..' not in pathlib.PurePosixPath(name).parts and '\\' not in name for name in old)
site.mkdir(parents=True,exist_ok=False)
new={}
with zipfile.ZipFile(base_zip) as z:
    assert sorted(z.namelist())==sorted(old)
    for name in sorted(old):
        data=z.read(name)
        assert (len(data),sha(data))==tuple(old[name]),name
        if name in patch['changes']:
            r=patch['changes'][name]
            data=base64.b64decode(r['data'],validate=True)
            assert len(data)==r['size'] and sha(data)==r['sha256'],name
        new[name]=(len(data),sha(data))
        path=site/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
assert len(new)==patch['count']==1699
assert sum(v[0] for v in new.values())==patch['size']==261676551
manifest=json.dumps([(n,*v) for n,v in new.items()],separators=(',',':'),ensure_ascii=True).encode()
assert sha(manifest)==patch['manifest_sha256']=='907cfbb571c6f7ac71ccf141821c368d14d5016fc88e8f47fadccac4b3bb1c8c'
assert 'v1.0.5 江泽民动作体型校准' in (site/'index.html').read_text()
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for name in new:
        zi=zipfile.ZipInfo(name,date_time=(2027,1,1,0,0,0))
        zi.external_attr=0o100644<<16
        zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,(site/name).read_bytes(),compresslevel=5)
with zipfile.ZipFile(output) as z:
    assert sorted(z.namelist())==sorted(new)
    for name,value in new.items():
        data=z.read(name)
        assert (len(data),sha(data))==value,name
assert len(list(p for p in site.rglob('*') if p.is_file()))==1699
print('Verified exact approved 1.0.5 runtime: 1699 files, 261676551 bytes')
print('Manifest SHA-256',sha(manifest))
print('Archive SHA-256',sha(output.read_bytes()))
