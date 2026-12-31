import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from "chart.js";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import api, { errMsg } from "../api";
import { useAuth } from "../AuthContext";

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  Filler
);

const PALETTE = [
  "#0f766e",
  "#0284c7",
  "#d97706",
  "#7c3aed",
  "#dc2626",
  "#059669",
  "#db2777",
  "#4f46e5",
];

const RISK_COLORS = {
  LOW: "#16a34a",
  MODERATE: "#d97706",
  HIGH: "#ea580c",
  CRITICAL: "#b91c1c",
  UNKNOWN: "#64748b",
};

const SCOPE_LABELS = {
  global: "Application-Wide (De-identified)",
  authorized_patients: "Authorized Patients (De-identified)",
  personal: "Personal Health Records",
};

const BASE_CHART_OPTIONS = {
  responsive: true,
  maintainAspectRatio: false,
};

export default function AnalyticsDashboard() {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [period, setPeriod] = useState("30d");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [granularity, setGranularity] = useState("month");

  const [loading, setLoading] = useState(true);
  const [loadMs, setLoadMs] = useState(null);
  const [error, setError] = useState("");

  const [summary, setSummary] = useState(null);
  const [disease, setDisease] = useState(null);
  const [symptoms, setSymptoms] = useState(null);
  const [insights, setInsights] = useState(null);
  const [perf, setPerf] = useState(null);

  const customDatesRef = useRef({ startDate: "", endDate: "" });
  customDatesRef.current = { startDate, endDate };

  const fetchAnalytics = useCallback(
    async (activePeriod, activeGranularity, customStart, customEnd) => {
      if (activePeriod === "custom" && !customStart && !customEnd) {
        setError("Please select a start date or end date for the custom range.");
        return;
      }
      setLoading(true);
      setError("");
      const t0 = performance.now();
      try {
        const params = { period: activePeriod };
        if (activePeriod === "custom") {
          if (customStart) params.start_date = customStart;
          if (customEnd) params.end_date = customEnd;
        }

        const requests = [
          api.get("/analytics/summary", { params }),
          api.get("/analytics/disease-distribution", { params }),
          api.get("/analytics/symptom-trends", {
            params: { ...params, granularity: activeGranularity },
          }),
          api.get("/analytics/healthcare-insights", { params }),
        ];
        if (isAdmin) {
          requests.push(
            api.get("/analytics/system-performance", {
              params: {
                ...params,
                granularity: activeGranularity === "month" ? "day" : activeGranularity,
              },
            })
          );
        }

        const results = await Promise.all(requests);
        setSummary(results[0].data);
        setDisease(results[1].data);
        setSymptoms(results[2].data);
        setInsights(results[3].data);
        setPerf(isAdmin ? results[4].data : null);
        setLoadMs(Math.round(performance.now() - t0));
      } catch (err) {
        setError(errMsg(err));
      } finally {
        setLoading(false);
      }
    },
    [isAdmin]
  );

  useEffect(() => {
    const { startDate: s, endDate: e } = customDatesRef.current;
    if (period !== "custom" || s || e) {
      fetchAnalytics(period, granularity, s, e);
    }
  }, [period, granularity, fetchAnalytics]);

  const diseaseBarData = disease?.items?.length
    ? {
        labels: disease.items.map((x) => x.disease),
        datasets: [
          {
            label: "Prediction Count",
            data: disease.items.map((x) => x.count),
            backgroundColor: disease.items.map((_, i) => PALETTE[i % PALETTE.length]),
            borderRadius: 6,
          },
        ],
      }
    : null;

  const scoreRangeData = disease?.score_ranges?.length
    ? {
        labels: disease.score_ranges.map((x) => x.label),
        datasets: [
          {
            label: "Predictions",
            data: disease.score_ranges.map((x) => x.count),
            backgroundColor: "#0284c7",
            borderRadius: 6,
          },
        ],
      }
    : null;

  const topSymptomsData = symptoms?.top_symptoms?.length
    ? {
        labels: symptoms.top_symptoms.map((x) => x.symptom.replaceAll("_", " ")),
        datasets: [
          {
            label: "Reports",
            data: symptoms.top_symptoms.map((x) => x.count),
            backgroundColor: "#0f766e",
            borderRadius: 6,
          },
        ],
      }
    : null;

  const symptomTrendData = symptoms?.time_series?.length
    ? {
        labels: symptoms.time_series.map((p) => p.bucket),
        datasets: [
          {
            label: "Total Assessments",
            data: symptoms.time_series.map((p) => p.total_assessments),
            borderColor: "#0f172a",
            backgroundColor: "rgba(15, 23, 42, 0.08)",
            fill: true,
            tension: 0.25,
          },
          ...(symptoms.tracked_symptoms || []).map((sym, idx) => ({
            label: sym.replaceAll("_", " "),
            data: symptoms.time_series.map((p) => p.symptom_counts?.[sym] ?? 0),
            borderColor: PALETTE[idx % PALETTE.length],
            backgroundColor: PALETTE[idx % PALETTE.length],
            tension: 0.25,
          })),
        ],
      }
    : null;

  const riskDoughnutData =
    insights && insights.total_risk_assessments > 0
      ? {
          labels: insights.risk_distribution.map((x) => x.category),
          datasets: [
            {
              data: insights.risk_distribution.map((x) => x.count),
              backgroundColor: insights.risk_distribution.map(
                (x) => RISK_COLORS[x.category] || "#64748b"
              ),
            },
          ],
        }
      : null;

  const funnelData = insights?.module_funnel?.length
    ? {
        labels: insights.module_funnel.map((x) => x.stage),
        datasets: [
          {
            label: "Records",
            data: insights.module_funnel.map((x) => x.count),
            backgroundColor: ["#0284c7", "#7c3aed", "#0f766e", "#059669"],
            borderRadius: 6,
          },
        ],
      }
    : null;

  const latencyLineData = perf?.latency_over_time?.length
    ? {
        labels: perf.latency_over_time.map((x) => x.bucket),
        datasets: [
          {
            label: "Avg Response (ms)",
            data: perf.latency_over_time.map((x) => x.avg_ms),
            borderColor: "#0284c7",
            backgroundColor: "rgba(2, 132, 199, 0.12)",
            fill: true,
            tension: 0.25,
          },
        ],
      }
    : null;

  const noAuthorizedPatients =
    summary?.scope === "authorized_patients" && summary.authorized_patients === 0;
  const noPersonalData =
    summary?.scope === "personal" &&
    summary.total_symptom_assessments === 0 &&
    summary.total_risk_assessments === 0;

  return (
    <div className="container an-page">
      <div className="card">
        <div className="an-header">
          <div>
            <h1>Analytics Dashboard</h1>
            <p className="muted">
              Scope: <span className="badge">{SCOPE_LABELS[summary?.scope] || user?.role}</span>
              {loadMs !== null && (
                <span className="an-load-pill">Dashboard loaded in {loadMs} ms</span>
              )}
            </p>
          </div>
          <div className="an-filters">
            <div>
              <label htmlFor="an-period">Date Range</label>
              <select
                id="an-period"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
              >
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
                <option value="90d">Last 3 Months</option>
                <option value="all">All Time</option>
                <option value="custom">Custom Date Range</option>
              </select>
            </div>
            <div>
              <label htmlFor="an-granularity">Trend Grouping</label>
              <select
                id="an-granularity"
                value={granularity}
                onChange={(e) => setGranularity(e.target.value)}
              >
                <option value="day">Daily</option>
                <option value="week">Weekly</option>
                <option value="month">Monthly</option>
              </select>
            </div>
            {period === "custom" && (
              <>
                <div>
                  <label htmlFor="an-start">Start Date</label>
                  <input
                    id="an-start"
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                  />
                </div>
                <div>
                  <label htmlFor="an-end">End Date</label>
                  <input
                    id="an-end"
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                  />
                </div>
              </>
            )}
            <div className="an-filter-btn">
              <button
                onClick={() => fetchAnalytics(period, granularity, startDate, endDate)}
                disabled={loading}
              >
                {loading ? "Loading..." : "Refresh"}
              </button>
            </div>
          </div>
        </div>
        {error && <div className="alert error">{error}</div>}
      </div>

      {noAuthorizedPatients && (
        <div className="card">
          <h3>No Authorized Patients Yet</h3>
          <p className="muted">
            No patients have granted you record access yet. Once a patient authorizes your account
            from their Sharing page, aggregated analytics will appear here.
          </p>
        </div>
      )}

      {noPersonalData && (
        <div className="card">
          <h3>No Assessment History Yet</h3>
          <p className="muted">
            Complete a symptom analysis and risk assessment to populate your personal health charts.
          </p>
          <div className="actions">
            <Link to="/symptoms">
              <button type="button">Start Symptom Analysis</button>
            </Link>
            <Link to="/risk-assessment">
              <button type="button" className="secondary">
                Go to Risk Assessment
              </button>
            </Link>
          </div>
        </div>
      )}

      {/* A. Summary Cards */}
      {summary && (
        <div className="grid an-kpis">
          {summary.total_users !== null && (
            <div className="stat">
              <span className="muted">Total Users</span>
              <b>{summary.total_users}</b>
            </div>
          )}
          {summary.authorized_patients !== null && (
            <div className="stat">
              <span className="muted">Authorized Patients</span>
              <b>{summary.authorized_patients}</b>
            </div>
          )}
          <div className="stat">
            <span className="muted">Symptom Assessments</span>
            <b>{summary.total_symptom_assessments}</b>
          </div>
          <div className="stat">
            <span className="muted">Disease Predictions</span>
            <b>{summary.total_disease_predictions}</b>
          </div>
          <div className="stat">
            <span className="muted">Risk Assessments</span>
            <b>{summary.total_risk_assessments}</b>
          </div>
          <div className="stat">
            <span className="muted">Health Reports</span>
            <b>{summary.total_health_reports}</b>
          </div>
          <div className="stat">
            <span className="muted">Top Reported Symptom</span>
            <b className="an-top-sym">
              {summary.most_frequent_symptom
                ? summary.most_frequent_symptom.replaceAll("_", " ")
                : "N/A"}
            </b>
          </div>
        </div>
      )}

      {/* B. Disease Prediction Analytics */}
      <div className="card">
        <h2>Disease Prediction Analytics</h2>
        {disease && (
          <>
            <p className="an-disclaimer">{disease.disclaimer}</p>
            {disease.total_predictions === 0 ? (
              <p className="muted">No disease prediction records found for this period.</p>
            ) : (
              <div className="an-charts-2">
                <div className="an-chart-box">
                  <h3>Predicted Disease Distribution</h3>
                  <div style={{ height: 260 }}>
                    <Bar
                      data={diseaseBarData}
                      options={{ ...BASE_CHART_OPTIONS, plugins: { legend: { display: false } } }}
                    />
                  </div>
                </div>
                <div className="an-chart-box">
                  <h3>
                    Score Distribution (
                    {disease.score_type === "probability" ? "Confidence" : "SVM Margin"})
                  </h3>
                  <div style={{ height: 260 }}>
                    <Bar
                      data={scoreRangeData}
                      options={{ ...BASE_CHART_OPTIONS, plugins: { legend: { display: false } } }}
                    />
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* C. Symptom Trend Analysis */}
      <div className="card">
        <h2>Symptom Trend Analysis</h2>
        {symptoms && (
          <>
            <p className="an-disclaimer">{symptoms.disclaimer}</p>
            {symptoms.total_assessments === 0 ? (
              <p className="muted">No symptom assessments found for this period.</p>
            ) : (
              <>
                <div className="an-charts-2">
                  <div className="an-chart-box">
                    <h3>Most Frequently Reported Symptoms</h3>
                    <div style={{ height: 280 }}>
                      <Bar
                        data={topSymptomsData}
                        options={{
                          ...BASE_CHART_OPTIONS,
                          indexAxis: "y",
                          plugins: { legend: { display: false } },
                        }}
                      />
                    </div>
                  </div>
                  <div className="an-chart-box">
                    <h3>Symptom Reporting Over Time ({symptoms.granularity})</h3>
                    <div style={{ height: 280 }}>
                      <Line data={symptomTrendData} options={BASE_CHART_OPTIONS} />
                    </div>
                  </div>
                </div>
                {symptoms.top_combinations?.length > 0 && (
                  <div className="an-sub">
                    <h3>Commonly Reported Symptom Combinations</h3>
                    <table>
                      <thead>
                        <tr>
                          <th>Symptom Pair</th>
                          <th>Occurrences</th>
                        </tr>
                      </thead>
                      <tbody>
                        {symptoms.top_combinations.map((c, idx) => (
                          <tr key={idx}>
                            <td>{c.symptoms.map((s) => s.replaceAll("_", " ")).join(" + ")}</td>
                            <td>{c.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </div>

      {/* D. Healthcare Insights */}
      <div className="card">
        <h2>Healthcare Insights</h2>
        {insights && (
          <>
            <p className="an-disclaimer">{insights.disclaimer}</p>
            <div className="an-charts-2">
              <div className="an-chart-box an-doughnut-wrap">
                <h3>Risk Category Distribution</h3>
                {riskDoughnutData ? (
                  <div style={{ height: 260 }}>
                    <Doughnut data={riskDoughnutData} options={BASE_CHART_OPTIONS} />
                  </div>
                ) : (
                  <p className="muted">No risk assessments recorded for this period.</p>
                )}
              </div>
              <div className="an-chart-box">
                <h3>Module Activity Funnel</h3>
                <div style={{ height: 260 }}>
                  <Bar
                    data={funnelData}
                    options={{ ...BASE_CHART_OPTIONS, plugins: { legend: { display: false } } }}
                  />
                </div>
              </div>
            </div>
            {insights.patterns?.length > 0 && (
              <div className="an-sub">
                <h3>Observed Patterns</h3>
                <ul className="an-patterns">
                  {insights.patterns.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>

      {/* E. System Performance Monitoring (Admin only) */}
      {isAdmin && perf && (
        <div className="card">
          <h2>System Performance Monitoring</h2>
          <div className="grid an-kpis">
            <div className="stat">
              <span className="muted">Tracked API Requests</span>
              <b>{perf.total_requests}</b>
            </div>
            <div className="stat">
              <span className="muted">Avg API Response</span>
              <b>{perf.avg_response_ms} ms</b>
            </div>
            <div className="stat">
              <span className="muted">P95 API Response</span>
              <b>{perf.p95_response_ms} ms</b>
            </div>
            <div className="stat">
              <span className="muted">Error Rate (5xx)</span>
              <b>{perf.error_rate_pct}%</b>
            </div>
          </div>

          {perf.total_requests === 0 ? (
            <p className="muted">No API performance logs recorded yet.</p>
          ) : (
            <div className="an-charts-2">
              <div className="an-chart-box">
                <h3>API Response Time Over Time</h3>
                <div style={{ height: 260 }}>
                  <Line data={latencyLineData} options={BASE_CHART_OPTIONS} />
                </div>
              </div>
              <div className="an-chart-box">
                <h3>Slowest Endpoints</h3>
                <table>
                  <thead>
                    <tr>
                      <th>Endpoint</th>
                      <th>Calls</th>
                      <th>Avg (ms)</th>
                      <th>P95 (ms)</th>
                      <th>Errors</th>
                    </tr>
                  </thead>
                  <tbody>
                    {perf.slowest_endpoints.map((ep, idx) => (
                      <tr key={idx}>
                        <td>
                          <code>
                            {ep.method} {ep.path}
                          </code>
                        </td>
                        <td>{ep.count}</td>
                        <td>{ep.avg_ms}</td>
                        <td>{ep.p95_ms}</td>
                        <td>{ep.error_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}