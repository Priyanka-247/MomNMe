import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { RefreshCw, Check, X, Sparkles, Repeat, Send, MessageCircle } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { SeverityBadge } from "../../components/ui/Brand";

export default function NutritionPage() {
  const { i18n } = useTranslation();
  const isTa = i18n.language === "ta";
  const qc = useQueryClient();

  const [tab, setTab] = useState<"daily" | "weekly" | "analysis" | "assistant">("daily");
  const [replacementModal, setReplacementModal] = useState<any | null>(null);
  const [repLoading, setRepLoading] = useState(false);
  const [toast, setToast] = useState("");
  const [foodQ, setFoodQ] = useState("");
  const [foodAns, setFoodAns] = useState<{ answer: string; source: string } | null>(null);

  const { data: daily } = useQuery({
    queryKey: ["nutrition-daily"],
    queryFn: () => apiFetch("/nutrition/daily"),
  });
  const { data: weekly } = useQuery({
    queryKey: ["nutrition-weekly"],
    queryFn: () => apiFetch("/nutrition/weekly-analysis"),
  });
  const { data: plan } = useQuery({
    queryKey: ["nutrition-plan"],
    queryFn: () => apiFetch("/nutrition/plan"),
  });

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["nutrition-daily"] });
    qc.invalidateQueries({ queryKey: ["nutrition-weekly"] });
    qc.invalidateQueries({ queryKey: ["nutrition-plan"] });
    qc.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const openReplacement = async (missedLogId?: string, foodId?: string, excludeIds?: string[]) => {
    setRepLoading(true);
    try {
      const res = await apiFetch("/nutrition/replacements", {
        method: "POST",
        body: JSON.stringify({
          missed_food_log_id: missedLogId || null,
          original_food_id: foodId || null,
          exclude_ids: excludeIds || [],
        }),
      });
      setReplacementModal({ ...res, missedLogId, foodId });
    } catch (e: any) {
      setToast(e.message);
    } finally {
      setRepLoading(false);
    }
  };

  const updateStatus = async (item: any, status: "completed" | "missed") => {
    if (!item.log_id) return;
    const res = await apiFetch<any>(`/nutrition/log/${item.log_id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
    invalidateAll();
    if (status === "missed" && res.suggest_replacement) {
      setToast("Meal marked missed. Generating 3 smart alternatives...");
      openReplacement(item.log_id, item.food_id);
    } else {
      setToast(`Meal marked ${status}. Nutrient totals & dashboard updated.`);
    }
  };

  const selectChoice = async (choiceIndex: number) => {
    if (!replacementModal) return;
    const res = await apiFetch<any>("/nutrition/select-replacement", {
      method: "POST",
      body: JSON.stringify({
        replacement_id: replacementModal.replacement_id,
        selected_choice_index: choiceIndex,
      }),
    });
    setToast(`Selected: ${res.selected.name_en}. Upcoming meal plan updated!`);
    setReplacementModal(null);
    invalidateAll();
  };

  const regeneratePlan = async () => {
    await apiFetch("/nutrition/plan", {
      method: "POST",
      body: JSON.stringify({ force_regenerate: true }),
    });
    invalidateAll();
    setToast("Generated a fresh regional & seasonal Indian weekly meal plan.");
  };

  const askFood = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!foodQ.trim()) return;
    const res = await apiFetch<{ answer: string; source: string }>("/nutrition/ask", {
      method: "POST",
      body: JSON.stringify({ question: foodQ, language: isTa ? "ta" : "en" }),
    });
    setFoodAns(res);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Smart Indian Nutrition</h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--muted)" }}>
            Stage-specific targets · Region: {plan?.region || "Tamil Nadu"} · Season: {plan?.season || "all"}
          </p>
        </div>
        <button onClick={regeneratePlan} className="btn-outline px-4 py-2 text-xs inline-flex items-center gap-1.5 self-start">
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Weekly Plan
        </button>
      </div>

      {toast && (
        <div className="p-3 rounded-xl bg-[#e6f7f8] text-[#007c86] text-xs font-medium flex items-center justify-between">
          <span>{toast}</span>
          <button onClick={() => setToast("")}><X className="w-3.5 h-3.5" /></button>
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: "daily", label: "Daily Tracker" },
          { id: "weekly", label: "Weekly Meal Plan" },
          { id: "analysis", label: "Weekly Analysis" },
          { id: "assistant", label: "Food Assistant" },
        ].map((tb) => (
          <button
            key={tb.id}
            onClick={() => setTab(tb.id as any)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              tab === tb.id ? "text-white border-[#00a8b5]" : "bg-white border-[#e4eeee] text-[#0f2c33]"
            }`}
            style={tab === tb.id ? { backgroundColor: "var(--primary)" } : undefined}
          >
            {tb.label}
          </button>
        ))}
      </div>

      {/* Daily Food Tracking */}
      {tab === "daily" && (
        <div className="space-y-3">
          {(daily?.items || []).map((item: any) => (
            <div key={item.id} className="card-surface p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-[11px] font-bold uppercase px-2 py-0.5 rounded-md bg-[#eef7f6] text-[#007c86]">
                    {item.meal_type.replace("_", " ")} · {item.suggested_time}
                  </span>
                  <SeverityBadge level={item.status} />
                </div>
                <div className="font-bold text-base">{isTa ? item.food_name_ta : item.food_name_en}</div>
                <div className="text-xs" style={{ color: "var(--muted)" }}>
                  {item.portion_label} · Key nutrient: <span className="capitalize font-semibold">{item.primary_nutrient}</span>
                  {item.nutrients?.iron ? ` · Iron ${item.nutrients.iron}mg` : ""}
                  {item.nutrients?.calcium ? ` · Calcium ${item.nutrients.calcium}mg` : ""}
                  {item.nutrients?.protein ? ` · Protein ${item.nutrients.protein}g` : ""}
                </div>
              </div>
              <div className="flex flex-wrap gap-2 shrink-0">
                <button onClick={() => updateStatus(item, "completed")} className="px-3 py-1.5 rounded-lg bg-[#dcfce7] text-[#15803d] text-xs font-semibold inline-flex items-center gap-1 hover:opacity-85">
                  <Check className="w-3.5 h-3.5" /> Completed
                </button>
                <button onClick={() => updateStatus(item, "missed")} className="px-3 py-1.5 rounded-lg bg-[#fee2e2] text-[#b91c1c] text-xs font-semibold inline-flex items-center gap-1 hover:opacity-85">
                  <X className="w-3.5 h-3.5" /> Missed
                </button>
                <button onClick={() => openReplacement(item.log_id, item.food_id)} className="px-3 py-1.5 rounded-lg border border-[#e4eeee] text-xs font-semibold inline-flex items-center gap-1 hover:bg-[#eef7f6]">
                  <Repeat className="w-3.5 h-3.5 text-[#00a8b5]" /> Replace
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Weekly Plan */}
      {tab === "weekly" && (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[0, 1, 2, 3, 4, 5, 6].map((dayIdx) => {
            const dayItems = (plan?.items || []).filter((i: any) => i.day_of_week === dayIdx);
            if (!dayItems.length) return null;
            return (
              <div key={dayIdx} className="card-surface p-4 space-y-2.5">
                <div className="font-bold text-sm border-b pb-2" style={{ borderColor: "var(--border)" }}>
                  {new Date(dayItems[0].planned_date + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" })}
                </div>
                {dayItems.map((it: any) => (
                  <div key={it.id} className="flex items-center justify-between gap-2 text-xs">
                    <div className="min-w-0">
                      <div className="font-semibold truncate">{isTa ? it.food_name_ta : it.food_name_en}</div>
                      <div className="text-[#6b8185] capitalize">{it.meal_type.replace("_", " ")} · {it.suggested_time}</div>
                    </div>
                    <SeverityBadge level={it.status} />
                  </div>
                ))}
              </div>
            );
          })}
        </div>
      )}

      {/* Weekly Analysis */}
      {tab === "analysis" && weekly && (
        <div className="space-y-6">
          <div className="grid sm:grid-cols-4 gap-4">
            <div className="card-surface p-4"><div className="text-xs text-[#6b8185]">Planned</div><div className="text-2xl font-bold mt-1">{weekly.total_planned}</div></div>
            <div className="card-surface p-4"><div className="text-xs text-[#6b8185]">Completed</div><div className="text-2xl font-bold mt-1 text-[#16a34a]">{weekly.total_completed}</div></div>
            <div className="card-surface p-4"><div className="text-xs text-[#6b8185]">Missed</div><div className="text-2xl font-bold mt-1 text-[#dc2626]">{weekly.total_missed}</div></div>
            <div className="card-surface p-4"><div className="text-xs text-[#6b8185]">Adherence %</div><div className="text-2xl font-bold mt-1 text-[#00a8b5]">{weekly.completion_percent}%</div></div>
          </div>

          <div className="card-surface p-5 space-y-3">
            <h2 className="font-bold">Weekly Meal Adherence Chart</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={weekly.daily_breakdown || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e4eeee" />
                  <XAxis dataKey="day" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="planned" name="Planned" fill="#99E1D9" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="completed" name="Completed" fill="#00a8b5" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="missed" name="Missed" fill="#ff7f50" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <p className="text-[11px]" style={{ color: "var(--muted)" }}>{weekly.clinical_note}</p>
          </div>

          <div className="card-surface p-5 space-y-3">
            <h2 className="font-bold">Nutrient Intake Estimates vs Daily Reference Target</h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {(weekly.nutrient_progress || []).map((n: any) => (
                <div key={n.nutrient_key} className="p-3.5 rounded-xl bg-[#f7fbfb] space-y-1.5">
                  <div className="flex justify-between text-xs font-semibold">
                    <span>{isTa ? n.label_ta : n.label_en}</span>
                    <span>{n.avg_daily} / {n.daily_target} {n.unit}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[#e4eeee] overflow-hidden">
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${Math.min(100, n.percent_of_reference)}%`,
                        backgroundColor: n.percent_of_reference >= 70 ? "var(--primary)" : "var(--accent)",
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Food Assistant */}
      {tab === "assistant" && (
        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center gap-2 font-bold">
            <MessageCircle className="w-5 h-5 text-[#00a8b5]" /> Stage-Aware Food Safety Assistant
          </div>
          <div className="flex flex-wrap gap-2">
            {[
              "Can I eat papaya during pregnancy?",
              "Is coffee suitable at this stage?",
              "What foods are rich in iron?",
              "Which foods should I avoid?",
              "What foods support breastfeeding nutrition?",
            ].map((q) => (
              <button key={q} onClick={() => setFoodQ(q)} className="px-3 py-1.5 rounded-full text-xs border border-[#e4eeee] bg-[#f7fbfb] hover:border-[#00a8b5]">
                {q}
              </button>
            ))}
          </div>
          <form onSubmit={askFood} className="flex gap-2">
            <input
              value={foodQ}
              onChange={(e) => setFoodQ(e.target.value)}
              placeholder="Ask about any Indian food, nutrient, or restriction..."
              className="flex-1 px-3.5 py-2.5 rounded-xl border text-sm"
              style={{ borderColor: "var(--border)" }}
            />
            <button type="submit" className="btn-primary px-5 py-2.5 text-sm inline-flex items-center gap-1.5">
              <Send className="w-4 h-4" /> Ask
            </button>
          </form>
          {foodAns && (
            <div className="p-4 rounded-xl bg-[#f0fbfb] border border-[#99E1D9] space-y-1.5">
              <p className="text-sm leading-relaxed whitespace-pre-line">{foodAns.answer}</p>
              <div className="text-[11px] text-[#6b8185]">Source: {foodAns.source}</div>
            </div>
          )}
        </div>
      )}

      {/* 3-Choice Food Replacement Modal */}
      {replacementModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40">
          <div className="w-full max-w-3xl bg-white rounded-2xl p-6 space-y-4 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#00a8b5]">
                  <Sparkles className="w-4 h-4" /> Intelligent 3-Choice Food Replacement
                </div>
                <h3 className="text-lg font-bold mt-1">
                  Choose a replacement for {isTa ? replacementModal.target_label_ta : replacementModal.target_label_en}
                </h3>
                <p className="text-xs text-[#6b8185] mt-0.5">{replacementModal.note}</p>
              </div>
              <button onClick={() => setReplacementModal(null)} className="p-1.5 rounded-lg hover:bg-slate-100"><X className="w-5 h-5" /></button>
            </div>

            <div className="grid sm:grid-cols-3 gap-4">
              {(replacementModal.choices || []).map((c: any) => (
                <div key={c.choice_index} className="p-4 rounded-2xl border flex flex-col justify-between gap-3 bg-[#f7fbfb]" style={{ borderColor: c.role === "alternative" ? "var(--primary)" : "var(--border)" }}>
                  <div className="space-y-1.5">
                    <div className="text-[10px] font-bold uppercase text-[#00a8b5]">
                      Choice {c.choice_index} · {c.role === "original" ? "Original Food" : "Alternative"}
                    </div>
                    <div className="font-bold text-sm">{isTa ? c.name_ta : c.name_en}</div>
                    <div className="text-xs text-[#6b8185]">{c.portion_label}</div>
                    <div className="text-base font-bold pt-1">
                      {c.target_amount} {c.unit} <span className="text-xs font-normal capitalize">{c.target_nutrient}</span>
                    </div>
                    {c.role === "alternative" && (
                      <div className={`text-[11px] font-semibold ${c.diff_from_original >= 0 ? "text-[#16a34a]" : "text-[#b45309]"}`}>
                        {c.diff_from_original >= 0 ? `+${c.diff_from_original}` : c.diff_from_original} {c.unit} vs original
                      </div>
                    )}
                    {c.caution_note_en && (
                      <p className="text-[11px] text-[#6b8185] pt-1">{isTa ? c.caution_note_ta : c.caution_note_en}</p>
                    )}
                  </div>
                  <button onClick={() => selectChoice(c.choice_index)} className="btn-primary w-full py-2 text-xs">
                    Select Choice {c.choice_index}
                  </button>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between pt-2 border-t" style={{ borderColor: "var(--border)" }}>
              <button
                disabled={repLoading}
                onClick={() => {
                  const exclude = (replacementModal.choices || []).map((c: any) => c.food_id);
                  openReplacement(replacementModal.missedLogId, replacementModal.foodId, exclude);
                }}
                className="btn-outline px-4 py-2 text-xs inline-flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Show 3 Different Suggestions
              </button>
              <button onClick={() => setReplacementModal(null)} className="text-xs text-[#6b8185] hover:underline">Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
