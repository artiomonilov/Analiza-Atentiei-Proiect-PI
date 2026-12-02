"""Verify trusted local stage-11 payloads and re-score validation only."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np

from audience_analysis.ai.feature_engagement.training import load_features,metrics
from audience_analysis.ai.stage11_analysis import ordinal_probabilities
from audience_analysis.video.daisee import sha256,write_json


def verify(directory,features,output,*,trusted_local=False):
    if not trusted_local:raise ValueError('Explicit trusted-local authorization required before joblib loading')
    directory=Path(directory);output=Path(output)
    if output.exists():raise FileExistsError(output)
    manifest=json.loads((directory/'experiment-manifest.json').read_text())
    if manifest['format']!='stage11-geometry-offline-v1' or manifest['live_enabled'] is not False:
        raise ValueError('Unsupported experiment manifest')
    for name,digest in manifest['payload_sha256'].items():
        path=(directory/name).resolve()
        if not path.is_relative_to(directory.resolve()) or sha256(path)!=digest:raise ValueError('Payload changed: '+name)
    if sha256(features)!=manifest['feature_csv_sha256']:raise ValueError('Feature dataset changed')
    data=load_features(features);validation=data[(data.split=='validation')&(data.status=='OK')]
    comparison=json.loads((directory/'validation-comparison.json').read_text());checked={}
    for path in sorted(directory.glob('*.joblib')):
        spec=comparison['models'][path.stem];x=validation.loc[:,spec['features']]
        model=joblib.load(path)
        if isinstance(model,dict):
            if model['classes']!=[0,1,2,3] or model['features']!=spec['features']:raise ValueError('Ordinal mapping/order changed')
            p=ordinal_probabilities(model['models'],x)
        else:
            if list(model.classes_)!=[0,1,2,3] or list(model.feature_names_in_)!=spec['features']:raise ValueError('Mapping/order changed')
            p=model.predict_proba(x)
        actual=metrics(validation.engagement,p)
        if actual!=spec['validation']:raise ValueError('Serialized model no longer reproduces metrics: '+path.name)
        checked[path.name]={'validation_metrics_exact_match':True,'sha256':sha256(path)}
    if len(checked)!=14:raise ValueError('Expected fourteen trained geometry variants')
    report={'format':'stage11-reproduction-v1','models_verified':checked,'validation_n':len(validation),
            'test_rescored':False,'feature_csv_sha256':sha256(features),'manifest_sha256':sha256(directory/'experiment-manifest.json')}
    write_json(output,report);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results');p.add_argument('features');p.add_argument('--out',required=True)
    p.add_argument('--trusted-local',action='store_true');a=p.parse_args()
    report=verify(a.results,a.features,a.out,trusted_local=a.trusted_local)
    print(json.dumps({'verified_models':len(report['models_verified']),'validation_n':report['validation_n'],'test_rescored':False}))
