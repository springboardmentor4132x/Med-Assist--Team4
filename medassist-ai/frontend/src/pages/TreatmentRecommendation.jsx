import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errMsg } from "../api";

const LIFESTYLE_LABELS = {
  diet: "Diet & Nutrition",
  physical_activity: "Physical Activity",
  sleep: "Sleep & Rest",
  wellness: "General Wellness",
};

function RecommendationSection({ title, items, emptyText }) {
  return (
    <div className="card">
      <h3>{title}</h3>
      {!items || items.length === 0 ? (
        <p className="muted">{emptyText}</p>
      ) : (
        <ul style={{ paddingLeft: 20, margin: "8px 0 0" }}>
          {items.map((item, idx) => (
            <li
              key={item.recommendation_id ?? `${title}-${idx}`}
              style={{ marginBottom: 10 }}
            >
              {item.sub_category && (
                <span className="badge" style={{ marginRight: 8 }}>
                  {LIFESTYLE_LABELS[item.sub_category] || item.sub_category}
                </span>
              )}
              <span>{item.text}</span>
              <div
                className="muted"
                style={{ fontSize: "0.82rem", marginTop: 2 }}
              >
                Source: {item.source}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function TreatmentRecommendation() {
  const [searchParams] = useSearchParams();
  const initialRiskId = searchParams.get("risk_assessment_id") || "";

  const [riskAssessments, setRiskAssessments] = useState([]);
  const [selectedRiskId, setSelectedRiskId] = useState(initialRiskId);
  const [currentRec, setCurrentRec] = useState(null);
  const [history, setHistory] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const loadInitialData = async () => {
    setLoadingList(true);
    setError("");

    try {
      const [raRes, histRes] = await Promise.all([
        api.get("/v1/risk-assessments/me", {
          params: { limit: 50, offset: 0 },
        }),
        api.get("/recommendations/history", {
          params: { limit: 20, offset: 0 },
        }),
      ]);

      const items = raRes.data?.items || [];
      setRiskAssessments(items);
      setHistory(histRes.data?.items || []);

      if (initialRiskId) {
        await handleGenerate(initialRiskId, false);
      } else if (items.length > 0 && !selectedRiskId) {
        setSelectedRiskId(items[0].assessment_id);
      }
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadInitialData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleGenerate = async (
    targetId = selectedRiskId,
    refreshHistory = true
  ) => {
    if (!targetId) {
      setError("Please select a completed assessment first.");
      return;
    }

    setGenerating(true);
    setError("");
    setStatusMsg("");

    try {
      const res = await api.post("/recommendations/generate", {
        risk_assessment_id: targetId,
      });

      setCurrentRec(res.data);
      setStatusMsg(
        res.status === 200
          ? "Loaded existing recommendations for this assessment."
          : "Generated and saved new preliminary recommendations."
      );

      if (refreshHistory) {
        const histRes = await api.get("/recommendations/history", {
          params: { limit: 20, offset: 0 },
        });
        setHistory(histRes.data?.items || []);
      }
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setGenerating(false);
    }
  };

  const viewSavedBundle = async (assessmentId) => {
    setError("");
    setStatusMsg("");
    setSelectedRiskId(assessmentId);

    try {
      const res = await api.get(`/recommendations/${assessmentId}`);
      setCurrentRec(res.data);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(errMsg(err));
    }
  };

  const recs = currentRec?.recommendations;

  return (
    <div className="container">
      <div className="card">
        <h2>Treatment &amp; Care Recommendations</h2>

        <p className="muted">
          Explore personalized healthcare guidance, preventive care,
          lifestyle advice, and follow-up suggestions based on your
          symptom information and risk assessment.
        </p>

        {error && <div className="alert error">{error}</div>}
        {statusMsg && <div className="alert success">{statusMsg}</div>}

        {loadingList ? (
          <p className="muted">
            Loading your completed assessments...
          </p>
        ) : riskAssessments.length === 0 ? (
          <div>
            <p className="muted">
              No completed assessments found yet. Please complete your
              symptom analysis and risk assessment first.
            </p>

            <div className="actions">
              <Link to="/risk-assessment">
                <button type="button">Go to Risk Assessment</button>
              </Link>
            </div>
          </div>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleGenerate(selectedRiskId, true);
            }}
          >
            <label htmlFor="ra-select">
              Select a Completed Assessment
            </label>

            <select
              id="ra-select"
              value={selectedRiskId}
              onChange={(e) => setSelectedRiskId(e.target.value)}
              disabled={generating}
            >
              <option value="">-- Choose an assessment --</option>

              {riskAssessments.map((ra) => (
                <option
                  key={ra.assessment_id}
                  value={ra.assessment_id}
                >
                  Symptom Assessment #{ra.symptom_assessment_id} |
                  Risk: {ra.risk_category}
                  {ra.emergency_flag ? " (EMERGENCY)" : ""} —{" "}
                  {new Date(ra.created_at).toLocaleString()}
                </option>
              ))}
            </select>

            <div className="actions">
              <button
                type="submit"
                disabled={generating || !selectedRiskId}
              >
                {generating ? "Generating..." : "Get Recommendations"}
              </button>
            </div>
          </form>
        )}
      </div>

      {currentRec && (
        <>
          {currentRec.emergency_priority && (
            <div className="alert error" role="alert">
              <strong>Emergency / High-Risk Priority:</strong>{" "}
              Immediate medical attention is recommended. Automated
              condition-specific self-care suggestions have been
              withheld so that urgent medical evaluation can take
              priority.
            </div>
          )}

          <div className="card">
            <h3>Assessment Context</h3>

            <div className="grid" style={{ marginBottom: 12 }}>
              <div className="stat">
                <b>{currentRec.risk_category}</b>
                Risk Category
              </div>

              <div className="stat">
                <b>{currentRec.severity_level}</b>
                Severity Level
              </div>

              <div className="stat">
                <b>
                  {currentRec.risk_score !== null
                    ? `${currentRec.risk_score}/100`
                    : "N/A"}
                </b>
                Risk Score
              </div>

              <div className="stat">
                <b>
                  {currentRec.primary_condition || "General / Deferred"}
                </b>
                Primary Condition / Pattern
              </div>
            </div>

            {currentRec.uncertainty_note && (
              <div
                className="alert"
                style={{
                  background: "#fffbeb",
                  borderColor: "#f59e0b",
                  color: "#92400e",
                }}
              >
                {currentRec.uncertainty_note}
              </div>
            )}

            {currentRec.top_predictions?.length > 0 && (
              <p className="muted" style={{ fontSize: "0.9rem" }}>
                Model ranking reference (SVM decision scores, not
                probabilities):{" "}
                {currentRec.top_predictions
                  .map((p) =>
                    typeof p.score === "number"
                      ? `${p.disease} (score: ${p.score.toFixed(2)})`
                      : `${p.disease}`
                  )
                  .join(" • ")}
              </p>
            )}
          </div>

          <RecommendationSection
            title="1. Healthcare Recommendations"
            items={recs?.healthcare_recommendations}
            emptyText="No general self-care items are displayed because urgent medical evaluation takes priority."
          />

          <RecommendationSection
            title="2. Preventive Care Suggestions"
            items={recs?.preventive_care}
            emptyText="Preventive care guidance is deferred until urgent symptoms are evaluated by a healthcare professional."
          />

          <RecommendationSection
            title="3. Lifestyle Advice"
            items={recs?.lifestyle_advice}
            emptyText="General lifestyle advice is deferred until urgent symptoms are evaluated by a healthcare professional."
          />

          <RecommendationSection
            title="4. Follow-up Guidance"
            items={recs?.follow_up_guidance}
            emptyText="Consult a healthcare professional for appropriate follow-up instructions."
          />

          <div className="card">
            <h3>Next Step: Generate Your Health Report</h3>

            <p className="muted">
              Bring together your symptom information, disease
              predictions, risk assessment, and care recommendations
              in a downloadable PDF report.
            </p>

            <div className="actions">
              <Link
                to={`/health-reports?risk_assessment_id=${currentRec.risk_assessment_id}`}
              >
                <button type="button">
                  Generate &amp; Download Health Report
                </button>
              </Link>
            </div>
          </div>

          <div className="card">
            <p
              className="muted"
              style={{ margin: 0, fontSize: "0.88rem" }}
            >
              <strong>Medical Disclaimer:</strong>{" "}
              {currentRec.medical_disclaimer}
            </p>
          </div>
        </>
      )}

      <div className="card">
        <h3>Previous Recommendation History</h3>

        {history.length === 0 ? (
          <p className="muted">
            No saved recommendations yet.
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Symptom ID</th>
                <th>Risk</th>
                <th>Focus Area</th>
                <th></th>
              </tr>
            </thead>

            <tbody>
              {history.map((item) => (
                <tr key={item.id}>
                  <td>
                    {new Date(item.generated_at).toLocaleString()}
                  </td>

                  <td>#{item.symptom_assessment_id}</td>

                  <td>
                    <span className="badge">
                      {item.risk_category}
                    </span>
                  </td>

                  <td>
                    {item.primary_condition || item.condition_group}
                  </td>

                  <td>
                    <button
                      type="button"
                      className="small secondary"
                      onClick={() =>
                        viewSavedBundle(item.risk_assessment_id)
                      }
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
