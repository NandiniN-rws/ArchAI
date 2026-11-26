export interface Room {
  id: string;
  name: string;
  room_type?: string;
  floor?: number;
  x: number;
  z: number;
  width: number;
  depth: number;
  height?: number;
  color?: string;
  area_sqft?: number;
  floor_level?: number;
}

export interface Opening {
  id: string;
  kind: 'door' | 'window';
  floor: number;
  x: number;
  z: number;
  width: number;
  wall: 'north' | 'south' | 'east' | 'west';
  room_id: string;
}

export interface FloorPlan {
  floor: number;
  width: number;
  depth: number;
  rooms: Room[];
  openings?: Opening[];
}

export interface Alternative {
  id?: string;
  name: string;
  strategy: string;
  explanation?: string;
  room_count: number;
  total_area_sqft?: number;
  floors: FloorPlan[];
  geometry_issues?: string[];
}

export interface WorkflowStep {
  step: string;
  status: string;
  detail: string;
}

export interface Result {
  alternatives: Alternative[];
  workflow: WorkflowStep[];
  compliance?: unknown;
  sustainability?: unknown;
  geometry_issues?: string[];
  research_metrics?: unknown;
}