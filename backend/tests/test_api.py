from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_health():assert c.get("/health").json()["status"]=="ok"
def test_three_alternatives():
 b={"description":"30 by 40 east-facing duplex with 3 bedrooms and 2 bathrooms","site_width_ft":30,"site_depth_ft":40,"floors":2,"entrance_direction":"east","bedrooms":3,"bathrooms":2,"include_kitchen":True,"include_living":True,"include_dining":True,"include_utility":False,"include_balcony":False,"staircase":"internal"}
 r=c.post("/api/generate",json={"brief":b});assert r.status_code==200;assert len(r.json()["alternatives"])==3
