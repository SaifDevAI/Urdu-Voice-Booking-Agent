export default function CallLogCard({ call }) {
  return (
    <div className="card">
      <div className="space-between" style={{ marginBottom: 8 }}>
        <span className="badge">{call.intent}</span>
        <span className="card-subtitle">
          Channel: {call.channel} | Confidence: {Number(call.confidence || 0).toFixed(2)}
        </span>
      </div>
      <p>
        <strong>Caller:</strong> {call.transcript}
      </p>
      <p className="urdu-text" style={{ marginTop: 6 }}>
        <strong>ایجنٹ:</strong> {call.reply_text}
      </p>
      {call.summary && (
        <p className="card-subtitle" style={{ marginTop: 6 }}>
          Summary: {call.summary}
        </p>
      )}
    </div>
  );
}
