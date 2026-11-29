import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import numpy as np
import torch
from src.structured_dynamics import (
 familiar_bank, training_catalog, StructuredDynamics, dataset, frozen_log_probabilities,
 support_decomposition, normalize_log, exact_posterior, target_log_density,
 mh_log_accept, ParticleImagination, shifted_bank, information_gain,
 model_probabilities,
)
from src.generative_dynamics import GenerativeDynamics

class StageExtensionTests(unittest.TestCase):
 def test_float32_proposal_normalization(self):
  o,m,_=dataset(4,343)
  model=StructuredDynamics().eval()
  q=model_probabilities(model,o,m,3)
  np.testing.assert_allclose(q.sum(-1),1.,rtol=0,atol=1e-14)
  filt=ParticleImagination(familiar_bank(),'fresh',seed=1)
  estimate=filt.step(o[0,:3],m[0,:3],q[0]*(1+1e-7))
  self.assertAlmostEqual(estimate.sum(),1.)

 def test_catalog_prior_and_structured_normalization(self):
  bank=familiar_bank(); cat=training_catalog(bank.worlds[:,:12],bank)
  self.assertEqual(len(cat.prior),160); self.assertAlmostEqual(cat.prior.sum(),1.)
  self.assertEqual(len(np.unique(bank.worlds[:,:12].reshape(200,-1),axis=0)),160)
  for kind in ('catalog','structured'):
   model=StructuredDynamics(kind).eval()
   o=torch.rand(3,12,81); m=torch.rand_like(o)>.7; p=torch.tensor([1,3,7])
   with torch.no_grad():
    a=model(o,m,p)
    altered=o.clone(); changed_masks=m.clone()
    for row,prefix in enumerate(p.tolist()):
     altered[row,prefix:]=1-altered[row,prefix:]
     changed_masks[row,prefix:]=~changed_masks[row,prefix:]
    torch.testing.assert_close(a,model(altered,changed_masks,p))
    torch.testing.assert_close(a,model(torch.where(m,o,torch.randn_like(o)),m,p))
    torch.testing.assert_close(a.exp().sum(-1),torch.ones(3))

 def test_exact_pixel_probability_and_mass_identity(self):
  model=GenerativeDynamics(grid_size=1,hidden_size=8,num_hypotheses=2,future_steps=2)
  outputs={'world_logits':torch.tensor([[[[-1.],[2.]],[[3.],[-2.]]]]),
           'mixture_logits':torch.tensor([[.4,-.7]])}
  all_worlds=np.array([[[a],[b]] for a in (0.,1.) for b in (0.,1.)])
  for joint in (False,True):
   lp=frozen_log_probabilities(outputs,all_worlds,joint)
   self.assertAlmostEqual(np.exp(lp).sum(),1.,places=12)
   for i,truth in enumerate(all_worlds):
    nll=model.negative_log_likelihood(outputs,torch.tensor(truth[None]),joint).item()
    self.assertAlmostEqual(-lp[0,i],nll,places=6)
   d=support_decomposition(lp[:,:2],np.array([1]))
   np.testing.assert_allclose(d['trajectory_nll'],d['structural_nll']+d['conditional_nll'])
   self.assertLessEqual(d['support_mass'][0],1.)

 def test_mh_detailed_balance_and_stationarity(self):
  p=np.array([.05,.2,.75]); q=np.array([.5,.3,.2])
  a=np.exp(mh_log_accept(np.log(p)[:,None],np.log(p)[None,:],np.log(q)[:,None],np.log(q)[None,:]))
  transition=a*q[None,:]; transition[np.diag_indices(3)]+=1-transition.sum(1)
  np.testing.assert_allclose(p[:,None]*transition,(p[:,None]*transition).T,atol=1e-14)
  np.testing.assert_allclose(p@transition,p,atol=1e-14)

 def test_smc_once_only_evidence_and_large_particle_convergence(self):
  bank=familiar_bank(); o,m,w=dataset(1,999)
  exact=exact_posterior(bank,o[0,:2],m[0,:2])
  # Large-N SIS approximates full-history posterior without reusing frame 0.
  f=ParticleImagination(bank,'persistent',n=100000,seed=42)
  for t in range(2): estimate=f.step(o[0,:t+1],m[0,:t+1],bank.prior)
  self.assertLess(np.abs(estimate-exact).sum()/2,.025)
  expected=normalize_log(target_log_density(bank,np.arange(200),o[0,:2],m[0,:2]))
  np.testing.assert_allclose(exact,expected)
  # Empty additional frames do not count earlier evidence again.
  mask=np.zeros_like(m[0,:3]); mask[:2]=m[0,:2]
  obs=np.zeros_like(o[0,:3]); obs[:2]=o[0,:2]
  new=f.step(obs,mask,bank.prior)
  np.testing.assert_allclose(new,estimate,atol=1e-14)

 def test_compute_matching_and_regeneration_convergence(self):
  bank=familiar_bank(); o,m,_=dataset(1,1001)
  counts=[]
  for method in ('fresh','persistent','resample','regenerative'):
   f=ParticleImagination(bank,method,n=20000,seed=3)
   for t in range(3):
    exact=exact_posterior(bank,o[0,:t+1],m[0,:t+1])
    est=f.step(o[0,:t+1],m[0,:t+1],.9*exact+.1*bank.prior)
   self.assertLess(np.abs(est-exact).sum()/2,.10)
   counts.append((f.calls['proposal_draws'],f.calls['target_evaluations']))
  self.assertEqual(len(set(counts)),1)

 def test_held_out_shift_support_is_disjoint(self):
  bank=familiar_bank(); known={x.tobytes() for x in bank.worlds[:,:12]}
  for family in ('diagonal_motion','ring_cross_structure','combined'):
   oracle=shifted_bank(family)
   self.assertTrue(all(x.tobytes() not in known for x in oracle.worlds[:,:12]))
   for prefix in (1,3,6,7):
    known_future={x.tobytes() for x in bank.worlds[:,prefix:prefix+5]}
    self.assertTrue(all(x.tobytes() not in known_future for x in oracle.worlds[:,prefix:prefix+5]))

 def test_information_gain_matches_enumerated_entropy_drop(self):
  belief=np.array([.1,.2,.7]); worlds=np.array([[0,1],[1,0],[1,1]])
  scores=information_gain(belief,worlds)
  entropy=lambda p: -np.sum(p*np.log(p))
  for c in range(2):
   expected=0.
   for y in (0,1):
    likelihood=np.where(worlds[:,c]==y,.95,.05)
    prob=(belief*likelihood).sum()
    expected+=prob*entropy(belief*likelihood/prob)
   self.assertAlmostEqual(scores[c],entropy(belief)-expected)

 def test_frozen_baseline_grid_flat_adapter(self):
  from experiments.train_generative_dynamics import evaluate_frozen_baseline
  from torch.utils.data import TensorDataset
  o,m,w=dataset(2,32)
  grid=TensorDataset(*[torch.tensor(a.reshape(2,12,9,9)) for a in (o,m,w)])
  flat=TensorDataset(*[torch.tensor(a) for a in (o,m,w)])
  # Adapter accepts grid/flat observations; targets are grids in the existing API.
  results=evaluate_frozen_baseline(grid)
  from src.neural_dynamics import NeuralDynamics
  ck=torch.load(Path(__file__).resolve().parents[1]/'checkpoints/temporal_neural_dynamics.pt',map_location='cpu',weights_only=True)
  model=NeuralDynamics(num_states=ck['num_states']); model.load_state_dict(ck['model_state_dict']); model.eval()
  with torch.no_grad():
   out=model(torch.tensor(o[:,:3]),torch.tensor(m[:,:3]),horizons=(1,3,5))
  direct=((out[1]['world_logits'][:,-1].sigmoid().numpy()-w[:,3])**2).mean(-1)
  np.testing.assert_allclose(results[3]['horizon_1_brier'],direct,rtol=1e-6)

if __name__=='__main__': unittest.main(verbosity=2)
