import { useState } from "react";
import api, { errMsg } from "../api";
import MedicalContextCard from "../components/MedicalContextCard";

const SYMPTOMS = [
  { key: "fever", label: "Fever" },
  { key: "cough", label: "Cough" },
  { key: "fatigue", label: "Fatigue" },
  { key: "difficulty_breathing", label: "Difficulty Breathing" },
];

const CONFIDENCE_COLORS = {
  High: { bg: "#dcfce7", text: "#166534" },
  Moderate: { bg: "#fef3c7", text: "#92400e" },
  Low: { bg: "#fee2e2", text: "#991b1b" },
};

export default function SymptomAnalysis() {
  const [form, setForm] = useState({
    fever: false,
    cough: false,
    fatigue: false,
    difficulty_breathing: false,
    blood_pressure: "Normal",
    cholesterol_level: "Normal",
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const toggleSymptom = (key) => {
    setForm((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handlePredict = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post("/predict", form);
      setResult(res.data);
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h2>Symptom Analysis &amp; Disease Prediction</h2>
      <p className="muted" style={{ marginBottom: 16 }}>
        Review your clinical history context, select your current symptoms, and run the Random Forest prediction engine.
      </p>

      {/* Module 2: Medical History Context */}
      <MedicalContextCard />

      {/* Module 3: Symptom & Vitals Input Form */}
      <form className="card" onSubmit={handlePredict}>
        <h3>Current Symptoms &amp; Vitals</h3>
        <p className="muted" style={{ fontSize: "0.9rem", marginBottom: 14 }}>
          Select all symptoms you are currently experiencing. Your age and gender are automatically included from your profile.
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, marginBottom: 16 }}>
          {SYMPTOMS.map(({ key, label }) => {
            const checked = form[key];
            return (
              <label
                key={key}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 10,
                  margin: 0,
                  padding: "10px 12px",
                  borderRadius: 8,
                  border: checked ? "2px solid var(--primary)" : "1px solid #cbd5e1",
                  background: checked ? "#f0fdfa" : "#fff",
                  cursor: "pointer",
                  fontWeight: 500,
                }}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleSymptom(key)}
                  style={{ width: "auto", margin: 0 }}
                />
                <span>{label}</span>
              </label>
            );
          })}
        </div>

        <div className="row">
          <div>
            <label htmlFor="blood_pressure">Blood Pressure</label>
            <select
              id="blood_pressure"
              value={form.blood_pressure}
              onChange={(e) => setForm((prev) => ({ ...prev, blood_pressure: e.target.value }))}
            >
              <option value="Low">Low</option>
              <option value="Normal">Normal</option>
              <option value="High">High</option>
            </select>
          </div>
          <div>
            <label htmlFor="cholesterol_level">Cholesterol Level</label>
            <select
              id="cholesterol_level"
              value={form.cholesterol_level}
              onChange={(e) => setForm((prev) => ({ ...prev, cholesterol_level: e.target.value }))}
            >
              <option value="Low">Low</option>
              <option value="Normal">Normal</option>
              <option value="High">High</option>
            </select>
          </div>
        </div>

        {error && (
          <div className="alert error" style={{ marginTop: 14, marginBottom: 0 }}>
            {error}
          </div>
        )}

        <div className="actions">
          <button type="submit" disabled={loading}>
            {loading ? "Analyzing Symptoms..." : "Predict Possible Diseases"}
          </button>
        </div>
      </form>

      {/* Module 3: Top-3 Prediction Results & Confidence Scoring */}
      {result && (
        <div className="card" style={{ borderTop: "4px solid var(--primary)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
            <h3 style={{ margin: 0 }}>Top-3 Predicted Disease Categories</h3>
            <span className="badge">Model: {result.algorithm}</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 20 }}>
            {result.predictions.map((item) => {
              const pct = (item.probability * 100).toFixed(1);
              return (
                <div
                  key={item.rank}
                  style={{
                    padding: 12,
                    borderRadius: 8,
                    border: "1px solid #e2e8f0",
                    background: item.rank === 1 ? "#f0fdfa" : "#fff",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                    <span style={{ fontWeight: 600 }}>
                      #{item.rank} {item.disease}
                    </span>
                    <span style={{ fontWeight: 700, color: "var(--primary-dark)" }}>{pct}%</span>
                  </div>
                  <div style={{ width: "100%", height: 8, background: "#e2e8f0", borderRadius: 999, overflow: "hidden" }}>
                    <div
                      style={{
                        width: `${Math.min(100, Math.max(2, item.probability * 100))}%`,
                        height: "100%",
                        background: item.rank === 1 ? "var(--primary)" : "#64748b",
                        borderRadius: 999,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          {/* Confidence Summary */}
          {(() => {
            const level = result.confidence.confidence_level;
            const colors = CONFIDENCE_COLORS[level] || CONFIDENCE_COLORS.Low;
            return (
              <div style={{ padding: 14, borderRadius: 8, background: "#f8fafc", border: "1px solid #e2e8f0", marginBottom: 14 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
                  <strong style={{ fontSize: "0.95rem" }}>Prediction Confidence:</strong>
                  <span className="badge" style={{ background: colors.bg, color: colors.text }}>
                    {level}
                  </span>
                </div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 16, fontSize: "0.85rem", color: "#475569" }}>
                  <span>Top Probability: <b>{(result.confidence.top_probability * 100).toFixed(1)}%</b></span>
                  <span>Top-1 vs Top-2 Margin: <b>{(result.confidence.margin_top1_top2 * 100).toFixed(1)}%</b></span>
                  <span>Normalized Entropy: <b>{result.confidence.normalized_entropy}</b></span>
                </div>
              </div>
            );
          })()}

          {/* Medical Disclaimer */}
          <div className="alert" style={{ background: "#fef3c7", color: "#92400e", marginBottom: 0 }}>
            <strong>Disclaimer:</strong> {result.disclaimer}
          </div>
        </div>
      )}
    </div>
  );
}
