"""Small immutable scientific batches with atomic, hash-checked publication."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone

from results_io import publish_directory, _atomic_write


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()


def dumps(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n'


def atomic_json(path, value):
    # Reuse the repository's Windows sharing-violation retry and preserve a
    # complete temporary file on persistent failure. Final batch directories
    # are still published once, never replaced.
    content=dumps(value)
    _atomic_write(Path(path),lambda stream:stream.write(content))


def seed_for(master, *identity):
    digest=hashlib.sha256(json.dumps([master,*identity],separators=(',',':')).encode()).digest()
    return int.from_bytes(digest[:16],'little')


class ScientificBatchStore:
    def __init__(self,root,limit=128*1024**2):
        self.root=Path(root);self.limit=int(limit)
        self.root.mkdir(parents=True,exist_ok=True)
        (self.root/'batches').mkdir(exist_ok=True)

    def bytes_used(self):
        return sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file())

    def read(self,key):
        path=self.root/'batches'/key
        if not path.exists():return None
        marker=json.loads((path/'complete.json').read_text(encoding='utf-8'))
        if marker['key']!=key or marker['status']!='complete':
            raise ValueError('Invalid finalized batch')
        if sha256(path/'data.json')!=marker['sha256']:
            raise ValueError('Finalized batch changed: '+key)
        return json.loads((path/'data.json').read_text(encoding='utf-8'))

    def publish(self,key,value):
        destination=self.root/'batches'/key
        if destination.exists():
            raise FileExistsError('Refusing to overwrite finalized batch: '+key)
        content=dumps(value)
        if self.bytes_used()+len(content.encode())+2048>self.limit:
            raise RuntimeError('Scientific output ceiling would be exceeded')
        pending=Path(tempfile.mkdtemp(prefix='.pending-'+key+'-',dir=self.root/'batches'))
        atomic_json(pending/'data.json',value)
        atomic_json(pending/'complete.json',dict(status='complete',key=key,
                    sha256=sha256(pending/'data.json'),
                    finalized_utc=datetime.now(timezone.utc).isoformat()))
        publish_directory(pending,destination)
        return destination
