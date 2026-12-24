#!/usr/bin/env python3
"""Share of the MH_01 error made before the main flight (first 45 s). Run from the repository root."""
import copy,numpy as np
from evo.core import sync
from evo.tools import file_interface as f
for t in('stereo_imu_run1','mono_imu_run1'):
    g,e=sync.associate_trajectories(f.read_tum_trajectory_file('work/data/MH_01_easy.txt'),f.read_tum_trajectory_file(f'results/MH_01_easy/{t}/estimate.tum'))
    T=g.timestamps-g.timestamps[0]; a=copy.deepcopy(e); a.align(g); r=np.linalg.norm(a.positions_xyz-g.positions_xyz,axis=1)
    m=T<45; print(t,'share poses<45s %.2f  rmse rest %.3f  rmse flight (same alignment) %.3f  share of squared err %.2f'%(m.mean(),np.sqrt((r[m]**2).mean()),np.sqrt((r[~m]**2).mean()),(r[m]**2).sum()/(r**2).sum()))
    p=g.positions_xyz; print(' path 0-20 %.1f, 20-45 %.1f'%tuple(np.linalg.norm(np.diff(p[(T>=lo)&(T<hi)],axis=0),axis=1).sum() for lo,hi in((0,20),(20,45))))
    k=~m; g.reduce_to_ids(np.where(k)[0]); e.reduce_to_ids(np.where(k)[0]); e.align(g); print(' realigned flight only ATE %.3f'%np.sqrt((np.linalg.norm(e.positions_xyz-g.positions_xyz,axis=1)**2).mean()))
