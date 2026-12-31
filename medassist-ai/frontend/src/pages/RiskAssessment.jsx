import { forwardRef, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errMsg } from "../api";

const DISCLAIMER =
  "MedAssist AI is an educational prototype and does not provide a medical diagnosis. Its predictions and risk assessments " +
  "should not replace advice from a qualified healthcare professional. Seek urgent medical care for emergency symptoms.";

// Display labels for the values the backend returns (the backend decides the values; this only words them).
const CATEGORY = {
  LOW: ["Low", "ra-cat-low"],
  MODERATE: ["Moderate", "ra-cat-moderate"],
  HIGH: ["High", "ra-cat-high"],
  CRITICAL: ["Very high", "ra-cat-critical"],
  UNKNOWN: ["Not determined", "ra-cat-unknown"],
};
const SEVERITY = { MILD: "Mild", MODERATE: "Moderate", SEVERE: "Severe", UNKNOWN: "Not determined" };
const PREDICTION_STATUS = {
  available: "Available",
  unavailable: "Not available",
  invalid: "Ignored (failed validation)",
  mismatched: "Rejected (belonged to a different assessment)",
};

const pretty = (name) => {
  const t = String(name).replace(/_/g, " ").trim();
  return t.charAt(0).toUpperCase() + t.slice(1);
};
const when = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "Unknown date" : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
};

/** "" -> null (not provided). Otherwise a whole number inside [min, max], or an error message. */
function parseOptional(text, min, max, what) {
  const t = String(text ?? "").trim();
  if (t === "") return { value: null };
  if (!/^\d+$/.test(t) || Number(t) < min || Number(t) > max) {
    return { error: `${what}: enter a whole number from ${min} to ${max}, or leave it blank.` };
  }
  return { value: Number(t) };
}

export default function RiskAssessment() {
  const [searchParams] = useSearchParams();
  const preselectedId = searchParams.get("symptom_assessment_id") || "";

  const [list, setList] = useState({ loading: true, error: "", items: [] });
  const [selectedId, setSelectedId] = useState(preselectedId);
  const [details, setDetails] = useState({}); // { symptomName: { intensity: "", duration: "" } }
  const [submitted, setSubmitted] = useState(false); // show validation messages only after the first attempt
  const [busy, setBusy] = useState(false);
  const [runError, setRunError] = useState("");
  const [result, setResult] = useState(null); // { data, reused }
  const busyRef = useRef(false);
  const seqRef = useRef(0);
  const resultRef = useRef(null);

  const load = () => {
    setList((l) => ({ ...l, loading: true, error: "" }));
    api
      .get("/symptoms/assessments")
      .then((r) => {
        const items = Array.isArray(r.data) ? r.data : [];
        setList({ loading: false, error: "", items });
        if (preselectedId && items.some((a) => String(a.id) === String(preselectedId))) {
          setSelectedId(String(preselectedId));
        }
      })
      .catch((e) => setList({ loading: false, error: errMsg(e), items: [] }));
  };
  useEffect(load, [preselectedId]); // eslint-disable-line react-hooks/exhaustive-deps

  const selected = useMemo(() => list.items.find((a) => String(a.id) === selectedId) || null, [list.items, selectedId]);

  const choose = (id) => {
    if (busyRef.current) return;
    seqRef.current += 1; // anything still in flight belongs to the previous selection
    setSelectedId(id);
    setDetails({});
    setSubmitted(false);
    setRunError("");
    setResult(null);
  };

  const setField = (name, field, value) => setDetails((d) => ({ ...d, [name]: { ...(d[name] || {}), [field]: value } }));

  // Validation of every entered value.
  const parsed = useMemo(() => {
    const out = {};
    for (const name of selected?.selected_symptoms || []) {
      const raw = details[name] || {};
      out[name] = {
        intensity: parseOptional(raw.intensity, 1, 10, "Intensity"),
        duration: parseOptional(raw.duration, 0, 3650, "Duration"),
      };
    }
    return out;
  }, [selected, details]);
  const hasErrors = Object.values(parsed).some((p) => p.intensity.error || p.duration.error);

  useEffect(() => {
    if (result && resultRef.current) {
      resultRef.current.focus();
      resultRef.current.scrollIntoView?.({ behavior: "smooth", block: "start" });
    }
  }, [result]);

  const run = async (e) => {
    e.preventDefault();
    if (busyRef.current || !selected) return; // blocks double clicks / double Enter
    setSubmitted(true);
    setRunError("");
    if (hasErrors) return;

    const symptom_details = Object.entries(parsed)
      .filter(([, p]) => p.intensity.value !== null || p.duration.value !== null)
      .map(([name, p]) => ({ name, intensity: p.intensity.value, duration_days: p.duration.value }));

    const seq = ++seqRef.current;
    busyRef.current = true;
    setBusy(true);
    setResult(null);
    try {
      const res = await api.post("/v1/risk-assessments", { symptom_assessment_id: String(selected.id), symptom_details });
      if (seq === seqRef.current) setResult({ data: res.data, reused: res.status === 200 });
    } catch (err) {
      if (seq === seqRef.current) {
        setRunError(
          err.response?.status === 404
            ? "That symptom assessment could not be found. Please reload the page and choose another."
            : errMsg(err)
        );
      }
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  };

  return (
    <div className="container ra-page">
      <header className="card ra-header">
        <h1>Risk Assessment</h1>
        <p className="muted">
          Choose one of your saved symptom assessments and, if you can, add how strong each symptom is and how long you have had
          it. MedAssist AI then combines this with your medical history to give a preliminary risk category with an explanation.
          It is an educational prototype, not a diagnosis.
        </p>
      </header>

      {/* Step 1 */}
      <section className="card" aria-labelledby="ra-step1">
        <h2 id="ra-step1"><span className="ra-step">1</span> Choose a saved symptom assessment</h2>
        {list.loading && <p className="muted" role="status">Loading your symptom assessments…</p>}
        {list.error && (
          <div className="alert error" role="alert">
            {list.error}{" "}
            <button type="button" className="secondary small" onClick={load}>Try again</button>
          </div>
        )}
        {!list.loading && !list.error && list.items.length === 0 && (
          <div className="ra-empty">
            <p><strong>You have no saved symptom assessments yet.</strong></p>
            <p className="muted">A risk assessment is based on a symptom assessment, so please create one first.</p>
            <Link to="/symptoms" className="ra-linkbutton">Create a symptom assessment</Link>
          </div>
        )}
        {list.items.length > 0 && (
          <fieldset className="ra-fieldset" disabled={busy}>
            <legend className="ra-sr">Saved symptom assessments</legend>
            <ul className="ra-choices">
              {list.items.map((a) => {
                const id = String(a.id);
                return (
                  <li key={id}>
                    <label className={`ra-choice${selectedId === id ? " is-selected" : ""}`}>
                      <input type="radio" name="symptom-assessment" value={id} checked={selectedId === id} onChange={() => choose(id)} />
                      <span>
                        <span className="ra-choice-date">{when(a.created_at)}</span>
                        <span className="ra-chips">
                          {(a.selected_symptoms || []).map((s) => <span className="badge" key={s}>{pretty(s)}</span>)}
                        </span>
                      </span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>
        )}
      </section>

      {/* Step 2 */}
      {selected && (
        <form className="card" onSubmit={run} noValidate aria-labelledby="ra-step2">
          <h2 id="ra-step2"><span className="ra-step">2</span> Add details <span className="muted ra-optional">(optional)</span></h2>
          <p className="muted">
            Intensity: 1 (very mild) to 10 (worst imaginable). Duration: how many days you have had the symptom.
            <strong> A blank field means “not provided”. It is not treated as zero or as “none”.</strong> Leaving details blank
            can make the result less complete.
          </p>

          <div className="ra-details">
            <div className="ra-details-head" aria-hidden="true">
              <span>Symptom</span><span>Intensity (1–10)</span><span>Duration (days)</span>
            </div>
            {(selected.selected_symptoms || []).map((name) => {
              const p = parsed[name] || { intensity: {}, duration: {} };
              const d = details[name] || {};
              const iid = `ra-i-${name}`;
              const did = `ra-d-${name}`;
              return (
                <div className="ra-detail-row" key={name}>
                  <span className="ra-detail-name">{pretty(name)}</span>
                  <div>
                    <label htmlFor={iid} className="ra-mobile-label">Intensity (1–10)</label>
                    <input
                      id={iid} type="text" inputMode="numeric" autoComplete="off" placeholder="Not provided"
                      value={d.intensity ?? ""} disabled={busy}
                      aria-invalid={submitted && !!p.intensity.error} aria-describedby={submitted && p.intensity.error ? `${iid}-e` : undefined}
                      onChange={(e) => setField(name, "intensity", e.target.value)}
                    />
                    {submitted && p.intensity.error && <div className="error-text" id={`${iid}-e`}>{p.intensity.error}</div>}
                  </div>
                  <div>
                    <label htmlFor={did} className="ra-mobile-label">Duration (days)</label>
                    <input
                      id={did} type="text" inputMode="numeric" autoComplete="off" placeholder="Not provided"
                      value={d.duration ?? ""} disabled={busy}
                      aria-invalid={submitted && !!p.duration.error} aria-describedby={submitted && p.duration.error ? `${did}-e` : undefined}
                      onChange={(e) => setField(name, "duration", e.target.value)}
                    />
                    {submitted && p.duration.error && <div className="error-text" id={`${did}-e`}>{p.duration.error}</div>}
                  </div>
                </div>
              );
            })}
          </div>

          {submitted && hasErrors && <div className="alert error" role="alert">Please correct the highlighted fields.</div>}
          {runError && <div className="alert error" role="alert">{runError}</div>}

          <div className="actions">
            <button type="submit" disabled={busy}>{busy ? "Assessing…" : "Run risk assessment"}</button>
          </div>
          {busy && <p className="muted" role="status">Running the assessment. This usually takes a moment.</p>}
        </form>
      )}

      {/* Step 3 */}
      {result && <ResultView ref={resultRef} data={result.data} reused={result.reused} />}

      <aside className="ra-disclaimer" role="note" aria-label="Medical disclaimer">
        <strong>Medical disclaimer.</strong> {DISCLAIMER}
      </aside>
    </div>
  );
}


const ResultView = forwardRef(function ResultView({ data, reused }, ref) {
  const [catLabel, catClass] = CATEGORY[data.risk_category] || CATEGORY.UNKNOWN;
  const hasScore = typeof data.risk_score === "number";
  const factors = data.risk_factors || [];
  const unavailable = data.unavailable_factors || [];

  return (
    <section className="ra-result" aria-labelledby="ra-result-title">
      <h2 id="ra-result-title" tabIndex={-1} ref={ref}><span className="ra-step">3</span> Your result</h2>
      <div className="alert success" role="status">
        {reused
          ? "These are the same inputs as an earlier assessment, so the saved result is shown."
          : "Risk assessment completed and saved."}
      </div>

      {data.emergency_flag && (
        <div className="ra-emergency" role="alert">
          <h3>Emergency warning</h3>
          <p>Your reported symptoms include possible warning signs.</p>
          <ul>
            {(data.emergency_reasons || []).map((r, i) => (
              <li key={`${r.rule_id}-${i}`}><strong>{r.label}</strong> ({pretty(r.symptom)}): {r.basis}</li>
            ))}
          </ul>
          <NextSteps items={data.guidance} urgent />
        </div>
      )}

      <div className="ra-tiles">
        <div className={`ra-tile ${catClass}`}>
          <span className="ra-tile-label">Risk category</span>
          <span className="ra-tile-value">{catLabel}</span>
        </div>
        <div className="ra-tile">
          <span className="ra-tile-label">Severity</span>
          <span className="ra-tile-value">{SEVERITY[data.severity_level] || data.severity_level}</span>
        </div>
        <div className="ra-tile">
          <span className="ra-tile-label">Risk score</span>
          <span className="ra-tile-value">{hasScore ? <>{data.risk_score}<small> / 100</small></> : "Not calculated"}</span>
          {!hasScore && <span className="ra-tile-note">Not enough information was provided.</span>}
        </div>
        <div className="ra-tile">
          <span className="ra-tile-label">Disease prediction</span>
          <span className="ra-tile-value ra-small">{PREDICTION_STATUS[data.prediction_status] || data.prediction_status}</span>
        </div>
      </div>

      <div className="card">
        <h3>Explanation</h3>
        <p>{data.explanation}</p>
      </div>

      {!data.emergency_flag && (
        <div className="card"><NextSteps items={data.guidance} /></div>
      )}

      <div className="card">
        <h3>What contributed to the score</h3>
        {factors.length === 0 ? (
          <p className="muted">No score was calculated, so there are no contributing factors to show.</p>
        ) : (
          <ul className="ra-factors">
            {factors.map((f) => (
              <li key={f.key}>
                <div className="ra-factor-top"><strong>{f.label}</strong><span>{f.contribution} points</span></div>
                <div className="ra-meter" aria-hidden="true"><span style={{ width: `${Math.max(0, Math.min(100, f.contribution))}%` }} /></div>
                <p className="muted">{f.rationale}</p>
              </li>
            ))}
          </ul>
        )}
        {unavailable.length > 0 && (
          <>
            <h4>Information that was not available</h4>
            <ul className="ra-plain">
              {unavailable.map((u) => <li key={u.key}><strong>{u.label}:</strong> {u.reason}</li>)}
            </ul>
          </>
        )}
      </div>

      <Prediction status={data.prediction_status} summary={data.prediction_summary} />

      <div className="card">
        <h3>Next Step: Preliminary Care &amp; Lifestyle Guidance</h3>
        <p className="muted">
          Generate structured healthcare, preventive care, lifestyle, and follow-up guidance based on this assessment.
        </p>
        <div className="actions">
          <Link to={`/recommendations?risk_assessment_id=${data.assessment_id}`}>
            <button type="button">View Treatment &amp; Care Recommendations</button>
          </Link>
        </div>
      </div>

      <p className="muted ra-meta">
        Methodology {data.methodology_version} · {data.validation_status} · Saved {when(data.created_at)}
      </p>
    </section>
  );
});

function NextSteps({ items, urgent }) {
  if (!items || items.length === 0) return null;
  return (
    <div className={urgent ? "ra-steps urgent" : "ra-steps"}>
      <h3>Recommended next steps</h3>
      <ul>{items.map((g, i) => <li key={i}>{g}</li>)}</ul>
    </div>
  );
}

function Prediction({ status, summary }) {
  const top = Array.isArray(summary?.top) ? summary.top : [];
  const isProbability = summary?.score_type === "probability";
  const ignored = summary?.ignored_symptoms || [];
  return (
    <div className="card">
      <h3>Possible conditions the model associates with your symptoms</h3>
      {status !== "available" || top.length === 0 ? (
        <p className="muted">
          {summary?.error ||
            (status === "available"
              ? "The model returned no conditions."
              : "No disease prediction is included in this assessment.")}
          {" "}Your risk assessment above does not depend on it.
        </p>
      ) : (
        <>
          {summary.is_fixture && <div className="alert error">Development sample data. This is not a real prediction.</div>}
          <ol className="ra-predictions">
            {top.map((p, i) => (
              <li key={`${p.disease}-${i}`}>
                <span className="ra-rank" aria-label={`Rank ${i + 1}`}>{i + 1}</span>
                <span className="ra-pred-name">{p.disease}</span>
                <span className="ra-pred-score">
                  {isProbability && typeof p.confidence === "number"
                    ? `Model confidence: ${Math.round(p.confidence * 100)}%`
                    : typeof p.score === "number" ? `Model score: ${p.score.toFixed(2)}` : ""}
                </span>
              </li>
            ))}
          </ol>
          {!isProbability && (
            <p className="muted ra-caption">
              These are ranking scores from a support-vector-machine model. A higher score means the model leans more towards that
              condition (negative values are normal). They are <strong>not probabilities or percentages</strong> and do not
              show how likely a condition is.
            </p>
          )}
          {ignored.length > 0 && (
            <p className="muted ra-caption">Not recognised by the model, so not used: {ignored.map(pretty).join(", ")}.</p>
          )}
          <p className="muted ra-caption">
            This is a list of possibilities, not a diagnosis. The model was trained on a small educational dataset and has not been
            clinically validated. It was not used to calculate your risk score.
            {summary.model_version ? ` Model: ${summary.model_version}.` : ""}
          </p>
        </>
      )}
    </div>
  );
}