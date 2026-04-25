import React, { useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  BarChart3,
  Database,
  LoaderCircle,
  Play,
  ShieldCheck,
  Sparkles,
  Square,
} from "lucide-react";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

function parseSseEvents(buffer) {
  const events = [];
  let remainder = buffer;
  let boundary = remainder.indexOf("\n\n");

  while (boundary !== -1) {
    const rawEvent = remainder.slice(0, boundary);
    remainder = remainder.slice(boundary + 2);

    const lines = rawEvent.split("\n");
    const eventLine = lines.find((line) => line.startsWith("event:"));
    const dataLines = lines.filter((line) => line.startsWith("data:"));

    if (eventLine && dataLines.length > 0) {
      events.push({
        event: eventLine.slice("event:".length).trim(),
        data: dataLines.map((line) => line.slice("data:".length).trim()).join("\n"),
      });
    }

    boundary = remainder.indexOf("\n\n");
  }

  return { events, remainder };
}

function App() {
  const [question, setQuestion] = useState("帮我查一下美国最新的 CPI 数据");
  const [analysis, setAnalysis] = useState("");
  const [sql, setSql] = useState("");
  const [rows, setRows] = useState([]);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const abortRef = useRef(null);

  const rowCount = rows.length;
  const firstValue = useMemo(() => {
    if (!rows[0]) return "-";
    return rows[0].indicator_value ?? rows[0].value ?? Object.values(rows[0])[0] ?? "-";
  }, [rows]);

  async function runStream() {
    if (!question.trim() || status === "running") return;

    setStatus("running");
    setError("");
    setAnalysis("");
    setSql("");
    setRows([]);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const response = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_question: question }),
        signal: controller.signal,
      });

      if (!response.ok || !response.body) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parsed = parseSseEvents(buffer);
        buffer = parsed.remainder;

        for (const item of parsed.events) {
          if (item.event === "meta") {
            const meta = JSON.parse(item.data);
            setSql(meta.sql ?? "");
            setRows(meta.data ?? []);
          }

          if (item.event === "token") {
            setAnalysis((current) => current + item.data);
          }

          if (item.event === "error") {
            const err = JSON.parse(item.data);
            setError(err.message ?? "流式分析失败");
            setStatus("error");
            return;
          }

          if (item.event === "done") {
            setStatus("done");
          }
        }
      }

      setStatus((current) => (current === "running" ? "done" : current));
    } catch (err) {
      if (err.name === "AbortError") {
        setStatus("idle");
        return;
      }
      setError(err.message);
      setStatus("error");
    } finally {
      abortRef.current = null;
    }
  }

  function stopStream() {
    abortRef.current?.abort();
  }

  return (
    <main className="app-shell">
      <section className="workspace">
        <aside className="control-panel">
          <div className="brand-row">
            <div className="brand-mark">
              <BarChart3 size={22} />
            </div>
            <div>
              <h1>NL2SQL Finance Analyst</h1>
              <p>自然语言查询与流式数据解读</p>
            </div>
          </div>

          <label className="field-label" htmlFor="question">
            分析问题
          </label>
          <textarea
            id="question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="例如：帮我查一下美国最新的 CPI 数据"
          />

          <div className="button-row">
            <button className="primary-button" onClick={runStream} disabled={status === "running"}>
              {status === "running" ? <LoaderCircle className="spin" size={18} /> : <Play size={18} />}
              <span>{status === "running" ? "分析中" : "开始分析"}</span>
            </button>
            <button className="ghost-button" onClick={stopStream} disabled={status !== "running"}>
              <Square size={16} />
              <span>停止</span>
            </button>
          </div>

          <div className="status-stack">
            <div className="status-item">
              <Sparkles size={16} />
              <span>LLM 生成 SQL</span>
            </div>
            <div className="status-item">
              <ShieldCheck size={16} />
              <span>只读 SQL 安全校验</span>
            </div>
            <div className="status-item">
              <Database size={16} />
              <span>PostgreSQL 查询</span>
            </div>
            <div className="status-item">
              <Activity size={16} />
              <span>流式生成分析</span>
            </div>
          </div>
        </aside>

        <section className="result-panel">
          <div className="metric-grid">
            <div className="metric-card">
              <span>状态</span>
              <strong>{status === "running" ? "Streaming" : status === "done" ? "Ready" : status}</strong>
            </div>
            <div className="metric-card">
              <span>结果行数</span>
              <strong>{rowCount}</strong>
            </div>
            <div className="metric-card">
              <span>首个值</span>
              <strong>{firstValue}</strong>
            </div>
          </div>

          {error ? <div className="error-banner">{error}</div> : null}

          <section className="analysis-panel">
            <div className="section-heading">
              <Sparkles size={18} />
              <h2>实时分析</h2>
            </div>
            <div className="analysis-output">
              {analysis || (status === "running" ? "正在等待模型输出..." : "点击开始分析后，这里会实时显示模型生成的分析文本。")}
              {status === "running" ? <span className="cursor" /> : null}
            </div>
          </section>

          <section className="detail-grid">
            <div className="code-panel">
              <div className="section-heading">
                <Database size={18} />
                <h2>生成 SQL</h2>
              </div>
              <pre>{sql || "等待生成 SQL"}</pre>
            </div>
            <div className="data-panel">
              <div className="section-heading">
                <BarChart3 size={18} />
                <h2>查询数据</h2>
              </div>
              <pre>{rows.length ? JSON.stringify(rows, null, 2) : "等待查询结果"}</pre>
            </div>
          </section>
        </section>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
