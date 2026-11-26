from pydantic import BaseModel, Field
from typing import Literal
Direction=Literal["north","south","east","west"]
class Brief(BaseModel):
 description:str=Field(min_length=5,max_length=4000)
 site_width_ft:float=Field(default=30,ge=10,le=200)
 site_depth_ft:float=Field(default=40,ge=10,le=200)
 floors:int=Field(default=1,ge=1,le=5)
 entrance_direction:Direction="east"
 bedrooms:int=Field(default=2,ge=0,le=10)
 bathrooms:int=Field(default=2,ge=1,le=10)
 include_kitchen:bool=True
 include_living:bool=True
 include_dining:bool=True
 include_utility:bool=False
 include_balcony:bool=False
 staircase:Literal["internal","external","none"]="internal"
class Room(BaseModel):
 id:str; name:str; room_type:str; floor:int; x:float; z:float; width:float; depth:float; height:float=10
 area_sqft:float; color:str
class Opening(BaseModel):
 id:str; kind:Literal["door","window"]; floor:int; x:float; z:float; width:float
 wall:Literal["north","south","east","west"]; room_id:str
class FloorPlan(BaseModel):
 floor:int; rooms:list[Room]; openings:list[Opening]; width:float; depth:float
class Alternative(BaseModel):
 id:str; name:str; strategy:str; explanation:str; floors:list[FloorPlan]
 room_count:int; total_area_sqft:float; geometry_issues:list[str]
class GenerateRequest(BaseModel): brief:Brief
class GenerateResponse(BaseModel):
 brief:Brief; alternatives:list[Alternative]; workflow:list[dict]
 compliance:dict; sustainability:dict; research_metrics:dict
