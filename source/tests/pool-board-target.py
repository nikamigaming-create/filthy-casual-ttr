from pathlib import Path
import importlib.util,json,sys
import numpy as np
r=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("pose",r/"tests/pool-equipment-pose.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
e=p.load(r/"sim-session/pool-equipment.json")
rot,scale,offset,_=p.world_tracking_map(e)
print(json.dumps((np.array([float(k) for k in sys.argv[1:]])@rot*scale+offset).tolist()))
