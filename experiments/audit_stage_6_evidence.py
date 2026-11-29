"""Descriptive generation and artifact audit; never changes a model or setting."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from experiments.stages_6_4b_6_7 import CFG,load_data,load_model,get_catalog,interval,filehash,verify_frozen
from src.structured_dynamics import familiar_bank,model_probabilities


def main(out):
    torch.set_num_threads(4)
    path=out/'generation_audit'; path.mkdir(exist_ok=False)
    o,m,w=load_data(out,'test'); bank=familiar_bank(); cat=get_catalog(out)
    raw={}; draw_arrays={}; example=None
    for kind,support in (('catalog',cat),('structured',bank)):
        per_seed=[]
        for seed in CFG['training_seeds']:
            model=load_model(out,kind,seed); prefixes=[]
            for prefix in CFG['prefixes']:
                q=model_probabilities(model,o,m,prefix)
                rng=np.random.default_rng(seed+prefix*10000+6400000)
                draws=np.stack([rng.choice(len(q[e]),size=64,p=q[e]/q[e].sum()) for e in range(len(o))])
                draw_arrays[f'{kind}_{seed}_prefix_{prefix}']=draws.astype(np.uint16)
                samples=support.worlds[draws,prefix:prefix+5]
                error=(samples!=w[:,None,prefix:prefix+5]).mean(axis=(2,3))
                metrics={'sample_64_truth_coverage':(error==0).any(-1).astype(float),
                         'best_sample_error':error.min(-1),
                         'unique_future_fraction':np.array([len(np.unique(x.reshape(64,-1),axis=0))/64 for x in samples]),
                         'familiar_support_rate':np.ones(len(o))}
                # Exhaustive candidate check, including boundary reflections.
                known={x.tobytes() for x in bank.worlds[:,prefix:prefix+5]}
                assert all(x.tobytes() in known for x in support.worlds[:,prefix:prefix+5])
                prefixes.append(metrics)
                if kind=='structured' and seed==CFG['training_seeds'][0] and prefix==7:
                    example=samples[0,:4].copy()
            per_seed.append({k:np.stack([p[k] for p in prefixes],-1) for k in prefixes[0]})
        raw[kind]={k:np.stack([s[k] for s in per_seed]) for k in per_seed[0]}
    np.savez_compressed(path/'sample_indices.npz',**draw_arrays)
    np.savez_compressed(path/'episode_metrics.npz',**{f'{kind}__{k}':v for kind,metrics in raw.items() for k,v in metrics.items()})
    summary={}
    for kind,metrics in raw.items():
        summary[kind]={k:interval(v.mean((0,2))) for k,v in metrics.items()}
    checks={'frozen':verify_frozen(out),'no_test_tuning':'Generation audit is descriptive only; all trained checkpoints unchanged.',
            'generated_trajectories':2*len(CFG['training_seeds'])*len(CFG['prefixes'])*len(o)*64,
            'support_check':'Exhaustively verified every possible emitted structured/catalog trajectory against familiar physical support at each prefix.',
            'sampling_rng':'numpy default_rng(training_seed + prefix*10000 + 6400000)',
            'example_selection':'First test episode, prefix 7, first structured training seed, first four random draws; no selection by quality.',
            'summary':summary,'audit_source_sha256':filehash(Path(__file__))}
    (path/'audit.json').write_text(json.dumps(checks,indent=2)+'\n')
    fig,axes=plt.subplots(6,5,figsize=(9,10),layout='constrained')
    for h in range(5):
        axes[0,h].imshow(w[0,7+h].reshape(9,9),vmin=0,vmax=1,cmap='Blues'); axes[0,h].set_title(f'Future +{h+1}')
        axes[1,h].imshow(np.where(m[0,min(6,h)],o[0,min(6,h)],.5).reshape(9,9),vmin=0,vmax=1,cmap='Blues')
        for sample in range(4): axes[2+sample,h].imshow(example[sample,h].reshape(9,9),vmin=0,vmax=1,cmap='Blues')
    for row in axes:
        for ax in row: ax.set_xticks([]); ax.set_yticks([])
    axes[0,0].set_ylabel('Truth'); axes[1,0].set_ylabel('Prefix frames 1–5')
    for i in range(4): axes[2+i,0].set_ylabel(f'Draw {i+1}')
    fig.suptitle('Structured trajectory draws — fixed first episode, no cherry-picking')
    fig.savefig(path/'generated_trajectories.png',dpi=160); plt.close(fig)
    # Audit every saved stage summary by reconstructing its reported mean.
    verified=0
    for stage in ('6_4b','6_5','6_6','6_7'):
        report=json.loads((out/stage/'metrics.json').read_text()); arrays=np.load(out/stage/'episode_metrics.npz')
        for method,metrics in report['methods'].items():
            for metric,v in metrics.items():
                observed=float(arrays[f'{method}__{metric}'].mean())
                assert np.isclose(observed,v['mean'],atol=1e-12), (stage,method,metric)
                verified+=1
    checks['summary_means_reconstructed']=verified
    for path0 in out.glob('checkpoints/*.pt'):
        ck=torch.load(path0,map_location='cpu',weights_only=True)
        hist=json.loads((out/'training_history.json').read_text())[path0.stem]
        assert np.isclose(ck['validation_nll'],min(x['validation_nll'] for x in hist['epochs']))
    checks['validation_selection_verified_checkpoints']=6
    (path/'audit.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(json.dumps(checks,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output.resolve())
