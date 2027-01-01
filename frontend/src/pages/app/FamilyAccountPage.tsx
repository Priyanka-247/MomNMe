import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Download, HeartHandshake, Lock, LogOut, ShieldCheck, Trash2, UserPlus } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { apiFetch } from "../../lib/api";
import { SeverityBadge, StagePill } from "../../components/ui/Brand";

export default function FamilyAccountPage() {
  const { user, logout, refreshUser, setLanguage } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [msg, setMsg] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [newStage, setNewStage] = useState(user?.current_stage || "postpartum");
  const [babyName, setBabyName] = useState("");

  const { data: profile } = useQuery({ queryKey: ["profile"], queryFn: () => apiFetch("/profile") });
  const { data: conn } = useQuery({ queryKey: ["partner-conn"], queryFn: () => apiFetch("/partner/connection") });
  const { data: partnerDash } = useQuery({
    queryKey: ["partner-dashboard"],
    queryFn: () => apiFetch("/partner/dashboard"),
    retry: false,
    enabled: user?.role === "partner",
  });

  const createInvite = async () => {
    const res = await apiFetch<any>("/partner/invitation", { method: "POST" });
    qc.invalidateQueries({ queryKey: ["partner-conn"] });
    setMsg(`Referral code generated: ${res.referral_code} (expires in 72h). You must approve before anything is shared.`);
  };

  const joinPartner = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch<any>("/partner/join", { method: "POST", body: JSON.stringify({ referral_code: joinCode }) });
      setMsg(res.message);
      setJoinCode("");
      qc.invalidateQueries({ queryKey: ["partner-conn"] });
    } catch (err: any) {
      setMsg(err.message);
    }
  };

  const togglePerm = async (rel: any, key: string) => {
    await apiFetch("/partner/permissions", {
      method: "PUT",
      body: JSON.stringify({ relationship_id: rel.id, [key]: !rel.permissions[key] }),
    });
    qc.invalidateQueries({ queryKey: ["partner-conn"] });
    setMsg("Sharing permission updated.");
  };

  const handleStageSwitch = async () => {
    await apiFetch("/profile/stage", {
      method: "PUT",
      body: JSON.stringify({ new_stage: newStage, baby_name: babyName || undefined }),
    });
    await refreshUser();
    qc.invalidateQueries();
    setMsg(`Switched stage to ${newStage.replace("_", " ")}. All historical records were preserved.`);
  };

  const handleExport = async () => {
    const data = await apiFetch("/profile/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "MomNMe_My_Health_Data.json";
    a.click();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Family & Account</h1>
        <p className="text-xs mt-0.5" style={{ color: "var(--muted)" }}>
          Permission-based Partner Access · Profile & Stage History · Privacy & DPDP Controls
        </p>
      </div>

      {msg && <div className="p-3 rounded-xl bg-[#e6f7f8] text-[#007c86] text-xs font-medium">{msg}</div>}

      {/* Partner View if logged in as Partner */}
      {user?.role === "partner" && (
        <div className="card-surface p-6 space-y-4">
          <h2 className="font-bold flex items-center gap-2"><HeartHandshake className="w-5 h-5 text-[#ff7f50]" /> Partner Support Dashboard</h2>
          {!partnerDash ? (
            <form onSubmit={joinPartner} className="space-y-3 max-w-md">
              <p className="text-xs text-[#6b8185]">Enter the referral code shared by the mother. She must approve your request before any permitted info appears.</p>
              <div className="flex gap-2">
                <input value={joinCode} onChange={(e) => setJoinCode(e.target.value)} placeholder="MM-XXXXXX" className="flex-1 px-3 py-2 rounded-xl border text-sm uppercase" style={{ borderColor: "var(--border)" }} />
                <button type="submit" className="btn-primary px-4 py-2 text-xs">Request Access</button>
              </div>
            </form>
          ) : (
            <div className="space-y-3 text-sm">
              <div className="flex items-center gap-2"><span className="font-bold">{partnerDash.mother_name}</span> <StagePill stage={partnerDash.stage} /></div>
              <div className="p-3 rounded-xl bg-[#f7fbfb] text-xs flex items-center gap-2 text-[#6b8185]">
                <Lock className="w-4 h-4 text-[#16a34a]" /> Private medical documents, mood logs, and personal notes are hidden by design.
              </div>
              {partnerDash.pregnancy_progress && (
                <div className="p-3 rounded-xl bg-[#f0fbfb] text-xs">Week {partnerDash.pregnancy_progress.current_week} · EDD: {partnerDash.pregnancy_progress.expected_delivery_date || "TBD"}</div>
              )}
              {partnerDash.upcoming_appointments && (
                <div className="space-y-1 text-xs">
                  <div className="font-semibold">Shared Upcoming Appointments</div>
                  {partnerDash.upcoming_appointments.map((a: any, i: number) => (
                    <div key={i} className="p-2 rounded-lg bg-[#f7fbfb]">{a.title} — {a.date}</div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Mother's Partner Management */}
      {user?.role === "mother" && (
        <div className="card-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-bold flex items-center gap-2"><UserPlus className="w-4 h-4 text-[#00a8b5]" /> Partner Access & Referral Codes</h2>
              <p className="text-xs text-[#6b8185]">A referral code never grants access automatically — your approval and permission choices are required.</p>
            </div>
            <button onClick={createInvite} className="btn-primary px-4 py-2 text-xs">Generate Referral Code</button>
          </div>

          {(conn?.active_invitations || []).map((inv: any) => (
            <div key={inv.id} className="p-3 rounded-xl bg-[#f0fbfb] border border-[#99E1D9] flex items-center justify-between text-xs">
              <div>
                <span className="font-bold text-sm tracking-wider">{inv.referral_code}</span>
                <span className="text-[#6b8185] ml-2">Expires {new Date(inv.expires_at).toLocaleDateString()}</span>
              </div>
              <button
                onClick={() => {
                  navigator.clipboard.writeText(inv.referral_code);
                  setMsg(`Copied ${inv.referral_code}`);
                }}
                className="btn-outline px-3 py-1 text-[11px] inline-flex items-center gap-1"
              >
                <Copy className="w-3 h-3" /> Copy
              </button>
            </div>
          ))}

          {(conn?.as_mother || []).map((rel: any) => (
            <div key={rel.id} className="p-4 rounded-xl border space-y-3" style={{ borderColor: "var(--border)" }}>
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div>
                  <div className="font-bold text-sm">{rel.partner_name}</div>
                  <div className="text-xs text-[#6b8185]">{rel.partner_email}</div>
                </div>
                <div className="flex items-center gap-2">
                  <SeverityBadge level={rel.status} />
                  {rel.status === "pending" && (
                    <>
                      <button onClick={async () => { await apiFetch("/partner/approve", { method: "POST", body: JSON.stringify({ relationship_id: rel.id, decision: "approved" }) }); qc.invalidateQueries({ queryKey: ["partner-conn"] }); }} className="btn-primary px-3 py-1 text-xs">Approve</button>
                      <button onClick={async () => { await apiFetch("/partner/approve", { method: "POST", body: JSON.stringify({ relationship_id: rel.id, decision: "rejected" }) }); qc.invalidateQueries({ queryKey: ["partner-conn"] }); }} className="btn-outline px-3 py-1 text-xs text-[#dc2626]">Reject</button>
                    </>
                  )}
                  {rel.status === "approved" && (
                    <button onClick={async () => { await apiFetch(`/partner/connection?relationship_id=${rel.id}`, { method: "DELETE" }); qc.invalidateQueries({ queryKey: ["partner-conn"] }); }} className="text-xs text-[#dc2626] underline">Disconnect</button>
                  )}
                </div>
              </div>
              {rel.status === "approved" && (
                <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 pt-2 border-t text-xs" style={{ borderColor: "var(--border)" }}>
                  {[
                    ["share_pregnancy_progress", "Pregnancy Progress"],
                    ["share_appointments", "Upcoming Appointments"],
                    ["share_food_schedule", "Food Schedule"],
                    ["share_nutrition_progress", "Nutrition Progress"],
                    ["share_reminders", "Reminders"],
                    ["share_baby_development", "Baby Development"],
                  ].map(([key, label]) => (
                    <label key={key} className="flex items-center gap-2 p-2 rounded-lg bg-[#f7fbfb] cursor-pointer">
                      <input type="checkbox" checked={Boolean(rel.permissions[key])} onChange={() => togglePerm(rel, key)} />
                      <span>{label}</span>
                    </label>
                  ))}
                  <div className="sm:col-span-2 lg:col-span-3 text-[11px] text-[#6b8185] flex items-center gap-1.5 pt-1">
                    <ShieldCheck className="w-3.5 h-3.5 text-[#16a34a]" /> Medical documents, mental health logs, and personal notes are always kept private.
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Profile, Stage Switch & Privacy */}
      <div className="grid md:grid-cols-2 gap-6">
        <div className="card-surface p-5 space-y-4">
          <h2 className="font-bold">Profile & Stage Transition</h2>
          <div className="text-xs space-y-1">
            <div><span className="text-[#6b8185]">Name:</span> <strong>{profile?.full_name || "—"}</strong></div>
            <div><span className="text-[#6b8185]">Location:</span> <strong>{profile?.city || "—"}, {profile?.state}</strong></div>
            <div><span className="text-[#6b8185]">Blood Group:</span> <strong>{profile?.blood_group || "Unknown"}</strong></div>
            <div><span className="text-[#6b8185]">Diet:</span> <strong className="capitalize">{profile?.preferences?.dietary_preference?.replace("_", " ")}</strong></div>
            <div><span className="text-[#6b8185]">Allergies:</span> <strong>{(profile?.preferences?.food_allergies || []).join(", ") || "None"}</strong></div>
          </div>

          {user?.role === "mother" && (
            <div className="pt-3 border-t space-y-2.5" style={{ borderColor: "var(--border)" }}>
              <div className="text-xs font-bold">Change Maternal Stage (History Preserved)</div>
              <select value={newStage} onChange={(e) => setNewStage(e.target.value as any)} className="w-full px-3 py-2 rounded-xl border text-xs bg-white" style={{ borderColor: "var(--border)" }}>
                <option value="pre_pregnancy">Before Pregnancy</option>
                <option value="pregnancy">During Pregnancy</option>
                <option value="postpartum">After Pregnancy (Postpartum & Baby)</option>
              </select>
              {newStage === "postpartum" && (
                <input value={babyName} onChange={(e) => setBabyName(e.target.value)} placeholder="Baby name (if transitioning now)" className="w-full px-3 py-2 rounded-xl border text-xs" style={{ borderColor: "var(--border)" }} />
              )}
              <button onClick={handleStageSwitch} className="btn-primary px-4 py-2 text-xs">Switch Stage & Preserve History</button>
            </div>
          )}
        </div>

        <div className="card-surface p-5 space-y-4">
          <h2 className="font-bold">Settings, Privacy & DPDP Controls</h2>
          <div className="flex gap-2">
            <button onClick={() => setLanguage("en")} className="btn-outline px-4 py-2 text-xs">English</button>
            <button onClick={() => setLanguage("ta")} className="btn-outline px-4 py-2 text-xs">தமிழ் (Tamil)</button>
          </div>
          <div className="space-y-2 pt-2 border-t" style={{ borderColor: "var(--border)" }}>
            <button onClick={handleExport} className="btn-outline w-full py-2.5 text-xs flex items-center justify-center gap-2">
              <Download className="w-4 h-4 text-[#00a8b5]" /> Export My Health Data (JSON)
            </button>
            <button
              onClick={() => {
                logout();
                navigate("/");
              }}
              className="btn-outline w-full py-2.5 text-xs flex items-center justify-center gap-2"
            >
              <LogOut className="w-4 h-4" /> Logout
            </button>
            <button
              onClick={async () => {
                if (!window.confirm("Schedule your MomNMe! account for deletion?")) return;
                await apiFetch("/profile/account", { method: "DELETE" });
                logout();
                navigate("/");
              }}
              className="w-full py-2.5 text-xs flex items-center justify-center gap-2 rounded-xl border border-[#fecaca] text-[#dc2626] hover:bg-[#fef2f2]"
            >
              <Trash2 className="w-4 h-4" /> Delete Account
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
