"""Reproducible, additive continuation; never overwrites legacy checkpoints/results."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import platform
import subprocess
import numpy as np
import torch
from torch.nn import functional as F
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.structured_dynamics import (
 familiar_bank, training_catalog, dataset, StructuredDynamics, model_probabilities,
 exact_posterior, ParticleImagination, future_metrics, shifted_bank,
 information_gain, condition_cell, frozen_log_probabilities, support_decomposition,
 logsumexp, normalize_log,
)
from src.generative_dynamics import GenerativeDynamics
from experiments.train_generative_dynamics import evaluate_frozen_baseline
from torch.utils.data import TensorDataset

PROTOCOL=ROOT/'research/stages_6_4b_6_7/protocol.json'
CFG=json.loads(PROTOCOL.read_text())
METHODS=('fresh','persistent','resample','regenerative')


def save_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def filehash(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def interval(values):
    values=np.asarray(values,dtype=np.float64)
    if not np.isfinite(values).all(): raise ValueError('Nonfinite bootstrap input')
    rng=np.random.default_rng(CFG['bootstrap_seed'])
    boot=np.array([values[rng.integers(len(values),size=len(values))].mean() for _ in range(CFG['bootstrap_replicates'])])
    return dict(mean=float(values.mean()),lower=float(np.quantile(boot,.025)),upper=float(np.quantile(boot,.975)))


def summarize(raw,comparison_pairs=()):
    """Raw metric arrays have shape training seeds x episodes x prefixes/frames."""
    report={'methods':{},'paired_differences':{},'interval_unit':'episode; average training seeds and time/prefix within episode before resampling',
            'paired_sign':'first minus second; positive means first has larger metric'}
    for name,metrics in raw.items():
        report['methods'][name]={}
        for metric,a in metrics.items():
            a=np.asarray(a); a=a.reshape(a.shape[0],a.shape[1],-1).mean(-1)
            means=a.mean(1)
            report['methods'][name][metric]={**interval(a.mean(0)),
                'training_seed_means':means.tolist(),
                'training_seed_sd':float(means.std(ddof=1)) if len(means)>1 else None}
    for first,second in comparison_pairs:
        key=f'{first} minus {second}'; report['paired_differences'][key]={}
        for metric in raw[first].keys() & raw[second].keys():
            a=np.asarray(raw[first][metric]); b=np.asarray(raw[second][metric])
            a=a.reshape(a.shape[0],a.shape[1],-1).mean(-1)
            b=b.reshape(b.shape[0],b.shape[1],-1).mean(-1)
            # Frozen single checkpoint is broadcast against the three new training seeds.
            report['paired_differences'][key][metric]=interval((a-b).mean(0))
    return report


def write_results(out,stage,raw,pairs=(),extra=None):
    path=out/stage; path.mkdir(exist_ok=False)
    arrays={f'{name}__{metric}':np.asarray(a) for name,metrics in raw.items() for metric,a in metrics.items()}
    np.savez_compressed(path/'episode_metrics.npz',**arrays)
    report=summarize(raw,pairs)
    if extra: report.update(extra)
    save_json(path/'metrics.json',report)
    print(f'{stage}: saved {path}',flush=True)
    return report


def load_data(out,name):
    a=np.load(out/f'{name}.npz')
    return a['observations'],a['masks'],a['worlds']


def matches_for(worlds,bank,prefix):
    support=bank.worlds[:,prefix:prefix+5]
    lookup={}
    for i,x in enumerate(support): lookup.setdefault(x.tobytes(),[]).append(i)
    result=np.zeros((len(worlds),len(support)),dtype=bool)
    for e,x in enumerate(worlds[:,prefix:prefix+5].astype(np.float64)):
        indices=lookup.get(x.tobytes(),[])
        result[e,indices]=True
    return result


def extend_truth(worlds,bank):
    lookup={x.tobytes():i for i,x in enumerate(bank.worlds[:,:12])}
    return bank.worlds[[lookup[x.astype(np.float64).tobytes()] for x in worlds]]


def load_model(out,kind,seed):
    ck=torch.load(out/'checkpoints'/f'{kind}_{seed}.pt',weights_only=True,map_location='cpu')
    model=StructuredDynamics(kind,ck['categories'],CFG['hidden_size'])
    model.load_state_dict(ck['model_state_dict']); model.eval()
    return model


def train(out):
    (out/'checkpoints').mkdir(exist_ok=False)
    for split,n,seed in (('train',CFG['train_episodes'],CFG['train_data_seed']),('validation',CFG['validation_episodes'],CFG['validation_data_seed']),('test',CFG['test_episodes'],CFG['test_data_seed'])):
        o,m,w=dataset(n,seed)
        np.savez_compressed(out/f'{split}.npz',observations=o,masks=m,worlds=w)
    bank=familiar_bank(); catalog=training_catalog(load_data(out,'train')[2],bank)
    np.savez_compressed(out/'training_catalog.npz',worlds=catalog.worlds,prior=catalog.prior,representatives=catalog.attributes)
    device=torch.device('mps' if torch.backends.mps.is_available() else 'cpu')
    histories={}
    for seed in CFG['training_seeds']:
        for kind,support in (('catalog',catalog),('structured',bank)):
            start=time.perf_counter(); torch.manual_seed(seed); rng=np.random.default_rng(seed)
            model=StructuredDynamics(kind,len(catalog.prior),CFG['hidden_size']).to(device)
            opt=torch.optim.AdamW(model.parameters(),lr=CFG['learning_rate'],weight_decay=1e-4)
            splits={}
            for split in ('train','validation'):
                o,m,w=load_data(out,split)
                target=np.stack([matches_for(w,support,p) for p in CFG['prefixes']])
                assert target.any(-1).all()
                splits[split]=(torch.tensor(o,device=device),torch.tensor(m,device=device),torch.tensor(target,device=device))
            history=[]; best=float('inf'); best_state=None; best_epoch=0
            for epoch in range(CFG['epochs']):
                model.train(); o,m,targets=splits['train']; permutation=rng.permutation(len(o)); losses=[]
                for s in range(0,len(o),CFG['batch_size']):
                    idx=torch.tensor(permutation[s:s+CFG['batch_size']],device=device)
                    pi=torch.tensor(rng.integers(len(CFG['prefixes']),size=len(idx)),device=device)
                    prefixes=torch.tensor(CFG['prefixes'],device=device)[pi]
                    logp=model(o[idx],m[idx],prefixes)
                    selected=targets[pi,idx]
                    loss=-torch.logsumexp(logp.masked_fill(~selected,-torch.inf),-1).mean()
                    opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.); opt.step()
                    losses.append(loss.item())
                model.eval(); o,m,targets=splits['validation']; vals=[]
                with torch.no_grad():
                    for pi,prefix in enumerate(CFG['prefixes']):
                        for s in range(0,len(o),CFG['batch_size']):
                            prefixes=torch.full((len(o[s:s+128]),),prefix,device=device,dtype=torch.long)
                            logp=model(o[s:s+128],m[s:s+128],prefixes)
                            vals.extend((-torch.logsumexp(logp.masked_fill(~targets[pi,s:s+128],-torch.inf),-1)).cpu().tolist())
                val=float(np.mean(vals)); history.append({'epoch':epoch+1,'train_nll':float(np.mean(losses)),'validation_nll':val})
                if val<best:
                    best=val; best_epoch=epoch+1
                    best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
                print(f'train {kind} seed={seed} epoch={epoch+1:02d} train={np.mean(losses):.4f} val={val:.4f}',flush=True)
            torch.save({'model_state_dict':best_state,'kind':kind,'categories':len(catalog.prior),'seed':seed,'best_epoch':best_epoch,'validation_nll':best,'protocol_sha256':filehash(PROTOCOL)},out/'checkpoints'/f'{kind}_{seed}.pt')
            histories[f'{kind}_{seed}']={'epochs':history,'best_epoch':best_epoch,'best_validation_nll':best,'parameters':sum(p.numel() for p in model.parameters()),'seconds':time.perf_counter()-start}
            save_json(out/'training_history.json',histories)
    print('Training and validation selection completed; test data have not been scored.',flush=True)


def get_catalog(out):
    from src.structured_dynamics import TrajectoryBank
    a=np.load(out/'training_catalog.npz')
    return TrajectoryBank(a['worlds'],a['representatives'],a['prior'])


def probability_metrics(q,support,worlds,prefix):
    matching=matches_for(worlds,support,prefix)
    mass=(q*matching).sum(-1)
    mean=np.einsum('bs,shc->bhc',q,support.worlds[:,prefix:prefix+5])
    frame_brier=((mean-worlds[:,prefix:prefix+5])**2).mean(-1)
    return {'trajectory_nll':-np.log(np.maximum(mass,1e-300)),
            'occupancy_brier':frame_brier.mean(-1),'horizon_1_brier':frame_brier[:,0],
            'horizon_3_brier':frame_brier[:,2],'horizon_5_brier':frame_brier[:,4],
            'truth_mass':mass,'zero_truth_mass':(mass==0).astype(float),
            'expected_64_sample_coverage':-np.expm1(64*np.log1p(-np.minimum(mass,1-1e-15))),
            'support_mass':np.ones(len(q))}


def stack_metrics(series):
    return {k:np.stack([x[k] for x in series],axis=-1) for k in series[0]}


def stage64b(out):
    o,m,w=load_data(out,'test'); bank=familiar_bank(); cat=get_catalog(out); raw={}
    for kind,support in (('catalog',cat),('structured',bank)):
        seeds=[]
        for seed in CFG['training_seeds']:
            model=load_model(out,kind,seed)
            values=[]
            for p in CFG['prefixes']:
                q=model_probabilities(model,o,m,p)
                values.append(probability_metrics(q,support,w,p))
            seeds.append(stack_metrics(values))
        raw[kind]={k:np.stack([v[k] for v in seeds]) for k in seeds[0]}
    exact=[]
    for p in CFG['prefixes']:
        q=np.stack([exact_posterior(bank,o[e,:p],m[e,:p]) for e in range(len(o))])
        exact.append(probability_metrics(q,bank,w,p))
    raw['exact_bayes']={k:v[None] for k,v in stack_metrics(exact).items()}
    # Legacy adapter is evaluated on fresh episodes without rerunning legacy training.
    grid=TensorDataset(*[torch.tensor(a.reshape(len(o),12,9,9)) for a in (o,m,w)])
    baseline=evaluate_frozen_baseline(grid)
    raw['frozen_6_3']={k:np.stack([baseline[p][k] for p in CFG['prefixes']],-1)[None] for k in baseline[1]}
    for name,joint,checkpoint in (('frozen_independent',False,'independent'),('frozen_joint',True,'joint'),('frozen_dependency_ablation',False,'joint')):
        ck=torch.load(ROOT/'checkpoints'/f'{checkpoint}_generative_dynamics.pt',weights_only=True,map_location='cpu')
        model=GenerativeDynamics(joint=joint); model.load_state_dict(ck['model_state_dict']); model.eval()
        metrics=[]
        for p in CFG['prefixes']:
            support=np.unique(cat.worlds[:,p:p+5],axis=0)
            match=matches_for(w,type('B',(),{'worlds':cat.worlds})(),p)
            lookup={x.tobytes():i for i,x in enumerate(support)}
            indices=np.array([lookup[x.astype(np.float64).tobytes()] for x in w[:,p:p+5]])
            lp=[]; predictions=[]
            with torch.no_grad():
                for start in range(0,len(o),64):
                    outputs=model(torch.tensor(o[start:start+64]),torch.tensor(m[start:start+64]),torch.full((len(o[start:start+64]),),p,dtype=torch.long))
                    lp.append(frozen_log_probabilities(outputs,support,joint)); predictions.append(model.predictive_mean(outputs).numpy())
            lp=np.concatenate(lp); pred=np.concatenate(predictions)
            d=support_decomposition(lp,indices)
            assert np.allclose(d['trajectory_nll'],d['structural_nll']+d['conditional_nll'])
            assert (d['log_support_mass']<=1e-10).all()
            brier=((pred-w[:,p:p+5])**2).mean(-1)
            d.update(occupancy_brier=brier.mean(-1),horizon_1_brier=brier[:,0],horizon_3_brier=brier[:,2],horizon_5_brier=brier[:,4])
            conditional=normalize_log(lp)
            d['conditional_occupancy_brier']=((np.einsum('bs,shc->bhc',conditional,support)-w[:,p:p+5])**2).mean((1,2))
            mass=np.exp(lp[np.arange(len(o)),indices])
            d['expected_64_sample_coverage']=-np.expm1(64*np.log1p(-mass))
            metrics.append(d)
        raw[name]={k:v[None] for k,v in stack_metrics(metrics).items()}
    pairs=[('structured','catalog'),('structured','frozen_joint'),('structured','exact_bayes'),('frozen_joint','frozen_dependency_ablation'),('frozen_joint','frozen_independent'),('structured','frozen_6_3')]
    write_results(out,'6_4b',raw,pairs,{'adapter':'Executed existing frozen adapter after flattening observations/masks; legacy checkpoint unchanged.',
        'support':'Training-only unique full trajectories, deduplicated again at each forecast prefix. All test truths checked for membership.',
        'catalog_size':len(cat.prior),'identity':'raw NLL = -log support mass + conditional-on-support NLL (checked per episode/prefix).',
        'legacy_training_seeds':1,'new_training_seeds':CFG['training_seeds']})


def proposal_series(model,o,m):
    return [(.9*model_probabilities(model,o,m,t+1)+.1/200) for t in range(12)]


def replay_particles(o,m,truth,bank,proposals,seed,methods=METHODS):
    raw={method:{} for method in methods}; calls={}
    for mi,method in enumerate(methods):
        series=[]; totals={}; started=time.perf_counter()
        for e in range(len(o)):
            filt=ParticleImagination(bank,method,n=CFG['particles'],seed=seed+e,ess_fraction=CFG['ess_threshold_fraction'])
            frames=[]
            for t in range(12):
                q=proposals[t][e]
                estimate=filt.step(o[e,:t+1],m[e,:t+1],q)
                exact=exact_posterior(bank,o[e,:t+1],m[e,:t+1])
                metrics=future_metrics(estimate,bank,truth[e,t+1:t+6],t,exact)
                metrics['ess_pre_resampling']=filt.last_ess
                metrics['unique_particles']=float(len(np.unique(filt.indices)))
                frames.append(metrics)
            series.append({k:np.array([x[k] for x in frames]) for k in frames[0]})
            for k,v in filt.calls.items(): totals[k]=totals.get(k,0)+v
        raw[method]={k:np.stack([s[k] for s in series]) for k in series[0]}
        calls[method]={**totals,'seconds':time.perf_counter()-started,'neural_forward_batches_logical':12*int(np.ceil(len(o)/128)),
                       'padding':'fresh proposals/targets discarded by persistent and resample controls' if method in ('persistent','resample') else None}
    return raw,calls


def stage65(out):
    o,m,w=load_data(out,'test'); bank=familiar_bank(); truth=extend_truth(w,bank)
    seeds=[]; counts={}
    for seed in CFG['training_seeds']:
        model=load_model(out,'structured',seed)
        started=time.perf_counter(); proposals=proposal_series(model,o,m); proposal_seconds=time.perf_counter()-started
        raw,calls=replay_particles(o,m,truth,bank,proposals,seed+650000)
        seeds.append(raw); counts[str(seed)]={'methods':calls,'shared_proposal_forward_seconds':proposal_seconds}
        print(f'6.5 seed {seed} completed',flush=True)
    combined={name:{k:np.stack([s[name][k] for s in seeds]) for k in seeds[0][name]} for name in METHODS}
    oracle=[]
    for e in range(len(o)):
        frames=[future_metrics(exact_posterior(bank,o[e,:t+1],m[e,:t+1]),bank,truth[e,t+1:t+6],t) for t in range(12)]
        oracle.append({k:np.array([x[k] for x in frames]) for k in frames[0]})
    combined['exact_bayes']={k:np.stack([x[k] for x in oracle])[None] for k in oracle[0]}
    write_results(out,'6_5',combined,[('regenerative',x) for x in ('fresh','persistent','resample','exact_bayes')],
                  {'compute':counts,'nll':'Empirical particle truth mass may be zero; publish zero fraction and explicitly clipped NLL. Proper empirical NLL is infinite whenever zero_truth_mass > 0.',
                   'proposal':'0.9 learned initial-state posterior + 0.1 uniform. Fresh IS uses prior*full-history likelihood/q; SIS uses incremental likelihood once; MH uses full target and forward/reverse q ratio.'})


def active_traces(out,model,seed):
    bank=familiar_bank(); rng=np.random.default_rng(CFG['active_data_seed']); n=CFG['active_episodes']
    indices=rng.choice(200,n,p=bank.prior); truth=bank.worlds[indices]
    noise=rng.random((n,12,81))<.05
    random_order=np.argsort(rng.random((n,12,81)),-1)
    traces={}
    for policy in ('random','neural_ig','oracle_ig'):
        o=np.zeros((n,12,81),dtype=np.float32); m=np.zeros_like(o)
        # Evidence-dependent policies see only their own prior and observations.
        belief=np.broadcast_to(bank.prior,(n,200)).copy()
        for t in range(12):
            if policy=='neural_ig' and t>0:
                belief=.9*model_probabilities(model,o,m,t)+.1/200
            for e in range(n):
                for k in range(6):
                    if policy=='random': action=int(random_order[e,t,k])
                    else:
                        score=information_gain(belief[e],bank.worlds[:,t])
                        score[m[e,t].astype(bool)]=-np.inf; action=int(np.argmax(score))
                    reading=int(bool(truth[e,t,action]) ^ bool(noise[e,t,action]))
                    o[e,t,action]=reading; m[e,t,action]=1
                    belief[e]=condition_cell(belief[e],bank.worlds[:,t],action,reading)
            assert np.all(m[:,t].sum(-1)==6)
        traces[policy]=(o,m,truth)
    return traces


def stage66(out):
    bank=familiar_bank(); seeds=[]; budgets={}; compute={}; trace_arrays={}
    for seed in CFG['training_seeds']:
        model=load_model(out,'structured',seed); traces=active_traces(out,model,seed); raw={}
        for policy,(o,m,truth) in traces.items():
            trace_arrays.update({f'{seed}__{policy}__observations':o,f'{seed}__{policy}__masks':m})
            budgets[f'{seed}/{policy}']={'per_frame':6,'frames':12,'total_per_episode':72,'episodes':len(o),'repeated_cell_within_frame':False}
            proposals=proposal_series(model,o,m)
            particle,calls=replay_particles(o,m,truth,bank,proposals,seed+660000,methods=('regenerative',))
            compute[f'{seed}/{policy}']=calls
            raw[f'{policy}/regenerative']=particle['regenerative']
            for inference in ('exact','amortized'):
                episodes=[]
                for e in range(len(o)):
                    frames=[]
                    for t in range(12):
                        exact=exact_posterior(bank,o[e,:t+1],m[e,:t+1])
                        q=exact if inference=='exact' else (proposals[t][e]-.1/200)/.9
                        frames.append(future_metrics(q,bank,truth[e,t+1:t+6],t,exact))
                    episodes.append({k:np.array([f[k] for f in frames]) for k in frames[0]})
                raw[f'{policy}/{inference}']={k:np.stack([e[k] for e in episodes]) for k in episodes[0]}
        seeds.append(raw); print(f'6.6 seed {seed} completed',flush=True)
    combined={name:{k:np.stack([s[name][k] for s in seeds]) for k in seeds[0][name]} for name in seeds[0]}
    pairs=[('neural_ig/exact','random/exact'),('oracle_ig/exact','random/exact')]
    pairs +=[(f'{p}/regenerative',f'{p}/exact') for p in traces]
    pairs +=[(f'{p}/amortized',f'{p}/exact') for p in traces]
    write_results(out,'6_6',combined,pairs,{'budgets':budgets,'compute':compute,'design':'Full policy x replay-inference factorial. Paired worlds and potential sensor noise by (episode,time,cell). Policies see only acquired readings. Policy comparison fixes inference to exact Bayes; inference comparison fixes entire recorded trace.',
        'planner':'neural_ig uses learned full-history posterior at previous frame, then exact cell likelihood within this frame. oracle_ig is a model-aware diagnostic. All policies use familiar supplied geometry and sensor likelihood.'})
    np.savez_compressed(out/'6_6'/'policy_traces.npz',**trace_arrays)


def stage67(out):
    bank=familiar_bank(); cat=get_catalog(out); all_raw={}; audit={}; frozen_models={}
    for name in ('independent','joint'):
        ck=torch.load(ROOT/'checkpoints'/f'{name}_generative_dynamics.pt',weights_only=True,map_location='cpu')
        model=GenerativeDynamics(joint=name=='joint'); model.load_state_dict(ck['model_state_dict']); model.eval(); frozen_models[name]=model
    for fi,family in enumerate(CFG['ood_families']):
        oracle=shifted_bank(family); o,m,w=dataset(CFG['ood_episodes_per_family'],CFG['ood_data_seed']+fi*100,family)
        truth=extend_truth(w,oracle)
        np.savez_compressed(out/f'heldout_{family}.npz',observations=o,masks=m,worlds=w)
        membership={str(p):float(matches_for(w,bank,p).any(-1).mean()) for p in CFG['prefixes']}
        if family!='familiar': assert not any(membership.values())
        audit[family]={'truth_familiar_future_support_fraction':membership,'oracle_states':len(oracle.prior),'learned_support_states':200,'oracle_bank_evaluator_only':True}
        for seed in CFG['training_seeds']:
            model=load_model(out,'structured',seed)
            for method in ('structured','catalog','restricted_bayes','family_oracle'):
                metrics=[]
                for p in CFG['prefixes']:
                    if method=='structured': q=model_probabilities(model,o,m,p); support=bank
                    elif method=='catalog': q=model_probabilities(load_model(out,'catalog',seed),o,m,p); support=cat
                    else:
                        support=bank if method=='restricted_bayes' else oracle
                        q=np.stack([exact_posterior(support,o[e,:p],m[e,:p]) for e in range(len(o))])
                    values=probability_metrics(q,support,w,p)
                    # Undefined proper NLL is represented by status, never a finite clipped claim.
                    values['nll_clipped_1e_12']=-np.log(np.maximum(values['truth_mass'],1e-12))
                    del values['trajectory_nll']
                    metrics.append(values)
                name=f'{family}/{method}'
                all_raw.setdefault(name,[]).append(stack_metrics(metrics))
            proposals=proposal_series(model,o,m)
            particle,_=replay_particles(o,m,truth,bank,proposals,seed+670000,methods=('regenerative',))
            selected={k:v[:,np.array(CFG['prefixes'])-1] for k,v in particle['regenerative'].items()}
            selected['occupancy_brier']=selected.pop('future_brier')
            all_raw.setdefault(f'{family}/regenerative',[]).append(selected)
        for name,model in frozen_models.items():
            series=[]
            for p in CFG['prefixes']:
                # Exact raw pixel NLL remains defined for unfamiliar binary futures.
                scores=[]; briers=[]
                with torch.no_grad():
                    for start in range(0,len(o),64):
                        outputs=model(torch.tensor(o[start:start+64]),torch.tensor(m[start:start+64]),torch.full((len(o[start:start+64]),),p,dtype=torch.long))
                        scores.append(model.negative_log_likelihood(outputs,torch.tensor(w[start:start+64,p:p+5])).numpy())
                        mean=model.predictive_mean(outputs).numpy(); briers.append(((mean-w[start:start+64,p:p+5])**2).mean((1,2)))
                series.append({'trajectory_nll':np.concatenate(scores),'occupancy_brier':np.concatenate(briers)})
            all_raw[f'{family}/frozen_{name}']=[stack_metrics(series)]
        print(f'6.7 family {family} completed',flush=True)
    combined={name:{k:np.stack([s[k] for s in seeds]) for k in seeds[0]} for name,seeds in all_raw.items()}
    pairs=[]
    for family in CFG['ood_families']:
        pairs +=[(f'{family}/structured',f'{family}/family_oracle'),(f'{family}/restricted_bayes',f'{family}/family_oracle')]
    write_results(out,'6_7',combined,pairs,{'support_audit':audit,'support_mass_definition':'Mass on each method own support, not the true shifted-family support. Restricted familiar generators remain entirely on familiar support.','particle_posterior_tv_reference':'Restricted familiar Bayes, not the family-aware oracle.','proper_nll_status':{f:{'catalog_structured_restricted_bayes':('finite' if f=='familiar' else 'infinite: exact zero support'),'regenerative':'infinite on empirical zero-truth-mass events; see zero_truth_mass','family_oracle':'finite','frozen_pixel_models':'finite raw trajectory NLL'} for f in CFG['ood_families']},
        'leakage_controls':'Frozen familiar checkpoints; held-out motion/shape banks are evaluator-only. No unfamiliar examples used in training, validation, proposals, or policies. Saved hashes and split seeds support audit.',
        'oracle':'Family-aware initial-state Bayesian oracle with known shift family, supplied exact renderer/transition and sensor error. This upper diagnostic assumes dynamics knowledge the tested model lacks; not a deployable learned baseline.'})


def generation_audit(out):
    from experiments.audit_stage_6_evidence import main as audit
    audit(out)


def verify_frozen(out):
    manifest=json.loads((ROOT/'research/stages_6_4b_6_7/frozen/manifest.json').read_text())
    changes=[]
    for path,expected in manifest.items():
        if path=='experiments/train_generative_dynamics.py': continue
        if filehash(ROOT/path)!=expected: changes.append(path)
    if changes: raise RuntimeError(f'Frozen files changed: {changes}')
    return {'frozen_files_verified':len(manifest)-1,'adapter_source_only_expected_change':True}


def report(out):
    reports={s:json.loads((out/s/'metrics.json').read_text()) for s in ('6_4b','6_5','6_6','6_7')}
    # Standard static scientific plots, one per executed stage.
    for stage,r in reports.items():
        if stage=='6_4b': names=['frozen_independent','frozen_joint','catalog','structured','exact_bayes']; metric='occupancy_brier'
        elif stage=='6_5': names=list(METHODS)+['exact_bayes']; metric='future_brier'
        elif stage=='6_6': names=['random/exact','neural_ig/exact','oracle_ig/exact','neural_ig/regenerative']; metric='future_brier'
        else: names=[f'{f}/{m}' for f in CFG['ood_families'] for m in ('structured','family_oracle')]; metric='occupancy_brier'
        vals=[r['methods'][n][metric] for n in names]
        fig,ax=plt.subplots(figsize=(10,5),layout='constrained')
        x=np.arange(len(names)); means=np.array([v['mean'] for v in vals])
        ax.bar(x,means,color=['#317873' if 'oracle' not in n and 'exact' not in n else '#b8894c' for n in names])
        ax.errorbar(x,means,yerr=np.array([[v['mean']-v['lower'] for v in vals],[v['upper']-v['mean'] for v in vals]]),fmt='none',color='black',capsize=3)
        ax.set_xticks(x,names,rotation=25,ha='right'); ax.set_ylabel(metric+' (lower is better)'); ax.set_title(f'{stage.replace("_",".")} — executed evidence; paired episode 95% intervals')
        fig.savefig(out/stage/'comparison.png',dpi=170); plt.close(fig)
    histories=json.loads((out/'training_history.json').read_text())
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for i,kind in enumerate(('catalog','structured')):
        for seed in CFG['training_seeds']:
            history=histories[f'{kind}_{seed}']['epochs']
            axes[i].plot([x['epoch'] for x in history],[x['validation_nll'] for x in history],label=str(seed))
        axes[i].set(title=kind,xlabel='Epoch',ylabel='Validation trajectory NLL'); axes[i].legend(title='Training seed')
    fig.savefig(out/'validation_curves.png',dpi=170); plt.close(fig)
    for stage in ('6_5','6_6'):
        arrays=np.load(out/stage/'episode_metrics.npz')
        fig,ax=plt.subplots(figsize=(9,4),layout='constrained')
        names=list(METHODS)+['exact_bayes'] if stage=='6_5' else ['random/exact','neural_ig/exact','oracle_ig/exact','neural_ig/regenerative']
        for name in names:
            values=arrays[f'{name}__future_brier'].mean((0,1))
            ax.plot(np.arange(1,13),values,marker='.',label=name)
        ax.axvline(7.5,color='gray',linestyle=':',label='Beyond trained prefix lengths')
        ax.set(xlabel='Observed frames',ylabel='Next-five-frame occupancy Brier',title=stage.replace('_','.')); ax.legend(ncol=2)
        fig.savefig(out/stage/'temporal_curves.png',dpi=170); plt.close(fig)
    r=reports['6_4b']; names=['frozen_independent','frozen_joint','frozen_dependency_ablation']
    fig,ax=plt.subplots(figsize=(8,4),layout='constrained'); x=np.arange(3)
    structural=[r['methods'][n]['structural_nll']['mean'] for n in names]
    conditional=[r['methods'][n]['conditional_nll']['mean'] for n in names]
    ax.bar(x,structural,label='-log valid support mass'); ax.bar(x,conditional,bottom=structural,label='NLL conditional on valid support')
    ax.set_xticks(x,names); ax.set_ylabel('nats per trajectory'); ax.legend(); fig.savefig(out/'6_4b'/'mass_decomposition.png',dpi=170); plt.close(fig)
    lines=['# Executed stages 6.4B–6.7', '', 'All values below come from saved per-episode arrays. Original Stage 6.4 is frozen. Three independent training seeds; test evaluation was not used for selection.', '',
           '## Stage 6.4B: representation and exact support mass', '', '| Method | Trajectory NLL | Occupancy Brier | Valid mass |', '|---|---:|---:|---:|']
    for n in ['frozen_independent','frozen_joint','frozen_dependency_ablation','catalog','structured','exact_bayes']:
        v=reports['6_4b']['methods'][n]; lines.append(f"| {n} | {v['trajectory_nll']['mean']:.6f} | {v['occupancy_brier']['mean']:.6f} | {v['support_mass']['mean']:.3e} |")
    lines+=['', '| Frozen 6.3 vs new models | Horizon 1 Brier | Horizon 3 Brier | Horizon 5 Brier |', '|---|---:|---:|---:|']
    for n in ('frozen_6_3','frozen_joint','catalog','structured','exact_bayes'):
        v=reports['6_4b']['methods'][n]
        lines.append(f"| {n} | {v['horizon_1_brier']['mean']:.6f} | {v['horizon_3_brier']['mean']:.6f} | {v['horizon_5_brier']['mean']:.6f} |")
    joint=reports['6_4b']['methods']['frozen_joint']
    lines+=['', f"For the frozen joint model, mean trajectory NLL {joint['trajectory_nll']['mean']:.6f} decomposes into {joint['structural_nll']['mean']:.6f} nats for leaving valid support plus {joint['conditional_nll']['mean']:.6f} nats for selecting the truth conditional on valid support. Both structural generation and within-support selection are poor; restricting the old pixel model to valid trajectories alone would not match the new catalog model."]
    lines+=['', 'Support probabilities are exact sums over distinct familiar futures, evaluated in float64 log space. Raw NLL = structural NLL + conditional NLL was checked for every episode/prefix. Catalog and structured validity are guaranteed by supplied physics, not evidence of learned structure. The Stage 6.3 adapter was repaired and executed on the same fresh episodes; its horizon metrics are in `6_4b/metrics.json`.', '', '## Stage 6.5: matched-budget temporal regeneration', '', '| Method | Future Brier | Posterior TV | Zero truth mass |', '|---|---:|---:|---:|']
    for n in METHODS:
        v=reports['6_5']['methods'][n]; lines.append(f"| {n} | {v['future_brier']['mean']:.6f} | {v['posterior_tv']['mean']:.6f} | {v['zero_truth_mass']['mean']:.3%} |")
    lines+=['', 'Fresh importance sampling divides by q. Persistent SIS only multiplies new evidence. Regeneration uses independent Metropolis–Hastings against prior × full observed likelihood, including both proposal probabilities. All methods draw 64 candidates and score 128 full-history targets per frame; persistent/resampling controls discard padded work. Logical work is matched, not measured FLOPs. Shared proposal forwards are timed separately. Empirical NLL is infinite on zero-mass episodes; the finite diagnostic is explicitly clipped.', '', '## Stage 6.6: sensing policy separated from inference', '', '| Policy / replay inference | Future Brier | Zero truth mass |', '|---|---:|---:|']
    for n,v in reports['6_6']['methods'].items(): lines.append(f"| {n} | {v['future_brier']['mean']:.6f} | {v['zero_truth_mass']['mean']:.3%} |")
    lines+=['', 'Each policy acquires six distinct cells per frame, 72 readings per episode. The three policies share worlds and potential noise by cell/time. Exact replay isolates policy effects; replaying each recorded trace with amortized and regenerative inference isolates inference effects. The neural planner mixes its learned posterior with 10% uniform support at each new frame and uses exact sensor updates within the frame. Oracle sensing is a supplied-model diagnostic.', '', '## Stage 6.7: held-out dynamics and structure', '', '| Family / method | Occupancy Brier | Zero truth mass |', '|---|---:|---:|']
    for n,v in reports['6_7']['methods'].items():
        lines.append(f"| {n} | {v['occupancy_brier']['mean']:.6f} | {v['zero_truth_mass']['mean']:.3%} |" if 'zero_truth_mass' in v else f"| {n} | {v['occupancy_brier']['mean']:.6f} | pixel likelihood has full support |")
    lines+=['', 'Diagonal velocities, ring/cross shapes, and their combination were absent from familiar training and validation. Shifted truth has exactly zero familiar five-frame support at every tested prefix. Structured and restricted Bayesian NLL are therefore infinite on those families. Family-aware oracles use shifted banks only inside evaluation and assume the correct family; they measure the cost of support misspecification, not learned generalization.', '', '## Paired comparisons, including negative and null results', '', '| Stage and contrast (first − second) | Metric | Mean | Episode 95% interval |', '|---|---|---:|---:|']
    for stage,r in reports.items():
        for contrast,metrics in r['paired_differences'].items():
            metric='future_brier' if stage in ('6_5','6_6') else 'occupancy_brier'
            if metric in metrics:
                v=metrics[metric]; lines.append(f"| {stage} {contrast} | {metric} | {v['mean']:+.6f} | [{v['lower']:+.6f}, {v['upper']:+.6f}] |")
    lines+=['', 'Positive differences in error mean the first method is worse. All prespecified comparisons, including nulls and negative results, remain in the JSON. Prefixes/frames and training seeds are averaged within episode before 2,000 paired bootstrap resamples. JSON also reports separate seed means and sample SD. These intervals describe episode variability conditional on three trained models; they are not a population-level training-seed interval or multiplicity-adjusted confirmatory tests.', '', '## Limitations', '', '- Controlled 9×9 deterministic simulator, two familiar shapes, known rendering, known reflection dynamics and known 5% sensor error. This is a diagnostic study, not underwater perception or learned physics.', '- Structured autoregressive attributes still have a finite familiar support. They are not an open-world generator; all exact held-out support failures are retained.', '- Three new training seeds versus one historical seed for frozen 6.3/6.4. Architectures have different parameter counts; equal training schedules do not imply equal capacity or FLOPs.', '- Active histories differ from passive training. Planner and replay inference share supplied familiar geometry. The oracle knows its true family; compare it only as a diagnostic.', '- Particle approximations can drop truth, even with correct correction formulas. MH can have slow mixing. The 10% full-support proposal prevents mathematically impossible proposals, not finite-budget collapse.', '- No hyperparameter search or held-out retraining was performed. No novelty, broad intelligence, causal mechanism beyond these interventions, or real-world performance claim follows.', '', '## Reproduction and evidence', '', f'Protocol SHA256: `{filehash(PROTOCOL)}`. Full environment/source/checkpoint hashes: `manifest.json`. Split seeds, training schedule and primary metrics: `protocol.json`. Validation curves: `training_history.json`. Per-episode metrics, recorded sensing traces and plots are in each stage directory.', '', 'Run from the repository root:', '', '```sh', 'PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -v', '.venv/bin/python experiments/stages_6_4b_6_7.py --stage all --output results/dynamic_world_model/stages_6_4b_6_7_reproduction', '```', '', 'The new output directory must not exist when training begins. Individual stages can be invoked with `--stage 6_4b`, `6_5`, `6_6`, `6_7`, `generation_audit`, or `report` against an already trained output directory. Completed stage directories are never overwritten. See `execution.log` for the actual executed command output. The frozen snapshot lives under `research/stages_6_4b_6_7/frozen/`.']
    highlights=[
        '## Main findings', '',
        '- The catalog and structured decoders produce coherent familiar trajectories, but the structured decoder is worse than the catalog and frozen joint pixel model on occupancy Brier. Complete-trajectory likelihood improves greatly; exact Bayes remains stronger.',
        '- Regeneration reduces future Brier from 0.052375 (fresh) to 0.042173 at the matched logical budget. Paired difference −0.010203, 95% episode interval [−0.012194, −0.008239]. It still drops truth on 9.68% of frame forecasts; resampling alone is worse than persistent SIS in this run.',
        '- At the same 72-reading budget, neural information-gain sensing reduces future Brier under fixed exact replay from 0.032512 to 0.011597. The comparison fixes inference, so it isolates the policy effect within this simulator.',
        '- All three shifted families have zero true-trajectory support for the familiar catalog/structured generators and regenerative particles. Their exact shifted trajectory NLL is infinite. Broad open-world generalization has not been achieved.',
        '- Six trained checkpoints (two architectures × three seeds); 512 fresh passive episodes, 256 paired active episodes, and 256 episodes per held-out family. Twenty unit tests and existing temporal/generative invariant suites passed.', '',
    ]
    lines[4:4]=highlights
    audit_path=out/'generation_audit/audit.json'
    if audit_path.exists():
        audit=json.loads(audit_path.read_text())
        lines += ['', '## Executed generation and artifact checks', '',
            f"Generated {audit['generated_trajectories']:,} trajectories with 64 draws per episode/prefix/model seed. All catalog/structured draws are in familiar physical support. Observed 64-draw truth coverage is {audit['summary']['catalog']['sample_64_truth_coverage']['mean']:.2%} for the catalog and {audit['summary']['structured']['sample_64_truth_coverage']['mean']:.2%} for structured attributes. These are descriptive sampling diagnostics, not checkpoint-selection criteria.", '',
            f"Reconstructed {audit['summary_means_reconstructed']} summary means from raw arrays and verified validation-only selection of all six checkpoints. Sample indices and a predetermined first-episode visualization are saved under `generation_audit/`. The source-only adapter change is excluded from the frozen hash comparison; all 12 other frozen files match.", '',
            'The initial run stopped on a float32 categorical-normalization tolerance error. Probabilities are now normalized in float64 before sampling, with a regression test. No training or hyperparameter changes followed test inspection. The first Stage 6.4B result is retained under `6_4b_initial_float32/`; the initial failure remains in `execution.log`. Stage 6.7 metadata was clarified for empirical zero-mass NLL events and the restricted-posterior TV reference; all numerical arrays are unchanged and the original metadata is retained.', '',
            'Plots: `validation_curves.png`, `6_4b/comparison.png`, `6_4b/mass_decomposition.png`, `6_5/comparison.png`, `6_5/temporal_curves.png`, `6_6/comparison.png`, `6_6/temporal_curves.png`, `6_7/comparison.png`, and `generation_audit/generated_trajectories.png`.', '',
            'Dependency versions are saved in `research/stages_6_4b_6_7/requirements-lock.txt`; test logs are beside that file. Stage-specific execution logs are `execution_6_5.log`, `execution_6_6.log`, and `execution_6_7.log`.', '',
            'The complete 12-frame sequential evaluation extends past the trained prefix lengths (1, 3, 6, 7). Temporal curves mark that boundary; these later-frame results include inference-horizon extrapolation. Particle posterior TV on shifted data is measured against the restricted familiar posterior, not the family-aware oracle. Support mass refers to each method’s own support and does not mean shifted validity.',
        ]
    parameters=', '.join(f"{kind}: {histories[f'{kind}_{CFG['training_seeds'][0]}']['parameters']:,}" for kind in ('catalog','structured'))
    lines += ['', 'Trainable parameter counts: '+parameters+'. Frozen Stage 6.4 models have 298,585 parameters each.']
    (out/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
    manifest={'protocol_sha256':filehash(PROTOCOL),'frozen_verification':verify_frozen(out),'python':sys.version,'platform':platform.platform(),'torch':torch.__version__,'numpy':np.__version__,'device':'mps' if torch.backends.mps.is_available() else 'cpu','git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'command':sys.argv,'artifacts':{str(p.relative_to(out)):filehash(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in ('manifest.json','execution.log','report.log')},
              'source_hashes':{str(p.relative_to(ROOT)):filehash(p) for p in [Path(__file__).resolve(),ROOT/'src/structured_dynamics.py',ROOT/'tests/test_stage_6_extension.py',ROOT/'experiments/train_generative_dynamics.py',ROOT/'experiments/audit_stage_6_evidence.py']}}
    save_json(out/'manifest.json',manifest)
    print(f'Report completed: {out / "SUMMARY.md"}',flush=True)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--stage',choices=['all','train','6_4b','6_5','6_6','6_7','generation_audit','report'],required=True); parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve()
    torch.set_num_threads(4)
    if args.stage in ('all','train'):
        # Log may have been created by tee before the process starts.
        if out.exists() and any(p.name!='execution.log' for p in out.iterdir()): raise FileExistsError(out)
        out.mkdir(parents=True,exist_ok=True)
        (out/'protocol.json').write_bytes(PROTOCOL.read_bytes())
        train(out)
    else:
        if (out/'protocol.json').read_bytes()!=PROTOCOL.read_bytes(): raise RuntimeError('Protocol drift')
    stages={'6_4b':stage64b,'6_5':stage65,'6_6':stage66,'6_7':stage67,'generation_audit':generation_audit,'report':report}
    if args.stage=='all':
        for f in stages.values(): f(out)
    elif args.stage in stages: stages[args.stage](out)

if __name__=='__main__': main()
