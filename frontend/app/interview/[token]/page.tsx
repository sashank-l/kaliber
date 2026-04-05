"use client";

/**
 * AI Interview Page — Phase 3
 *
 * Flow:
 * 1. getUserMedia (camera + mic)
 * 2. Connect WebSocket to /ws/interview/{token}
 * 3. Receive JSON { type: "question", text } → display + play TTS audio
 * 4. MediaRecorder records video → 5s chunks → send as binary WS frames
 * 5. Deepgram browser SDK streams mic audio → on transcript event → send { type: "transcript", text } to WS
 * 6. On { type: "session_end" } → show completion screen
 */

import { useEffect, useRef, useState, useCallback } from "react";
import { useParams } from "next/navigation";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";
const DEEPGRAM_KEY = process.env.NEXT_PUBLIC_DEEPGRAM_KEY || "";

type Phase = "INTRO" | "QUESTIONING" | "CLOSING" | "DONE";

export default function InterviewPage() {
  const { token } = useParams<{ token: string }>();

  const videoRef = useRef<HTMLVideoElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const deepgramRef = useRef<WebSocket | null>(null);

  const [phase, setPhase] = useState<Phase>("INTRO");
  const [question, setQuestion] = useState("Connecting...");
  const [transcript, setTranscript] = useState<string[]>([]);
  const [elapsed, setElapsed] = useState(0);
  const [hasPermission, setHasPermission] = useState(false);
  const [error, setError] = useState("");

  // Timer
  useEffect(() => {
    if (phase === "DONE") return;
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, [phase]);

  const formatTime = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  const timeLeft = Math.max(0, 900 - elapsed);

  // Play TTS audio bytes from WebSocket binary frames
  const playAudio = useCallback(async (data: ArrayBuffer) => {
    const ctx = audioContextRef.current || (audioContextRef.current = new AudioContext());
    const buffer = await ctx.decodeAudioData(data);
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);
    source.start();
  }, []);

  // Connect Deepgram browser STT
  const connectDeepgram = useCallback((stream: MediaStream) => {
    const dg = new WebSocket(
      `wss://api.deepgram.com/v1/listen?model=nova-2&language=en&punctuate=true&interim_results=false`,
      ["token", DEEPGRAM_KEY]
    );

    dg.onopen = () => {
      // Stream mic audio to Deepgram
      const audioCtx = new AudioContext();
      const source = audioCtx.createMediaStreamSource(stream);
      const processor = audioCtx.createScriptProcessor(4096, 1, 1);
      source.connect(processor);
      processor.connect(audioCtx.destination);
      processor.onaudioprocess = (e) => {
        if (dg.readyState === WebSocket.OPEN) {
          // Convert Float32 → Int16
          const input = e.inputBuffer.getChannelData(0);
          const buf = new Int16Array(input.length);
          for (let i = 0; i < input.length; i++) {
            buf[i] = Math.max(-32768, Math.min(32767, input[i] * 32768));
          }
          dg.send(buf.buffer);
        }
      };
    };

    dg.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        const text: string = data?.channel?.alternatives?.[0]?.transcript;
        if (text && data.is_final) {
          setTranscript((prev) => [...prev, text]);
          // Forward to interview WS
          wsRef.current?.send(JSON.stringify({ type: "transcript", text }));
        }
      } catch {
        /* ignore */
      }
    };

    deepgramRef.current = dg;
  }, []);

  // Start media + WebSocket
  const startInterview = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setHasPermission(true);

      // Record video in 5s chunks
      const recorder = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp9" });
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(e.data);
        }
      };
      recorder.start(5000);
      mediaRecorderRef.current = recorder;

      // Connect STT
      connectDeepgram(stream);

      // Connect interview WS
      const ws = new WebSocket(`${WS_BASE}/ws/interview/${token}`);

      ws.onmessage = async (e) => {
        if (e.data instanceof Blob) {
          // TTS audio — strip "AUDIO:" prefix bytes
          const buf = await e.data.arrayBuffer();
          const view = new Uint8Array(buf);
          const prefix = new TextEncoder().encode("AUDIO:");
          const audioData = buf.slice(prefix.length);
          try {
            await playAudio(audioData);
          } catch {
            /* ignore decode errors */
          }
          return;
        }

        try {
          const event = JSON.parse(e.data);
          if (event.type === "question") {
            setQuestion(event.text);
            setPhase(event.phase || "QUESTIONING");
          } else if (event.type === "session_end") {
            setPhase("DONE");
            recorder.stop();
            stream.getTracks().forEach((t) => t.stop());
            deepgramRef.current?.close();
          }
        } catch {
          /* ignore */
        }
      };

      ws.onerror = () => setError("Connection lost. Please refresh.");
      wsRef.current = ws;
    } catch (err: unknown) {
      setError("Camera/mic access denied. Please allow permissions and refresh.");
    }
  }, [token, connectDeepgram, playAudio]);

  if (phase === "DONE") {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center text-white">
        <div className="text-center max-w-md">
          <div className="text-6xl mb-6">✓</div>
          <h1 className="text-3xl font-bold mb-4">Interview Complete</h1>
          <p className="text-gray-400">
            Thank you for your time. Our team will review your responses and be in touch soon.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-950 text-white flex flex-col">
      {/* Header */}
      <div className="border-b border-white/10 px-8 py-4 flex items-center justify-between">
        <span className="font-bold text-indigo-400">Kaliber Interview</span>
        <div className={`font-mono text-lg font-bold ${timeLeft < 120 ? "text-red-400" : "text-white"}`}>
          {formatTime(timeLeft)}
        </div>
      </div>

      {!hasPermission ? (
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center max-w-md">
            <div className="text-5xl mb-6">🎥</div>
            <h1 className="text-2xl font-bold mb-4">Ready to begin?</h1>
            <p className="text-gray-400 mb-8">
              This is a 15-minute AI interview. Your video and audio will be recorded. Please ensure you are in a quiet space.
            </p>
            {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}
            <button
              onClick={startInterview}
              className="px-8 py-4 bg-indigo-500 hover:bg-indigo-600 rounded-xl font-semibold text-lg transition-all"
            >
              Start Interview
            </button>
          </div>
        </div>
      ) : (
        <div className="flex-1 grid grid-cols-3 gap-0">
          {/* Video feed */}
          <div className="col-span-2 relative bg-black">
            <video
              ref={videoRef}
              autoPlay
              muted
              playsInline
              className="w-full h-full object-cover"
            />
            <div className="absolute top-4 left-4 flex items-center gap-2 bg-red-500/80 text-white text-xs px-3 py-1 rounded-full">
              <span className="w-2 h-2 bg-white rounded-full animate-pulse" />
              REC
            </div>
            <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-6">
              <p className="text-xs text-gray-400 uppercase tracking-wider mb-2">Phase: {phase}</p>
            </div>
          </div>

          {/* Right panel */}
          <div className="flex flex-col border-l border-white/10 p-6 overflow-y-auto">
            {/* AI question */}
            <div className="mb-6">
              <p className="text-xs text-indigo-400 uppercase tracking-wider mb-3">AI is asking…</p>
              <div className="bg-indigo-500/10 border border-indigo-500/20 rounded-2xl p-5">
                <p className="text-white leading-relaxed">{question}</p>
              </div>
            </div>

            {/* Live transcript */}
            <div>
              <p className="text-xs text-gray-500 uppercase tracking-wider mb-3">Your responses</p>
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {transcript.length === 0 ? (
                  <p className="text-gray-600 text-sm italic">Your speech will appear here…</p>
                ) : (
                  transcript.slice(-8).map((t, i) => (
                    <div key={i} className="text-sm text-gray-300 bg-white/5 rounded-xl px-4 py-3">
                      {t}
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* End session */}
            <button
              onClick={() => {
                wsRef.current?.send(JSON.stringify({ type: "close_session" }));
                setPhase("DONE");
              }}
              className="mt-auto pt-6 text-gray-600 hover:text-red-400 text-sm transition-colors"
            >
              End session early
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
