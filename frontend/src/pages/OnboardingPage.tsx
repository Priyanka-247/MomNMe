import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Baby, CalendarHeart, Stethoscope, ArrowLeft, ArrowRight, Check } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { apiFetch } from "../lib/api";
import { BrandLogo } from "../components/ui/Brand";

const CONDITIONS = [
  "Diabetes",
  "High blood pressure",
  "Thyroid condition",
  "PCOS",
  "Anaemia",
  "Other",
  "None",
  "Prefer not to say",
];

const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown"];

export default function OnboardingPage() {
  const { t } = useTranslation();
  const { user, refreshUser, setLanguage } = useAuth();
  const navigate = useNavigate();

  // Steps: 1 Personal, 2 Food, 3 Health, 4 Stage Selection, 5 Stage Setup
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Section A
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [dob, setDob] = useState("");
  const [city, setCity] = useState("Chennai");
  const [stateName, setStateName] = useState("Tamil Nadu");
  const [lang, setLang] = useState<"en" | "ta">(user?.preferred_language || "en");

  // Section B
  const [diet, setDiet] = useState("vegetarian");
  const [allergies, setAllergies] = useState("");
  const [dislikes, setDislikes] = useState("");

  // Section C
  const [bloodGroup, setBloodGroup] = useState("Unknown");
  const [heightCm, setHeightCm] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [conditions, setConditions] = useState<string[]>([]);
  const [medicines, setMedicines] = useState("");
  const [ecName, setEcName] = useState("");
  const [ecPhone, setEcPhone] = useState("");

  // Stage Selection & Setup
  const [stage, setStage] = useState<"pre_pregnancy" | "pregnancy" | "postpartum">("pregnancy");
  const [lmpDate, setLmpDate] = useState("");
  const [avgCycle, setAvgCycle] = useState("28");
  const [regularity, setRegularity] = useState("regular");
  const [currentWeek, setCurrentWeek] = useState("16");
  const [fetusCount, setFetusCount] = useState("one");
  const [edd, setEdd] = useState("");
  const [deliveryDate, setDeliveryDate] = useState("");
  const [deliveryType, setDeliveryType] = useState("vaginal");
  const [babyCount, setBabyCount] = useState(1);
  const [babyName, setBabyName] = useState("");

  const toggleCondition = (c: string) => {
    setConditions((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));
  };

  const handleFinish = async () => {
    setSaving(true);
    setError("");
    try {
      await apiFetch("/profile/onboarding", {
        method: "POST",
        body: JSON.stringify({
          stage,
          profile: {
            full_name: fullName || user?.full_name || "Mother",
            date_of_birth: dob || null,
            city,
            state: stateName,
            preferred_language: lang,
            dietary_preference: diet,
            food_allergies: allergies.split(",").map((s) => s.trim()).filter(Boolean),
            disliked_foods: dislikes.split(",").map((s) => s.trim()).filter(Boolean),
            blood_group: bloodGroup,
            height_cm: heightCm ? Number(heightCm) : null,
            weight_kg: weightKg ? Number(weightKg) : null,
            previous_conditions: conditions,
            current_medicines: medicines.split(",").map((s) => s.trim()).filter(Boolean),
            emergency_contact_name: ecName || null,
            emergency_contact_phone: ecPhone || null,
          },
          lmp_date: lmpDate || null,
          avg_cycle_length: Number(avgCycle) || 28,
          cycle_regularity: regularity,
          current_week: stage === "pregnancy" && currentWeek ? Number(currentWeek) : null,
          fetus_count: fetusCount,
          expected_delivery_date: edd || null,
          delivery_date: deliveryDate || null,
          delivery_type: deliveryType,
          baby_count: babyCount,
          babies:
            stage === "postpartum"
              ? Array.from({ length: babyCount }).map((_, idx) => ({
                  name: idx === 0 && babyName ? babyName : babyCount > 1 ? `Baby ${idx + 1}` : "Little Star",
                  date_of_birth: deliveryDate || new Date().toISOString().slice(0, 10),
                }))
              : undefined,
        }),
      });
      setLanguage(lang);
      await refreshUser();
      navigate("/app/overview");
    } catch (err: any) {
      setError(err.message || "Could not complete onboarding.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen py-8 px-4 flex flex-col items-center" style={{ backgroundColor: "var(--bg)" }}>
      <div className="w-full max-w-2xl space-y-6">
        <div className="flex items-center justify-between">
          <BrandLogo />
          <span className="text-xs font-semibold px-3 py-1 rounded-full bg-[#e6f7f8] text-[#007c86]">
            Step {step} of 5
          </span>
        </div>

        {/* Progress bar */}
        <div className="h-2 rounded-full bg-[#e4eeee] overflow-hidden">
          <div
            className="h-full transition-all duration-300 rounded-full"
            style={{ width: `${(step / 5) * 100}%`, backgroundColor: "var(--primary)" }}
          />
        </div>

        <div className="card-surface p-6 sm:p-8 space-y-5">
          {error && <div className="p-3 rounded-xl bg-[#fee2e2] text-[#b91c1c] text-xs">{error}</div>}

          {step === 1 && (
            <div className="space-y-4">
              <h1 className="text-xl font-bold">{t("onboarding.sectionPersonal")}</h1>
              <p className="text-xs" style={{ color: "var(--muted)" }}>{t("onboarding.basicSubtitle")}</p>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs font-semibold">Full Name *</label>
                  <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="Priya Lakshmi" />
                </div>
                <div>
                  <label className="text-xs font-semibold">Date of Birth (Optional)</label>
                  <input type="date" value={dob} onChange={(e) => setDob(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                </div>
                <div>
                  <label className="text-xs font-semibold">City / Location</label>
                  <input value={city} onChange={(e) => setCity(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="Chennai" />
                </div>
                <div>
                  <label className="text-xs font-semibold">Preferred Language</label>
                  <select value={lang} onChange={(e) => setLang(e.target.value as "en" | "ta")} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm bg-white" style={{ borderColor: "var(--border)" }}>
                    <option value="en">English</option>
                    <option value="ta">தமிழ் (Tamil)</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <h1 className="text-xl font-bold">{t("onboarding.sectionFood")}</h1>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {["vegetarian", "non_vegetarian", "eggetarian", "vegan"].map((d) => (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setDiet(d)}
                    className={`py-2.5 px-3 rounded-xl border text-xs font-semibold capitalize ${
                      diet === d ? "border-[#00a8b5] bg-[#e6f7f8] text-[#007c86]" : "border-[#e4eeee] text-[#6b8185]"
                    }`}
                  >
                    {d.replace("_", " ")}
                  </button>
                ))}
              </div>
              <div>
                <label className="text-xs font-semibold">Food Allergies (comma separated, optional)</label>
                <input value={allergies} onChange={(e) => setAllergies(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="e.g. peanuts, dairy, shellfish" />
              </div>
              <div>
                <label className="text-xs font-semibold">Strong Food Dislikes (optional)</label>
                <input value={dislikes} onChange={(e) => setDislikes(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="e.g. bitter gourd, mushrooms" />
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <h1 className="text-xl font-bold">{t("onboarding.sectionHealth")}</h1>
              <p className="text-xs" style={{ color: "var(--muted)" }}>{t("onboarding.skipNote")}</p>
              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="text-xs font-semibold">Blood Group</label>
                  <select value={bloodGroup} onChange={(e) => setBloodGroup(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm bg-white" style={{ borderColor: "var(--border)" }}>
                    {BLOOD_GROUPS.map((bg) => <option key={bg} value={bg}>{bg}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-xs font-semibold">Height (cm, optional)</label>
                  <input type="number" value={heightCm} onChange={(e) => setHeightCm(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="158" />
                </div>
                <div>
                  <label className="text-xs font-semibold">Weight (kg, optional)</label>
                  <input type="number" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} placeholder="58" />
                </div>
              </div>
              <div>
                <label className="text-xs font-semibold block mb-2">Previous Medical Conditions (optional)</label>
                <div className="flex flex-wrap gap-2">
                  {CONDITIONS.map((c) => {
                    const active = conditions.includes(c);
                    return (
                      <button
                        type="button"
                        key={c}
                        onClick={() => toggleCondition(c)}
                        className={`px-3 py-1.5 rounded-full border text-xs font-medium inline-flex items-center gap-1 ${
                          active ? "border-[#00a8b5] bg-[#e6f7f8] text-[#007c86]" : "border-[#e4eeee] text-[#6b8185]"
                        }`}
                      >
                        {active && <Check className="w-3 h-3" />} {c}
                      </button>
                    );
                  })}
                </div>
              </div>
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-semibold">Emergency Contact Name (optional)</label>
                  <input value={ecName} onChange={(e) => setEcName(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                </div>
                <div>
                  <label className="text-xs font-semibold">Emergency Contact Phone (optional)</label>
                  <input value={ecPhone} onChange={(e) => setEcPhone(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                </div>
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-4">
              <h1 className="text-xl font-bold">{t("onboarding.stageQuestion")}</h1>
              <div className="grid sm:grid-cols-3 gap-4">
                {[
                  { id: "pre_pregnancy" as const, title: "Before Pregnancy", desc: "Cycle, fertility awareness & wellness", icon: CalendarHeart },
                  { id: "pregnancy" as const, title: "During Pregnancy", desc: "Week-by-week care, symptoms & nutrition", icon: Stethoscope },
                  { id: "postpartum" as const, title: "After Pregnancy", desc: "Mother recovery & newborn care", icon: Baby },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setStage(opt.id)}
                    className={`p-5 rounded-2xl border-2 text-left space-y-2 transition-all ${
                      stage === opt.id ? "border-[#00a8b5] bg-[#f0fbfb]" : "border-[#e4eeee] bg-white hover:border-[#99E1D9]"
                    }`}
                  >
                    <opt.icon className="w-6 h-6" style={{ color: "var(--primary)" }} />
                    <div className="font-bold text-sm">{opt.title}</div>
                    <p className="text-xs" style={{ color: "var(--muted)" }}>{opt.desc}</p>
                  </button>
                ))}
              </div>
            </div>
          )}

          {step === 5 && (
            <div className="space-y-4">
              <h1 className="text-xl font-bold">{t("onboarding.setupTitle")} — {stage.replace("_", " ").toUpperCase()}</h1>
              {stage === "pre_pregnancy" && (
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-semibold">Last Menstrual Period Date</label>
                    <input type="date" value={lmpDate} onChange={(e) => setLmpDate(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Average Cycle Length (days)</label>
                    <input type="number" value={avgCycle} onChange={(e) => setAvgCycle(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="text-xs font-semibold">Cycle Regularity</label>
                    <select value={regularity} onChange={(e) => setRegularity(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm bg-white" style={{ borderColor: "var(--border)" }}>
                      <option value="regular">Regular</option>
                      <option value="somewhat_irregular">Somewhat irregular</option>
                      <option value="irregular">Irregular</option>
                      <option value="unsure">Unsure</option>
                    </select>
                  </div>
                </div>
              )}

              {stage === "pregnancy" && (
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-semibold">Current Pregnancy Week (if known)</label>
                    <input type="number" min={1} max={42} value={currentWeek} onChange={(e) => setCurrentWeek(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Number of Babies</label>
                    <select value={fetusCount} onChange={(e) => setFetusCount(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm bg-white" style={{ borderColor: "var(--border)" }}>
                      <option value="one">One</option>
                      <option value="multiple">Multiple</option>
                      <option value="unsure">Unsure</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Expected Delivery Date (optional)</label>
                    <input type="date" value={edd} onChange={(e) => setEdd(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Last Menstrual Period (optional)</label>
                    <input type="date" value={lmpDate} onChange={(e) => setLmpDate(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                </div>
              )}

              {stage === "postpartum" && (
                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs font-semibold">Baby's Date of Birth</label>
                    <input type="date" value={deliveryDate} onChange={(e) => setDeliveryDate(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Delivery Type</label>
                    <select value={deliveryType} onChange={(e) => setDeliveryType(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm bg-white" style={{ borderColor: "var(--border)" }}>
                      <option value="vaginal">Vaginal</option>
                      <option value="c_section">C-section</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Baby's Name (optional)</label>
                    <input value={babyName} onChange={(e) => setBabyName(e.target.value)} placeholder="e.g. Nila" className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                  <div>
                    <label className="text-xs font-semibold">Number of Babies</label>
                    <input type="number" min={1} max={4} value={babyCount} onChange={(e) => setBabyCount(Number(e.target.value))} className="w-full mt-1 px-3 py-2.5 rounded-xl border text-sm" style={{ borderColor: "var(--border)" }} />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Nav Buttons */}
          <div className="flex items-center justify-between pt-4 border-t" style={{ borderColor: "var(--border)" }}>
            <button
              type="button"
              disabled={step === 1}
              onClick={() => setStep((s) => Math.max(1, s - 1))}
              className="btn-outline px-4 py-2.5 text-sm inline-flex items-center gap-1.5 disabled:opacity-40"
            >
              <ArrowLeft className="w-4 h-4" /> {t("onboarding.back")}
            </button>
            {step < 5 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                className="btn-primary px-5 py-2.5 text-sm inline-flex items-center gap-1.5"
              >
                {t("onboarding.next")} <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={handleFinish}
                className="btn-accent px-6 py-2.5 text-sm"
              >
                {saving ? t("common.loading") : t("onboarding.finish")}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
