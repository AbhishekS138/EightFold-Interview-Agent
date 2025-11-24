// frontend/src/App.jsx
// UI updates: large feedback panel, matched panel heights, footer visibility.
// Coded by Abhishek Sahoo

import React, { useState, useEffect, useRef } from "react";
import { startInterview, sendAnswer, endInterview, getFeedback } from "./api";
import "./styles.css";

export default function App() {
  const [role, setRole] = useState("software_engineer");
  const [name, setName] = useState("");
  const [started, setStarted] = useState(false);
  const [intro, setIntro] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [history, setHistory] = useState([]);
  const [feedback, setFeedback] = useState("");
  const [feedbackVisible, setFeedbackVisible] = useState(false);
  const [submitDisabled, setSubmitDisabled] = useState(false);
  const [darkMode, setDarkMode] = useState(true);

  // ensure panels align after render
  const centerRef = useRef(null);
  const rightRef = useRef(null);
  const leftRef = useRef(null);

  useEffect(() => {
    clearUIState();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // keep panels equal height if window resizes
  useEffect(() => {
    function syncHeights() {
      try {
        const left = leftRef.current;
        const center = centerRef.current;
        const right = rightRef.current;
        if (!left || !center || !right) return;
        const h = Math.max(left.clientHeight, center.clientHeight, right.clientHeight);
        left.style.minHeight = `${h}px`;
        center.style.minHeight = `${h}px`;
        right.style.minHeight = `${h}px`;
      } catch (e) {
        // ignore
      }
    }
    syncHeights();
    window.addEventListener("resize", syncHeights);
    const id = setInterval(syncHeights, 500);
    return () => {
      window.removeEventListener("resize", syncHeights);
      clearInterval(id);
    };
  }, [started, feedbackVisible, history]);

  function clearUIState() {
    setHistory([]);
    setFeedback("");
    setFeedbackVisible(false);
    setSubmitDisabled(false);
    setIntro("");
    setQuestion("");
    setAnswer("");
    setStarted(false);
  }

  const handleStart = async () => {
    setHistory([]);
    setFeedback("");
    setFeedbackVisible(false);
    setSubmitDisabled(false);

    try {
      const data = await startInterview(role, name);
      const introText = data.intro || "";
      const questionText = data.question || "";

      setIntro(introText);
      setQuestion(questionText);

      const initial = [];
      if (introText) initial.push({ id: 1, speaker: "interviewer", text: introText });
      if (questionText) initial.push({ id: 2, speaker: "interviewer", text: questionText });

      setHistory(initial);
      setStarted(true);
    } catch (e) {
      console.error("Start failed", e);
      alert("Failed to start session. Confirm backend and python service are running.");
    }
  };

  const handleSubmit = async () => {
    if (!answer.trim() || submitDisabled) return;
    setHistory((h) => [...h, { id: h.length + 1, speaker: "you", text: answer.trim() }]);
    setSubmitDisabled(true);

    try {
      const data = await sendAnswer(answer.trim());
      const nextText = data.next || "";

      if (nextText) {
        setHistory((h) => [...h, { id: h.length + 2, speaker: "interviewer", text: nextText }]);
        setQuestion(nextText);
      } else {
        setQuestion("");
      }
      setAnswer("");
    } catch (e) {
      console.error("Submit error", e);
      alert("Error sending answer.");
    } finally {
      // re-enable when appropriate (unless feedback locked it)
      if (!feedbackVisible) setSubmitDisabled(false);
    }
  };

  const handleGetFeedback = async () => {
    try {
      const data = await getFeedback();
      const report = data.report || data;
      setFeedback(report);
      setFeedbackVisible(true);
      setSubmitDisabled(true); // disable non-End controls
    } catch (e) {
      console.error("Get feedback failed", e);
      alert("Failed to fetch feedback.");
    }
  };

  const handleEnd = async () => {
    try {
      const data = await endInterview();
      const report = data.report || data;
      setFeedback(report);
      setFeedbackVisible(true);
      // reset UI (landing) after a short delay so user sees feedback
      setTimeout(() => clearUIState(), 900);
    } catch (e) {
      console.error("End failed", e);
      alert("Failed to end session.");
    }
  };

  return (
    <div className={darkMode ? "app-root dark" : "app-root light"}>
      <header className="topbar">
        <div className="brand">Interview Practice Partner</div>
        <div className="controls">
          <button
            className="ghost"
            onClick={() => {
              setDarkMode((d) => !d);
            }}
          >
            {darkMode ? "Light" : "Dark"}
          </button>
          <button
            className="ghost"
            onClick={() => {
              clearUIState();
            }}
          >
            Landing
          </button>
        </div>
      </header>

      <main className="main-grid">
        <aside className="left-panel" ref={leftRef}>
          <div className="panel-head">Session Settings</div>

          <label className="field">
            Role
            <select value={role} onChange={(e) => setRole(e.target.value)} disabled={started}>
              <option value="software_engineer">Software Engineer</option>
              <option value="sales">Sales</option>
              <option value="retail_associate">Retail Associate</option>
            </select>
          </label>

          <label className="field">
            Your name (optional)
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Type your name" disabled={started}/>
          </label>

          {!started ? (
            <button className="primary" onClick={handleStart}>
              Start session
            </button>
          ) : (
            <>
              <div className="muted small">Session running</div>
              <div style={{ height: 8 }} />
              <button className="danger" onClick={handleEnd}>
                End interview and return
              </button>
            </>
          )}

          <div style={{ marginTop: 18 }} />
          <div className="muted small">Help: type 'switch' or 'example' during the session.</div>
        </aside>

        <section className="center-panel" ref={centerRef}>
          {!started ? (
            <div className="landing">
              <h2>Welcome</h2>
              <p>Configure a role and start a mock interview. The interviewer will appear here.</p>
            </div>
          ) : (
            <>
              {/* when feedback is visible, take up the primary area */}
              {feedbackVisible ? (
                <div className="feedback-main">
                  <div className="panel-head">Feedback (session)</div>
                  <div className="feedback-large">
                    <pre className="feedback-text">{feedback}</pre>
                  </div>
                </div>
              ) : (
                <>
                  <div className="interviewer-box">
                    {intro && <div className="intro">{intro}</div>}
                    {question && <div className="question">{question}</div>}
                  </div>

                  <div className="answer-area">
                    <textarea
                      className="answer-box"
                      placeholder="Type your answer here..."
                      value={answer}
                      onChange={(e) => setAnswer(e.target.value)}
                      disabled={submitDisabled}
                    />
                    <div className="answer-actions">
                      <button className="primary" onClick={handleSubmit} disabled={submitDisabled}>
                        Submit answer
                      </button>
                      <button className="secondary" onClick={handleGetFeedback} disabled={submitDisabled}>
                        Get feedback (no end)
                      </button>
                      <button className="ghost" onClick={() => setAnswer("")} disabled={submitDisabled}>
                        Clear
                      </button>
                    </div>
                  </div>
                </>
              )}
            </>
          )}
        </section>

        <aside className="right-panel" ref={rightRef}>
          <div className="pane-head">Q/A History</div>
          <div className="history-list">
            {history.length === 0 && <div className="muted small">No history yet</div>}
            {history.map((h) => (
              <div key={h.id} className={h.speaker === "interviewer" ? "history-item interviewer" : "history-item you"}>
                <div className="who">{h.speaker === "interviewer" ? "Interviewer" : "You"}</div>
                <div className="what">{h.text}</div>
              </div>
            ))}
          </div>
        </aside>
      </main>

      <footer className="footer">Coded by Abhishek Sahoo</footer>
    </div>
  );
}
