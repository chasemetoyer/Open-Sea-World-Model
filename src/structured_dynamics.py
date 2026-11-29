"""Controlled structured trajectory models and correctly weighted imagination.

The renderer and transition rule are supplied physics, not learned physics.
Catalog categories are extracted only from training episodes. The structured
model generates initial shape/row/column/velocity attributes autoregressively.
Both have familiar support, so neither can invent unseen shapes or velocities.
"""
from dataclasses import dataclass
import numpy as np
import torch
from torch import nn
from src.dynamic_environment import DynamicEnvironment, SHAPES, VELOCITIES


def logsumexp(x, axis=-1, keepdims=False):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(x, axis=axis, keepdims=True)
    # All -inf is a legitimate zero-support event.
    safe = np.where(np.isfinite(m), m, 0.)
    with np.errstate(divide='ignore'):
        out = safe + np.log(np.exp(x-safe).sum(axis=axis, keepdims=True))
    return out if keepdims else np.squeeze(out, axis=axis)


def normalize_log(logp):
    z = logsumexp(logp, keepdims=True)
    if not np.isfinite(z).all():
        raise ValueError('Evidence has zero probability under all hypotheses')
    return np.exp(logp-z)


@dataclass
class TrajectoryBank:
    worlds: np.ndarray  # initial-hypothesis x absolute time x flattened cells
    attributes: np.ndarray
    prior: np.ndarray


def familiar_bank(steps=17):
    env = DynamicEnvironment()
    states = env.enumerate_states()
    trajectories, attrs = [], []
    for state in states:
        attrs.append([list(SHAPES).index(state.shape), state.row, state.col,
                      VELOCITIES.index((state.velocity_row, state.velocity_col))])
        frames = []
        for _ in range(steps):
            frames.append(env.render(state).reshape(-1))
            state = env.transition(state)
        trajectories.append(frames)
    return TrajectoryBank(np.array(trajectories, dtype=np.float64),
                          np.array(attrs), np.full(len(states), 1/len(states)))


def training_catalog(training_worlds, bank):
    """Only training worlds determine categories; simulator matches verify coverage."""
    flat = np.asarray(training_worlds).reshape(len(training_worlds), 12*81)
    unique = np.unique(flat, axis=0).reshape(-1, 12, 81)
    reps, priors = [], []
    for sequence in unique:
        matches = np.all(bank.worlds[:, :12] == sequence, axis=(1, 2))
        if not matches.any():
            raise ValueError('Training trajectory absent from familiar simulator')
        reps.append(np.flatnonzero(matches)[0]); priors.append(bank.prior[matches].sum())
    if not np.isclose(sum(priors), 1):
        raise ValueError('Training data did not cover the entire familiar support')
    return TrajectoryBank(bank.worlds[reps], np.array(reps), np.array(priors))


def dataset(n, seed, family='familiar'):
    if family == 'familiar':
        env = DynamicEnvironment(seed=seed)
        eps = [env.generate_episode() for _ in range(n)]
        worlds = np.array([e.worlds for e in eps], dtype=np.float32).reshape(n, 12, 81)
        obs = np.array([e.observations for e in eps], dtype=np.float32).reshape(n, 12, 81)
        masks = np.array([e.masks for e in eps]).reshape(n, 12, 81)
    else:
        bank = shifted_bank(family)
        rng = np.random.default_rng(seed)
        indices = rng.choice(len(bank.prior), size=n, p=bank.prior)
        worlds = bank.worlds[indices, :12].astype(np.float32)
        obs, masks = passive_observations(worlds, seed+1)
    obs = np.where(masks, obs, 0).astype(np.float32)
    return obs, masks.astype(np.float32), worlds


def passive_observations(worlds, seed, budget=6, error=.05):
    rng = np.random.default_rng(seed)
    masks = np.zeros_like(worlds, dtype=bool)
    for e in range(len(worlds)):
        for t in range(worlds.shape[1]):
            masks[e,t,rng.choice(81, budget, replace=False)] = True
    noise = rng.random(worlds.shape) < error
    return np.where(masks, np.logical_xor(worlds, noise), 0).astype(np.float32), masks


class StructuredDynamics(nn.Module):
    def __init__(self, kind='structured', categories=160, hidden=64):
        super().__init__()
        self.kind = kind
        self.encoder = nn.Sequential(nn.Linear(162, hidden), nn.LayerNorm(hidden), nn.GELU())
        self.memory = nn.GRU(hidden, hidden, batch_first=True)
        self.head = nn.Linear(hidden, categories if kind == 'catalog' else 262)
        self.register_buffer('attributes', torch.tensor(familiar_bank().attributes, dtype=torch.long))

    def forward(self, observations, masks, prefixes):
        b, t = observations.shape[:2]
        o = observations.reshape(b,t,81)
        m = masks.reshape(b,t,81).bool()
        x = torch.cat([torch.where(m, o, 0.), m.float()], -1)
        history, _ = self.memory(self.encoder(x))
        logits = self.head(history[torch.arange(b, device=x.device), prefixes-1])
        if self.kind == 'catalog':
            return logits.log_softmax(-1)
        a = self.attributes
        # p(shape) p(row|shape) p(col|shape,row) p(v|shape,row,col).
        s = logits[:,:2].log_softmax(-1)[:, a[:,0]]
        r = logits[:,2:12].reshape(b,2,5).log_softmax(-1)[:,a[:,0],a[:,1]]
        c = logits[:,12:62].reshape(b,2,5,5).log_softmax(-1)[:,a[:,0],a[:,1],a[:,2]]
        v = logits[:,62:].reshape(b,2,5,5,4).log_softmax(-1)[:,a[:,0],a[:,1],a[:,2],a[:,3]]
        return s+r+c+v


@torch.no_grad()
def model_probabilities(model, observations, masks, prefix, batch=128):
    device = next(model.parameters()).device
    values=[]
    for start in range(0,len(observations),batch):
        o=torch.as_tensor(observations[start:start+batch],device=device,dtype=torch.float32)
        m=torch.as_tensor(masks[start:start+batch],device=device,dtype=torch.float32)
        p=torch.full((len(o),),prefix,device=device,dtype=torch.long)
        values.append(model(o,m,p).exp().cpu().numpy())
    probabilities = np.concatenate(values).astype(np.float64)
    # exp(log_softmax) is evaluated in float32. NumPy's float64 categorical
    # sampler requires a tighter unit-sum tolerance than that calculation.
    return probabilities / probabilities.sum(axis=-1, keepdims=True)


def target_log_density(bank, indices, observation, mask, error=.05):
    """Unnormalized prior times full masked history, for selected particles only."""
    worlds = bank.worlds[indices, :len(observation)]
    mismatches = ((worlds != observation) * mask.astype(bool)).sum(axis=(-1,-2))
    count = mask.sum()
    return np.log(bank.prior[indices]) + (count-mismatches)*np.log1p(-error)+mismatches*np.log(error)


def exact_posterior(bank, observations, masks):
    return normalize_log(target_log_density(bank, np.arange(len(bank.prior)), observations,masks))


def mh_log_accept(log_target_old, log_target_new, log_q_old, log_q_new):
    return np.minimum(0., log_target_new-log_target_old+log_q_old-log_q_new)


def systematic_resample(weights, rng):
    positions = (rng.random()+np.arange(len(weights)))/len(weights)
    return np.minimum(np.searchsorted(np.cumsum(weights),positions,side='right'),len(weights)-1)


class ParticleImagination:
    """SIS, resampling, full-history IS, and independent-MH resample/move.

    All controls execute equal proposal and target-scoring work. Discarded work
    is intentional compute padding. No exact posterior enters this class.
    """
    def __init__(self, bank, method, n=64, seed=0, ess_fraction=.5):
        if method not in ('fresh','persistent','resample','regenerative'):
            raise ValueError(method)
        self.bank=bank; self.method=method; self.n=n
        self.rng=np.random.default_rng(seed); self.threshold=ess_fraction*n
        self.indices=self.rng.choice(len(bank.prior),n,p=bank.prior)
        self.log_weights=np.full(n,-np.log(n)); self.last_target=np.log(bank.prior[self.indices])
        self.calls={'proposal_draws':0,'target_evaluations':0,'mh_accepted':0,'mh_attempted':0,'resampling_events':0}
        self.last_ess=float(n)

    def step(self, observations, masks, proposal):
        q=np.asarray(proposal,dtype=np.float64)
        if (q<=0).any() or not np.isclose(q.sum(),1):
            raise ValueError('Proposal requires normalized full support')
        q = q / q.sum()
        new=self.rng.choice(len(q), self.n, p=q)
        old_target=target_log_density(self.bank,self.indices,observations,masks)
        new_target=target_log_density(self.bank,new,observations,masks)
        self.calls['proposal_draws']+=self.n; self.calls['target_evaluations']+=2*self.n
        if self.method=='fresh':
            self.indices=new
            self.log_weights=new_target-np.log(q[new])
            self.last_target=new_target
        else:
            # Incremental ratio cancels the previously scored history.
            self.log_weights += old_target-self.last_target
            self.last_target=old_target
        self.log_weights -= logsumexp(self.log_weights)
        weights=np.exp(self.log_weights); self.last_ess=1/np.square(weights).sum()
        if self.method in ('resample','regenerative') and self.last_ess < self.threshold:
            ancestors=systematic_resample(weights,self.rng)
            self.indices=self.indices[ancestors]; self.last_target=self.last_target[ancestors]
            self.log_weights=np.full(self.n,-np.log(self.n))
            self.calls['resampling_events']+=1
        if self.method=='regenerative':
            loga=mh_log_accept(self.last_target,new_target,np.log(q[self.indices]),np.log(q[new]))
            accept=np.log(self.rng.random(self.n)) < loga
            self.indices=np.where(accept,new,self.indices)
            self.last_target=np.where(accept,new_target,self.last_target)
            self.calls['mh_accepted']+=int(accept.sum()); self.calls['mh_attempted']+=self.n
        return np.bincount(self.indices,weights=np.exp(self.log_weights),minlength=len(q))


def binary_entropy(p):
    p=np.clip(p,1e-15,1-1e-15)
    return -p*np.log(p)-(1-p)*np.log1p(-p)


def information_gain(belief, worlds, error=.05):
    p=belief@worlds
    return binary_entropy(error+(1-2*error)*p)-binary_entropy(error)


def condition_cell(belief, worlds, action, reading, error=.05):
    likelihood=np.where(worlds[:,action]==reading,1-error,error)
    posterior=belief*likelihood
    return posterior/posterior.sum()


def future_metrics(belief, bank, truth, t, oracle=None):
    future=bank.worlds[:,t+1:t+6]
    mean=np.einsum('n,nhc->hc',belief,future)
    matching=np.all(future==truth,axis=(1,2))
    mass=float(belief[matching].sum())
    out={'future_brier':float(np.mean((mean-truth)**2)),
         'truth_mass':mass,'zero_truth_mass':float(mass==0),
         'nll_clipped_1e_12':float(-np.log(max(mass,1e-12))),
         'entropy':float(-np.sum(belief[belief>0]*np.log(belief[belief>0])))}
    if oracle is not None:
        out['posterior_tv']=float(np.abs(belief-oracle).sum()/2)
    return out


def shifted_bank(family, steps=17):
    """Evaluator-only family-aware oracle. Never supplied to a learned model."""
    if family=='familiar': return familiar_bank(steps)
    ring=np.ones((5,5),dtype=np.int8); ring[1:4,1:4]=0
    cross=np.zeros((5,5),dtype=np.int8); cross[2,:]=1; cross[:,2]=1
    shapes=list(SHAPES.values()) if family=='diagonal_motion' else [ring,cross]
    velocities=((-1,-1),(-1,1),(1,-1),(1,1)) if family in ('diagonal_motion','combined') else VELOCITIES
    worlds=[]; attrs=[]
    for s,shape in enumerate(shapes):
        for row in range(5):
            for col in range(5):
                for vi,(vr0,vc0) in enumerate(velocities):
                    r,c,vr,vc=row,col,vr0,vc0; frames=[]
                    for _ in range(steps):
                        frame=np.zeros((9,9)); frame[r:r+5,c:c+5]=shape
                        frames.append(frame.reshape(-1))
                        if not 0<=r+vr<=4: vr=-vr
                        if not 0<=c+vc<=4: vc=-vc
                        r+=vr; c+=vc
                    worlds.append(frames); attrs.append([s,row,col,vi])
    return TrajectoryBank(np.array(worlds),np.array(attrs),np.full(len(worlds),1/len(worlds)))


def frozen_log_probabilities(outputs, trajectories, joint=True):
    """Exact probability of each distinct binary trajectory under Stage 6.4.

    Uses log-space contractions rather than stochastic support sampling.
    Returns batch x trajectories, in float64 for tiny probability masses.
    """
    z=outputs['world_logits'].detach().cpu().double().numpy()
    mix=outputs['mixture_logits'].detach().cpu().double().numpy()
    lw=mix-logsumexp(mix,keepdims=True)
    frames=np.einsum('bkhc,shc->bksh',z,np.asarray(trajectories))
    frames+=(-np.logaddexp(0,z).sum(-1))[:,:,None,:]
    if joint:
        return logsumexp(lw[:,:,None]+frames.sum(-1),axis=1)
    return logsumexp(lw[:,:,None,None]+frames,axis=1).sum(-1)


def support_decomposition(log_catalog_probabilities, truth_indices):
    log_mass=logsumexp(log_catalog_probabilities)
    raw_nll=-log_catalog_probabilities[np.arange(len(truth_indices)),truth_indices]
    conditional_nll=raw_nll+log_mass
    return {'trajectory_nll':raw_nll,'log_support_mass':log_mass,
            'structural_nll':-log_mass,'conditional_nll':conditional_nll,
            'support_mass':np.exp(log_mass)}
