"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Report {
  candidate: {
    name: string;
    email: string;
    parsed_skills: string[];
    screening_score: number;
    interview_score: number;
    final_score: number;
    status: string;
  };
  interview: {
    transcript: { role: string; text: string; timestamp: number }[];
    started_at: string;
    ended_at: string;
  } | null;
  score: {
    question_scores: { question: string; answer: string; score: number; rubric_notes: string }[];
    communication_score: number;
    depth_score: number;
    culture_fit_score: number;
    strengths: string[];
    weaknesses: string[];
    recommendation: string;
  } | null;
  video_urls: string[];
}

function ScoreBar({ score, max = 100 }: { score: number; max?: number }) {
  const pct = (score / max) * 100;
  return (
    <div className="w-full bg-white/10 rounded-full h-2">
      <div
        className="h-2 rounded-full bg-indigo-500 transition-all"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export default function CandidateReportPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<"overview" | "transcript" | "video">("overview");

  useEffect(() => {
    fetch(`${API}/candidates/${id}/report`)
      .then((r) => r.json())
      .then((data) => {
        setReport(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!report) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center text-gray-500">
        Report not found.
      </div>
    );
  }

  const { candidate, interview, score, video_urls } = report;

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <nav className="border-b border-white/10 px-8 py-4">
        <span className="font-bold text-xl text-indigo-400">Kaliber</span>
      </nav>

      <div className="max-w-5xl mx-auto px-8 py-10">
        {/* Header */}
        <div className="flex items-start gap-6 mb-10">
          <div className="w-16 h-16 rounded-2xl bg-indigo-500/30 flex items-center justify-center text-indigo-300 text-2xl font-bold">
            {candidate.name?.[0]?.toUpperCase() || "?"}
          </div>
          <div className="flex-1">
            <h1 className="text-3xl font-bold">{candidate.name || "Unknown Candidate"}</h1>
            <p className="text-gray-400">{candidate.email}</p>
            <div className="flex flex-wrap gap-2 mt-3">
              {candidate.parsed_skills.slice(0, 6).map((s) => (
                <span key={s} className="text-xs px-2.5 py-1 bg-indigo-500/20 text-indigo-300 rounded-full">
                  {s}
                </span>
              ))}
            </div>
          </div>
          <div className="text-right">
            <p className="text-5xl font-bold text-indigo-400">{candidate.final_score.toFixed(0)}</p>
            <p className="text-gray-500 text-sm mt-1">Final Score / 100</p>
          </div>
        </div>

        {/* Score cards */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          {[
            { label: "Resume Score (40%)", value: candidate.screening_score, max: 100 },
            { label: "Interview Score (60%)", value: candidate.interview_score, max: 100 },
            { label: "Final Composite", value: candidate.final_score, max: 100 },
          ].map(({ label, value, max }) => (
            <div key={label} className="bg-white/5 border border-white/10 rounded-2xl p-5">
              <p className="text-sm text-gray-400 mb-2">{label}</p>
              <p className="text-3xl font-bold mb-3">{value.toFixed(1)}</p>
              <ScoreBar score={value} max={max} />
            </div>
          ))}
        </div>

        {/* Trait scores */}
        {score && (
          <div className="bg-white/5 border border-white/10 rounded-2xl p-6 mb-8">
            <h2 className="font-semibold mb-5">Trait Analysis</h2>
            <div className="grid grid-cols-3 gap-6">
              {[
                { label: "Communication", value: score.communication_score },
                { label: "Technical Depth", value: score.depth_score },
                { label: "Culture Fit", value: score.culture_fit_score },
              ].map(({ label, value }) => (
                <div key={label}>
                  <div className="flex justify-between text-sm mb-2">
                    <span className="text-gray-400">{label}</span>
                    <span className="font-medium">{value.toFixed(1)}/10</span>
                  </div>
                  <ScoreBar score={value} max={10} />
                </div>
              ))}
            </div>

            {score.recommendation && (
              <div className="mt-6 p-4 bg-indigo-500/10 border border-indigo-500/20 rounded-xl">
                <p className="text-sm text-indigo-300">{score.recommendation}</p>
              </div>
            )}

            <div className="grid grid-cols-2 gap-4 mt-4">
              {score.strengths.length > 0 && (
                <div>
                  <p className="text-xs text-green-400 mb-2">Strengths</p>
                  <ul className="space-y-1">
                    {score.strengths.map((s) => (
                      <li key={s} className="text-sm text-gray-300 flex gap-2">
                        <span className="text-green-400">✓</span> {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {score.weaknesses.length > 0 && (
                <div>
                  <p className="text-xs text-yellow-400 mb-2">Areas to Explore</p>
                  <ul className="space-y-1">
                    {score.weaknesses.map((w) => (
                      <li key={w} className="text-sm text-gray-300 flex gap-2">
                        <span className="text-yellow-400">△</span> {w}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-1 mb-6 bg-white/5 p-1 rounded-xl w-fit">
          {(["overview", "transcript", "video"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-5 py-2 rounded-lg text-sm font-medium capitalize transition-all ${
                tab === t ? "bg-indigo-500 text-white" : "text-gray-400 hover:text-white"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {tab === "overview" && score && (
          <div className="space-y-4">
            {score.question_scores.map((qs, i) => (
              <div key={i} className="bg-white/5 border border-white/10 rounded-2xl p-5">
                <div className="flex justify-between mb-3">
                  <p className="text-sm font-medium text-gray-300">{qs.question}</p>
                  <span className={`text-lg font-bold ${qs.score >= 7 ? "text-green-400" : qs.score >= 5 ? "text-yellow-400" : "text-red-400"}`}>
                    {qs.score}/10
                  </span>
                </div>
                <p className="text-sm text-gray-400 mb-2">{qs.answer}</p>
                <p className="text-xs text-gray-500 italic">{qs.rubric_notes}</p>
              </div>
            ))}
          </div>
        )}

        {tab === "transcript" && interview?.transcript && (
          <div className="space-y-3">
            {interview.transcript.map((turn, i) => (
              <div
                key={i}
                className={`flex gap-3 ${turn.role === "ai" ? "" : "flex-row-reverse"}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${turn.role === "ai" ? "bg-indigo-500/30 text-indigo-300" : "bg-white/10 text-gray-300"}`}>
                  {turn.role === "ai" ? "AI" : "C"}
                </div>
                <div className={`max-w-2xl px-4 py-3 rounded-2xl text-sm ${turn.role === "ai" ? "bg-indigo-500/10 border border-indigo-500/20 text-white" : "bg-white/5 border border-white/10 text-gray-300"}`}>
                  {turn.text}
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === "video" && (
          <div className="grid grid-cols-2 gap-4">
            {video_urls.length === 0 ? (
              <p className="text-gray-500 col-span-2 text-center py-12">No video clips available.</p>
            ) : (
              video_urls.map((url, i) => (
                <video key={i} src={url} controls className="w-full rounded-xl border border-white/10" />
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
}
