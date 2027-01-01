import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { Mic, MicOff, Send, Sparkles, Volume2, VolumeX, ShieldAlert } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { speakText, startVoiceCapture, stopSpeaking } from "../../lib/voice";

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  tool_calls?: { tool: string }[];
  safety_flags?: string[];
  engine?: string;
}

function renderFormattedText(text: string) {
  return text.split("\n").map((line, lineIdx) => {
    const tokens = line.split(/(\*\*[^*]+\*\*|_[^_]+_|`[^`]+`)/g);
    return (
      <p key={lineIdx} className={lineIdx > 0 ? "mt-1.5" : ""}>
        {tokens.map((tok, i) => {
          if (tok.startsWith("**") && tok.endsWith("**")) {
            return <strong key={i}>{tok.slice(2, -2)}</strong>;
          }
          if (tok.startsWith("_") && tok.endsWith("_")) {
            return (
              <em key={i} className="text-xs opacity-80">
                {tok.slice(1, -1)}
              </em>
            );
          }
          if (tok.startsWith("`") && tok.endsWith("`")) {
            return (
              <code key={i} className="px-1.5 py-0.5 rounded bg-white/80 border border-[#e4eeee] text-[11px] font-mono">
                {tok.slice(1, -1)}
              </code>
            );
          }
          return <React.Fragment key={i}>{tok}</React.Fragment>;
        })}
      </p>
    );
  });
}

export default function AIAssistantPage() {
  const { i18n } = useTranslation();
  const isTa = i18n.language === "ta";
  const lang: "en" | "ta" = isTa ? "ta" : "en";

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([]);

  const welcomeMessage = isTa
    ? "வணக்கம்! நான் MomNMe! AI உதவியாளர். உங்கள் நிலை, இந்திய உணவுகள், அறிகுறிகள், சந்திப்புகள் அல்லது பதிவேற்றிய மருத்துவ ஆவணங்கள் பற்றி தமிழில் அல்லது ஆங்கிலத்தில் கேளுங்கள்."
    : "Hello! I am your stage-aware MomNMe! Assistant. Ask me about Indian foods, symptoms, upcoming appointments, baby care, or your uploaded medical records in English or Tamil.";

  const sendMessage = async (textOverride?: string) => {
    const content = (textOverride ?? input).trim();
    if (!content || sending) return;
    setMessages((prev) => [...prev, { role: "user", content }]);
    setInput("");
    setSending(true);
    try {
      const res = await apiFetch<any>("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: content,
          conversation_id: conversationId,
          language: lang,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          tool_calls: res.tool_calls || [],
          safety_flags: res.safety_flags || [],
          engine: res.engine,
        },
      ]);
    } catch (e: any) {
      setMessages((prev) => [...prev, { role: "assistant", content: `Error: ${e.message}` }]);
    } finally {
      setSending(false);
    }
  };

  const toggleVoice = () => {
    if (listening) {
      setListening(false);
      return;
    }
    setListening(true);
    startVoiceCapture(
      lang,
      (transcript) => {
        setInput(transcript);
        setListening(false);
      },
      () => setListening(false)
    );
  };

  const quickPrompts = isTa
    ? [
        "கர்ப்ப காலத்தில் பப்பாளி சாப்பிடலாமா?",
        "என் அடுத்த மருத்துவ சந்திப்பு எப்போது?",
        "இரும்புச்சத்து நிறைந்த தமிழ் உணவுகள் எவை?",
        "என் பதிவேற்றிய மருத்துவ ஆவணங்களைச் சுருக்கவும்.",
      ]
    : [
        "Can I eat papaya during pregnancy?",
        "What is my next appointment and follow-up status?",
        "Which iron-rich Tamil foods fit my diet?",
        "Summarize my latest uploaded medical documents.",
      ];

  const allMessages: ChatMsg[] = [{ role: "assistant", content: welcomeMessage }, ...messages];

  return (
    <div className="space-y-4 flex flex-col" style={{ minHeight: "calc(100vh - 10rem)" }}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-[#00a8b5]" />{" "}
            {isTa ? "நிலை சார்ந்த AI உதவியாளர்" : "Stage-Aware AI Assistant"}
          </h1>
          <p className="text-xs mt-0.5" style={{ color: "var(--muted)" }}>
            {isTa
              ? "உங்கள் அங்கீகரிக்கப்பட்ட பதிவுகளை மட்டுமே பயன்படுத்துகிறது · எச்சரிக்கை விதிகளை மாற்றாது"
              : "Gemini Orchestrator · Uses only your authorized context · Never overrides deterministic warning rules"}
          </p>
        </div>
        <button onClick={() => stopSpeaking()} className="btn-outline px-3 py-1.5 text-xs inline-flex items-center gap-1.5">
          <VolumeX className="w-3.5 h-3.5" /> {isTa ? "ஒலியை நிறுத்து" : "Stop Audio"}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {quickPrompts.map((p) => (
          <button
            key={p}
            onClick={() => sendMessage(p)}
            className="px-3 py-1.5 rounded-full text-xs bg-white border hover:border-[#00a8b5] transition-colors"
            style={{ borderColor: "var(--border)" }}
          >
            {p}
          </button>
        ))}
      </div>

      <div className="card-surface p-4 sm:p-6 flex-1 space-y-4 overflow-y-auto max-h-[56vh]">
        {allMessages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-sm space-y-2 ${
                m.role === "user" ? "text-white" : "bg-[#f0fbfb] border border-[#d6eeee] text-[#0f2c33]"
              }`}
              style={m.role === "user" ? { backgroundColor: "var(--primary)" } : undefined}
            >
              {(m.safety_flags || []).length > 0 && (
                <div className="flex items-center gap-1.5 text-[11px] font-bold text-[#dc2626] bg-[#fee2e2] px-2.5 py-1 rounded-lg">
                  <ShieldAlert className="w-3.5 h-3.5" /> Safety Rule Triggered: {m.safety_flags!.join(", ")}
                </div>
              )}
              <div className="leading-relaxed">{renderFormattedText(m.content)}</div>
              {m.role === "assistant" && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                  <div className="flex flex-wrap gap-1">
                    {(m.tool_calls || []).slice(0, 4).map((tc, idx) => (
                      <span key={idx} className="text-[10px] px-2 py-0.5 rounded-full bg-white border border-[#e4eeee] text-[#6b8185]">
                        {tc.tool}
                      </span>
                    ))}
                  </div>
                  <button
                    onClick={() => speakText(m.content, lang)}
                    className="text-[11px] text-[#00a8b5] inline-flex items-center gap-1 hover:underline"
                    title="Read aloud"
                  >
                    <Volume2 className="w-3.5 h-3.5" /> {isTa ? "கேளுங்கள்" : "Listen"}
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
        {sending && (
          <div className="text-xs text-[#6b8185] animate-pulse">
            {isTa ? "உங்கள் பதிவுகள் மற்றும் பாதுகாப்பு விதிகள் சரிபார்க்கப்படுகின்றன..." : "Checking authorized records & safety rules..."}
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        className="flex gap-2"
      >
        <button
          type="button"
          onClick={toggleVoice}
          className={`btn-outline px-3.5 ${listening ? "border-[#dc2626] bg-[#fee2e2]" : ""}`}
          title={isTa ? "தமிழில் அல்லது ஆங்கிலத்தில் பேசவும்" : "Speak in Tamil or English (review before sending)"}
        >
          {listening ? <MicOff className="w-4 h-4 text-[#dc2626]" /> : <Mic className="w-4 h-4 text-[#00a8b5]" />}
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={isTa ? "தமிழில் அல்லது ஆங்கிலத்தில் கேளுங்கள்..." : "Type or speak your question (review before sending)..."}
          className="flex-1 px-4 py-3 rounded-xl border bg-white text-sm"
          style={{ borderColor: "var(--border)" }}
        />
        <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-5 py-3 text-sm inline-flex items-center gap-1.5">
          <Send className="w-4 h-4" /> {isTa ? "அனுப்பு" : "Send"}
        </button>
      </form>
    </div>
  );
}
