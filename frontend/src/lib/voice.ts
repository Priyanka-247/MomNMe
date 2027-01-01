// Browser Web Speech API wrapper for Tamil (ta-IN) and English (en-IN) STT & TTS.
// Always requires user review before saving transcribed speech as a medical record.

export function isSpeechRecognitionSupported(): boolean {
  return typeof window !== "undefined" && ("SpeechRecognition" in window || "webkitSpeechRecognition" in window);
}

export function startVoiceCapture(
  language: "en" | "ta",
  onResult: (transcript: string) => void,
  onError: (msg: string) => void
): () => void {
  const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  if (!SR) {
    onError("Voice recognition is not supported in this browser. Try Chrome or Edge.");
    return () => {};
  }
  const recognition = new SR();
  recognition.lang = language === "ta" ? "ta-IN" : "en-IN";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onresult = (event: any) => {
    const text = event.results?.[0]?.[0]?.transcript || "";
    onResult(text);
  };
  recognition.onerror = (event: any) => {
    onError(event.error || "Voice capture error");
  };
  recognition.start();
  return () => {
    try {
      recognition.stop();
    } catch {
      // ignore
    }
  };
}

export function speakText(text: string, language: "en" | "ta") {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const clean = text.replace(/[*_`#]/g, "").slice(0, 600);
  const utt = new SpeechSynthesisUtterance(clean);
  utt.lang = language === "ta" ? "ta-IN" : "en-IN";
  utt.rate = 0.96;
  window.speechSynthesis.speak(utt);
}

export function stopSpeaking() {
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}
