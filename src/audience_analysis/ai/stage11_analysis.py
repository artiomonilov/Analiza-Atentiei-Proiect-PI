"""Fresh train/validation experiments and descriptive diagnosis; never retunes on test."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .feature_engagement.training import load_features, metrics
from .feature_engagement.predictor import FeatureEngagementPredictor
from .tabular.dataset import sha256,write_json
from ..engine.engagement_features import FEATURES,VARIANTS


def constant_probabilities(label, count):
    p=np.zeros((count,4));p[:,label]=1.;return p


def median_level(y):
    """Lower sample median is an ordinal absolute-loss baseline, fitted on train only."""
    return int(np.sort(np.asarray(y,dtype=int))[(len(y)-1)//2])


def ordinal_probabilities(models, x):
    """Apply the saved cumulative heads with the same monotone projection used in evaluation."""
    if len(models)!=3:raise ValueError('Three ordered threshold heads required')
    q=np.minimum.accumulate(np.column_stack([m.predict_proba(x)[:,1] for m in models]),axis=1)
    return np.column_stack([1-q[:,0],q[:,0]-q[:,1],q[:,1]-q[:,2],q[:,2]])


def acceptance(model, majority, ordinal, support, participants, protocol):
    checks={"macro_f1":model["macro_f1"]>=majority["macro_f1"]+protocol["minimum_macro_f1_gain_over_majority"],
            "balanced_accuracy":model["balanced_accuracy"]>=majority["balanced_accuracy"]+protocol["minimum_balanced_accuracy_gain_over_majority"],
            "ordinal_mae":model["ordinal_mae"]<=ordinal["ordinal_mae"]-protocol["minimum_ordinal_mae_reduction_over_median"],
            "class_support":all(support.get(str(c),0)>=protocol["minimum_validation_samples_per_class"] for c in range(4)),
            "participants":participants>=protocol["minimum_validation_participants"]}
    return {"validation_gates":checks,"passes_validation_gates":all(checks.values()),"ready_for_live":False,
            "independent_confirmation":"required; previously consulted test cannot provide an untouched final confirmation"}


def diagnose(data, previous_package):
    """Descriptive test statistics only, explicitly part of already-seen-data diagnosis."""
    p=Path(previous_package);old=json.loads((p/'evaluation.json').read_text());m=json.loads((p/'manifest.json').read_text())
    summary={"scope":"descriptive diagnosis, includes already-consulted test; no new test scoring",
             "previous_evaluation_sha256":sha256(p/'evaluation.json'),"classes":m['classes'],"splits":{},
             "features":{},"feature_order_matches_estimator":None,"old_confusion":old['selected_test']['confusion_matrix']}
    predictor=FeatureEngagementPredictor(p,trusted_local=True)
    if predictor.pipeline is None:raise ValueError(predictor.reason)
    summary['feature_order_matches_estimator']=list(predictor.pipeline.feature_names_in_)==m['features']
    for split,frame in data.groupby('split'):
        eligible=frame[frame.status=='OK'];summary['splits'][split]={
            'all':len(frame),'eligible':len(eligible),'excluded':len(frame)-len(eligible),
            'class_counts':{str(c):int(n) for c,n in eligible.engagement.value_counts().sort_index().items()},
            'people':int(eligible.participant_id.nunique()),'status_counts':frame.status.value_counts().to_dict(),
            'face_coverage_quantiles':{str(k):float(v) for k,v in eligible.face_coverage.quantile([0,.1,.5,.9,1]).items()}}
    tr=data[(data.split=='train')&(data.status=='OK')]
    for c in FEATURES:
        entry={}
        for s,f in data[data.status=='OK'].groupby('split'):
            v=f[c];entry[s]={'missing':int(v.isna().sum()),'unique':int(v.nunique()),
                           'mean':None if v.dropna().empty else float(v.mean()),'std':None if v.dropna().empty else float(v.std(ddof=0)),
                           'min':None if v.dropna().empty else float(v.min()),'max':None if v.dropna().empty else float(v.max())}
        scale=float(tr[c].std(ddof=0))
        entry['train_near_constant']=bool(not np.isfinite(scale) or scale<1e-8)
        for s in ['validation','test']:
            entry[s+'_standardized_mean_shift']=None if scale<1e-8 or not np.isfinite(scale) else float(abs(entry[s]['mean']-entry['train']['mean'])/scale)
        summary['features'][c]=entry
    matrix=np.asarray(summary['old_confusion']);summary['old_prediction_counts']={str(c):int(n) for c,n in enumerate(matrix.sum(axis=0))}
    summary['old_ordinal_error_histogram']={str(d):int(sum(matrix[i,j] for i in range(4) for j in range(4) if abs(i-j)==d)) for d in range(4)}
    imp=predictor.pipeline.named_steps['impute'];scale=predictor.pipeline.named_steps['scale']
    x=tr.loc[:,m['features']]
    summary['imputer_fitted_on_train_medians']=bool(np.allclose(imp.statistics_,np.nanmedian(x.to_numpy(),axis=0)))
    summary['scaler_mean_matches_imputed_train']=bool(np.allclose(scale.mean_,imp.transform(x).mean(axis=0)))
    summary['aggregate_selected_feature_missing_train']=int(x.isna().sum().sum())
    summary['class_weights_inverse_frequency']={str(c):float(len(tr)/(4*n)) for c,n in tr.engagement.value_counts().sort_index().items()}
    return summary


def run(features, previous_package, protocol_path, output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    data=load_features(features);protocol=json.loads(Path(protocol_path).read_text())
    write_json(output/'protocol.json',protocol)
    write_json(output/'diagnosis.json',diagnose(data,previous_package))
    # Training and model evaluation below receive only these two partitions.
    train=data[(data.split=='train')&(data.status=='OK')]
    val=data[(data.split=='validation')&(data.status=='OK')]
    majority=int(train.engagement.value_counts().idxmax());median=median_level(train.engagement)
    result={'scope':'fresh train-validation-only; test was previously consulted and is not rescored',
            'feature_csv_sha256':sha256(features),'protocol_sha256':sha256(protocol_path),
            'train_n':len(train),'validation_n':len(val),'seed':protocol['seed'],'models':{}}
    for name,label in [('majority',majority),('ordinal_median',median)]:
        result['models'][name]={'constant_level':label,'validation':metrics(val.engagement,constant_probabilities(label,len(val)))}
    old=FeatureEngagementPredictor(previous_package,trusted_local=True)
    with threadpool_limits(limits=1):
        result['models']['frozen_previous_eyes_logistic']={'validation':metrics(val.engagement,old.pipeline.predict_proba(val.loc[:,old.manifest['features']]))}
        for subset in ['eyes','combined']:
            columns=list(VARIANTS[subset]);x=train.loc[:,columns];v=val.loc[:,columns]
            for weight in [None,'balanced']:
                for scaled in [False,True]:
                    name=f'{subset}_logistic_{weight or "unweighted"}_{"scaled" if scaled else "unscaled"}'
                    steps=[('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True))]
                    if scaled:steps.append(('scale',StandardScaler()))
                    steps.append(('classifier',LogisticRegression(C=1.,max_iter=3000,class_weight=weight,random_state=protocol['seed'])))
                    model=Pipeline(steps);start=time.perf_counter();model.fit(x,train.engagement)
                    result['models'][name]={'features':columns,'fit_seconds':time.perf_counter()-start,'validation':metrics(val.engagement,model.predict_proba(v))}
                    joblib.dump(model,output/(name+'.joblib'),compress=3)
            # Quality sensitivity is selected without consulting the test split.
            good=train.face_coverage>=.9
            for label,mask in [('all_train',np.ones(len(train),dtype=bool)),('high_coverage_train',good.to_numpy())]:
                model=Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)),
                                ('classifier',RandomForestClassifier(n_estimators=200,min_samples_leaf=2,n_jobs=1,random_state=protocol['seed']))])
                start=time.perf_counter();model.fit(x.loc[mask],train.engagement.loc[mask])
                name=f'{subset}_rf_unweighted_{label}'
                result['models'][name]={'features':columns,'train_n':int(mask.sum()),'fit_seconds':time.perf_counter()-start,'validation':metrics(val.engagement,model.predict_proba(v))}
                joblib.dump(model,output/(name+'.joblib'),compress=3)
            # Cumulative ordinal logistic: three P(y>k), projected to monotone probabilities.
            cumulative=[];start=time.perf_counter()
            for k in range(3):
                model=Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),('scale',StandardScaler()),
                                ('classifier',LogisticRegression(C=1.,max_iter=3000,random_state=protocol['seed']))])
                model.fit(x,(train.engagement>k).astype(int));cumulative.append(model)
            probability=ordinal_probabilities(cumulative,v)
            name=f'{subset}_ordinal_cumulative'
            joblib.dump({'models':cumulative,'features':columns,'classes':[0,1,2,3],
                         'projection':'minimum_accumulate'},output/(name+'.joblib'),compress=3)
            result['models'][name]={'features':columns,'validation':metrics(val.engagement,probability),'fit_seconds':time.perf_counter()-start,
                                                            'definition':'three train-fitted binary logistic models; monotone minimum projection'}
    support={str(c):int(n) for c,n in val.engagement.value_counts().items()}
    for name,item in result['models'].items():
        item['acceptance']=acceptance(item['validation'],result['models']['majority']['validation'],result['models']['ordinal_median']['validation'],support,val.participant_id.nunique(),protocol)
    write_json(output/'validation-comparison.json',result)
    write_json(output/'experiment-manifest.json',{
        'format':'stage11-geometry-offline-v1','version':'1.0.0','classes':[0,1,2,3],
        'label_meaning':'DAiSEE observed engagement: very low, low, high, very high; not validated cognitive attention',
        'input':'P2 feature-window-v1 columns in each model entry; not raw measurements.csv rows',
        'preprocessing_versions':sorted(data.preprocessing_version.unique().tolist()),
        'feature_csv_sha256':sha256(features),'previous_package_manifest_sha256':sha256(Path(previous_package)/'manifest.json'),
        'protocol_sha256':sha256(protocol_path),'source_sha256':sha256(__file__),
        'libraries':{n:version(n) for n in ['numpy','pandas','scikit-learn','joblib','threadpoolctl']},
        'live_enabled':False,'real_predictor_compatible':False,'validated_for_attention':False,
        'selection':'no candidate passed all validation gates; no production model selected',
        'test_role':'previously seen, no new scoring',
        'payload_sha256':{p.name:sha256(p) for p in sorted(output.iterdir()) if p.is_file()}})
    print(json.dumps({n:{k:round(v['validation'][k],6) for k in ['accuracy','balanced_accuracy','macro_f1','ordinal_mae']} for n,v in result['models'].items()},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('features');p.add_argument('previous_package');p.add_argument('protocol');p.add_argument('--out',required=True)
    a=p.parse_args();run(a.features,a.previous_package,a.protocol,a.out)
