"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Card from "../../components/Card";
import ChartCard from "../../components/ChartCard";
import Loader from "../../components/Loader";
import { useAuth } from "../../hooks/useAuth";

const LINE_COLORS = ["#0f766e", "#d97706", "#2563eb", "#7c3aed", "#dc2626", "#059669"];

export default function MetricsPage() {
  const { token, loading: authLoading, authFetch } = useAuth({
    redirectIfUnauth: true,
  });

  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;

    async function fetchMetrics() {
      setLoading(true);
      setError("");
      try {
        const data = await authFetch("/metrics");
        if (active) setMetrics(data);
      } catch (err) {
        if (active) setError(err.message || "Failed to fetch evaluation metrics.");
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchMetrics();
    return () => {
      active = false;
    };
  }, [token, authFetch]);

  if (authLoading || !token) {
    return <Loader text="Checking authentication..." />;
  }

  const isEmpty = !metrics || metrics.empty;

  const summaryChartData = !isEmpty
    ? [
        { metric: "Accuracy", score: Number((metrics.accuracy * 100).toFixed(2)) },
        { metric: "Precision", score: Number((metrics.precision * 100).toFixed(2)) },
        { metric: "Recall", score: Number((metrics.recall * 100).toFixed(2)) },
        { metric: "F1 Score", score: Number((metrics.f1 * 100).toFixed(2)) },
      ]
    : [];

  const rocSeries = !isEmpty && Array.isArray(metrics.roc_data) ? metrics.roc_data : [];
  const primaryRocPoints =
    rocSeries.length > 0
      ? rocSeries[0].points.map((pt) => ({
          fpr: pt.fpr,
          [rocSeries[0].label]: pt.tpr,
        }))
      : [];

  return (
    <div className="stack">
      <Card
        title="Model Evaluation Metrics"
        subtitle="Computed by evaluate.py on held-out 20% test split and stored in MongoDB"
      >
        {loading && <Loader text="Fetching metrics from /metrics..." />}
        {!loading && error && <div className="alert alert-error">{error}</div>}
        {!loading && !error && isEmpty && (
          <div className="alert">
            {metrics?.message ||
              "No evaluation metrics stored yet. Run python scripts/run_evaluation.py with GEMINI_API_KEY configured."}
          </div>
        )}
        {!loading && !error && !isEmpty && (
          <div className="row">
            <span className="badge">Model: {metrics.model_version}</span>
            <span className="badge">Test Samples: {metrics.test_size}</span>
            <span className="card-subtitle">
              Evaluated: {new Date(metrics.evaluated_at).toLocaleString()}
            </span>
          </div>
        )}
      </Card>

      <div className="grid-2">
        <ChartCard
          title="Classification Scores (%)"
          subtitle="Accuracy, Precision, Recall, and F1"
          loading={loading}
          error={error}
          empty={isEmpty}
          emptyMessage="Run run_evaluation.py to populate classification scores."
        >
          {mounted && (
            <div style={{ width: "100%", height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summaryChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="metric" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="score" fill="#0f766e" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </ChartCard>

        <ChartCard
          title="ROC Curve (One-vs-Rest)"
          subtitle={
            rocSeries.length > 0
              ? `Primary intent ROC (${rocSeries[0].label}, AUC=${rocSeries[0].auc})`
              : "Unavailable unless continuous score data is stored"
          }
          loading={loading}
          error={error}
          empty={isEmpty || rocSeries.length === 0}
          emptyMessage="No ROC curve points available yet."
        >
          {mounted && primaryRocPoints.length > 0 && (
            <div style={{ width: "100%", height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={primaryRocPoints}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="fpr" type="number" domain={[0, 1]} name="FPR" />
                  <YAxis type="number" domain={[0, 1]} name="TPR" />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey={rocSeries[0].label}
                    stroke={LINE_COLORS[0]}
                    strokeWidth={2}
                    dot
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </ChartCard>
      </div>

      <ChartCard
        title="Confusion Matrix"
        subtitle="Actual intents (rows) vs Predicted intents (columns)"
        loading={loading}
        error={error}
        empty={isEmpty || !metrics?.confusion_matrix}
        emptyMessage="Confusion matrix will appear after evaluation runs."
      >
        {metrics?.confusion_matrix && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Actual \ Predicted</th>
                  {metrics.confusion_matrix.labels.map((lbl) => (
                    <th key={`col-${lbl}`}>{lbl}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {metrics.confusion_matrix.labels.map((rowLbl, rIdx) => (
                  <tr key={`row-${rowLbl}`}>
                    <td>
                      <strong>{rowLbl}</strong>
                    </td>
                    {metrics.confusion_matrix.matrix[rIdx].map((val, cIdx) => {
                      const isDiag = rIdx === cIdx;
                      return (
                        <td
                          key={`cell-${rIdx}-${cIdx}`}
                          style={{
                            backgroundColor: isDiag && val > 0 ? "#dcfce7" : "transparent",
                            fontWeight: isDiag ? 700 : 400,
                          }}
                        >
                          {val}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </ChartCard>
    </div>
  );
}
