import Card from "../../components/Card";

export const dynamic = "force-static";

export default function DocsPage() {
  return (
    <div className="stack">
      <Card
        title="Model Accuracy & Pipeline Documentation"
        subtitle="Pre-trained API models + student-implemented evaluation & data pipeline (SSG)"
      >
        <p>
          This system uses <strong>pre-trained APIs only</strong> — no custom neural
          network training loop or epochs are run. Intent classification, slot filling,
          and Urdu-script replies run through the Google Gemini API wrapped in{" "}
          <code>backend/app/pipeline/model.py</code>, while voice STT/TTS runs through
          ElevenLabs.
        </p>
      </Card>

      <div className="grid-2">
        <Card title="5-Stage Pipeline Architecture">
          <ul style={{ paddingLeft: 20 }} className="stack">
            <li>
              <strong>1. gather.py:</strong> Reads{" "}
              <code>data/raw/urdu_booking_intents.csv</code>, validates every row with
              Pydantic, rejects invalid rows, and records dataset provenance.
            </li>
            <li>
              <strong>2. clean.py:</strong> Removes nulls/duplicates, checks hour/length
              outliers, normalizes Urdu script (Arabic kaf/yeh unification) and Roman Urdu
              casing.
            </li>
            <li>
              <strong>3. features.py:</strong> Fits TF-IDF, One-Hot Encoding, and
              StandardScaler strictly on the <strong>80% train split</strong> (saved via{" "}
              <code>joblib</code>) for feature analysis and documented fallback scoring.
            </li>
            <li>
              <strong>4. model.py:</strong> Loads Gemini &amp; ElevenLabs clients once at
              FastAPI startup and exposes <code>predict_intent(text)</code>.
            </li>
            <li>
              <strong>5. evaluate.py:</strong> Evaluates on the stratified 20% held-out
              test set, computes Accuracy, Precision, Recall, F1, Confusion Matrix, and OvR
              ROC points, and stores results in MongoDB.
            </li>
          </ul>
        </Card>

        <Card title="Dataset & Metric Honesty">
          <p>
            <strong>Dataset:</strong> 1,200 synthetically generated Urdu, Roman Urdu, and
            mixed Urdu-English utterances across 6 intents (200 per intent) and 5+
            features (<code>utterance</code>, <code>service</code>, <code>language</code>,{" "}
            <code>hour_of_day</code>, <code>utterance_length_chars</code>). Not sourced
            from Kaggle.
          </p>
          <p style={{ marginTop: 12 }}>
            <strong>Metrics Policy:</strong> No metrics are hardcoded. Until{" "}
            <code>python scripts/run_evaluation.py</code> executes against MongoDB and
            Gemini, <code>/metrics</code> and <code>/leaderboard</code> display an empty
            state.
          </p>
        </Card>
      </div>
    </div>
  );
}
