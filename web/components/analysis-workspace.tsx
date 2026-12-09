"use client";

import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import Image from "next/image";
import { askAboutChange, compareAnalysis, uploadAnalysis } from "@/lib/api";
import type { AnalysisResult, Change, QuestionAnswer } from "@/lib/types";

type Stage = "idle" | "uploading" | "comparing";
type View = "overlay" | "side-by-side";
const MAX_FILE_BYTES = 20 * 1024 * 1024;

function fileError(file: File): string | null {
  if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
    return `${file.name} must be a PDF.`;
  }
  if (file.size > MAX_FILE_BYTES) return `${file.name} exceeds 20 MB.`;
  if (file.size === 0) return `${file.name} is empty.`;
  return null;
}

function FileField({
  label,
  hint,
  file,
  onChange,
  disabled,
}: {
  label: string;
  hint: string;
  file: File | null;
  onChange: (file: File | null) => void;
  disabled: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  return (
    <div className="file-field">
      <div className="file-field-heading">
        <span className="file-field-label">{label}</span>
        <span className="file-field-hint">{hint}</span>
      </div>
      <input
        ref={inputRef}
        className="sr-only"
        type="file"
        accept=".pdf,application/pdf"
        disabled={disabled}
        aria-label={label}
        onChange={(event: ChangeEvent<HTMLInputElement>) => {
          onChange(event.target.files?.[0] ?? null);
          event.target.value = "";
        }}
      />
      <button
        type="button"
        className={`file-drop ${file ? "file-drop-selected" : ""}`}
        onClick={() => inputRef.current?.click()}
        disabled={disabled}
      >
        <span className="file-icon" aria-hidden="true">▤</span>
        <span className="file-copy">
          <strong>{file ? file.name : "Choose a PDF drawing"}</strong>
          <small>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · Click to replace` : "Single-page PDF · up to 20 MB"}</small>
        </span>
        <span className="file-action" aria-hidden="true">{file ? "Change" : "Browse"}</span>
      </button>
    </div>
  );
}

function percentage(value: number): string {
  return `${Math.round(value * 100)}%`;
}

function changeName(change: Change): string {
  return `Change ${String(change.id).padStart(2, "0")}`;
}

export function AnalysisWorkspace() {
  const [original, setOriginal] = useState<File | null>(null);
  const [revised, setRevised] = useState<File | null>(null);
  const [supporting, setSupporting] = useState<File[]>([]);
  const [stage, setStage] = useState<Stage>("idle");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [view, setView] = useState<View>("overlay");
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<Record<number, QuestionAnswer>>({});
  const [askingId, setAskingId] = useState<number | null>(null);
  const [questionError, setQuestionError] = useState<string | null>(null);
  const supportingInput = useRef<HTMLInputElement>(null);

  const busy = stage !== "idle";
  const selected = result?.changes.find((change) => change.id === selectedId) ?? null;
  const selectedAnswer = selectedId === null ? null : answers[selectedId];

  function selectChange(id: number) {
    setSelectedId(id);
    setQuestion("");
    setQuestionError(null);
  }

  async function handleQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!result || selectedId === null || text.length < 3 || askingId !== null) return;

    const changeId = selectedId;
    setAskingId(changeId);
    setQuestionError(null);
    setAnswers((current) => {
      const next = { ...current };
      delete next[changeId];
      return next;
    });
    try {
      const answer = await askAboutChange(result.run_id, changeId, text);
      setAnswers((current) => ({ ...current, [changeId]: answer }));
    } catch (cause) {
      setQuestionError(cause instanceof Error ? cause.message : "Could not answer this question.");
    } finally {
      setAskingId(null);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!original || !revised) {
      setError("Choose both drawing revisions to continue.");
      return;
    }
    const validationError = [original, revised, ...supporting].map(fileError).find(Boolean);
    if (validationError) {
      setError(validationError);
      return;
    }

    setError(null);
    setResult(null);
    setSelectedId(null);
    setAnswers({});
    setQuestion("");
    setQuestionError(null);
    try {
      setStage("uploading");
      const upload = await uploadAnalysis(original, revised, supporting);
      setStage("comparing");
      const comparison = await compareAnalysis(upload.run_id);
      setResult({ ...upload, ...comparison });
      setSelectedId(comparison.changes[0]?.id ?? null);
      setView("overlay");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The analysis could not be completed.");
    } finally {
      setStage("idle");
    }
  }

  function handleSupporting(files: FileList | null) {
    if (!files) return;
    const selectedFiles = Array.from(files);
    if (selectedFiles.length > 3) {
      setError("Choose at most three supporting PDFs.");
      return;
    }
    const validationError = selectedFiles.map(fileError).find(Boolean);
    if (validationError) {
      setError(validationError);
      return;
    }
    setError(null);
    setSupporting(selectedFiles);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true"><span /></span>
          <span>REVISION<span className="brand-light">INTELLIGENCE</span></span>
        </div>
        {/* <div className="topbar-right"> */}
          {/* <span className="status-dot" aria-hidden="true" /> */}
          {/* <span>LOCAL MVP</span> */}
          <span className="topbar-divider" />
          {/* <span>Drawing comparison</span> */}
        {/* </div> */}
      </header>

      <main className="main-content">
        <section className="intro" aria-labelledby="page-title">
          <div className="eyebrow"><span className="eyebrow-line" /> DOCUMENT REVIEW WORKSPACE</div>
          <h1 id="page-title">See what changed.<br /><em>Know where to look.</em></h1>
          <p>Compare two architectural drawing revisions and inspect every detected visual change in one place.</p>
        </section>

        <div className="workspace-grid">
          <section className="panel upload-panel" aria-labelledby="upload-title">
            <div className="panel-heading">
              <div>
                <span className="section-index">01 / INPUTS</span>
                <h2 id="upload-title">New comparison</h2>
              </div>
              <span className="panel-badge">PDF ONLY</span>
            </div>
            <p className="panel-intro">Add two versions of the same single-page floor plan. You can attach specifications for a later review step.</p>

            <form onSubmit={handleSubmit}>
              <FileField label="Original drawing" hint="BEFORE" file={original} onChange={setOriginal} disabled={busy} />
              <div className="connector" aria-hidden="true"><span>↓</span></div>
              <FileField label="Revised drawing" hint="AFTER" file={revised} onChange={setRevised} disabled={busy} />

              <div className="supporting-section">
                <div className="supporting-title">
                  <span>Supporting documents</span>
                  <span className="optional">OPTIONAL</span>
                </div>
                <p>Up to 3 PDF specifications. Stored with this run for future conflict analysis.</p>
                <input
                  ref={supportingInput}
                  className="sr-only"
                  type="file"
                  accept=".pdf,application/pdf"
                  multiple
                  disabled={busy}
                  aria-label="Supporting PDF documents"
                  onChange={(event) => {
                    handleSupporting(event.target.files);
                    event.target.value = "";
                  }}
                />
                <button type="button" className="supporting-button" disabled={busy} onClick={() => supportingInput.current?.click()}>
                  <span aria-hidden="true">＋</span> {supporting.length ? `${supporting.length} document${supporting.length === 1 ? "" : "s"} selected` : "Add supporting PDFs"}
                </button>
                {supporting.length > 0 && <div className="supporting-files">{supporting.map((file) => <span key={`${file.name}-${file.size}`}>{file.name}</span>)}</div>}
              </div>

              {error && <div className="error-message" role="alert"><span aria-hidden="true">!</span>{error}</div>}

              <button className="primary-button" type="submit" disabled={busy || !original || !revised}>
                <span>{stage === "uploading" ? "Uploading drawings…" : stage === "comparing" ? "Comparing revisions…" : "Run comparison"}</span>
                <span aria-hidden="true">↗</span>
              </button>
            </form>
            <p className="upload-footnote">Files stay in your local backend. Results require human review.</p>
          </section>

          <section className="panel results-panel" aria-labelledby="results-title">
            <div className="panel-heading results-heading">
              <div>
                <span className="section-index">02 / ANALYSIS</span>
                <h2 id="results-title">Comparison results</h2>
              </div>
              <span className={`result-state ${result ? "result-state-ready" : ""}`}><span />{result ? "READY" : "AWAITING FILES"}</span>
            </div>

            {result ? (
              <div className="results-body">
                <div className="metrics">
                  <div><strong>{result.changes.length}</strong><span>CHANGED REGIONS</span></div>
                  <div><strong>{percentage(result.alignment_score)}</strong><span>ALIGNMENT SCORE</span></div>
                  <div><strong>{result.supporting_count}</strong><span>SUPPORTING FILES</span></div>
                </div>
                <div className="viewer-toolbar">
                  <div className="segmented" role="group" aria-label="Drawing view">
                    <button type="button" className={view === "overlay" ? "active" : ""} aria-pressed={view === "overlay"} onClick={() => setView("overlay")}>Diff overlay</button>
                    <button type="button" className={view === "side-by-side" ? "active" : ""} aria-pressed={view === "side-by-side"} onClick={() => setView("side-by-side")}>Side by side</button>
                  </div>
                  <span className="viewer-caption">{result.image_width} × {result.image_height} px</span>
                </div>

                {view === "overlay" ? (
                  <div className="viewer-frame">
                    <div className="image-stage">
                      <Image src={result.overlay_url} alt="Aligned revised drawing with visual differences marked in red and green" width={result.image_width} height={result.image_height} unoptimized priority />
                      {result.changes.map((change) => (
                        <button
                          key={change.id}
                          type="button"
                          className={`change-box ${selectedId === change.id ? "change-box-active" : ""}`}
                          style={{ left: `${change.bbox.x * 100}%`, top: `${change.bbox.y * 100}%`, width: `${change.bbox.width * 100}%`, height: `${change.bbox.height * 100}%` }}
                          onClick={() => selectChange(change.id)}
                          aria-label={`Select ${changeName(change)}`}
                          aria-pressed={selectedId === change.id}
                          title={changeName(change)}
                        >
                          <span>{String(change.id).padStart(2, "0")}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="side-by-side">
                    <div><span className="drawing-label">ORIGINAL</span><Image src={result.original_preview} alt="Original drawing" width={result.image_width} height={result.image_height} unoptimized /></div>
                    <div><span className="drawing-label">REVISED</span><Image src={result.revised_preview} alt="Revised drawing" width={result.image_width} height={result.image_height} unoptimized /></div>
                  </div>
                )}

                <div className="legend"><span><i className="legend-red" />Removed or lighter</span><span><i className="legend-green" />Added or darker</span><span className="legend-note">Visual differences only</span></div>

                <div className="findings-heading"><h3>Detected regions</h3><span>{result.changes.length} TOTAL</span></div>
                {result.changes.length ? (
                  <div className="findings-layout">
                    <div className="findings-list" aria-label="Detected changes">
                      {result.changes.map((change) => (
                        <button key={change.id} type="button" className={`finding-item ${selectedId === change.id ? "finding-item-active" : ""}`} onClick={() => { selectChange(change.id); setView("overlay"); }} aria-pressed={selectedId === change.id}>
                          <span className="finding-number">{String(change.id).padStart(2, "0")}</span>
                          <span><strong>{changeName(change)}</strong><small>{change.changed_pixels.toLocaleString()} changed pixels</small></span>
                          <span className="finding-arrow" aria-hidden="true">↗</span>
                        </button>
                      ))}
                    </div>
                    <div className="finding-detail">
                      <span className="detail-kicker">SELECTED REGION</span>
                      <h4>{selected ? changeName(selected) : "Select a change"}</h4>
                      <p>{selected ? "This area differs between the aligned drawings. Inspect the overlay and both source pages to confirm the actual design change." : "Choose a detected region to inspect it."}</p>
                      {selected && <div className="detail-meta"><span>POSITION</span><strong>{percentage(selected.bbox.x)} from left · {percentage(selected.bbox.y)} from top</strong></div>}
                      {selected && (
                        <div className="question-panel">
                          <form onSubmit={handleQuestion}>
                            <label htmlFor="change-question">Ask about this change</label>
                            <textarea
                              id="change-question"
                              value={question}
                              onChange={(event) => setQuestion(event.target.value)}
                              placeholder="What visibly changed here?"
                              maxLength={500}
                              rows={3}
                            />
                            <button type="submit" disabled={question.trim().length < 3 || askingId !== null || busy}>
                              {askingId === selected.id ? "Analyzing locally…" : "Ask local model"}
                            </button>
                          </form>
                          {questionError && <p className="question-error" role="alert">{questionError}</p>}
                          {selectedAnswer && (
                            <div className="question-answer" aria-live="polite">
                              <span className="detail-kicker">LOCAL MODEL INTERPRETATION</span>
                              <p>{selectedAnswer.answer}</p>
                              {selectedAnswer.evidence.length > 0 && (
                                <>
                                  <strong>Visible evidence</strong>
                                  <ul>{selectedAnswer.evidence.map((item, index) => <li key={index}>{item}</li>)}</ul>
                                </>
                              )}
                              {selectedAnswer.uncertain && <span className="answer-uncertain">Needs human review</span>}
                              <small>Based on the drawing crops only. Supporting PDFs are not included in this answer.</small>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ) : <div className="no-changes">No visual changes were detected after alignment. Review both drawings to confirm.</div>}
              </div>
            ) : (
              <div className="empty-results">
                <div className="empty-illustration" aria-hidden="true"><span className="sheet sheet-back" /><span className="sheet sheet-front"><i /><i /><i /></span><span className="lens">⌕</span></div>
                <span className="empty-index">YOUR CANVAS IS READY</span>
                <h3>Upload drawings to begin</h3>
                <p>Your comparison overlay, detected regions, and drawing previews will appear here.</p>
                <div className="empty-steps"><span><b>01</b> Upload</span><span className="step-line" /><span><b>02</b> Compare</span><span className="step-line" /><span><b>03</b> Review</span></div>
              </div>
            )}
          </section>
        </div>
        <footer className="footer"><span>REVISION INTELLIGENCE / PROTOTYPE</span><span>Visual findings are advisory and require human verification.</span></footer>
      </main>
    </div>
  );
}
