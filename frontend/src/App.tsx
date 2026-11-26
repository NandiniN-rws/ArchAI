
import { useState } from 'react';
import {
  Sparkles,
  Building2,
  Leaf,
  ShieldCheck,
  House,
  Compass,
  Layers3,
  ArrowUpRight,
  MapPin,
  MessageCircle,
  FileText,
  Send,
  LoaderCircle,
  AlertCircle,
  Workflow,
  Brain,
  CheckCircle2,
} from 'lucide-react';

import Plan from './Plan';
import Walk from './Walk';
import './style.css';

const API_URL = 'http://127.0.0.1:8000';

const demo =
  'Design a 30 by 40 feet east-facing duplex with three bedrooms, three bathrooms, living, dining, kitchen, utility, balcony and internal staircase. Place two bedrooms upstairs.';

type WorkspaceTab =
  | 'design'
  | 'workflow'
  | 'compliance'
  | 'sustainability'
  | 'qa'
  | 'report';

type ProjectLocation = {
  country: string;
  state: string;
  city: string;
  local_authority: string;
};

function StatusPill({ status }: { status?: string }) {
  const value = (status || 'NOT ASSESSED').replace(/_/g, ' ');

  return (
    <span
      className={`status-pill status-${(
        status || 'NOT_ASSESSED'
      ).toLowerCase().replace(/\s+/g, '-')}`}
    >
      {value}
    </span>
  );
}

function formatValue(value: unknown) {
  if (value === null || value === undefined) return 'Not available';
  if (typeof value === 'string') return value;
  return JSON.stringify(value, null, 2);
}

export default function App() {
  const [prompt, setPrompt] = useState(demo);

  const [result, setResult] = useState<any>(null);
  const [workflowData, setWorkflowData] = useState<any>(null);

  const [selected, setSelected] = useState(0);
  const [floor, setFloor] = useState(0);
  const [tab, setTab] = useState<WorkspaceTab>('design');

  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const [location, setLocation] = useState<ProjectLocation>({
    country: 'India',
    state: 'Karnataka',
    city: 'Bengaluru',
    local_authority: '',
  });

  const [locationOpen, setLocationOpen] = useState(true);

  const [compliance, setCompliance] = useState<any>(null);
  const [complianceBusy, setComplianceBusy] = useState(false);
  const [complianceError, setComplianceError] = useState('');

  const [question, setQuestion] = useState(
    'What are the natural ventilation requirements for residential rooms?'
  );
  const [qaBusy, setQaBusy] = useState(false);
  const [qaError, setQaError] = useState('');
  const [qaAnswer, setQaAnswer] = useState<any>(null);
  const [qaHistory, setQaHistory] = useState<any[]>([]);

  const tabs = [
    { id: 'design' as const, label: '3D DESIGN', icon: Building2 },
    { id: 'workflow' as const, label: 'AGENT WORKFLOW', icon: Workflow },
    { id: 'compliance' as const, label: 'COMPLIANCE', icon: ShieldCheck },
    { id: 'sustainability' as const, label: 'SUSTAINABILITY', icon: Leaf },
    { id: 'qa' as const, label: 'RAG RETRIEVAL', icon: MessageCircle },
    { id: 'report' as const, label: 'REPORT', icon: FileText },
  ];

  // COMPLETE AGENTIC WORKFLOW
  async function generate() {
    if (!prompt.trim()) {
      setError('Please describe the home you want to design.');
      return;
    }

    setBusy(true);
    setError('');

    try {
      // STEP 1: Interpret the user's architectural brief.
      const interpretResponse = await fetch(
        `${API_URL}/api/interpret`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ description: prompt }),
        }
      );

      const interpreted = await interpretResponse.json();

      if (!interpretResponse.ok) {
        throw new Error(
          interpreted.detail ||
            `Brief interpretation failed (${interpretResponse.status}).`
        );
      }

      const brief = interpreted.brief ?? interpreted;

      // STEP 2: Execute the complete agentic workflow.
      const workflowResponse = await fetch(
        `${API_URL}/api/workflow/execute`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
  brief,
  jurisdiction: {
    country: location.country,
    state: location.state,
    city: location.city,
    local_authority: location.local_authority,
    district: '',
    planning_authority: '',
    planning_area: '',
    land_use_zone: '',
  },
}),
        }
      );

      const workflowBody = await workflowResponse.json();

      if (!workflowResponse.ok) {
        throw new Error(
          workflowBody.detail ||
            `Agent workflow failed (${workflowResponse.status}).`
        );
      }

      const alternatives =
        workflowBody.results?.alternatives ||
        workflowBody.alternatives ||
        [];

      if (!alternatives.length) {
        throw new Error(
          'The workflow completed but returned no design alternatives. Check the backend response.'
        );
      }

      // Save the complete workflow response.
      setWorkflowData(workflowBody);

      // Keep the existing 3D and 2D design components working.
      setResult({ alternatives });
      setSelected(0);
      setFloor(alternatives[0]?.floors?.[0]?.floor ?? 0);

      setCompliance(null);
      setComplianceError('');
      setQaAnswer(null);

      setTab('workflow');
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong while executing the workflow.'
      );
    } finally {
      setBusy(false);
    }
  }

  // REGULATORY EVIDENCE RETRIEVAL
  async function runCompliance() {
    setComplianceBusy(true);
    setComplianceError('');

    try {
      const checks = [
        {
          check_id: 'SETBACK-001',
          parameter: 'Building setbacks',
          category: null,
          query: 'What provisions govern residential building setbacks?',
        },
        {
          check_id: 'FAR-001',
          parameter: 'Floor Area Ratio',
          category: null,
          query: 'What rules govern floor area ratio or floor space index for residential buildings?',
        },
        {
          check_id: 'VENT-001',
          parameter: 'Natural ventilation',
          category: null,
          query: 'What are the requirements for natural ventilation in residential rooms?',
        },
        {
          check_id: 'DAYLIGHT-001',
          parameter: 'Natural lighting',
          category: null,
          query: 'What are the requirements for natural lighting and daylight in residential buildings?',
        },
      ];

      const response = await fetch(
        `${API_URL}/api/compliance/analyze`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            project_id: 'FORM-SPACE-PROJECT',
            project_name:
              result?.alternatives?.[selected]?.name ||
              'Residential project',
            jurisdiction: {
              ...location,
              // Legacy optional fields retained for backend model compatibility.
              district: '',
              planning_authority: '',
              planning_area: '',
              land_use_zone: '',
              site_address: '',
              jurisdiction_status: 'NOT_ASSESSED',
            },
            checks,
            top_k: 3,
          }),
        }
      );

      const body = await response.json();

      if (!response.ok) {
        throw new Error(
          body.detail || `Compliance request failed (${response.status}).`
        );
      }

      setCompliance(body);
    } catch (err) {
      setComplianceError(
        err instanceof Error
          ? err.message
          : 'Unable to retrieve regulatory evidence.'
      );
    } finally {
      setComplianceBusy(false);
    }
  }

  // PURE RAG RETRIEVAL — NO LLM ANSWER GENERATION
  async function askQuestion() {
    if (!question.trim()) return;

    setQaBusy(true);
    setQaError('');
    setQaAnswer(null);

    try {
      const response = await fetch(
        `${API_URL}/api/compliance/analyze`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            project_id: 'FORM-SPACE-RAG-QUERY',
            project_name: 'Regulatory document retrieval',
            jurisdiction: {
              ...location,
              // Legacy optional fields retained for backend model compatibility.
              district: '',
              planning_authority: '',
              planning_area: '',
              land_use_zone: '',
              site_address: '',
              jurisdiction_status: 'NOT_ASSESSED',
            },
            checks: [
              {
                check_id: 'RAG-QUESTION-001',
                parameter: 'User regulatory query',
                category: null,
                query: question,
              },
            ],
            top_k: 5,
          }),
        }
      );

      const body = await response.json();

      if (!response.ok) {
        throw new Error(
          body.detail || `RAG retrieval failed (${response.status}).`
        );
      }

      const passages =
        body.checks?.flatMap(
          (check: any) => check.evidence || []
        ) || [];

      const answer = {
        status: 'RETRIEVAL_ONLY',
        answer: passages.length
          ? `Retrieved ${passages.length} matching passage(s) from the regulatory document index. These are source excerpts, not an AI-generated interpretation.`
          : 'No matching passages were returned. Try different wording or a more specific regulatory term.',
        evidence: passages,
      };

      setQaAnswer(answer);
      setQaHistory((previous) => [
        ...previous,
        { question, answer },
      ]);
    } catch (err) {
      setQaError(
        err instanceof Error
          ? err.message
          : 'Unable to retrieve regulatory documents.'
      );
    } finally {
      setQaBusy(false);
    }
  }

  // SELECTED DESIGN DATA
  const alternative = result?.alternatives?.[selected];

  const floorPlan =
    alternative?.floors?.find(
      (item: any) => item.floor === floor
    ) || alternative?.floors?.[0];

  const workflowSteps = workflowData?.workflow || [];
  const workflowResults = workflowData?.results || {};
  const workflowSummary = workflowData?.summary || {};

  // The orchestrator returns one GraphSAGE result per alternative.
  // Each result contains its own nested node-level predictions.
  const gnnPredictions = Array.isArray(workflowResults.gnn_predictions)
    ? workflowResults.gnn_predictions
    : [];

  const sustainability = workflowResults.sustainability || {};
  const sustainabilityAssessments = sustainability.assessments || {};
  const grihaAssessment = sustainabilityAssessments.griha_v6 || {};
  const svagrihaAssessment = sustainabilityAssessments.svagriha_v3 || {};

  const regulatoryEvidence =
    workflowResults.regulatory_evidence || [];

  const locationLabel = [
    location.city,
    location.state,
    location.country,
  ]
    .filter(Boolean)
    .join(', ');

  return (
    <div className="shell">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand-mark">
          <House size={25} strokeWidth={1.7} />
        </div>

        <div className="brand-name">
          FORM<span>/</span>SPACE
        </div>

        <div className="brand-sub">
          ARCHITECTURAL INTELLIGENCE
        </div>

        <div className="side-label">YOUR WORKSPACE</div>

        {tabs.map((item) => {
          const Icon = item.icon;

          return (
            <button
              key={item.id}
              className={`nav-item ${tab === item.id ? 'active' : ''}`}
              onClick={() => setTab(item.id)}
            >
              <Icon size={17} />
              {item.id === 'design'
                ? 'Project studio'
                : item.id === 'qa'
                  ? 'RAG retrieval'
                  : item.label}
            </button>
          );
        })}

        <div className="sidebar-bottom">
          <div className="online-dot" />
          LOCAL RESEARCH PROTOTYPE
          <br />
          Concept design environment
          <div className="sidebar-version">FORM/SPACE · 02</div>
        </div>
      </aside>

      <main>
        {/* HERO */}
        <header className="hero-header">
          <div className="hero-copy">
            <div className="section-kicker">
              <Sparkles size={15} />
              SPACES BUILT INTELLIGENTLY
            </div>

            <h1>
              Space,
              <br />
              shaped around <em>you.</em>
            </h1>

            <p>
              Design residential spaces, explore regulatory evidence
              and understand the decisions behind your architecture.
            </p>

            <button
              className="hero-start"
              onClick={() =>
                document.querySelector('.brief')?.scrollIntoView({
                  behavior: 'smooth',
                })
              }
            >
              Start designing
              <ArrowUpRight size={15} />
            </button>

            <div className="hero-note">
              <span />
              YOUR VISION. YOUR SPACE. YOUR DESIGN.
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-visual-label">
              <span>01 / CONCEPT</span>
              <span>RESIDENTIAL</span>
            </div>

            <div className="hero-house">
              <div className="hero-roof" />
              <div className="hero-house-body">
                <div className="hero-window left" />
                <div className="hero-window right" />
                <div className="hero-door" />
              </div>
              <div className="hero-house-shadow" />
            </div>

            <div className="hero-caption">
              <span>FORM / SPACE</span>
              <span>ARCHITECTURAL EXPLORATION</span>
            </div>
          </div>
        </header>

        {/* PROJECT LOCATION */}
        <section className="location-card">
          <div className="location-card-head">
            <div>
              <div className="section-kicker">
                <MapPin size={14} />
                PROJECT JURISDICTION
              </div>

              <h2>Where is your building site?</h2>

              <p>
                Enter any project location. FORM/SPACE uses it as context when searching the available regulatory documents.
              </p>
            </div>

            <button
              className="subtle-button"
              onClick={() => setLocationOpen(!locationOpen)}
            >
              {locationOpen ? 'Collapse' : 'Edit location'}
            </button>
          </div>

          {locationOpen && (
            <div className="location-grid">
              {(
                [
                  ['country', 'Country'],
                  ['state', 'State / region'],
                  ['city', 'City / town'],
                  ['local_authority', 'Local authority (optional)'],
                ] as const
              ).map(([key, label]) => (
                <label className="field" key={key}>
                  <span>{label}</span>
                  <input
                    value={location[key] || ''}
                    onChange={(event) =>
                      setLocation((previous) => ({
                        ...previous,
                        [key]: event.target.value,
                      }))
                    }
                    placeholder={
                      key === 'local_authority'
                        ? 'Optional — municipality / planning body'
                        : `Enter ${label.toLowerCase()}`
                    }
                  />
                </label>
              ))}
            </div>
          )}

          <div className="location-foot">
            <span>
              <MapPin size={13} />
              Current project: {locationLabel}
            </span>
            <span className="muted-note">
              Jurisdiction status: NOT VERIFIED
            </span>
          </div>
        </section>

        {/* DESIGN BRIEF */}
        <section className="brief">
          <div className="section-kicker">
            <Sparkles size={15} />
            TELL US WHAT YOU WANT TO BUILD
          </div>

          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            placeholder="Describe the home you want to create..."
          />

          <div className="brief-bottom">
            <span>
              Describe rooms, floors, orientation and special requirements.
            </span>

            <button onClick={generate} disabled={busy}>
              {busy ? (
                <>
                  <LoaderCircle className="spin" size={16} />
                  Running agents...
                </>
              ) : (
                <>
                  Generate with AI agents
                  <ArrowUpRight size={15} />
                </>
              )}
            </button>
          </div>

          {busy && (
            <p className="muted-note">
              Interpreting brief and executing the architectural workflow.
              This may take a moment.
            </p>
          )}

          {error && <p className="error">{error}</p>}
        </section>

        {/* GENERATED WORKSPACE */}
        {result && alternative ? (
          <>
            <section className="concept-heading">
              <div>
                <div className="section-kicker">DESIGN EXPLORATION</div>
                <h2>Three ways to shape your home</h2>
              </div>

              <div className="concept-count">
                {String(result.alternatives.length).padStart(2, '0')}
                <small> CONCEPTS</small>
              </div>
            </section>

            {/* DESIGN ALTERNATIVES */}
            <section className="alts">
              {result.alternatives.map((item: any, index: number) => (
                <button
                  key={item.id || `${item.strategy}-${index}`}
                  className={index === selected ? 'chosen' : ''}
                  onClick={() => {
                    setSelected(index);
                    setFloor(item.floors?.[0]?.floor ?? 0);
                  }}
                >
                  <span className="alt-number">
                    {String(index + 1).padStart(2, '0')}
                  </span>

                  <span className="alt-copy">
                    <b>
                      {[
                        'Balanced living',
                        'Linear zoning',
                        'Distributed spaces',
                      ][index] || item.name}
                    </b>
                    <small>{item.strategy?.replace(/_/g, ' ')}</small>
                  </span>

                  <span className="alt-arrow">
                    <ArrowUpRight size={17} />
                  </span>
                </button>
              ))}
            </section>

            {/* WORKSPACE */}
            <section className="workspace">
              <div className="workspace-head">
                <div>
                  <div className="section-kicker">PROJECT WORKSPACE</div>
                  <h3>
                    {alternative.name}
                    <span>
                      {' · '}
                      {alternative.strategy?.replace(/_/g, ' ')}
                    </span>
                  </h3>
                </div>

                {tab === 'design' && (
                  <div className="floor-control">
                    <Layers3 size={15} />
                    <select
                      value={floor}
                      onChange={(event) =>
                        setFloor(Number(event.target.value))
                      }
                    >
                      {alternative.floors?.map((item: any) => (
                        <option key={item.floor} value={item.floor}>
                          Floor {item.floor + 1}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </div>

              {/* WORKSPACE TABS */}
              <div className="tabs">
                {tabs.map((item) => (
                  <button
                    key={item.id}
                    className={tab === item.id ? 'chosen' : ''}
                    onClick={() => setTab(item.id)}
                  >
                    {item.label}
                  </button>
                ))}
              </div>

              {/* DESIGN */}
              {tab === 'design' && (
                <div className="design-panel">
                  <div className="design-subtabs">
                    <span>
                      <Compass size={14} />
                      3D EXPLORER
                    </span>
                    <span>2D FLOOR PLAN</span>
                  </div>

                  <Walk a={alternative} floor={floor} />

                  {floorPlan && (
                    <div className="plan-wrap">
                      <div>
                        <b>
                          Floor {floor + 1} · Spatial arrangement
                        </b>
                        <small>
                          Illustrative room blocks · Not a construction drawing
                        </small>
                      </div>
                      <Plan p={floorPlan} />
                    </div>
                  )}
                </div>
              )}

              {/* AGENT WORKFLOW */}
              {tab === 'workflow' && (
                <div className="tab-panel">
                  <div className="panel-intro">
                    <div>
                      <h3>Agent orchestration pipeline</h3>
                      <p>
                        Execution results returned by the FORM/SPACE
                        backend workflow.
                      </p>
                    </div>
                    <StatusPill status={workflowData?.status || 'COMPLETED'} />
                  </div>

                  <div className="workflow-meta">
                    <div>
                      <small>WORKFLOW ID</small>
                      <b>{workflowData?.workflow_id || 'Not returned'}</b>
                    </div>
                    <div>
                      <small>CREATED AT</small>
                      <b>
                        {workflowData?.created_at
                          ? new Date(workflowData.created_at).toLocaleString()
                          : 'Not returned'}
                      </b>
                    </div>
                  </div>

                  <h4 className="workflow-section-title">
                    <Workflow size={17} />
                    Agent execution steps
                  </h4>

                  {workflowSteps.length > 0 ? (
                    <div className="workflow-list">
                      {workflowSteps.map((step: any, index: number) => (
                        <article className="workflow-step" key={index}>
                          <div className="workflow-step-number">
                            {String(index + 1).padStart(2, '0')}
                          </div>
                          <div className="workflow-step-content">
                            <div className="workflow-step-head">
                              <b>{step.agent}</b>
                              <StatusPill status={step.status} />
                            </div>
                            <p>{step.detail}</p>
                            {step.output && (
                              <pre>{formatValue(step.output)}</pre>
                            )}
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <p className="muted-note">
                      No workflow steps were returned by the backend.
                    </p>
                  )}

                  <h4 className="workflow-section-title">
                    <Brain size={17} />
                    GraphSAGE predictions
                  </h4>

                  <div className="result-card">
                    <div className="result-card-head">
                      <div>
                        <small>GRAPH NEURAL NETWORK</small>
                        <h4>Room-type classification</h4>
                      </div>
                      <StatusPill
                        status={
                          workflowSummary.gnn ||
                          workflowResults.gnn?.status ||
                          'EXPERIMENTAL'
                        }
                      />
                    </div>

                    <p>
                      The trained GraphSAGE model predicts room types
                      from graph node features. These predictions are
                      experimental and do not generate the floor plan.
                    </p>

                    {gnnPredictions.length > 0 ? (
                      <div className="prediction-list">
                        {gnnPredictions.map((alternativeResult: any, index: number) => (
                          <article className="result-card" key={alternativeResult.alternative_id || index}>
                            <div className="result-card-head">
                              <div>
                                <small>{alternativeResult.model || 'GraphSAGE'}</small>
                                <h4>{alternativeResult.alternative_name || `Alternative ${index + 1}`}</h4>
                              </div>
                              <StatusPill status="EXPERIMENTAL" />
                            </div>

                            <p>
                              {alternativeResult.node_count ?? 0} room nodes analysed.
                              {' '}Prediction type: {alternativeResult.prediction_type || 'Room-type classification'}.
                            </p>

                            {(alternativeResult.predictions || []).map((prediction: any, nodeIndex: number) => (
                              <div className="value-row" key={nodeIndex}>
                                <span>Node {prediction.node_index ?? nodeIndex}</span>
                                <b>
                                  {prediction.predicted_room_type ||
                                    prediction.room_type ||
                                    prediction.predicted_class ||
                                    prediction.label ||
                                    'Unknown'}
                                  {prediction.confidence != null
                                    ? ` · ${(Number(prediction.confidence) * 100).toFixed(1)}%`
                                    : ''}
                                </b>
                              </div>
                            ))}

                            {alternativeResult.limitations?.length > 0 && (
                              <p className="muted-note">
                                Limitations: {alternativeResult.limitations.join(' ')}
                              </p>
                            )}
                          </article>
                        ))}
                      </div>
                    ) : (
                      <p className="muted-note">
                        The workflow did not return GraphSAGE predictions.
                        Check the GraphSAGE agent output in the backend.
                      </p>
                    )}
                  </div>

                  <h4 className="workflow-section-title">
                    <FileText size={17} />
                    Retrieved regulatory evidence
                  </h4>

                  {regulatoryEvidence.length > 0 ? (
                    regulatoryEvidence.map((item: any, index: number) => (
                      <div className="source-item" key={index}>
                        <div>
                          <FileText size={14} />
                          <b>{item.document_name || 'Regulatory document'}</b>
                        </div>
                        <small>
                          Page {item.page_number ?? 'unknown'}
                          {' · '}
                          {item.category || 'Unclassified'}
                          {item.score != null
                            ? ` · Retrieval score ${Number(item.score).toFixed(3)}`
                            : ''}
                        </small>
                        <p>{item.text || item.quoted_text || 'No text returned.'}</p>
                      </div>
                    ))
                  ) : (
                    <p className="muted-note">
                      No regulatory passages were returned.
                    </p>
                  )}

                  <div className="notice">
                    <AlertCircle size={16} />
                    <p>
                      Retrieved passages are evidence candidates.
                      They do not independently establish legal
                      applicability or statutory compliance.
                    </p>
                  </div>
                </div>
              )}

              {/* COMPLIANCE */}
              {tab === 'compliance' && (
                <div className="tab-panel">
                  <div className="panel-intro">
                    <div>
                      <h3>Regulatory compliance evidence</h3>
                      <p>
                        Retrieve potentially relevant provisions for
                        {` ${locationLabel}`}. Retrieval is not a
                        compliance certification.
                      </p>
                    </div>

                    <button
                      className="primary-action"
                      onClick={runCompliance}
                      disabled={complianceBusy}
                    >
                      {complianceBusy
                        ? 'Searching...'
                        : 'Retrieve regulatory evidence'}
                    </button>
                  </div>

                  {complianceError && (
                    <p className="error">
                      <AlertCircle size={15} />
                      {complianceError}
                    </p>
                  )}

                  {compliance?.summary && (
                    <div className="summary-grid">
                      <div>
                        <b>{compliance.summary.total_checks}</b>
                        <small>Checks</small>
                      </div>
                      <div>
                        <b>{compliance.summary.passed}</b>
                        <small>Pass</small>
                      </div>
                      <div>
                        <b>{compliance.summary.failed}</b>
                        <small>Fail</small>
                      </div>
                      <div>
                        <b>{compliance.summary.not_assessed}</b>
                        <small>Not assessed</small>
                      </div>
                    </div>
                  )}

                  {compliance?.checks?.map((check: any) => (
                    <article className="result-card" key={check.check_id}>
                      <div className="result-card-head">
                        <div>
                          <small>{check.check_id}</small>
                          <h4>{check.parameter}</h4>
                        </div>
                        <StatusPill status={check.status} />
                      </div>

                      <p>{check.explanation}</p>

                      <div className="evidence-list">
                        <b>Retrieved source passages</b>
                        {check.evidence?.map((evidence: any, index: number) => (
                          <div className="source-item" key={index}>
                            <div>
                              <FileText size={14} />
                              <b>{evidence.document_name}</b>
                            </div>
                            <small>
                              Page {evidence.page_number ?? 'unknown'}
                              {' · '}
                              Clause {evidence.clause_number || 'not extracted'}
                            </small>
                            <p>
                              {evidence.quoted_text ||
                                evidence.text ||
                                'No passage text returned.'}
                            </p>
                          </div>
                        ))}
                      </div>
                    </article>
                  ))}

                  {!compliance && !complianceBusy && (
                    <div className="empty-inline">
                      <ShieldCheck size={26} />
                      <b>
                        Compliance evidence has not been retrieved yet
                      </b>
                      <p>
                        Run the evidence search to view matching
                        regulatory passages.
                      </p>
                    </div>
                  )}

                  {compliance?.source_gaps?.map((gap: string, index: number) => (
                    <p className="muted-note" key={index}>
                      Source gap: {gap}
                    </p>
                  ))}
                </div>
              )}

              {/* SUSTAINABILITY */}
              {tab === 'sustainability' && (
                <div className="tab-panel">
                  <div className="panel-intro sustainability-intro">
                    <div>
                      <div className="section-kicker">ENVIRONMENTAL PERFORMANCE</div>
                      <h3>Sustainability scorecards</h3>
                      <p>
                        Separate assessments for GRIHA V6 and SVAGRIHA V3.
                        Scores are shown only when verified criterion-level data is available.
                      </p>
                    </div>
                    <StatusPill status={sustainability.status || 'NOT_ASSESSED'} />
                  </div>

                  <div className="sustainability-grid">
                    {[
                      {
                        id: 'griha',
                        title: 'GRIHA Version 6',
                        subtitle: 'Comprehensive green building rating',
                        assessment: grihaAssessment,
                        max: 100,
                        unit: 'points',
                        criteria: 'Energy · Water · Materials · Waste · Site',
                      },
                      {
                        id: 'svagriha',
                        title: 'SVAGRIHA V3',
                        subtitle: 'Small-project green building rating',
                        assessment: svagrihaAssessment,
                        max: 50,
                        unit: 'points',
                        criteria: 'Site · Energy · Water · Materials · Waste',
                      },
                    ].map((item) => {
                      const scoreValue =
                        item.assessment.score ??
                        item.assessment.total_score ??
                        item.assessment.awarded_points ??
                        null;
                      const maxValue =
                        item.assessment.max_points ??
                        item.assessment.applicable_points ??
                        item.max;
                      const numericScore =
                        scoreValue !== null && Number.isFinite(Number(scoreValue))
                          ? Number(scoreValue)
                          : null;
                      const progress =
                        numericScore !== null && Number(maxValue) > 0
                          ? Math.max(0, Math.min(100, (numericScore / Number(maxValue)) * 100))
                          : 0;

                      let band = 'Awaiting evidence';
                      let bandClass = 'band-pending';

                      if (numericScore !== null && item.id === 'griha') {
                        if (numericScore >= 86) { band = 'Excellent · 5 star band'; bandClass = 'band-best'; }
                        else if (numericScore >= 71) { band = 'Very good · 4 star band'; bandClass = 'band-good'; }
                        else if (numericScore >= 56) { band = 'Good · 3 star band'; bandClass = 'band-good'; }
                        else if (numericScore >= 41) { band = 'Developing · 2 star band'; bandClass = 'band-watch'; }
                        else if (numericScore >= 25) { band = 'Entry · 1 star band'; bandClass = 'band-watch'; }
                        else { band = 'Below rating threshold'; bandClass = 'band-low'; }
                      }

                      if (numericScore !== null && item.id === 'svagriha') {
                        if (numericScore >= 45) { band = 'Excellent · 5 star band'; bandClass = 'band-best'; }
                        else if (numericScore >= 40) { band = 'Very good · 4 star band'; bandClass = 'band-good'; }
                        else if (numericScore >= 35) { band = 'Good · 3 star band'; bandClass = 'band-good'; }
                        else if (numericScore >= 30) { band = 'Developing · 2 star band'; bandClass = 'band-watch'; }
                        else if (numericScore >= 25) { band = 'Entry · 1 star band'; bandClass = 'band-watch'; }
                        else { band = 'Below rating threshold'; bandClass = 'band-low'; }
                      }

                      return (
                        <article className="sustainability-card" key={item.id}>
                          <div className="scorecard-top">
                            <div className="score-icon">
                              {item.id === 'griha' ? <Leaf size={20} /> : <Building2 size={20} />}
                            </div>
                            <StatusPill status={item.assessment.status || 'NOT_ASSESSED'} />
                          </div>
                          <h4>{item.title}</h4>
                          <p className="scorecard-subtitle">{item.subtitle}</p>

                          <div className="score-display">
                            <div className="score-number">
                              {numericScore === null ? '—' : numericScore}
                              <span>{numericScore === null ? 'No score' : `/ ${maxValue} ${item.unit}`}</span>
                            </div>
                            <span className={`performance-band ${bandClass}`}>{band}</span>
                          </div>

                          <div className="score-track" aria-label="Assessment score">
                            <div className="score-fill" style={{ width: `${progress}%` }} />
                          </div>

                          <div className="scorecard-criteria">{item.criteria}</div>

                          {item.assessment.rating && (
                            <div className="rating-result">
                              <span>Assessment rating</span>
                              <b>{item.assessment.rating}</b>
                            </div>
                          )}

                          <p className="scorecard-message">
                            {item.assessment.message ||
                              (numericScore === null
                                ? 'Score pending: verified criterion-level evidence and mandatory checks have not yet been supplied.'
                                : 'Indicative score band only. Confirm eligibility, applicable criteria and mandatory requirements before interpreting a rating.')}
                          </p>
                        </article>
                      );
                    })}
                  </div>

                  <div className="score-legend">
                    <b>How to read the result</b>
                    <div>
                      <span className="legend-dot best" /> Excellent
                      <span className="legend-dot good" /> Good
                      <span className="legend-dot watch" /> Developing
                      <span className="legend-dot pending" /> Not assessed
                    </div>
                    <p>
                      These bands are indicative displays of the published score thresholds,
                      not an official certification. No score is inferred from the floor plan.
                    </p>
                  </div>

                  <div className="notice">
                    <AlertCircle size={17} />
                    <p>
                      Statutory building-code compliance and green-building ratings are different
                      assessments. Add verified evidence for each criterion before calculating
                      points or presenting a final rating.
                    </p>
                  </div>
                </div>
              )}

              {/* RAG RETRIEVAL */}
              {tab === 'qa' && (
                <div className="tab-panel qa-panel">
                  <div className="panel-intro">
                    <div>
                      <h3>Regulatory document retrieval</h3>
                      <p>
                        Search indexed regulatory documents and view
                        matching passages, source documents and page
                        references. Retrieval only — no LLM-generated
                        answers.
                      </p>
                    </div>
                    <StatusPill status="RETRIEVAL ONLY" />
                  </div>

                  <div className="suggested-questions">
                    {[
                      'What are the natural ventilation requirements?',
                      'How is FAR calculated?',
                      'Which regulations govern residential setbacks?',
                      'What does NBC say about daylight?',
                    ].map((item) => (
                      <button
                        key={item}
                        onClick={() => setQuestion(item)}
                      >
                        {item}
                      </button>
                    ))}
                  </div>

                  <div className="question-box">
                    <textarea
                      value={question}
                      onChange={(event) => setQuestion(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' && !event.shiftKey) {
                          event.preventDefault();
                          askQuestion();
                        }
                      }}
                      placeholder="Enter a query to search your regulatory documents..."
                    />

                    <button
                      onClick={askQuestion}
                      disabled={qaBusy || !question.trim()}
                    >
                      {qaBusy ? (
                        <LoaderCircle className="spin" size={16} />
                      ) : (
                        <Send size={16} />
                      )}
                      {qaBusy ? 'Retrieving...' : 'Retrieve'}
                    </button>
                  </div>

                  {qaError && (
                    <p className="error">
                      <AlertCircle size={15} />
                      {qaError}
                    </p>
                  )}

                  {qaAnswer && (
                    <article className="answer-card">
                      <div className="answer-title">
                        <MessageCircle size={17} />
                        <b>Retrieved document passages</b>
                      </div>

                      <p>{qaAnswer.answer}</p>

                      {qaAnswer.evidence?.map((item: any, index: number) => (
                        <div className="source-item" key={index}>
                          <div>
                            <FileText size={14} />
                            <b>{item.document_name}</b>
                          </div>
                          <small>
                            Page {item.page_number ?? 'unknown'}
                            {' · '}
                            Clause {item.clause_number || 'not extracted'}
                          </small>
                          <p>
                            {item.quoted_text ||
                              item.text ||
                              'No extracted passage text was returned.'}
                          </p>
                        </div>
                      ))}

                      <p className="muted-note">
                        Verify document version, jurisdiction and
                        applicability before using retrieved passages.
                      </p>
                    </article>
                  )}

                  {!qaAnswer && !qaError && (
                    <div className="empty-inline">
                      <MessageCircle size={26} />
                      <b>Search your regulatory knowledge base</b>
                      <p>
                        Enter a query to retrieve relevant passages
                        from your indexed documents.
                      </p>
                    </div>
                  )}

                  {qaHistory.length > 0 && (
                    <div className="qa-history">
                      <b>Recent searches</b>
                      {qaHistory
                        .slice(-5)
                        .reverse()
                        .map((item, index) => (
                          <button
                            key={index}
                            onClick={() => {
                              setQuestion(item.question);
                              setQaAnswer(item.answer);
                            }}
                          >
                            {item.question}
                          </button>
                        ))}
                    </div>
                  )}
                </div>
              )}

              {/* REPORT */}
              {tab === 'report' && (
                <div className="tab-panel">
                  <div className="panel-intro">
                    <div>
                      <h3>Project assessment report</h3>
                      <p>
                        Summary of the design, agent workflow and
                        regulatory evidence.
                      </p>
                    </div>
                    <StatusPill
                      status={
                        compliance?.summary?.overall_status ||
                        'NOT_ASSESSED'
                      }
                    />
                  </div>

                  <div className="report-block">
                    <h4>Project details</h4>
                    <p><b>Location:</b> {locationLabel}</p>
                    <p>
                      <b>Local authority:</b>{' '}
                      {location.local_authority || 'Not verified'}
                    </p>
                    <p><b>Selected concept:</b> {alternative.name}</p>
                    <p>
                      <b>Rooms:</b> {alternative.room_count}
                      {' · '}
                      <b>Floors:</b> {alternative.floors?.length}
                    </p>
                  </div>

                  <div className="report-block">
                    <h4>Agent workflow summary</h4>
                    <p>
                      <b>Workflow ID:</b>{' '}
                      {workflowData?.workflow_id || 'Not available'}
                    </p>
                    <p>
                      <b>Alternatives:</b>{' '}
                      {workflowSummary.alternatives ?? result.alternatives.length}
                    </p>
                    <p>
                      <b>GraphSAGE:</b>{' '}
                      {workflowSummary.gnn || 'Not returned'}
                    </p>
                    <p>
                      <b>Regulatory passages:</b>{' '}
                      {workflowSummary.regulatory_passages ??
                        regulatoryEvidence.length}
                    </p>
                  </div>

                  <div className="report-block">
                    <h4>Compliance summary</h4>
                    <p>
                      {compliance
                        ? `${compliance.summary?.passed ?? 0} passed, ${compliance.summary?.failed ?? 0} failed, ${compliance.summary?.not_assessed ?? 0} not assessed.`
                        : 'No separate compliance analysis retrieved yet.'}
                    </p>
                    <p className="muted-note">
                      This prototype does not issue statutory approvals
                      or certify code compliance.
                    </p>
                  </div>

                  <button
                    className="primary-action"
                    onClick={() => window.print()}
                  >
                    <FileText size={15} />
                    Print / save report as PDF
                  </button>
                </div>
              )}
            </section>

            {/* PROJECT METRICS */}
            <section className="stats">
              <div>
                <small>ROOMS GENERATED</small>
                <b>{alternative.room_count}</b>
              </div>
              <div>
                <small>FLOORS</small>
                <b>{alternative.floors?.length}</b>
              </div>
              <div>
                <small>RAG INDEX</small>
                <b>1,433 CHUNKS</b>
              </div>
              <div>
                <small>AGENT STEPS</small>
                <b>{workflowSteps.length}</b>
              </div>
            </section>
          </>
        ) : (
          <div className="empty">
            <div className="empty-house">
              <House size={38} strokeWidth={1.5} />
            </div>
            <div className="section-kicker">
              YOUR DESIGN JOURNEY STARTS HERE
            </div>
            <h2>Your next space starts with a sentence.</h2>
            <p>
              Describe your home above and execute the complete
              architectural agent workflow.
            </p>
            <button onClick={generate} disabled={busy}>
              {busy ? 'Running agents...' : 'Create my concepts ↗'}
            </button>
          </div>
        )}

        <footer>
          FORM/SPACE · RESEARCH PROTOTYPE · CONCEPTUAL OUTPUTS
          ONLY — NOT FOR CONSTRUCTION
        </footer>
      </main>
    </div>
  );
}
