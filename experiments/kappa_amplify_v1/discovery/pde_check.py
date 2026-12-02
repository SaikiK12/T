# Check: under a driftless GBM, E[d Delta_BS] = -sigma^2 * S * Gamma * dt  (from differentiating the BS PDE in S, r=0)
import numpy as np
from scipy.stats import norm
def delta(S,K,T,s): d1=(np.log(S/K)+0.5*s*s*T)/(s*np.sqrt(T)); return norm.cdf(d1)
def gamma(S,K,T,s): d1=(np.log(S/K)+0.5*s*s*T)/(s*np.sqrt(T)); return norm.pdf(d1)/(S*s*np.sqrt(T))
rng=np.random.default_rng(1)
S,s,dt=100.0,0.6,1/365
for K,T in [(100,7/365),(110,7/365),(90,30/365),(100,1/365)]:
    z=rng.standard_normal(4_000_000); z=np.concatenate([z,-z])
    S1=S*np.exp(-0.5*s*s*dt+s*np.sqrt(dt)*z)          # martingale
    mc=(delta(S1,K,T-dt,s)-delta(S,K,T,s)).mean()
    th=-s*s*S*gamma(S,K,T,s)*dt
    print(K,round(T*365),f"MC {mc:+.3e}  theory {th:+.3e}  ratio {mc/th:.3f}")
