"""Populate a dedicated, empty Windows venv from installed local distributions, offline.

Only files listed by distribution RECORDs are copied; the source environments
are never changed or added to sys.path in the resulting environment.
"""
import argparse
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import shutil

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def populate(destination,sources,report):
    destination=Path(destination).resolve();target=destination/'Lib/site-packages'
    if not (destination/'pyvenv.cfg').is_file():raise ValueError('Create the isolated venv first')
    catalog={}
    for source in sources:
        for distribution in metadata.distributions(path=[str(Path(source).resolve())]):
            catalog.setdefault(canonicalize_name(distribution.metadata['Name']),distribution)
    pending=['torch','torchvision','numpy','opencv-contrib-python','pandas','scikit-learn','pytest','packaging']
    selected={}
    while pending:
        name=canonicalize_name(pending.pop())
        if name in selected:continue
        if name not in catalog:raise ValueError('Missing local dependency: '+name)
        distribution=catalog[name];selected[name]=distribution
        for spec in distribution.requires or []:
            req=Requirement(spec)
            if req.marker and not req.marker.evaluate({'extra':''}):continue
            dependency=catalog.get(canonicalize_name(req.name))
            if dependency is None or not req.specifier.contains(dependency.version,prereleases=True):
                raise ValueError('Local dependency version unavailable: '+str(req))
            pending.append(req.name)
    evidence={}
    for name,distribution in sorted(selected.items()):
        source=Path(distribution.locate_file('')).resolve();copied=0
        record=next(p for p in distribution.files if str(p).endswith('.dist-info/RECORD'))
        record_path=Path(distribution.locate_file(record))
        record_sha=hashlib.sha256(record_path.read_bytes()).hexdigest()
        for relative in distribution.files:
            original=Path(distribution.locate_file(relative)).resolve()
            if not original.is_relative_to(source) or '__pycache__' in original.parts or original.suffix=='.pyc':continue
            if not original.is_file():continue
            path=target/original.relative_to(source)
            path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists():
                if path.read_bytes()!=original.read_bytes():raise ValueError('Conflicting package file: '+str(path))
            else:shutil.copy2(original,path)
            copied+=1
        evidence[name]={'version':distribution.version,'source_site_packages':str(source),'source_record_sha256':record_sha,'files_copied':copied}
        print(name,distribution.version,copied,flush=True)
    Path(report).write_text(json.dumps({'strategy':'independent physical file copies from local RECORDs; no source paths injected',
                                      'destination':str(destination),'packages':evidence},indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('destination');p.add_argument('sources',nargs='+');p.add_argument('--report',required=True)
    a=p.parse_args();populate(a.destination,a.sources,a.report)
