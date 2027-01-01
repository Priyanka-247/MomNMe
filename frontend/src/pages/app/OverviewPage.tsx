import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import {
  AlertTriangle,
  ArrowRight,
  Baby,
  Bell,
  Calendar,
  CheckCircle2,
  Clock,
  FileText,
  HeartPulse,
  Sparkles,
} from "lucide-react";
import { apiFetch } from "../../lib/api";
import { SeverityBadge } from "../../components/ui/Brand";

export default function OverviewPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [actionMsg, setActionMsg] = useState("");

  const { data: dash, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiFetch("/dashboard"),
  });

  const { data: notifRes } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<{ notifications: any[] }>("/notifications"),
  });

  const handleNotifAction = async (notificationId: string, action: string) => {
    const key = `${notificationId}:${action}`;
    try {
      const res = await apiFetch<any>("/notifications/action", {
        method: "POST",
        body: JSON.stringify({ notification_id: notificationId, action, idempotency_key: key }),
      });
      setActionMsg(
        res.duplicate_prevented
          ? "Already processed (duplicate prevented)."
          : `Updated successfully (${action}). Dashboard & timeline refreshed.`
      );
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["nutrition-weekly"] });
      qc.invalidateQueries({ queryKey: ["nutrition-daily"] });
    } catch (e: any) {
      setActionMsg(e.message);
    }
  };

  if (isLoading || !dash) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-24 rounded-2xl bg-white border border-[#e4eeee]" />
        <div className="grid sm:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <div key={i} className="h-28 rounded-2xl bg-white border border-[#e4eeee]" />)}
        </div>
      </div>
    );
  }

  const stage = dash.stage;
  const sd = dash.stage_data || {};
  const nut = dash.nutrition || {};
  const notifs = notifRes?.notifications || [];

  return (
    <div className="space-y-6">
      {/* Greeting Banner */}
      <div
        className="card-surface p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
        style={{ background: "linear-gradient(120deg, #ffffff 0%, #eaf8f7 100%)" }}
      >
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--primary)" }}>
            {stage === "pre_pregnancy"
              ? "Before Pregnancy Care"
              : stage === "pregnancy"
              ? "During Pregnancy Care"
              : "Postpartum & Newborn Care"}
          </p>
          <h1 className="text-2xl font-bold mt-1">Hello, {dash.user?.name || "Mother"}!</h1>
          <p className="text-sm mt-1" style={{ color: "var(--muted)" }}>
            {stage === "pregnancy" && `Week ${sd.current_week} · Trimester ${sd.week_info?.trimester || 2} · ${sd.expected_delivery_date ? `Est. due date ${sd.expected_delivery_date}` : "Due date not set"}`}
            {stage === "pre_pregnancy" && `Avg cycle: ${sd.avg_cycle_length_days || 28} days · ${sd.estimated_next_period ? `Est. next period: ${sd.estimated_next_period}` : "Log a cycle to estimate next period"}`}
            {stage === "postpartum" && `${sd.days_postpartum} days postpartum · Mother & Baby records kept cleanly separate`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => navigate("/app/health")} className="btn-primary px-4 py-2 text-xs">
            Log Health Update
          </button>
          <button onClick={() => navigate("/app/assistant")} className="btn-outline px-4 py-2 text-xs inline-flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-[#00a8b5]" /> Ask AI
          </button>
        </div>
      </div>

      {/* Urgent Alerts */}
      {(dash.alerts || []).length > 0 && (
        <div className="space-y-2">
          {dash.alerts.map((al: any) => (
            <div
              key={al.id}
              className="p-4 rounded-2xl border flex items-start justify-between gap-3"
              style={{
                backgroundColor: al.severity === "urgent" ? "#fef2f2" : "#fffbeb",
                borderColor: al.severity === "urgent" ? "#fecaca" : "#fde68a",
              }}
            >
              <div className="flex items-start gap-3">
                <AlertTriangle className={`w-5 h-5 shrink-0 mt-0.5 ${al.severity === "urgent" ? "text-[#dc2626]" : "text-[#f59e0b]"}`} />
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-sm">{al.title}</span>
                    <SeverityBadge level={al.severity} />
                  </div>
                  <p className="text-xs mt-1">{al.recommended_action}</p>
                </div>
              </div>
              <button
                onClick={async () => {
                  await apiFetch(`/health/alerts/${al.id}/dismiss`, { method: "POST" });
                  qc.invalidateQueries({ queryKey: ["dashboard"] });
                }}
                className="text-xs underline shrink-0"
              >
                Dismiss
              </button>
            </div>
          ))}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <button onClick={() => navigate("/app/nutrition")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
          <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Weekly Meal Adherence</div>
          <div className="text-2xl font-bold mt-1" style={{ color: "var(--primary)" }}>{nut.completion_percent ?? 0}%</div>
          <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>
            {nut.total_completed ?? 0} done · {nut.total_missed ?? 0} missed
          </div>
        </button>

        <button onClick={() => navigate("/app/support")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
          <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Appointments</div>
          <div className="text-2xl font-bold mt-1">{dash.appointments?.upcoming?.length ?? 0}</div>
          <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>
            {dash.appointments?.completed_count ?? 0} completed · {dash.appointments?.missed_count ?? 0} missed
          </div>
        </button>

        <button onClick={() => navigate("/app/support")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
          <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Open Follow-up Tasks</div>
          <div className="text-2xl font-bold mt-1" style={{ color: (dash.appointments?.open_followups ?? 0) > 0 ? "var(--accent)" : "var(--ink)" }}>
            {dash.appointments?.open_followups ?? 0}
          </div>
          <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>From missed visits & checklists</div>
        </button>

        {stage === "pregnancy" && (
          <button onClick={() => navigate("/app/health")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
            <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Pregnancy Progress</div>
            <div className="text-2xl font-bold mt-1" style={{ color: "var(--primary)" }}>Week {sd.current_week}</div>
            <div className="w-full h-2 rounded-full bg-[#e4eeee] mt-2 overflow-hidden">
              <div className="h-full rounded-full" style={{ width: `${sd.progress_percent || 0}%`, backgroundColor: "var(--primary)" }} />
            </div>
          </button>
        )}

        {stage === "pre_pregnancy" && (
          <button onClick={() => navigate("/app/health")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
            <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Next Period (Estimate)</div>
            <div className="text-lg font-bold mt-1">{sd.estimated_next_period || "Not logged"}</div>
            <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>Avg {sd.avg_cycle_length_days || 28} day cycle</div>
          </button>
        )}

        {stage === "postpartum" && (
          <button onClick={() => navigate("/app/health")} className="card-surface p-5 text-left hover:border-[#00a8b5] transition-colors">
            <div className="text-xs font-medium" style={{ color: "var(--muted)" }}>Baby Profiles</div>
            <div className="text-2xl font-bold mt-1">{sd.babies?.length ?? 0}</div>
            <div className="text-[11px] mt-1" style={{ color: "var(--muted)" }}>
              {sd.babies?.[0] ? `${sd.babies[0].name} · ${sd.babies[0].age_label}` : "Add baby profile"}
            </div>
          </button>
        )}
      </div>

      {/* Postpartum Dual Area: Mother vs Baby */}
      {stage === "postpartum" && (
        <div className="grid md:grid-cols-2 gap-5">
          <div className="card-surface p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold flex items-center gap-2"><HeartPulse className="w-4 h-4 text-[#00a8b5]" /> Mother's Health</h2>
              <button onClick={() => navigate("/app/health")} className="text-xs font-semibold text-[#00a8b5]">Manage →</button>
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="p-3 rounded-xl bg-[#f7fbfb]">
                <div className="text-xs text-[#6b8185]">Latest Mood</div>
                <div className="font-bold capitalize mt-0.5">{sd.mother?.latest_mood?.label || "Not logged"}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]">
                <div className="text-xs text-[#6b8185]">Sleep</div>
                <div className="font-bold mt-0.5">{sd.mother?.latest_sleep_hours ? `${sd.mother.latest_sleep_hours} hrs` : "Not logged"}</div>
              </div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]">
                <div className="text-xs text-[#6b8185]">Feeding Logs</div>
                <div className="font-bold mt-0.5">{sd.mother?.breastfeeding_sessions ?? 0} sessions</div>
              </div>
              <div className="p-3 rounded-xl bg-[#f7fbfb]">
                <div className="text-xs text-[#6b8185]">Recovery Pain</div>
                <div className="font-bold mt-0.5">{sd.mother?.latest_recovery?.pain != null ? `${sd.mother.latest_recovery.pain}/10` : "Not logged"}</div>
              </div>
            </div>
          </div>
          <div className="card-surface p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold flex items-center gap-2"><Baby className="w-4 h-4 text-[#ff7f50]" /> Baby's Health</h2>
              <button onClick={() => navigate("/app/health")} className="text-xs font-semibold text-[#00a8b5]">Manage →</button>
            </div>
            {(sd.babies || []).length === 0 ? (
              <p className="text-sm text-[#6b8185]">No baby profile yet. Add one inside My Health.</p>
            ) : (
              sd.babies.map((b: any) => (
                <div key={b.id} className="p-3.5 rounded-xl bg-[#f7fbfb] space-y-1.5 text-sm">
                  <div className="flex justify-between font-bold">
                    <span>{b.name}</span>
                    <span className="text-[#00a8b5] text-xs">{b.age_label}</span>
                  </div>
                  <div className="text-xs text-[#6b8185]">
                    Weight: {b.latest_weight_kg ? `${b.latest_weight_kg} kg` : "—"} · Milestones: {b.milestones_completed}/{b.milestones_total}
                  </div>
                  {b.next_vaccine && (
                    <div className="text-xs font-medium text-[#b45309]">
                      Next vaccine: {b.next_vaccine.name} ({b.next_vaccine.date})
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Pregnancy Week Highlight */}
      {stage === "pregnancy" && sd.week_info && (
        <div className="card-surface p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="text-xs font-semibold uppercase" style={{ color: "var(--primary)" }}>
              Week {sd.current_week} Baby Development Reference (≈ {sd.week_info.size_en})
            </div>
            <p className="text-sm font-medium">{sd.week_info.development_en}</p>
            <p className="text-xs" style={{ color: "var(--muted)" }}>Ask your doctor: {sd.week_info.questions_en}</p>
          </div>
          <button onClick={() => navigate("/app/health")} className="btn-outline px-4 py-2 text-xs shrink-0 inline-flex items-center gap-1">
            View Journey <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Main Grid: Nutrition Weekly Chart + Notifications Centre */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 card-surface p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-bold">Weekly Nutrition Adherence</h2>
              <p className="text-xs" style={{ color: "var(--muted)" }}>Planned vs completed meals (not clinical adequacy)</p>
            </div>
            <button onClick={() => navigate("/app/nutrition")} className="text-xs font-semibold text-[#00a8b5] hover:underline">
              Open Nutrition →
            </button>
          </div>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={nut.daily_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e4eeee" />
                <XAxis dataKey="day" tick={{ fontSize: 12, fill: "#6b8185" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#6b8185" }} />
                <Tooltip />
                <Bar dataKey="planned" name="Planned" fill="#99E1D9" radius={[6, 6, 0, 0]} />
                <Bar dataKey="completed" name="Completed" fill="#00a8b5" radius={[6, 6, 0, 0]} />
                <Bar dataKey="missed" name="Missed" fill="#ff7f50" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Interactive Notification Centre */}
        <div id="notifications" className="lg:col-span-5 card-surface p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold flex items-center gap-2"><Bell className="w-4 h-4 text-[#ff7f50]" /> Notifications Centre</h2>
            <span className="text-xs font-semibold text-[#6b8185]">{notifs.filter((n) => !n.is_read).length} unread</span>
          </div>
          {actionMsg && (
            <div className="p-2.5 rounded-xl text-xs bg-[#e6f7f8] text-[#007c86] font-medium">{actionMsg}</div>
          )}
          <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
            {notifs.length === 0 ? (
              <p className="text-xs text-[#6b8185] py-6 text-center">You're all caught up! Reminders will appear here.</p>
            ) : (
              notifs.slice(0, 8).map((n: any) => (
                <div key={n.id} className="p-3 rounded-xl border bg-[#f7fbfb] space-y-2" style={{ borderColor: n.is_read ? "var(--border)" : "var(--turquoise)" }}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-xs font-bold">{n.title}</div>
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-[#ff7f50] mt-1 shrink-0" />}
                  </div>
                  <p className="text-xs text-[#6b8185]">{n.body}</p>
                  {n.status !== "actioned" && (n.action_options || []).length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {n.action_options.map((opt: any) => (
                        <button
                          key={opt.key}
                          onClick={() => handleNotifAction(n.id, opt.key)}
                          className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-colors ${
                            opt.key === "completed" || opt.key === "attended"
                              ? "bg-[#dcfce7] text-[#15803d] hover:opacity-85"
                              : opt.key === "missed"
                              ? "bg-[#fee2e2] text-[#b91c1c] hover:opacity-85"
                              : "bg-white border border-[#e4eeee] text-[#0f2c33]"
                          }`}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  )}
                  {n.status === "actioned" && (
                    <div className="text-[11px] text-[#16a34a] font-medium inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> Action recorded
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Upcoming Appointments & Central Health Timeline */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card-surface p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold flex items-center gap-2"><Calendar className="w-4 h-4 text-[#00a8b5]" /> Upcoming Appointments</h2>
            <button onClick={() => navigate("/app/support")} className="text-xs font-semibold text-[#00a8b5]">Manage →</button>
          </div>
          {(dash.appointments?.upcoming || []).length === 0 ? (
            <p className="text-xs text-[#6b8185] py-4">No upcoming appointments scheduled yet.</p>
          ) : (
            <div className="space-y-2">
              {dash.appointments.upcoming.map((a: any) => (
                <div key={a.id} className="p-3 rounded-xl border flex items-center justify-between gap-2" style={{ borderColor: "var(--border)" }}>
                  <div>
                    <div className="text-sm font-semibold">{a.title}</div>
                    <div className="text-xs text-[#6b8185]">{a.scheduled_date} {a.scheduled_time ? `· ${a.scheduled_time}` : ""} {a.doctor_name ? `· Dr. ${a.doctor_name}` : ""}</div>
                  </div>
                  <SeverityBadge level={a.status} />
                </div>
              ))}
            </div>
          )}
          {(dash.recent_documents || []).length > 0 && (
            <div className="pt-2 border-t space-y-1.5" style={{ borderColor: "var(--border)" }}>
              <div className="text-xs font-semibold flex items-center gap-1.5 text-[#6b8185]"><FileText className="w-3.5 h-3.5" /> Recent Records</div>
              {dash.recent_documents.map((d: any) => (
                <div key={d.id} className="text-xs flex justify-between">
                  <span className="font-medium truncate">{d.title}</span>
                  <span className="text-[#6b8185] capitalize">{d.type.replace("_", " ")}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card-surface p-5 space-y-3">
          <h2 className="font-bold flex items-center gap-2"><Clock className="w-4 h-4 text-[#00a8b5]" /> Central Health Timeline</h2>
          {(dash.recent_activity || []).length === 0 ? (
            <p className="text-xs text-[#6b8185] py-4">Your connected events will appear here automatically.</p>
          ) : (
            <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
              {dash.recent_activity.map((ev: any) => (
                <div key={ev.id} className="flex items-start gap-3 text-xs border-l-2 pl-3 py-0.5" style={{ borderColor: "var(--turquoise)" }}>
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold text-[#0f2c33]">{ev.title}</div>
                    {ev.description && <div className="text-[#6b8185] mt-0.5">{ev.description}</div>}
                    <div className="text-[10px] text-[#6b8185] mt-0.5">
                      {new Date(ev.event_at).toLocaleString()} · {ev.subject_type} · {ev.source}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
