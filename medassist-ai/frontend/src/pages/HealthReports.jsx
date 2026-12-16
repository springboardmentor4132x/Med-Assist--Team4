import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errMsg } from "../api";

const formatSymptom = (s) =>
  String(s)
    .replace(/_/g, " ")
    .replace(/^\w/, (c) => c.toUpperCase());

export default function HealthReports() {
  const [searchParams] = useSearchParams();
  const initialRiskId = searchParams.get("risk_assessment_id") || "";

  const [riskAssessments, setRiskAssessments] = useState([]);
  const [selectedRiskId, setSelectedRiskId] = useState(initialRiskId);
  const [summary, setSummary] = useState(null);
  const [reports, setReports] = useState([]);
  const [activeReport, setActiveReport] = useState(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [downloadingId, setDownloadingId] = useState("");
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const loadDashboard = async () => {
    setLoading(true);
    setError("");
    try {
      const [raRes, repRes, sumRes] = await Promise.all([
        api.get("/v1/risk-assessments/me", {
          params: { limit: 50, offset: 0 },
        }),
        api.get("/health-reports", {
          params: { limit: 30, offset: 0 },
        }),
        api.get("/health-reports/summary"),
      ]);

      const raItems = raRes.data?.items || [];
      const repItems = repRes.data?.items || [];

      setRiskAssessments(raItems);
      setReports(repItems);
      setSummary(sumRes.data || null);

      if (initialRiskId) {
        await handleGenerate(initialRiskId, false);
      } else {
        if (raItems.length > 0 && !selectedRiskId) {
          setSelectedRiskId(raItems[0].assessment_id);
        }

        if (repItems.length > 0) {
          const detail = await api.get(
            `/health-reports/${repItems[0].report_id}`
          );
          setActiveReport(detail.data);
        }
      }
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleGenerate = async (
    targetRiskId = selectedRiskId,
    refreshLists = true
  ) => {
    if (!targetRiskId) {
      setError("Please select a completed risk assessment to generate a report.");
      return;
    }

    setGenerating(true);
    setError("");
    setStatusMsg("");

    try {
      const res = await api.post("/health-reports/generate", {
        risk_assessment_id: targetRiskId,
      });

      setActiveReport(res.data);

      setStatusMsg(
        res.status === 200
          ? "Loaded existing health report for this assessment."
          : "New health report generated and saved successfully."
      );

      if (refreshLists) {
        const [repRes, sumRes] = await Promise.all([
          api.get("/health-reports", {
            params: { limit: 30, offset: 0 },
          }),
          api.get("/health-reports/summary"),
        ]);

        setReports(repRes.data?.items || []);
        setSummary(sumRes.data || null);
      }
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setGenerating(false);
    }
  };

  const handleViewReport = async (reportId) => {
    setError("");
    setStatusMsg("");

    try {
      const res = await api.get(`/health-reports/${reportId}`);
      setActiveReport(res.data);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(errMsg(err));
    }
  };

  const handleDownloadPdf = async (reportId) => {
    setDownloadingId(reportId);
    setError("");

    try {
      const res = await api.get(
        `/health-reports/${reportId}/download`,
        {
          responseType: "blob",
        }
      );

      const blob = new Blob([res.data], {
        type: "application/pdf",
      });

      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = `MedAssist_Health_Report_${reportId.slice(0, 8)}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(errMsg(err) || "Could not download the PDF report.");
    } finally {
      setDownloadingId("");
    }
  };

  return (
    <div className="container">
      {/* Header & Generate Section */}
      <div className="card">
        <h2>Health Reports</h2>

        <p className="muted">
          View your health information, symptom analysis, disease predictions,
          risk assessment, and personalized care recommendations in one
          comprehensive report. Download a PDF copy for your records.
        </p>

        {error && <div className="alert error">{error}</div>}
        {statusMsg && <div className="alert success">{statusMsg}</div>}

        {loading ? (
          <p className="muted">
            Loading your health records and reports...
          </p>
        ) : riskAssessments.length === 0 ? (
          <div>
            <p className="muted">
              No completed risk assessments found yet. Please complete your
              symptom analysis and risk assessment before generating a
              health report.
            </p>

            <div className="actions">
              <Link to="/symptoms">
                <button type="button">Start Symptom Analysis</button>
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
            <label htmlFor="hr-ra-select">
              Select an Assessment to Generate Your Report
            </label>

            <select
              id="hr-ra-select"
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
                  Symptom Assessment #{ra.symptom_assessment_id} | Risk:{" "}
                  {ra.risk_category}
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
                {generating ? "Generating Report..." : "Generate Report"}
              </button>
            </div>
          </form>
        )}
      </div>

      {/* Patient Health Summary */}
      {summary && (
        <div className="card">
          <h3>Patient Health Summary</h3>

          <div className="grid" style={{ marginBottom: 12 }}>
            <div className="stat">
              <b>{summary.total_symptom_assessments}</b>
              Symptom Checks
            </div>

            <div className="stat">
              <b>{summary.total_risk_assessments}</b>
              Risk Assessments
            </div>

            <div className="stat">
              <b>{summary.total_recommendation_bundles}</b>
              Care Plans
            </div>

            <div className="stat">
              <b>{summary.total_health_reports}</b>
              Saved Reports
            </div>
          </div>

          {summary.recent_symptoms?.length > 0 && (
            <p className="muted" style={{ marginBottom: 6 }}>
              <strong>Recent symptoms:</strong>{" "}
              {summary.recent_symptoms.map(formatSymptom).join(", ")}
            </p>
          )}

          {summary.active_conditions?.length > 0 && (
            <p className="muted" style={{ margin: 0 }}>
              <strong>Active medical history:</strong>{" "}
              {summary.active_conditions.join(", ")}
            </p>
          )}
        </div>
      )}

      {/* Selected Report Details View */}
      {activeReport && (
        <div className="card">
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <div>
              <h3 style={{ marginBottom: 4 }}>Health Report Details</h3>

              <p
                className="muted"
                style={{ margin: 0, fontSize: "0.88rem" }}
              >
                Report ID: <code>{activeReport.report_id}</code> · Generated:{" "}
                {new Date(activeReport.created_at).toLocaleString()}
              </p>
            </div>

            <button
              type="button"
              onClick={() => handleDownloadPdf(activeReport.report_id)}
              disabled={downloadingId === activeReport.report_id}
            >
              {downloadingId === activeReport.report_id
                ? "Preparing PDF..."
                : "Download PDF"}
            </button>
          </div>

          <hr
            style={{
              margin: "16px 0",
              border: "none",
              borderTop: "1px solid #e5e7eb",
            }}
          />

          {/* A. Patient Information */}
          <h4>A. Patient Information</h4>

          <dl>
            <dt>Patient Name</dt>
            <dd>{activeReport.patient_info.full_name}</dd>

            <dt>Age / Gender</dt>
            <dd style={{ textTransform: "capitalize" }}>
              {activeReport.patient_info.age} yrs /{" "}
              {activeReport.patient_info.gender}
            </dd>

            <dt>Blood Group</dt>
            <dd>
              {activeReport.patient_info.blood_group || "Not specified"}
            </dd>

            <dt>Assessment References</dt>
            <dd>
              Symptom #{activeReport.symptom_assessment_id} · Risk{" "}
              {activeReport.risk_assessment_id.slice(0, 8)}...
            </dd>
          </dl>

          {/* B. Symptom Analysis */}
          <h4 style={{ marginTop: 18 }}>B. Symptom Analysis</h4>

          {activeReport.symptom_analysis.selected_symptoms?.length > 0 ? (
            <div>
              {activeReport.symptom_analysis.selected_symptoms.map((s) => (
                <span
                  key={s}
                  className="badge"
                  style={{ margin: "3px" }}
                >
                  {formatSymptom(s)}
                </span>
              ))}
            </div>
          ) : (
            <p className="muted">No symptoms recorded.</p>
          )}

          {/* C. Disease Prediction */}
          <h4 style={{ marginTop: 18 }}>C. Disease Prediction</h4>

          {activeReport.disease_prediction.prediction_status === "available" &&
          activeReport.disease_prediction.predictions?.length > 0 ? (
            <>
              <table>
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Condition Pattern</th>
                    <th>Model Output</th>
                  </tr>
                </thead>

                <tbody>
                  {activeReport.disease_prediction.predictions.map(
                    (p, idx) => (
                      <tr key={`${p.disease}-${idx}`}>
                        <td>{idx + 1}</td>
                        <td>{p.disease}</td>
                        <td>
                          {p.score_label}: {p.score_value}
                        </td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>

              <p
                className="muted"
                style={{ fontSize: "0.85rem", marginTop: 6 }}
              >
                {activeReport.disease_prediction.limitation_note}
              </p>
            </>
          ) : (
            <p className="muted">
              {activeReport.disease_prediction.unavailable_reason ||
                "Disease prediction was unavailable."}
            </p>
          )}

          {/* D. Risk Assessment */}
          <h4 style={{ marginTop: 18 }}>D. Risk Assessment</h4>

          {activeReport.risk_assessment.emergency_flag && (
            <div className="alert error" role="alert">
              <strong>Emergency Warning:</strong> Possible emergency warning
              signs were detected. Seek urgent medical care immediately.
            </div>
          )}

          <div className="grid" style={{ marginBottom: 10 }}>
            <div className="stat">
              <b>{activeReport.risk_assessment.risk_category}</b>
              Risk Level
            </div>

            <div className="stat">
              <b>{activeReport.risk_assessment.severity_level}</b>
              Severity
            </div>

            <div className="stat">
              <b>
                {activeReport.risk_assessment.risk_score !== null
                  ? `${activeReport.risk_assessment.risk_score}/100`
                  : "N/A"}
              </b>
              Risk Score
            </div>
          </div>

          <p>{activeReport.risk_assessment.explanation}</p>

          {activeReport.risk_assessment.guidance?.length > 0 && (
            <ul style={{ paddingLeft: 20 }}>
              {activeReport.risk_assessment.guidance.map((g, idx) => (
                <li key={idx}>{g}</li>
              ))}
            </ul>
          )}

          {/* E. Care & Lifestyle Recommendations */}
          <h4 style={{ marginTop: 18 }}>
            E. Care &amp; Lifestyle Recommendations
          </h4>

          {!activeReport.treatment_recommendations.available ? (
            <p className="muted">
              {activeReport.treatment_recommendations.unavailable_reason}{" "}
              <Link
                to={`/recommendations?risk_assessment_id=${activeReport.risk_assessment_id}`}
              >
                Generate recommendations now
              </Link>
              .
            </p>
          ) : (
            <>
              {activeReport.treatment_recommendations.uncertainty_note && (
                <div
                  className="alert"
                  style={{
                    background: "#fffbeb",
                    borderColor: "#f59e0b",
                    color: "#92400e",
                  }}
                >
                  {activeReport.treatment_recommendations.uncertainty_note}
                </div>
              )}

              {[
                [
                  "Healthcare Recommendations",
                  activeReport.treatment_recommendations.healthcare_recommendations,
                ],
                [
                  "Preventive Care",
                  activeReport.treatment_recommendations.preventive_care,
                ],
                [
                  "Lifestyle Advice",
                  activeReport.treatment_recommendations.lifestyle_advice,
                ],
                [
                  "Follow-up Guidance",
                  activeReport.treatment_recommendations.follow_up_guidance,
                ],
              ].map(([catTitle, items]) => (
                <div key={catTitle} style={{ marginBottom: 10 }}>
                  <strong>{catTitle}</strong>

                  {items?.length > 0 ? (
                    <ul style={{ paddingLeft: 20, margin: "4px 0" }}>
                      {items.map((it, i) => (
                        <li key={i}>
                          {it.text}{" "}
                          {it.source && (
                            <span
                              className="muted"
                              style={{ fontSize: "0.82rem" }}
                            >
                              ({it.source})
                            </span>
                          )}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p
                      className="muted"
                      style={{ margin: "2px 0" }}
                    >
                      None recorded for this category.
                    </p>
                  )}
                </div>
              ))}
            </>
          )}

          {/* F. Disclaimer */}
          <div
            className="alert"
            style={{
              marginTop: 16,
              background: "#f8fafc",
              borderColor: "#cbd5e1",
              color: "#334155",
            }}
          >
            <strong>Medical Disclaimer:</strong> {activeReport.disclaimer}
          </div>
        </div>
      )}

      {/* Previous Reports List */}
      <div className="card">
        <h3>Previously Generated Reports</h3>

        {!loading && reports.length === 0 ? (
          <p className="muted">
            No health reports generated yet. Select an assessment above and
            click Generate Report.
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Report ID</th>
                <th>Risk</th>
                <th>Top Pattern</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {reports.map((rep) => (
                <tr key={rep.report_id}>
                  <td>{new Date(rep.created_at).toLocaleString()}</td>

                  <td>
                    <code>{rep.report_id.slice(0, 8)}...</code>
                  </td>

                  <td>
                    <span className="badge">{rep.risk_category}</span>
                  </td>

                  <td>
                    {rep.primary_prediction || "Unavailable / Deferred"}
                  </td>

                  <td>
                    <button
                      type="button"
                      className="small secondary"
                      onClick={() => handleViewReport(rep.report_id)}
                    >
                      View Report
                    </button>{" "}

                    <button
                      type="button"
                      className="small"
                      disabled={downloadingId === rep.report_id}
                      onClick={() => handleDownloadPdf(rep.report_id)}
                    >
                      {downloadingId === rep.report_id
                        ? "Downloading..."
                        : "Download PDF"}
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
