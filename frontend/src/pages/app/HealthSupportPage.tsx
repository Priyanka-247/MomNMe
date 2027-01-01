import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  AlertTriangle,
  Calendar,
  Download,
  FileText,
  Mic,
  MicOff,
  Trash2,
  Upload,
} from "lucide-react";
import { API_BASE, apiFetch, getToken } from "../../lib/api";
import { startVoiceCapture } from "../../lib/voice";
import { SeverityBadge } from "../../components/ui/Brand";

export default function HealthSupportPage() {
  const { i18n } = useTranslation();
  const isTa = i18n.language === "ta";
  const qc = useQueryClient();

  const [tab, setTab] = useState<"symptoms" | "appointments" | "records" | "summary">("symptoms");
  const [msg, setMsg] = useState("");

  // Symptom checker
  const [symName, setSymName] = useState("");
  const [symSev, setSymSev] = useState(2);
  const [symNotes, setSymNotes] = useState("");
  const [listening, setListening] = useState(false);
  const [lastAssessment, setLastAssessment] = useState<any>(null);

  // Appointment
  const [apptTitle, setApptTitle] = useState("");
  const [apptDate, setApptDate] = useState(new Date().toISOString().slice(0, 10));
  const [apptType, setApptType] = useState("antenatal");
  const [apptDoc, setApptDoc] = useState("");

  // Upload document
  const [docTitle, setDocTitle] = useState("");
  const [docType, setDocType] = useState("prescription");
  const [docFile, setDocFile] = useState<File | null>(null);

  // Consultation voice note
  const [consDoc, setConsDoc] = useState("");
  const [consNote, setConsNote] = useState("");

  const { data: symptoms } = useQuery({ queryKey: ["symptoms"], queryFn: () => apiFetch<any[]>("/symptoms") });
  const { data: appts } = useQuery({ queryKey: ["appointments"], queryFn: () => apiFetch<any[]>("/appointments") });
  const { data: followups } = useQuery({ queryKey: ["followups"], queryFn: () => apiFetch("/followups") });
  const { data: docs } = useQuery({ queryKey: ["medical-documents"], queryFn: () => apiFetch<any[]>("/medical-documents") });
  const { data: consults } = useQuery({ queryKey: ["consultations"], queryFn: () => apiFetch<any[]>("/consultations") });
  const { data: summary } = useQuery({ queryKey: ["doctor-summary"], queryFn: () => apiFetch("/doctor-summary"), enabled: tab === "summary" });

  const submitSymptom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!symName.trim()) return;
    const res = await apiFetch<any>("/symptoms", {
      method: "POST",
      body: JSON.stringify({
        symptom_name: symName,
        severity_score: symSev,
        notes: symNotes,
        input_mode: listening ? "voice" : "form",
      }),
    });
    setLastAssessment(res.assessment);
    setSymName("");
    setSymNotes("");
    qc.invalidateQueries({ queryKey: ["symptoms"] });
    qc.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const handleVoiceSymptom = () => {
    setListening(true);
    startVoiceCapture(
      isTa ? "ta" : "en",
      (text) => {
        setSymName(text);
        setListening(false);
        setMsg("Voice captured — please review before saving.");
      },
      (err) => {
        setListening(false);
        setMsg(err);
      }
    );
  };

  const uploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docFile || !docTitle.trim()) return;
    const fd = new FormData();
    fd.append("file", docFile);
    fd.append("title", docTitle);
    fd.append("document_type", docType);
    const res = await apiFetch<any>("/medical-documents/upload", { method: "POST", body: fd });
    setDocTitle("");
    setDocFile(null);
    qc.invalidateQueries({ queryKey: ["medical-documents"] });
    qc.invalidateQueries({ queryKey: ["followups"] });
    qc.invalidateQueries({ queryKey: ["dashboard"] });
    setMsg(`Uploaded securely (${res.storage_backend}). Extraction status: ${res.extraction_status}`);
  };

  const downloadAuthenticatedFile = async (url: string, filename: string) => {
    const res = await fetch(`${API_BASE}${url}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Health Support</h1>
        <p className="text-xs mt-0.5" style={{ color: "var(--muted)" }}>
          Deterministic Symptom Rules · Smart Follow-ups · Private Medical Records · Doctor-Ready PDF
        </p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-[#e6f7f8] text-[#007c86] text-xs font-medium">{msg}</div>}

      <div className="flex flex-wrap gap-2">
        {[
          { id: "symptoms", label: "Symptom Checker" },
          { id: "appointments", label: "Appointments & Gaps" },
          { id: "records", label: "Medical Records & Voice Notes" },
          { id: "summary", label: "Doctor-Ready Summary" },
        ].map((tb) => (
          <button
            key={tb.id}
            onClick={() => setTab(tb.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border ${
              tab === tb.id ? "text-white border-[#00a8b5]" : "bg-white border-[#e4eeee]"
            }`}
            style={tab === tb.id ? { backgroundColor: "var(--primary)" } : undefined}
          >
            {tb.label}
          </button>
        ))}
      </div>

      {/* SYMPTOM CHECKER */}
      {tab === "symptoms" && (
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 card-surface p-5 space-y-4">
            <h2 className="font-bold">Record Symptom (Rule-Engine Assessed)</h2>
            <div className="flex flex-wrap gap-1.5">
              {["Nausea", "Headache", "Fatigue", "Back pain", "Fever", "Swelling", "Vaginal bleeding"].map((s) => (
                <button key={s} onClick={() => setSymName(s)} className="px-2.5 py-1 rounded-full border border-[#e4eeee] text-[11px] hover:border-[#00a8b5]">
                  {s}
                </button>
              ))}
            </div>
            <form onSubmit={submitSymptom} className="space-y-3">
              <div className="flex gap-2">
                <input
                  value={symName}
                  onChange={(e) => setSymName(e.target.value)}
                  placeholder="Describe symptom in English or Tamil"
                  className="flex-1 px-3 py-2.5 rounded-xl border text-sm"
                  style={{ borderColor: "var(--border)" }}
                />
                <button type="button" onClick={handleVoiceSymptom} className="btn-outline px-3" title="Voice input">
                  {listening ? <MicOff className="w-4 h-4 text-[#dc2626]" /> : <Mic className="w-4 h-4 text-[#00a8b5]" />}
                </button>
              </div>
              <div>
                <label className="text-xs font-semibold">Severity: {symSev}/5</label>
                <input type="range" min={1} max={5} value={symSev} onChange={(e) => setSymSev(Number(e.target.value))} className="w-full" />
              </div>
              <textarea
                value={symNotes}
                onChange={(e) => setSymNotes(e.target.value)}
                rows={2}
                placeholder="Duration, frequency, additional notes (optional)"
                className="w-full px-3 py-2 rounded-xl border text-xs"
                style={{ borderColor: "var(--border)" }}
              />
              <button type="submit" className="btn-primary w-full py-2.5 text-sm">Assess & Save Symptom</button>
            </form>
          </div>

          <div className="lg:col-span-7 space-y-4">
            {lastAssessment && (
              <div
                className="p-5 rounded-2xl border space-y-2"
                style={{
                  backgroundColor: lastAssessment.concern_level === "urgent" ? "#fef2f2" : "#f0fbfb",
                  borderColor: lastAssessment.concern_level === "urgent" ? "#fca5a5" : "#99E1D9",
                }}
              >
                <div className="flex items-center gap-2 flex-wrap">
                  <AlertTriangle className={`w-5 h-5 ${lastAssessment.concern_level === "urgent" ? "text-[#dc2626]" : "text-[#00a8b5]"}`} />
                  <span className="font-bold text-sm">{isTa ? lastAssessment.title_ta : lastAssessment.title_en}</span>
                  <SeverityBadge level={lastAssessment.concern_level} />
                  <span className="text-[10px] text-[#6b8185]">Rule {lastAssessment.matched_rule_id} v{lastAssessment.rule_version}</span>
                </div>
                <p className="text-sm font-medium">{isTa ? lastAssessment.recommended_action_ta : lastAssessment.recommended_action_en}</p>
                <p className="text-xs text-[#6b8185]">{lastAssessment.change_summary} · {lastAssessment.historical_pattern}</p>
                <p className="text-[11px] text-[#6b8185] italic">{lastAssessment.disclaimer}</p>
              </div>
            )}

            <div className="card-surface p-5 space-y-3">
              <h3 className="font-bold text-sm">Recent Symptom History</h3>
              {(symptoms || []).length === 0 ? (
                <p className="text-xs text-[#6b8185] py-4">No symptoms recorded yet.</p>
              ) : (
                <div className="space-y-2 max-h-80 overflow-y-auto">
                  {(symptoms || []).map((s: any) => (
                    <div key={s.id} className="p-3 rounded-xl bg-[#f7fbfb] flex items-start justify-between gap-2 text-xs">
                      <div>
                        <div className="font-bold">{s.symptom_name} ({s.severity_score}/5)</div>
                        <div className="text-[#6b8185]">{new Date(s.recorded_at).toLocaleString()} · {s.input_mode}</div>
                        {s.assessment && <div className="text-[#6b8185] mt-0.5">{s.assessment.change_summary}</div>}
                      </div>
                      {s.assessment && <SeverityBadge level={s.assessment.concern_level} />}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* APPOINTMENTS & GAP ANALYSIS */}
      {tab === "appointments" && (
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 space-y-4">
            <div className="card-surface p-5 space-y-3">
              <h2 className="font-bold flex items-center gap-2"><Calendar className="w-4 h-4 text-[#00a8b5]" /> Add Appointment / Test</h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!apptTitle.trim()) return;
                  await apiFetch("/appointments", { method: "POST", body: JSON.stringify({ title: apptTitle, scheduled_date: apptDate, appointment_type: apptType, doctor_name: apptDoc || null }) });
                  setApptTitle("");
                  qc.invalidateQueries({ queryKey: ["appointments"] });
                  qc.invalidateQueries({ queryKey: ["notifications"] });
                  qc.invalidateQueries({ queryKey: ["dashboard"] });
                  setMsg("Appointment added and interactive reminder created.");
                }}
                className="grid sm:grid-cols-2 gap-2.5"
              >
                <input required value={apptTitle} onChange={(e) => setApptTitle(e.target.value)} placeholder="e.g. Anomaly Scan" className="px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
                <input type="date" required value={apptDate} onChange={(e) => setApptDate(e.target.value)} className="px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
                <select value={apptType} onChange={(e) => setApptType(e.target.value)} className="px-3 py-2 rounded-xl border text-xs bg-white" style={{ borderColor: "var(--border)" }}>
                  <option value="antenatal">Antenatal Checkup</option><option value="scan">Scan</option><option value="lab_test">Lab Test</option><option value="postpartum">Postpartum Checkup</option><option value="pediatric">Pediatric Visit</option>
                </select>
                <input value={apptDoc} onChange={(e) => setApptDoc(e.target.value)} placeholder="Doctor name (optional)" className="px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
                <button type="submit" className="btn-primary sm:col-span-2 py-2 text-xs">Schedule Appointment</button>
              </form>
            </div>

            <div className="card-surface p-5 space-y-2.5">
              <h3 className="font-bold text-sm">All Appointments</h3>
              {(appts || []).length === 0 ? (
                <p className="text-xs text-[#6b8185]">No appointments scheduled yet.</p>
              ) : (
                (appts || []).map((a: any) => (
                  <div key={a.id} className="p-3 rounded-xl bg-[#f7fbfb] flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div>
                      <div className="font-bold">{a.title}</div>
                      <div className="text-[#6b8185]">{a.scheduled_date} · {a.appointment_type} {a.doctor_name ? `· Dr. ${a.doctor_name}` : ""}</div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <SeverityBadge level={a.status} />
                      {a.status === "upcoming" && (
                        <>
                          <button onClick={async () => { await apiFetch(`/appointments/${a.id}/complete`, { method: "POST" }); qc.invalidateQueries({ queryKey: ["appointments"] }); qc.invalidateQueries({ queryKey: ["dashboard"] }); }} className="px-2 py-1 rounded-lg bg-[#dcfce7] text-[#15803d] font-semibold">Done</button>
                          <button onClick={async () => { await apiFetch(`/appointments/${a.id}/missed`, { method: "POST" }); qc.invalidateQueries({ queryKey: ["appointments"] }); qc.invalidateQueries({ queryKey: ["followups"] }); qc.invalidateQueries({ queryKey: ["dashboard"] }); setMsg("Marked missed — follow-up task auto-created!"); }} className="px-2 py-1 rounded-lg bg-[#fee2e2] text-[#b91c1c] font-semibold">Missed</button>
                        </>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="lg:col-span-5 space-y-4">
            <div className="card-surface p-5 space-y-3">
              <h3 className="font-bold text-sm">Follow-up Tasks (Auto-created)</h3>
              {(followups?.tasks || []).length === 0 ? (
                <p className="text-xs text-[#6b8185]">No open follow-up gaps.</p>
              ) : (
                followups.tasks.map((t: any) => (
                  <div key={t.id} className="p-3 rounded-xl border border-[#fde68a] bg-[#fffbeb] text-xs space-y-1">
                    <div className="font-bold">{t.title}</div>
                    <div className="text-[#92400e]">{t.description}</div>
                    <div className="text-[10px] text-[#6b8185]">Due: {t.due_date} · Status: {t.status}</div>
                  </div>
                ))
              )}
            </div>

            <div className="card-surface p-5 space-y-2.5">
              <h3 className="font-bold text-sm">Stage Document Checklist</h3>
              {(followups?.document_checklist || []).map((c: any) => (
                <div key={c.type} className="p-2.5 rounded-xl bg-[#f7fbfb] flex items-center justify-between text-xs gap-2">
                  <span>{c.label}</span>
                  <SeverityBadge level={c.status} />
                </div>
              ))}
              <p className="text-[11px] text-[#6b8185]">{followups?.note}</p>
            </div>
          </div>
        </div>
      )}

      {/* MEDICAL RECORDS & VOICE NOTES */}
      {tab === "records" && (
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-4">
            <div className="card-surface p-5 space-y-3">
              <h2 className="font-bold flex items-center gap-2"><Upload className="w-4 h-4 text-[#00a8b5]" /> Upload Private Medical Record</h2>
              <form onSubmit={uploadDoc} className="space-y-3">
                <input required value={docTitle} onChange={(e) => setDocTitle(e.target.value)} placeholder="e.g. Week 20 Blood Test Report" className="w-full px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
                <select value={docType} onChange={(e) => setDocType(e.target.value)} className="w-full px-3 py-2 rounded-xl border text-xs bg-white" style={{ borderColor: "var(--border)" }}>
                  <option value="prescription">Prescription</option><option value="lab_report">Lab Report</option><option value="scan_report">Scan Report</option><option value="discharge_summary">Discharge Summary</option><option value="vaccination_card">Vaccination Card</option><option value="other">Other</option>
                </select>
                <input type="file" required accept=".pdf,.png,.jpg,.jpeg,.webp,.txt" onChange={(e) => setDocFile(e.target.files?.[0] || null)} className="text-xs w-full" />
                <button type="submit" className="btn-primary w-full py-2 text-xs">Encrypt & Store Privately</button>
              </form>
            </div>

            <div className="card-surface p-5 space-y-3">
              <h2 className="font-bold text-sm">Consultation Note (Patient Recollection)</h2>
              <p className="text-[11px] text-[#6b8185]">Stored strictly as a patient-created note — never represented as verified doctor audio.</p>
              <input value={consDoc} onChange={(e) => setConsDoc(e.target.value)} placeholder="Doctor name" className="w-full px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
              <div className="flex gap-2">
                <textarea rows={2} value={consNote} onChange={(e) => setConsNote(e.target.value)} placeholder="What did the doctor explain?" className="flex-1 px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
                <button
                  type="button"
                  onClick={() => startVoiceCapture(isTa ? "ta" : "en", (t) => setConsNote((p) => (p ? `${p} ${t}` : t)), (err) => setMsg(err))}
                  className="btn-outline px-3"
                  title="Record voice note"
                >
                  <Mic className="w-4 h-4 text-[#00a8b5]" />
                </button>
              </div>
              <button
                onClick={async () => {
                  if (!consDoc.trim()) return;
                  await apiFetch("/consultations", { method: "POST", body: JSON.stringify({ doctor_name: consDoc, consultation_date: new Date().toISOString().slice(0, 10), voice_note_transcript: consNote }) });
                  setConsDoc(""); setConsNote("");
                  qc.invalidateQueries({ queryKey: ["consultations"] });
                  setMsg("Consultation & patient recollection saved.");
                }}
                className="btn-outline w-full py-2 text-xs"
              >
                Save Consultation Note
              </button>
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            <div className="card-surface p-5 space-y-3">
              <h3 className="font-bold text-sm flex items-center gap-2"><FileText className="w-4 h-4 text-[#00a8b5]" /> Your Private Vault</h3>
              {(docs || []).length === 0 ? (
                <p className="text-xs text-[#6b8185]">No medical documents uploaded yet.</p>
              ) : (
                (docs || []).map((d: any) => (
                  <div key={d.id} className="p-3 rounded-xl bg-[#f7fbfb] space-y-1 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold">{d.title}</span>
                      <div className="flex items-center gap-2">
                        <SeverityBadge level={d.extraction_status} />
                        <button onClick={() => downloadAuthenticatedFile(`/medical-documents/${d.id}/download`, d.title)} className="text-[#00a8b5]" title="Download"><Download className="w-4 h-4" /></button>
                        <button onClick={async () => { await apiFetch(`/medical-documents/${d.id}`, { method: "DELETE" }); qc.invalidateQueries({ queryKey: ["medical-documents"] }); }} className="text-[#dc2626]" title="Delete"><Trash2 className="w-4 h-4" /></button>
                      </div>
                    </div>
                    {d.summary && <p className="text-[#6b8185]">{d.summary}</p>}
                    {d.confidence_note && <p className="text-[10px] italic text-[#6b8185]">{d.confidence_note}</p>}
                  </div>
                ))
              )}
            </div>

            {(consults || []).length > 0 && (
              <div className="card-surface p-5 space-y-2.5">
                <h3 className="font-bold text-sm">Consultation History</h3>
                {(consults || []).map((c: any) => (
                  <div key={c.id} className="p-3 rounded-xl bg-[#f7fbfb] text-xs space-y-1">
                    <div className="font-bold">Dr. {c.doctor_name} · {c.consultation_date}</div>
                    {c.voice_note_transcript && <p>{c.voice_note_transcript}</p>}
                    <div className="text-[10px] text-[#6b8185]">{c.voice_note_label}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* DOCTOR-READY SUMMARY */}
      {tab === "summary" && (
        <div className="card-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">Doctor-Ready Health Summary</h2>
              <p className="text-xs text-[#6b8185]">Distinguishes user-entered logs from uploaded clinical documents.</p>
            </div>
            <button onClick={() => downloadAuthenticatedFile("/doctor-summary/pdf", "MomNMe_Doctor_Summary.pdf")} className="btn-accent px-5 py-2.5 text-xs inline-flex items-center gap-1.5">
              <Download className="w-4 h-4" /> Download PDF Report
            </button>
          </div>
          {summary && (
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-[#6b8185]">Patient</div><div className="font-bold mt-0.5">{summary.patient?.full_name}</div></div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-[#6b8185]">Symptoms Logged</div><div className="font-bold mt-0.5">{summary.symptoms?.length || 0}</div></div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-[#6b8185]">Appointments</div><div className="font-bold mt-0.5">{summary.appointments?.length || 0}</div></div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-[#6b8185]">Uploaded Documents</div><div className="font-bold mt-0.5">{summary.documents?.length || 0}</div></div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
