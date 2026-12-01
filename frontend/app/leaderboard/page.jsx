import Card from "../../components/Card";
import { API_BASE_URL } from "../../lib/api";

export const revalidate = 60;

async function fetchLeaderboard() {
  try {
    const res = await fetch(`${API_BASE_URL}/metrics/leaderboard`, {
      next: { revalidate: 60 },
    });
    if (!res.ok) {
      return { entries: [], offline: true };
    }
    const entries = await res.json();
    return { entries: Array.isArray(entries) ? entries : [], offline: false };
  } catch {
    return { entries: [], offline: true };
  }
}

export default async function LeaderboardPage() {
  const { entries, offline } = await fetchLeaderboard();

  return (
    <div className="stack">
      <Card
        title="Model Evaluation Leaderboard"
        subtitle="Incremental Static Regeneration (ISR, revalidate = 60s) from MongoDB"
      >
        {offline && (
          <div className="alert">
            Backend API is currently unreachable at <code>{API_BASE_URL}</code>. Start
            FastAPI and run <code>python scripts/run_evaluation.py</code> to populate
            leaderboard metrics.
          </div>
        )}

        {!offline && entries.length === 0 && (
          <div className="alert">
            No evaluation runs stored yet. Run{" "}
            <code>python scripts/run_evaluation.py</code> with <code>GEMINI_API_KEY</code>{" "}
            configured to publish real scores.
          </div>
        )}

        {entries.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Model Version</th>
                  <th>Accuracy</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>Test Size</th>
                  <th>Evaluated At</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((row, idx) => (
                  <tr key={`${row.model_version}-${row.evaluated_at}-${idx}`}>
                    <td>{row.model_version}</td>
                    <td>{(row.accuracy * 100).toFixed(2)}%</td>
                    <td>{(row.precision * 100).toFixed(2)}%</td>
                    <td>{(row.recall * 100).toFixed(2)}%</td>
                    <td>{(row.f1 * 100).toFixed(2)}%</td>
                    <td>{row.test_size}</td>
                    <td>{new Date(row.evaluated_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
