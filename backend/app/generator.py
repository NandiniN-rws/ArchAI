from .schemas import *
COLORS={"living":"#d9c7a3","bedroom":"#c7d8cf","bathroom":"#c8d5e2","kitchen":"#e5d4bd","dining":"#e4c9bd","utility":"#d5d0c5","balcony":"#b9c9ad","staircase":"#c9c1b5"}
def make_room(name,typ,f,x,z,w,d):
 return Room(id=f"f{f}-{typ}-{name.lower().replace(' ','-')}",name=name,room_type=typ,floor=f,x=round(x,2),z=round(z,2),width=round(w,2),depth=round(d,2),area_sqft=round(w*d,2),color=COLORS.get(typ,"#ddd"))
def one(b,v):
 W,D=b.site_width_ft,b.site_depth_ft
 specs=[]
 if b.include_living:specs.append(("Living","living"))
 if b.include_dining:specs.append(("Dining","dining"))
 if b.include_kitchen:specs.append(("Kitchen","kitchen"))
 specs += [(f"Bedroom {i+1}","bedroom") for i in range(b.bedrooms)]
 specs += [(f"Bathroom {i+1}","bathroom") for i in range(b.bathrooms)]
 if b.include_utility:specs.append(("Utility","utility"))
 if b.include_balcony:specs.append(("Balcony","balcony"))
 if b.floors>1 and b.staircase!="none":specs.append(("Staircase","staircase"))
 public=[x for x in specs if x[1] not in ("bedroom","bathroom")]
 private=[x for x in specs if x[1] in ("bedroom","bathroom")]
 per=[[] for _ in range(b.floors)]; per[0]=public
 for i,x in enumerate(private):
  target=(i% b.floors) if v==2 else (1 if b.floors>1 and i < max(1,len(private)//2) else 0)
  if v==1 and b.floors>1:target=(i+1)%b.floors
  per[target].append(x)
 for f in range(b.floors):
  if not per[f] and private:per[f].append(private[f%len(private)])
 floors=[]
 for f,items in enumerate(per):
  n=len(items); cols=2 if v==0 else (3 if v==1 else max(1,min(4,round(n**.5))))
  rows=(n+cols-1)//cols; cw=(W-2)/cols; cd=(D-2)/rows; rooms=[]
  for i,(name,typ) in enumerate(items):
   if v==1:col,row=i//rows,i%rows
   elif v==2:col,row=(i*2)%cols,i//cols
   else:col,row=i%cols,i//cols
   if col>=cols:col=i%cols
   rooms.append(make_room(name,typ,f,1+col*cw+.15,1+row*cd+.15,max(4,cw-.3),max(4,cd-.3)))
  openings=[]
  for r in rooms:
   openings.extend([Opening(id=r.id+"-door",kind="door",floor=f,x=r.x+min(r.width/2,2),z=r.z,width=3,wall="south",room_id=r.id),
    Opening(id=r.id+"-window",kind="window",floor=f,x=r.x+r.width/2,z=r.z,width=min(4,r.width/2),wall="north",room_id=r.id)])
  floors.append(FloorPlan(floor=f,rooms=rooms,openings=openings,width=W,depth=D))
 issues=[]
 if b.floors>1 and b.staircase=="none":issues.append("Multiple floors requested without a staircase; vertical circulation is unresolved.")
 total=sum(r.area_sqft for fl in floors for r in fl.rooms)
 return Alternative(id=f"alternative-{v+1}",name=f"Alternative {v+1}",strategy=["balanced_rows","three_column_bands","distributed_clusters"][v],
 explanation="Deterministic schematic spatial strategy; not a construction drawing.",floors=floors,
 room_count=sum(len(fl.rooms) for fl in floors),total_area_sqft=round(total,2),geometry_issues=issues)
def generate_alternatives(b):return [one(b,i) for i in range(3)]
