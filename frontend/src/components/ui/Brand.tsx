import React from "react";
import { useTranslation } from "react-i18next";

export function BrandLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div
        className="w-9 h-9 rounded-xl flex items-center justify-center text-white font-bold text-lg shadow-sm"
        style={{ background: "var(--primary)" }}
      >
        M
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className="font-bold text-lg tracking-tight" style={{ color: "var(--ink)" }}>
            Mom<span style={{ color: "var(--primary)" }}>N</span>Me<span style={{ color: "var(--accent)" }}>!</span>
          </div>
          <div className="text-[10px] font-medium" style={{ color: "var(--muted)" }}>
            Every Stage. Every Mother.
          </div>
        </div>
      )}
    </div>
  );
}

export function SeverityBadge({ level }: { level: string }) {
  const map: Record<string, { bg: string; text: string; label: string }> = {
    urgent: { bg: "#fee2e2", text: "#b91c1c", label: "Urgent Attention" },
    contact_professional: { bg: "#fef3c7", text: "#b45309", label: "Contact Doctor" },
    monitor: { bg: "#e0f2fe", text: "#0369a1", label: "Monitor" },
    informational: { bg: "#dcfce7", text: "#15803d", label: "Informational" },
    completed: { bg: "#dcfce7", text: "#15803d", label: "Completed" },
    missed: { bg: "#fee2e2", text: "#b91c1c", label: "Missed" },
    upcoming: { bg: "#e6f7f8", text: "#007c86", label: "Upcoming" },
    rescheduled: { bg: "#fef3c7", text: "#b45309", label: "Rescheduled" },
    planned: { bg: "#f1f5f9", text: "#475569", label: "Planned" },
    pending: { bg: "#fef3c7", text: "#b45309", label: "Pending" },
    uploaded: { bg: "#dcfce7", text: "#15803d", label: "Uploaded" },
    missing: { bg: "#fee2e2", text: "#b91c1c", label: "Missing" },
    approved: { bg: "#dcfce7", text: "#15803d", label: "Approved" },
  };
  const s = map[level] || { bg: "#f1f5f9", text: "#475569", label: level.replace(/_/g, " ") };
  return (
    <span
      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize whitespace-nowrap"
      style={{ backgroundColor: s.bg, color: s.text }}
    >
      {s.label}
    </span>
  );
}

export function StagePill({ stage }: { stage: string }) {
  const { i18n } = useTranslation();
  const isTa = i18n.language === "ta";
  const labels: Record<string, string> = isTa
    ? {
        pre_pregnancy: "கர்ப்பத்திற்கு முன்",
        pregnancy: "கர்ப்ப காலம்",
        postpartum: "பிரசவத்திற்குப் பின்",
      }
    : {
        pre_pregnancy: "Before Pregnancy",
        pregnancy: "During Pregnancy",
        postpartum: "After Pregnancy",
      };
  return (
    <span
      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold"
      style={{ backgroundColor: "rgba(153, 225, 217, 0.35)", color: "var(--ink)" }}
    >
      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: "var(--primary)" }} />
      {labels[stage] || stage}
    </span>
  );
}
