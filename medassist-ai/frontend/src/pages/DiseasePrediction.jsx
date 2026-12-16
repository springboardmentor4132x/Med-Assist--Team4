import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api, { errMsg } from "../api";

const pretty = (name) => {
  const t = String(name).replace(/_/g, " ").trim();
  return t.charAt(0).toUpperCase() + t.slice(1);
};

const when = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? "Unknown date"
    : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
};

export default function DiseasePrediction() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [list, setList] = useState({ loading: true, error: "", items: [] });
  const [selectedId, setSelectedId] = useState(searchParams.get("symptom_assessment_id") || "");
  const [busy, setBusy] = useState(false);
  const [runError, setRunError] = useState("");
  const [result, setResult] = useState(null);

  const load = () => {
    setList((l) => ({ ...l, loading: true, error: "" }));
    api
      .get("/symptoms/assessments")
      .then((r) => {
        const items = Array.isArray(r.data) ? r.data : [];
        setList({ loading: false, error: "", items });
        const pre = searchParams.get("symptom_assessment_id");
        if (pre && items.some((a) => String(a.id) === String(pre))) {
          setSelectedId(String(pre));
        }
      })
      .catch((e) => setList({ loading: false, error: errMsg(e), items: [] }));
  };

  useEffect(load, [searchParams]);

  const selected = useMemo(
    () => list.items.find((a) => String(a.id) === selectedId) || null,
    [list.items, selectedId]
  );

  const runPrediction = async () => {
    if (!selected || busy) return;
    setBusy(true);
    setRunError("");
    setResult(null);
    try {
      const { data } = await api.post("/v1/disease-predictions", {
        symptom_assessment_id: String(selected.id),
      });
      setResult(data);
    } catch (err) {
      setRunError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const carryForward = () => {
    if (!selected) return;
    navigate(`/risk-assessment?symptom_assessment_id=${encodeURIComponent(selected.id)}`);
  };

  return (
    <div className="container ra-page">
      <div className="card">
        <h1>Disease Prediction</h1>
        <p className="muted">
          Select a saved symptom assessment to run Module 3&apos;s machine learning disease prediction,
          then carry forward to Risk Assessment (Module 4).
        </p>
      </div>

      <div className="card">
        <h2>
          <span className="ra-step">1</span> Choose a symptom assessment
        </h2>
        {list.loading && <p className="muted">Loading your symptom assessments…</p>}
        {!list.loading && list.error && (
          <div className="alert error">
            {list.error}{" "}
            <button type="button" className="secondary small" onClick={load}>
              Retry
            </button>
          </div>
        )}
        {!list.loading && !list.error && list.items.length === 0 && (
          <div className="ra-empty">
            <p className="muted">You haven&apos;t submitted any symptoms yet.</p>
            <Link className="ra-linkbutton" to="/symptoms">
              Go to Symptom Analysis
            </Link>
          </div>
        )}
        {!list.loading && !list.error && list.items.length > 0 && (
          <ul className="ra-choices">
            {list.items.map((a) => {
              const id = String(a.id);
              const isSelected = selectedId === id;
              return (
                <li key={id}>
                  <label className={`ra-choice${isSelected ? " is-selected" : ""}`}>
                    <input
                      type="radio"
                      name="dp-assessment"
                      checked={isSelected}
                      onChange={() => {
                        setSelectedId(id);
                        setResult(null);
                        setRunError("");
                      }}
                    />
                    <div>
                      <span className="ra-choice-date">{when(a.created_at)}</span>
                      <div className="ra-chips">
                        {(a.selected_symptoms || []).map((s) => (
                          <span key={s} className="badge">
                            {pretty(s)}
                          </span>
                        ))}
                      </div>
                    </div>
                  </label>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {selected && (
        <div className="card">
          <h2>
            <span className="ra-step">2</span> Run Disease Prediction
          </h2>
          <p className="muted">
            Selected symptoms: {(selected.selected_symptoms || []).map(pretty).join(", ")}
          </p>
          {runError && <div className="alert error">{runError}</div>}
          <div className="actions">
            <button type="button" onClick={runPrediction} disabled={busy}>
              {busy ? "Predicting…" : "Predict Disease"}
            </button>
            <button type="button" className="secondary" onClick={carryForward}>
              Skip to Risk Assessment
            </button>
          </div>
        </div>
      )}

      {result && (
        <div className="card">
          <h2>
            <span className="ra-step">3</span> Predicted Disease Categories
          </h2>
          {result.status !== "available" ? (
            <div className="alert error">
              {result.error || "Disease prediction is currently unavailable for these symptoms."}
            </div>
          ) : (
            <>
              <p className="muted">
                Top {result.predictions.length} predicted categories in descending order
                {result.model_version ? ` (${result.model_version})` : ""}.
              </p>
              <ul className="ra-predictions">
                {result.predictions.map((p, idx) => {
                  const isProb = result.score_type === "probability";
                  const val = isProb ? p.confidence : p.score;
                  const label =
                    typeof val === "number"
                      ? isProb
                        ? `Confidence: ${(val * 100).toFixed(1)}%`
                        : `SVM decision score: ${val.toFixed(3)}`
                      : "Ranked prediction";
                  return (
                    <li key={`${p.disease}-${idx}`}>
                      <span className="ra-rank">{idx + 1}</span>
                      <span className="ra-pred-name">{p.disease}</span>
                      <span className="ra-pred-score">{label}</span>
                    </li>
                  );
                })}
              </ul>
              {result.used_symptoms?.length > 0 && (
                <p className="ra-caption muted">
                  Used symptoms: {result.used_symptoms.map(pretty).join(", ")}
                </p>
              )}
              {result.ignored_symptoms?.length > 0 && (
                <p className="ra-caption muted">
                  Ignored (unmapped) symptoms: {result.ignored_symptoms.map(pretty).join(", ")}
                </p>
              )}
            </>
          )}

          <div className="actions">
            <button type="button" onClick={carryForward}>
              Carry Forward to Risk Assessment →
            </button>
          </div>
        </div>
      )}

      {result?.disclaimer && (
        <aside className="ra-disclaimer" role="note" aria-label="Medical disclaimer">
          <strong>Medical disclaimer.</strong> {result.disclaimer}
        </aside>
      )}
    </div>
  );
}