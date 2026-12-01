import Card from "./Card";
import Loader from "./Loader";

export default function ChartCard({
  title,
  subtitle,
  loading = false,
  error = "",
  empty = false,
  emptyMessage = "No data available yet.",
  children,
}) {
  return (
    <Card title={title} subtitle={subtitle}>
      {loading && <Loader text="Loading chart data..." />}
      {!loading && error && <div className="alert alert-error">{error}</div>}
      {!loading && !error && empty && <div className="alert">{emptyMessage}</div>}
      {!loading && !error && !empty && children}
    </Card>
  );
}
