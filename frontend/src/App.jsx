import { useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";
const MIN_LEN = 10;
const MAX_LEN = 128;

const SAMPLE_HIGH =
  "MKALTARQQEVFDLIRDHISQTGMPPTRAEIAQRLGFRSPNAAEEHLKALARKGVRHFGQTALGNLSSQRTPSTPAATGVPAQTLNQLPQKVSEGLLSKLSALGPQST";
const SAMPLE_LOW =
  "MSTPAGPVAVGPAGVLAAPAGAAAGAPAGVAAAPAGAAAGAPAGAAAAPAGAAAGAPAGVAAAPAGAAAGAPAGAAAAPAGAAAGAPAGVAAAPAGAAAGAPAGAAAAPAG";

function normalizeSequence(value) {
  return value.replace(/\s+/g, "").toUpperCase();
}

function lerp(a, b, t) {
  return Math.round(a + (b - a) * t);
}

function scoreColor(t) {
  const r = lerp(76, 0, t);
  const g = lerp(110, 230, t);
  const b = lerp(150, 180, t);
  return `rgb(${r}, ${g}, ${b})`;
}

function formatPercent(value) {
  return `${Math.round(value * 100)}%`;
}

export default function App() {
  const [sequence, setSequence] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const clean = normalizeSequence(sequence);
  const length = clean.length;
  const canAnalyze = length >= MIN_LEN && !loading;

  const analysis = useMemo(() => {
    if (!result) {
      return null;
    }
    const seq = result.sequence || "";
    const scores = Array.isArray(result.attention_scores)
      ? result.attention_scores
      : [];

    const clipped = scores.slice(0, seq.length);
    while (clipped.length < seq.length) {
      clipped.push(0);
    }

    const min = clipped.length ? Math.min(...clipped) : 0;
    const max = clipped.length ? Math.max(...clipped) : 1;
    const range = max - min || 1;
    const normalized = clipped.map((value) => (value - min) / range);

    const peakStart = Number.isFinite(result.peak_start) ? result.peak_start : -1;
    const peakLength = result.peak_motif ? result.peak_motif.length : 0;
    const peakEnd = peakLength ? peakStart + peakLength - 1 : -1;

    const topK = normalized
      .map((value, index) => ({ value, index }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 5);
    const topSum = topK.reduce((sum, item) => sum + item.value, 0);
    const total = normalized.reduce((sum, value) => sum + value, 0) || 1;
    const topPct = Math.round((topSum / total) * 100);

    return {
      seq,
      normalized,
      peakStart,
      peakEnd,
      topPct
    };
  }, [result]);

  const probHigh = result?.probability_high_soc ?? 0;
  const probLow = result?.probability_low_soc ?? 0;
  const label = result?.label ?? null;
  const arcLen = 282.7;
  const arcOffset = arcLen - arcLen * probHigh;
  const needleAngle = -90 + probHigh * 180;

  async function handleAnalyze() {
    const payload = normalizeSequence(sequence);
    if (payload.length < MIN_LEN) {
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(`${API_BASE}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sequence: payload.slice(0, MAX_LEN) })
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || `Server error ${response.status}`);
      }

      const data = await response.json();
      setResult(data);
      setSequence(data.sequence || payload);
    } catch (err) {
      const message =
        err instanceof Error && err.message.includes("Failed to fetch")
          ? "Cannot reach the API server. Start the backend on port 8000."
          : err instanceof Error
            ? err.message
            : "Unknown error";
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  function handleClear() {
    setSequence("");
    setError("");
    setResult(null);
  }

  return (
    <div className="app-shell">
      <div className="ambient">
        <div className="orb orb-a" />
        <div className="orb orb-b" />
        <div className="orb orb-c" />
        <div className="grid-overlay" />
      </div>

      <header className="topbar">
        <div className="brand">
          <div className="logo-mark" aria-hidden="true" />
          <div className="brand-text">
            <span className="brand-title">SoilPeptide AI</span>
            <span className="brand-sub">Biological Carbon Intelligence</span>
          </div>
        </div>
        <nav className="nav">
          <a href="#analyze">Analyze</a>
          <a href="#results">Results</a>
          <a href="#bio">Biology</a>
        </nav>
      </header>

      <main className="main">
        <section className="hero" id="about">
          <div className="hero-copy">
            <p className="eyebrow">Explainable protein inference engine</p>
            <h1>
              Read soil biology like a signal.
              <span>Explain what the model sees.</span>
            </h1>
            <p className="hero-lead">
              Paste a protein sequence from soil metagenomics and get a carbon
              potential score plus attention-driven motifs that guide the model
              decision.
            </p>
            <div className="chip-row">
              <div className="chip">
                <span className="chip-title">ESM-2</span>
                <span className="chip-sub">6-layer encoder</span>
              </div>
              <div className="chip">
                <span className="chip-title">XAI</span>
                <span className="chip-sub">attention aggregation</span>
              </div>
              <div className="chip">
                <span className="chip-title">ROC-AUC</span>
                <span className="chip-sub">0.75 on test</span>
              </div>
            </div>
            <div className="hero-actions">
              <a className="btn btn-primary" href="#analyze">Start analysis</a>
              <a className="btn btn-ghost" href="#bio">See explanation</a>
            </div>
          </div>
          <div className="hero-panel">
            <div className="hero-card">
              <div className="hero-card-header">Live signal preview</div>
              <div className="hero-card-body">
                <div className="signal-row">
                  <span>Input</span>
                  <span className="mono">128 aa</span>
                </div>
                <div className="signal-row">
                  <span>Inference</span>
                  <span className="mono">CPU-only</span>
                </div>
                <div className="signal-row">
                  <span>Output</span>
                  <span className="mono">SOC probability</span>
                </div>
                <div className="signal-row">
                  <span>Explainability</span>
                  <span className="mono">attention map</span>
                </div>
              </div>
              <div className="hero-card-footer">
                Sequence is truncated to 128 tokens for efficiency.
              </div>
            </div>
          </div>
        </section>

        <section className="panel reveal" id="analyze" style={{ "--delay": "0.1s" }}>
          <div className="panel-heading">
            <div>
              <p className="panel-label">01 / Input</p>
              <h2>Sequence analysis</h2>
              <p className="panel-sub">
                Enter a predicted CDS amino acid sequence. Non-letter characters
                are ignored. Minimum length {MIN_LEN}.
              </p>
            </div>
            <div className="counter">
              <span className={length >= MIN_LEN ? "counter-ready" : ""}>
                {length} aa
              </span>
              <span className="counter-cap">Max {MAX_LEN} used</span>
            </div>
          </div>

          <div className="card input-card">
            <textarea
              value={sequence}
              onChange={(event) => setSequence(event.target.value)}
              placeholder="MKALTARQQEVFDLIRDHISQTGMPPTRAEIAQRLGFR..."
              rows={5}
            />
            <div className="input-actions">
              <button
                className="btn btn-secondary"
                type="button"
                onClick={() => setSequence(SAMPLE_HIGH)}
              >
                Load high SOC sample
              </button>
              <button
                className="btn btn-secondary"
                type="button"
                onClick={() => setSequence(SAMPLE_LOW)}
              >
                Load low SOC sample
              </button>
              <button className="btn btn-ghost" type="button" onClick={handleClear}>
                Clear
              </button>
              <button
                className="btn btn-primary btn-cta"
                type="button"
                disabled={!canAnalyze}
                onClick={handleAnalyze}
              >
                {loading ? "Analyzing" : "Analyze sequence"}
                <span className={loading ? "spinner" : "arrow"} />
              </button>
            </div>
          </div>

          {error ? (
            <div className="error-card" role="alert">
              <span className="error-title">Request failed</span>
              <span className="error-msg">{error}</span>
            </div>
          ) : null}
        </section>

        <section className="results-grid reveal" id="results" style={{ "--delay": "0.2s" }}>
          <div className="card prediction-card">
            <div className="card-header">
              <div>
                <p className="panel-label">02 / Prediction</p>
                <h3>Carbon potential score</h3>
              </div>
              <span className="badge">SOC</span>
            </div>

            {result ? (
              <div className="prediction-body">
                <div className="gauge-wrap">
                  <svg viewBox="0 0 220 140" className="gauge" aria-label="SOC gauge">
                    <defs>
                      <linearGradient id="gaugeGradient" x1="0" y1="0" x2="1" y2="0">
                        <stop offset="0%" stopColor="#ff6b6b" />
                        <stop offset="50%" stopColor="#f4c66b" />
                        <stop offset="100%" stopColor="#00e3aa" />
                      </linearGradient>
                    </defs>
                    <path
                      className="gauge-track"
                      d="M 20 120 A 90 90 0 0 1 200 120"
                    />
                    <path
                      className="gauge-fill"
                      d="M 20 120 A 90 90 0 0 1 200 120"
                      stroke="url(#gaugeGradient)"
                      style={{
                        strokeDasharray: arcLen,
                        strokeDashoffset: arcOffset
                      }}
                    />
                    <line
                      className="gauge-needle"
                      x1="110"
                      y1="120"
                      x2="110"
                      y2="40"
                      style={{ transform: `rotate(${needleAngle}deg)` }}
                    />
                    <circle className="gauge-center" cx="110" cy="120" r="5" />
                  </svg>
                  <div className="gauge-center-text">
                    <span className="gauge-percent">{formatPercent(probHigh)}</span>
                    <span className="gauge-label">
                      {label === 1 ? "High SOC" : "Low SOC"}
                    </span>
                  </div>
                </div>

                <div className={`verdict ${label === 1 ? "high" : "low"}`}>
                  <span className="verdict-title">
                    {label === 1 ? "High SOC predicted" : "Low SOC predicted"}
                  </span>
                  <p>
                    {label === 1
                      ? "Model focus aligns with higher carbon sequestration signals."
                      : "Model focus aligns with carbon-limited soil profiles."}
                  </p>
                </div>

                <div className="confidence">
                  <div className="confidence-row">
                    <span>High SOC</span>
                    <div className="bar">
                      <div className="bar-fill high" style={{ width: `${probHigh * 100}%` }} />
                    </div>
                    <span className="mono">{formatPercent(probHigh)}</span>
                  </div>
                  <div className="confidence-row">
                    <span>Low SOC</span>
                    <div className="bar">
                      <div className="bar-fill low" style={{ width: `${probLow * 100}%` }} />
                    </div>
                    <span className="mono">{formatPercent(probLow)}</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="empty-state">Run an analysis to populate this panel.</div>
            )}
          </div>

          <div className="card heatmap-card">
            <div className="card-header">
              <div>
                <p className="panel-label">03 / Attention</p>
                <h3>Residue attention map</h3>
              </div>
              <span className="badge">XAI</span>
            </div>

            {analysis ? (
              <div className="heatmap-body">
                <div className="heatmap">
                  {analysis.seq.split("").map((aa, index) => {
                    const value = analysis.normalized[index] || 0;
                    const isPeak =
                      index >= analysis.peakStart && index <= analysis.peakEnd;
                    const bgAlpha = value > 0.6 ? (value - 0.6) * 0.4 : 0;
                    return (
                      <span
                        key={`${aa}-${index}`}
                        className={`token ${isPeak ? "token-peak" : ""}`}
                        style={{
                          color: scoreColor(value),
                          backgroundColor: `rgba(0, 227, 170, ${bgAlpha})`
                        }}
                        title={`${aa} attention ${Math.round(value * 100)}%`}
                      >
                        {aa}
                      </span>
                    );
                  })}
                </div>
                <div className="heatmap-stats">
                  <div>
                    <span className="stat-label">Peak motif</span>
                    <span className="stat-value mono">{result.peak_motif || "-"}</span>
                  </div>
                  <div>
                    <span className="stat-label">Focus region</span>
                    <span className="stat-value mono">
                      {analysis.peakStart >= 0
                        ? `pos ${analysis.peakStart + 1}-${analysis.peakEnd + 1}`
                        : "-"}
                    </span>
                  </div>
                  <div>
                    <span className="stat-label">Top attention</span>
                    <span className="stat-value mono">{analysis.topPct}%</span>
                  </div>
                </div>
                <p className="fine-print">
                  Attention weights are a proxy for model focus, not a validated
                  biochemical assay.
                </p>
              </div>
            ) : (
              <div className="empty-state">No attention map yet.</div>
            )}
          </div>
        </section>

        <section className="panel reveal" id="bio" style={{ "--delay": "0.3s" }}>
          <div className="panel-heading">
            <div>
              <p className="panel-label">04 / Biology</p>
              <h2>Biological interpretation</h2>
              <p className="panel-sub">
                InterPro lookup is optional and may return a curated fallback when
                the live API is slow.
              </p>
            </div>
          </div>

          <div className="card bio-card">
            {result ? (
              result.biological_context ? (
                <div className="bio-content">
                  <div className="bio-header">
                    <div className="bio-chip">Motif</div>
                    <span className="mono">{result.peak_motif || "-"}</span>
                  </div>
                  <div className="bio-grid">
                    <div>
                      <span className="stat-label">Family</span>
                      <span className="stat-value">
                        {result.biological_context.family_name || "-"}
                      </span>
                    </div>
                    <div>
                      <span className="stat-label">Accession</span>
                      <span className="stat-value mono">
                        {result.biological_context.accession || "-"}
                      </span>
                    </div>
                    <div>
                      <span className="stat-label">Role</span>
                      <span className="stat-value">
                        {result.biological_context.biological_role || "-"}
                      </span>
                    </div>
                  </div>
                  <p className="bio-text">
                    {result.biological_context.carbon_connection ||
                      "No carbon context available."}
                  </p>
                  <a
                    className="link"
                    href={result.biological_context.interpro_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    View in InterPro
                  </a>
                </div>
              ) : (
                <div className="empty-state">
                  No biological context returned. Try a longer sequence or check
                  the InterPro service.
                </div>
              )
            ) : (
              <div className="empty-state">Run an analysis to see context.</div>
            )}
          </div>
        </section>
      </main>

      <footer className="footer">
        <span>SoilPeptide AI is a research proof-of-concept.</span>
        <span>Attention-based explanations are indicative, not diagnostic.</span>
      </footer>
    </div>
  );
}
