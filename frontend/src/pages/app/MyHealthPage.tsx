import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { Baby, CheckCircle2, HeartPulse, Music, Plus, Sparkles } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { apiFetch } from "../../lib/api";
import { SeverityBadge } from "../../components/ui/Brand";

export default function MyHealthPage() {
  const { user } = useAuth();
  const stage = user?.current_stage || "pregnancy";
  const qc = useQueryClient();
  const [msg, setMsg] = useState("");

  // Pre-pregnancy forms
  const [periodStart, setPeriodStart] = useState("");
  const [flow, setFlow] = useState("medium");
  const [goalTitle, setGoalTitle] = useState("");

  // Pregnancy forms
  const [weightVal, setWeightVal] = useState("");
  const [bpSys, setBpSys] = useState("");
  const [bpDia, setBpDia] = useState("");

  // Postpartum & Baby forms
  const [ppTab, setPpTab] = useState<"mother" | "baby" | "parenting">("mother");
  const [moodLabel, setMoodLabel] = useState("calm");
  const [moodScore, setMoodScore] = useState(4);
  const [sleepHrs, setSleepHrs] = useState("6");
  const [bfMin, setBfMin] = useState("20");
  const [bfSide, setBfSide] = useState("both");
  const [recPain, setRecPain] = useState(3);
  const [recBleed, setRecBleed] = useState("light");
  const [babyName, setBabyName] = useState("");
  const [babyDob, setBabyDob] = useState(new Date().toISOString().slice(0, 10));
  const [gWeight, setGWeight] = useState("");
  const [gLength, setGLength] = useState("");
  const [feedMin, setFeedMin] = useState("15");
  const [nameOrigin, setNameOrigin] = useState("");
  const [cryRes, setCryRes] = useState<any>(null);

  const { data: menstrual } = useQuery({ queryKey: ["menstrual"], queryFn: () => apiFetch("/health/menstrual"), enabled: stage === "pre_pregnancy" });
  const { data: goals } = useQuery({ queryKey: ["goals"], queryFn: () => apiFetch<any[]>("/health/goals"), enabled: stage === "pre_pregnancy" });
  const { data: weights } = useQuery({ queryKey: ["weights"], queryFn: () => apiFetch<any[]>("/health/measurements?measurement_type=weight_kg"), enabled: stage === "pregnancy" });
  const { data: bps } = useQuery({ queryKey: ["bps"], queryFn: () => apiFetch<any[]>("/health/measurements?measurement_type=blood_pressure"), enabled: stage === "pregnancy" });
  const { data: babies } = useQuery({ queryKey: ["babies"], queryFn: () => apiFetch<any[]>("/babies"), enabled: stage === "postpartum" });
  const { data: moods } = useQuery({ queryKey: ["pp-mood"], queryFn: () => apiFetch<any[]>("/postpartum/mood"), enabled: stage === "postpartum" });
  const { data: names } = useQuery({ queryKey: ["baby-names", nameOrigin], queryFn: () => apiFetch(`/reference/baby-names${nameOrigin ? `?origin=${nameOrigin}` : ""}`), enabled: stage === "postpartum" });
  const { data: stories } = useQuery({ queryKey: ["stories"], queryFn: () => apiFetch("/reference/stories"), enabled: stage === "postpartum" });
  const { data: guides } = useQuery({ queryKey: ["guides"], queryFn: () => apiFetch("/reference/guides"), enabled: stage === "postpartum" });

  const notify = (t: string) => {
    setMsg(t);
    qc.invalidateQueries({ queryKey: ["dashboard"] });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">My Health</h1>
        <p className="text-xs mt-0.5" style={{ color: "var(--muted)" }}>
          Personalized tracking for your current stage: <span className="font-semibold capitalize">{stage.replace("_", " ")}</span>
        </p>
      </div>
      {msg && <div className="p-3 rounded-xl bg-[#e6f7f8] text-[#007c86] text-xs font-medium">{msg}</div>}

      {/* ================= BEFORE PREGNANCY ================= */}
      {stage === "pre_pregnancy" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="card-surface p-5 space-y-4">
            <h2 className="font-bold">Menstrual Health Tracker</h2>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-xs text-[#6b8185]">Avg Cycle</div><div className="font-bold">{menstrual?.average_cycle_length || 28} days</div></div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]"><div className="text-xs text-[#6b8185]">Est. Next Period</div><div className="font-bold">{menstrual?.estimated_next_period || "—"}</div></div>
            </div>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!periodStart) return;
                await apiFetch("/health/menstrual", { method: "POST", body: JSON.stringify({ period_start_date: periodStart, flow_intensity: flow }) });
                qc.invalidateQueries({ queryKey: ["menstrual"] });
                notify("Menstrual period logged & next cycle estimated.");
              }}
              className="flex flex-wrap gap-2"
            >
              <input type="date" required value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} className="px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
              <select value={flow} onChange={(e) => setFlow(e.target.value)} className="px-3 py-2 rounded-xl border text-xs bg-white" style={{ borderColor: "var(--border)" }}>
                <option value="light">Light flow</option>
                <option value="medium">Medium flow</option>
                <option value="heavy">Heavy flow</option>
              </select>
              <button type="submit" className="btn-primary px-4 py-2 text-xs">Log Period</button>
            </form>
            <div className="space-y-1.5 text-xs">
              {(menstrual?.cycles || []).map((c: any) => (
                <div key={c.id} className="p-2.5 rounded-lg bg-[#f7fbfb] flex justify-between">
                  <span className="font-semibold">{c.period_start_date}</span>
                  <span className="text-[#6b8185] capitalize">{c.flow_intensity} · {c.cycle_length_days}d</span>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-[#6b8185]">{menstrual?.disclaimer}</p>
          </div>

          <div className="card-surface p-5 space-y-4">
            <h2 className="font-bold">Health Goal Management</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!goalTitle.trim()) return;
                await apiFetch("/health/goals", { method: "POST", body: JSON.stringify({ title: goalTitle, category: "nutrition" }) });
                setGoalTitle("");
                qc.invalidateQueries({ queryKey: ["goals"] });
                notify("Health goal added.");
              }}
              className="flex gap-2"
            >
              <input value={goalTitle} onChange={(e) => setGoalTitle(e.target.value)} placeholder="e.g. Walk 30 mins daily" className="flex-1 px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
              <button type="submit" className="btn-primary px-4 py-2 text-xs">Add Goal</button>
            </form>
            <div className="space-y-2">
              {(goals || []).map((g: any) => (
                <div key={g.id} className="p-3 rounded-xl bg-[#f7fbfb] flex justify-between items-center text-xs">
                  <span className="font-semibold">{g.title}</span>
                  <button
                    onClick={async () => {
                      await apiFetch(`/health/goals/${g.id}`, { method: "PUT", body: JSON.stringify({ status: "completed" }) });
                      qc.invalidateQueries({ queryKey: ["goals"] });
                    }}
                    className="text-[#16a34a] font-semibold"
                  >
                    {g.status === "completed" ? "Done ✓" : "Mark Done"}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ================= DURING PREGNANCY ================= */}
      {stage === "pregnancy" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="card-surface p-5 space-y-4">
            <h2 className="font-bold">Weight Trend Tracking</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!weightVal) return;
                await apiFetch("/health/measurements", { method: "POST", body: JSON.stringify({ measurement_type: "weight_kg", value_primary: Number(weightVal), unit: "kg" }) });
                setWeightVal("");
                qc.invalidateQueries({ queryKey: ["weights"] });
                notify("Weight reading recorded.");
              }}
              className="flex gap-2"
            >
              <input type="number" step="0.1" value={weightVal} onChange={(e) => setWeightVal(e.target.value)} placeholder="Weight (kg)" className="flex-1 px-3 py-2 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
              <button type="submit" className="btn-primary px-4 py-2 text-xs">Save</button>
            </form>
            <div className="h-52">
              {(weights || []).length === 0 ? (
                <div className="h-full flex items-center justify-center text-xs text-[#6b8185]">No weight entries recorded yet.</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={(weights || []).map((w: any) => ({ date: new Date(w.recorded_at).toLocaleDateString(), kg: w.value_primary }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e4eeee" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="kg" stroke="#00a8b5" strokeWidth={2.5} dot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="card-surface p-5 space-y-4">
            <h2 className="font-bold">Blood Pressure Log</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!bpSys || !bpDia) return;
                await apiFetch("/health/measurements", { method: "POST", body: JSON.stringify({ measurement_type: "blood_pressure", value_primary: Number(bpSys), value_secondary: Number(bpDia), unit: "mmHg" }) });
                setBpSys("");
                setBpDia("");
                qc.invalidateQueries({ queryKey: ["bps"] });
                notify("Blood pressure reading saved.");
              }}
              className="flex gap-2"
            >
              <input type="number" value={bpSys} onChange={(e) => setBpSys(e.target.value)} placeholder="Systolic (118)" className="w-1/2 px-3 py-2 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
              <input type="number" value={bpDia} onChange={(e) => setBpDia(e.target.value)} placeholder="Diastolic (76)" className="w-1/2 px-3 py-2 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
              <button type="submit" className="btn-primary px-4 py-2 text-xs">Save</button>
            </form>
            <div className="space-y-1.5 text-xs max-h-52 overflow-y-auto">
              {(bps || []).length === 0 ? (
                <p className="text-[#6b8185] py-6 text-center">No BP readings recorded yet.</p>
              ) : (
                (bps || []).map((b: any) => (
                  <div key={b.id} className="p-2.5 rounded-lg bg-[#f7fbfb] flex justify-between">
                    <span className="font-bold">{b.value_primary}/{b.value_secondary} mmHg</span>
                    <span className="text-[#6b8185]">{new Date(b.recorded_at).toLocaleDateString()} · {b.source}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* ================= AFTER PREGNANCY (MOTHER & BABY SEPARATED) ================= */}
      {stage === "postpartum" && (
        <div className="space-y-5">
          <div className="flex flex-wrap gap-2">
            {[
              { id: "mother", label: "Mother's Recovery & Mood", icon: HeartPulse },
              { id: "baby", label: "Baby Profile & Trackers", icon: Baby },
              { id: "parenting", label: "Names, Stories & Cry Guide", icon: Music },
            ].map((tb) => (
              <button
                key={tb.id}
                onClick={() => setPpTab(tb.id as any)}
                className={`px-4 py-2 rounded-xl text-xs font-semibold border inline-flex items-center gap-1.5 ${
                  ppTab === tb.id ? "text-white border-[#00a8b5]" : "bg-white border-[#e4eeee] text-[#0f2c33]"
                }`}
                style={ppTab === tb.id ? { backgroundColor: "var(--primary)" } : undefined}
              >
                <tb.icon className="w-3.5 h-3.5" /> {tb.label}
              </button>
            ))}
          </div>

          {ppTab === "mother" && (
            <div className="grid md:grid-cols-2 gap-5">
              <div className="card-surface p-5 space-y-3">
                <h2 className="font-bold">Mood & Emotional Well-being Check-in</h2>
                <div className="flex flex-wrap gap-1.5">
                  {["happy", "calm", "sad", "anxious", "irritable", "overwhelmed"].map((m) => (
                    <button key={m} onClick={() => setMoodLabel(m)} className={`px-3 py-1 rounded-full text-xs capitalize border ${moodLabel === m ? "bg-[#e6f7f8] border-[#00a8b5] font-semibold" : "border-[#e4eeee]"}`}>{m}</button>
                  ))}
                </div>
                <div className="flex items-center gap-3 text-xs">
                  <span>Mood level: {moodScore}/5</span>
                  <input type="range" min={1} max={5} value={moodScore} onChange={(e) => setMoodScore(Number(e.target.value))} className="flex-1" />
                </div>
                <button
                  onClick={async () => {
                    const res = await apiFetch<any>("/postpartum/mood", { method: "POST", body: JSON.stringify({ mood_label: moodLabel, mood_score: moodScore }) });
                    qc.invalidateQueries({ queryKey: ["pp-mood"] });
                    notify(res.support_message);
                  }}
                  className="btn-primary px-4 py-2 text-xs"
                >
                  Save Mood Check-in
                </button>
                <div className="text-[11px] p-2.5 rounded-lg bg-[#fff7ed] text-[#9a3412]">
                  Need immediate emotional support? Call Tele-MANAS (India) at <strong>14416</strong> or <strong>108</strong>.
                </div>
                <div className="h-36">
                  {(moods || []).length > 0 && (
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={(moods || []).map((m: any) => ({ d: new Date(m.recorded_at).toLocaleDateString(), s: m.mood_score }))}>
                        <XAxis dataKey="d" tick={{ fontSize: 10 }} /><YAxis domain={[1, 5]} /><Tooltip />
                        <Line type="monotone" dataKey="s" stroke="#00a8b5" strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </div>

              <div className="card-surface p-5 space-y-4">
                <h2 className="font-bold">Physical Recovery, Sleep & Breastfeeding</h2>
                <div className="space-y-2 text-xs">
                  <div className="font-semibold">Recovery Log</div>
                  <div className="flex gap-2">
                    <select value={recBleed} onChange={(e) => setRecBleed(e.target.value)} className="px-2.5 py-2 rounded-lg border bg-white" style={{ borderColor: "var(--border)" }}>
                      <option value="none">No bleeding</option><option value="light">Light</option><option value="moderate">Moderate</option><option value="heavy">Heavy</option>
                    </select>
                    <input type="number" min={0} max={10} value={recPain} onChange={(e) => setRecPain(Number(e.target.value))} className="w-20 px-2.5 py-2 rounded-lg border" style={{ borderColor: "var(--border)" }} />
                    <button onClick={async () => { await apiFetch("/postpartum/recovery", { method: "POST", body: JSON.stringify({ bleeding_level: recBleed, pain_level: recPain }) }); notify("Recovery log saved."); }} className="btn-primary px-3 py-2">Save</button>
                  </div>
                </div>
                <div className="space-y-2 text-xs border-t pt-3" style={{ borderColor: "var(--border)" }}>
                  <div className="font-semibold">Mother's Sleep (hrs)</div>
                  <div className="flex gap-2">
                    <input type="number" step="0.5" value={sleepHrs} onChange={(e) => setSleepHrs(e.target.value)} className="w-24 px-2.5 py-2 rounded-lg border" style={{ borderColor: "var(--border)" }} />
                    <button onClick={async () => { await apiFetch("/postpartum/sleep", { method: "POST", body: JSON.stringify({ duration_hours: Number(sleepHrs) }) }); notify("Sleep entry saved."); }} className="btn-outline px-3 py-2">Log Sleep</button>
                  </div>
                </div>
                <div className="space-y-2 text-xs border-t pt-3" style={{ borderColor: "var(--border)" }}>
                  <div className="font-semibold">Breastfeeding / Feeding Session</div>
                  <div className="flex gap-2">
                    <input type="number" value={bfMin} onChange={(e) => setBfMin(e.target.value)} placeholder="min" className="w-20 px-2.5 py-2 rounded-lg border" style={{ borderColor: "var(--border)" }} />
                    <select value={bfSide} onChange={(e) => setBfSide(e.target.value)} className="px-2.5 py-2 rounded-lg border bg-white" style={{ borderColor: "var(--border)" }}>
                      <option value="left">Left</option><option value="right">Right</option><option value="both">Both</option><option value="formula">Formula</option><option value="combo">Combination</option>
                    </select>
                    <button onClick={async () => { await apiFetch("/postpartum/breastfeeding", { method: "POST", body: JSON.stringify({ duration_minutes: Number(bfMin), side: bfSide }) }); notify("Feeding session saved."); }} className="btn-primary px-3 py-2">Log</button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {ppTab === "baby" && (
            <div className="space-y-5">
              {(babies || []).length === 0 ? (
                <div className="card-surface p-6 space-y-3 max-w-md">
                  <h2 className="font-bold">Create Baby Profile</h2>
                  <input value={babyName} onChange={(e) => setBabyName(e.target.value)} placeholder="Baby name" className="w-full px-3 py-2 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  <input type="date" value={babyDob} onChange={(e) => setBabyDob(e.target.value)} className="w-full px-3 py-2 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  <button
                    onClick={async () => {
                      if (!babyName) return;
                      await apiFetch("/babies", { method: "POST", body: JSON.stringify({ name: babyName, date_of_birth: babyDob }) });
                      qc.invalidateQueries({ queryKey: ["babies"] });
                      notify("Baby profile created with Indian immunization schedule & milestones.");
                    }}
                    className="btn-primary px-4 py-2 text-xs inline-flex items-center gap-1"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Baby Profile
                  </button>
                </div>
              ) : (
                (babies || []).map((b: any) => (
                  <div key={b.id} className="space-y-5">
                    <div className="card-surface p-5 flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <h2 className="text-xl font-bold">{b.name}</h2>
                        <p className="text-xs text-[#6b8185]">DOB: {b.date_of_birth} · Separate Baby Health Record</p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <input value={feedMin} onChange={(e) => setFeedMin(e.target.value)} className="w-16 px-2 py-1.5 border rounded-lg text-xs" style={{ borderColor: "var(--border)" }} />
                        <button onClick={async () => { await apiFetch(`/babies/${b.id}/feeding`, { method: "POST", body: JSON.stringify({ feeding_type: "breastfeeding", duration_minutes: Number(feedMin) }) }); qc.invalidateQueries({ queryKey: ["babies"] }); notify("Baby feeding logged."); }} className="btn-primary px-3 py-1.5 text-xs">Log Feed</button>
                        <button onClick={async () => { await apiFetch(`/babies/${b.id}/diaper`, { method: "POST", body: JSON.stringify({ diaper_type: "wet" }) }); qc.invalidateQueries({ queryKey: ["babies"] }); notify("Wet diaper logged."); }} className="btn-outline px-3 py-1.5 text-xs">+ Wet Diaper</button>
                        <button onClick={async () => { await apiFetch(`/babies/${b.id}/sleep`, { method: "POST", body: JSON.stringify({ duration_minutes: 60 }) }); qc.invalidateQueries({ queryKey: ["babies"] }); notify("60m nap logged."); }} className="btn-outline px-3 py-1.5 text-xs">+ 60m Nap</button>
                      </div>
                    </div>

                    <div className="grid lg:grid-cols-2 gap-5">
                      {/* Growth */}
                      <div className="card-surface p-5 space-y-3">
                        <h3 className="font-bold text-sm">Growth Tracker</h3>
                        <div className="flex gap-2">
                          <input value={gWeight} onChange={(e) => setGWeight(e.target.value)} placeholder="Weight kg" className="w-1/2 px-3 py-2 border rounded-xl text-xs" style={{ borderColor: "var(--border)" }} />
                          <input value={gLength} onChange={(e) => setGLength(e.target.value)} placeholder="Length cm" className="w-1/2 px-3 py-2 border rounded-xl text-xs" style={{ borderColor: "var(--border)" }} />
                          <button onClick={async () => { if (!gWeight) return; await apiFetch(`/babies/${b.id}/growth`, { method: "POST", body: JSON.stringify({ weight_kg: Number(gWeight), length_cm: gLength ? Number(gLength) : null }) }); setGWeight(""); setGLength(""); qc.invalidateQueries({ queryKey: ["babies"] }); notify("Baby growth saved."); }} className="btn-primary px-3 py-2 text-xs">Save</button>
                        </div>
                        <div className="h-44">
                          {(b.growth || []).length === 0 ? (
                            <p className="text-xs text-[#6b8185] py-10 text-center">Add measurements to plot baby growth.</p>
                          ) : (
                            <ResponsiveContainer width="100%" height="100%">
                              <LineChart data={b.growth}>
                                <XAxis dataKey="measured_date" tick={{ fontSize: 10 }} /><YAxis /><Tooltip />
                                <Line type="monotone" dataKey="weight_kg" name="Weight (kg)" stroke="#ff7f50" strokeWidth={2.5} />
                              </LineChart>
                            </ResponsiveContainer>
                          )}
                        </div>
                      </div>

                      {/* Indian Immunization Schedule */}
                      <div className="card-surface p-5 space-y-2.5 max-h-80 overflow-y-auto">
                        <h3 className="font-bold text-sm">Indian Immunization Schedule</h3>
                        {(b.vaccinations || []).map((v: any) => (
                          <div key={v.id} className="p-2.5 rounded-xl bg-[#f7fbfb] flex items-center justify-between gap-2 text-xs">
                            <div>
                              <div className="font-semibold">{v.vaccine_name}</div>
                              <div className="text-[#6b8185]">{v.recommended_age_label} · {v.recommended_date}</div>
                            </div>
                            {v.status === "completed" ? (
                              <SeverityBadge level="completed" />
                            ) : (
                              <button onClick={async () => { await apiFetch(`/babies/${b.id}/vaccination`, { method: "POST", body: JSON.stringify({ vaccination_id: v.id, status: "completed" }) }); qc.invalidateQueries({ queryKey: ["babies"] }); notify(`Marked ${v.vaccine_name} completed!`); }} className="btn-outline px-2.5 py-1 text-[11px]">
                                Mark Done
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Milestones */}
                    <div className="card-surface p-5 space-y-3">
                      <h3 className="font-bold text-sm">Development Milestones (Motor · Communication · Social)</h3>
                      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                        {(b.milestones || []).map((m: any) => (
                          <button
                            key={m.id}
                            onClick={async () => {
                              await apiFetch(`/babies/${b.id}/milestones`, { method: "POST", body: JSON.stringify({ milestone_id: m.id, status: m.status === "completed" ? "not_yet" : "completed" }) });
                              qc.invalidateQueries({ queryKey: ["babies"] });
                            }}
                            className={`p-3 rounded-xl border text-left text-xs transition-colors ${m.status === "completed" ? "bg-[#f0fdf4] border-[#86efac]" : "bg-[#f7fbfb] border-[#e4eeee]"}`}
                          >
                            <div className="flex justify-between items-center font-semibold">
                              <span className="capitalize text-[10px] text-[#00a8b5]">{m.category}</span>
                              {m.status === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-[#16a34a]" />}
                            </div>
                            <div className="font-semibold mt-1">{m.milestone_name}</div>
                            <div className="text-[#6b8185] mt-0.5">Typical: {m.expected_age_range}</div>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {ppTab === "parenting" && (
            <div className="grid md:grid-cols-2 gap-5">
              <div className="card-surface p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold flex items-center gap-1.5"><Sparkles className="w-4 h-4 text-[#00a8b5]" /> Baby Name Finder</h3>
                  <select value={nameOrigin} onChange={(e) => setNameOrigin(e.target.value)} className="text-xs px-2 py-1 border rounded-lg bg-white" style={{ borderColor: "var(--border)" }}>
                    <option value="">All</option><option value="Tamil">Tamil</option><option value="Indian">Indian</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  {(names?.names || []).map((n: any) => (
                    <div key={n.name} className="p-2.5 rounded-xl bg-[#f7fbfb]">
                      <div className="font-bold">{n.name} <span className="text-[10px] text-[#00a8b5]">({n.origin})</span></div>
                      <div className="text-[#6b8185]">{n.meaning}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="space-y-4">
                <div className="card-surface p-5 space-y-2.5">
                  <h3 className="font-bold text-sm">Original Bedtime Stories & Lullabies</h3>
                  {(stories?.items || []).map((s: any) => (
                    <div key={s.id} className="p-3 rounded-xl bg-[#f7fbfb] text-xs space-y-1">
                      <div className="font-bold">{s.title_en} / {s.title_ta}</div>
                      <p className="text-[#6b8185] whitespace-pre-line">{s.body_en}</p>
                    </div>
                  ))}
                </div>
                <div className="card-surface p-5 space-y-2.5">
                  <h3 className="font-bold text-sm">Baby Cry Observation Guide</h3>
                  <button
                    onClick={async () => {
                      const res = await apiFetch("/reference/cry-guidance", { method: "POST", body: JSON.stringify({ duration_minutes: 25, fed_recently: false, diaper_changed: true }) });
                      setCryRes(res);
                    }}
                    className="btn-outline px-3 py-1.5 text-xs"
                  >
                    Check Observation Checklist
                  </button>
                  {cryRes && (
                    <div className="p-3 rounded-xl bg-[#fff7ed] text-xs space-y-1">
                      <p className="font-medium">{cryRes.message}</p>
                      <ul className="list-disc pl-4 text-[#6b8185]">{cryRes.checklist.map((c: string) => <li key={c}>{c}</li>)}</ul>
                    </div>
                  )}
                </div>
                <div className="card-surface p-5 space-y-2">
                  <h3 className="font-bold text-sm">Safe Sleep & Parenting Guides</h3>
                  {(guides?.guides || []).map((g: any) => (
                    <div key={g.title_en} className="text-xs border-b pb-2 last:border-0" style={{ borderColor: "var(--border)" }}>
                      <span className="font-bold">{g.title_en}:</span> <span className="text-[#6b8185]">{g.summary_en}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
