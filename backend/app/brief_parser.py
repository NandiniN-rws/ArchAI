import re
from .schemas import Brief
def interpret_description(description:str)->Brief:
 t=description.lower(); w,d=30.,40.
 m=re.search(r"(\d+(?:\.\d+)?)\s*(?:by|x|×)\s*(\d+(?:\.\d+)?)\s*(?:feet|foot|ft)?",t)
 if m:w,d=float(m.group(1)),float(m.group(2))
 direction=next((x for x in ("north","south","east","west") if x+"-facing" in t or x+" facing" in t),"east")
 floors=2 if any(x in t for x in ("duplex","two-storey","two story","2 floors")) else 1
 fm=re.search(r"(\d)\s*(?:floors|storeys|stories)",t)
 if fm:floors=max(1,min(5,int(fm.group(1))))
 bm=re.search(r"(\d+)\s*bedrooms?",t); am=re.search(r"(\d+)\s*bathrooms?",t)
 return Brief(description=description,site_width_ft=w,site_depth_ft=d,floors=floors,entrance_direction=direction,
 bedrooms=int(bm.group(1)) if bm else 2,bathrooms=int(am.group(1)) if am else 2,
 include_kitchen=True,include_living=True,include_dining="dining" in t,
 include_utility="utility" in t,include_balcony="balcony" in t,
 staircase="none" if "no staircase" in t or "without staircase" in t else "internal")
