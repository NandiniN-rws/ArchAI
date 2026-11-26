# FORM/SPACE
A runnable research-prototype starter for **An Agentic System for Compliance-Aware Architectural Layout Generation**.

## Included
- FastAPI backend and typed schemas
- Natural-language starter parser
- Three deterministic schematic alternatives
- Shared geometry payload for 2D and 3D
- React + TypeScript + Vite interface
- SVG floor plan
- Three.js first-person walkthrough: wheel down = forward, wheel up = backward; WASD movement
- Explicit `NOT ASSESSED` compliance/sustainability states

## Run (Windows PowerShell)
Backend terminal:
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```
Frontend terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. API docs: http://127.0.0.1:8000/docs.

If activation is blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.

## Important research limitations
This is a working foundation, not a finished architectural design or approval tool. The included generator is deterministic, not a trained GNN or genuine multi-agent LLM system. No ResPlan data, verified Indian building-code corpus, or GRIHA/SVAGRIHA manuals are bundled. Therefore compliance and sustainability remain `NOT ASSESSED`. Do not use for construction or regulatory submission. Room packing/openings are schematic and require professional review.
