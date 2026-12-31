import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errMsg } from "../api";

export default function SymptomAnalysis() {
  const [options, setOptions] = useState([]);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState([]);
  const [correlations, setCorrelations] = useState([]);
  const [loadingCorr, setLoadingCorr] = useState(false);
  const [msg, setMsg] = useState({ type: "", text: "" });
  const [savedAssessmentId, setSavedAssessmentId] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api
      .get("/symptoms")
      .then((r) => setOptions(r.data))
      .catch((e) => setMsg({ type: "error", text: errMsg(e) }));
  }, []);

  useEffect(() => {
    if (selected.length === 0) {
      setCorrelations([]);
      return;
    }

    let cancelled = false;
    setLoadingCorr(true);
    api
      .get("/symptoms/correlations", {
        params: { selected: selected.join(","), limit: 6 },
      })
      .then((r) => {
        if (!cancelled) {
          setCorrelations(r.data?.correlated_symptoms || []);
        }
      })
      .catch(() => {
        if (!cancelled) setCorrelations([]);
      })
      .finally(() => {
        if (!cancelled) setLoadingCorr(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selected]);

  const labelOf = (name) => options.find((o) => o.name === name)?.label || name.replace(/_/g, " ");

  const toggle = (name) => {
    setMsg({ type: "", text: "" });
    setSavedAssessmentId(null);
    setSelected((cur) => (cur.includes(name) ? cur.filter((s) => s !== name) : [...cur, name]));
  };

  const visible = options.filter((o) => o.label.toLowerCase().includes(search.trim().toLowerCase()));

  const submit = async () => {
    if (selected.length === 0) return setMsg({ type: "error", text: "Please select at least one symptom." });
    setSaving(true);
    try {
      const { data } = await api.post("/symptoms/assessments", { symptoms: selected });
      setMsg({ type: "success", text: data.message });
      setSavedAssessmentId(data.assessment?.id || null);
      setSelected([]);
      setCorrelations([]);
    } catch (err) {
      setMsg({ type: "error", text: errMsg(err) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container">
      <div className="card">
        <h2>Symptom Analysis</h2>
        <p className="muted">
          Select the symptoms you are experiencing. This gives preliminary information only and is not a medical
          diagnosis. For serious symptoms such as chest pain or difficulty breathing, seek medical attention.
        </p>
        {msg.text && (
          <div className={`alert ${msg.type}`}>
            {msg.text}{" "}
            {savedAssessmentId && (
              <Link to="/risk-assessment" style={{ fontWeight: 600, marginLeft: 8 }}>
                Proceed to Risk Assessment &rarr;
              </Link>
            )}
          </div>
        )}

        <label>Search symptoms</label>
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="e.g. head" />

        <div style={{ marginTop: 10 }}>
          {visible.length === 0 ? (
            <p className="muted">No matching symptoms.</p>
          ) : (
            visible.map((o) => (
              <button
                key={o.name}
                type="button"
                className={selected.includes(o.name) ? "small" : "small secondary"}
                style={{ margin: "4px" }}
                onClick={() => toggle(o.name)}
              >
                {o.label}
              </button>
            ))
          )}
        </div>
      </div>

      {selected.length > 0 && (
        <div className="card">
          <h3>Related Symptoms (Correlation Analysis)</h3>
          <p className="muted" style={{ fontSize: "0.9rem" }}>
            Symptoms commonly reported alongside your current selection. Click any symptom below if you are also
            experiencing it:
          </p>
          {loadingCorr ? (
            <p className="muted">Analyzing symptom correlations...</p>
          ) : correlations.length === 0 ? (
            <p className="muted">No additional correlated symptoms found for this combination.</p>
          ) : (
            <div>
              {correlations.map((c) => (
                <button
                  key={c.name}
                  type="button"
                  className="small secondary"
                  style={{ margin: "4px" }}
                  onClick={() => toggle(c.name)}
                  title={`Co-occurs with ${c.matched_with.map(labelOf).join(", ")} (${c.co_occurrence_pct}%)`}
                >
                  + {c.label}{" "}
                  <span className="muted" style={{ fontSize: "0.75rem" }}>
                    ({c.co_occurrence_pct}%)
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="card">
        <h2>Selected symptoms ({selected.length})</h2>
        {selected.length === 0 ? (
          <p className="muted">Nothing selected yet.</p>
        ) : (
          <div>
            {selected.map((s) => (
              <span key={s} className="badge" style={{ margin: "4px" }}>
                {labelOf(s)}{" "}
                <button
                  type="button"
                  className="small danger"
                  onClick={() => toggle(s)}
                  aria-label={`Remove ${labelOf(s)}`}
                >
                  x
                </button>
              </span>
            ))}
          </div>
        )}
        <div className="actions">
          <button onClick={submit} disabled={saving}>
            {saving ? "Saving..." : "Submit symptoms"}
          </button>
          {selected.length > 0 && (
            <button
              type="button"
              className="secondary"
              onClick={() => {
                setSelected([]);
                setCorrelations([]);
              }}
            >
              Clear all
            </button>
          )}
        </div>
      </div>
    </div>
  );
}