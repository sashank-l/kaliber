"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Candidate {
  id: string;
  name: string;
  email: string;
  resume_filename: string;
  parsed_skills: string[];
  screening_score: number;
  final_score: number;
  status: string;
}

const STATUS_COLORS: Record<string, string> = {
  pending: "bg-gray-500/20 text-gray-400",
  screening: "bg-yellow-500/20 text-yellow-400",
  shortlisted: "bg-blue-500/20 text-blue-400",
  invited: "bg-indigo-500/20 text-indigo-400",
  interviewed: "bg-purple-500/20 text-purple-400",
  evaluated: "bg-green-500/20 text-green-400",
  rejected: "bg-red-500/20 text-red-400",
};

export default function JobCandidatesPage() {
  const { id } = useParams<{ id: string }>();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [screening, setScreening] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  useEffect(() => {
    fetch(`${API}/jobs/${id}/candidates`)
      .then((r) => r.json())
      .then((data) => {
        setCandidates(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [id]);

  const triggerScreening = async () => {
    setScreening(true);
    await fetch(`${API}/jobs/${id}/screen`, { method: "POST" });
    setTimeout(() => {
      setScreening(false);
      window.location.reload();
    }, 2000);
  };

  const shortlistSelected = async () => {
    await fetch(`${API}/jobs/${id}/shortlist`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ candidate_ids: [...selected] }),
    });
    alert("Interview invites sent!");
  };

  const toggle = (id: string) => {
    const next = new Set(selected);
    next.has(id) ? next.delete(id) : next.add(id);
    setSelected(next);
  };

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <nav className="border-b border-white/10 px-8 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link href="/dashboard" className="text-gray-500 hover:text-white transition-colors">Dashboard</Link>
          <span className="text-gray-600">/</span>
          <span className="text-white">Candidates</span>
        </div>
        <div className="flex gap-3">
          {selected.size > 0 && (
            <button
              onClick={shortlistSelected}
              className="px-5 py-2 bg-green-500 hover:bg-green-600 rounded-lg text-sm font-medium transition-all"
            >
              Invite {selected.size} to Interview
            </button>
          )}
          <button
            onClick={triggerScreening}
            disabled={screening}
            className="px-5 py-2 bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 rounded-lg text-sm font-medium transition-all"
          >
            {screening ? "Screening..." : "Run AI Screening"}
          </button>
          <Link
            href={`/dashboard/jobs/${id}/upload`}
            className="px-5 py-2 bg-white/5 border border-white/10 hover:bg-white/10 rounded-lg text-sm font-medium transition-all"
          >
            + Upload Resumes
          </Link>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-8 py-10">
        <h1 className="text-2xl font-bold mb-8">
          Candidates
          <span className="ml-3 text-base text-gray-500 font-normal">{candidates.length} total</span>
        </h1>

        {loading ? (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-20 rounded-xl bg-white/5 animate-pulse" />
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            {candidates.map((c, i) => (
              <div
                key={c.id}
                className={`flex items-center gap-4 p-5 rounded-xl border transition-all cursor-pointer ${
                  selected.has(c.id)
                    ? "bg-indigo-500/10 border-indigo-500/40"
                    : "bg-white/5 border-white/10 hover:border-white/20"
                }`}
                onClick={() => toggle(c.id)}
              >
                {/* Rank */}
                <span className="text-2xl font-bold text-gray-600 w-8 text-center">
                  {i + 1}
                </span>

                {/* Avatar */}
                <div className="w-10 h-10 rounded-full bg-indigo-500/30 flex items-center justify-center text-indigo-300 font-bold flex-shrink-0">
                  {c.name ? c.name[0].toUpperCase() : "?"}
                </div>

                {/* Info */}
                <div className="flex-1 min-w-0">
                  <p className="font-medium">{c.name || c.resume_filename}</p>
                  <p className="text-gray-500 text-sm">{c.email}</p>
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {c.parsed_skills.slice(0, 5).map((s) => (
                      <span key={s} className="text-xs px-2 py-0.5 bg-white/10 text-gray-400 rounded-full">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Scores */}
                <div className="text-right flex-shrink-0">
                  <div className="flex items-center gap-6">
                    <div>
                      <p className="text-xs text-gray-500">Screen</p>
                      <p className="font-bold text-lg">{c.screening_score.toFixed(0)}</p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">Final</p>
                      <p className="font-bold text-lg text-indigo-400">{c.final_score.toFixed(0)}</p>
                    </div>
                  </div>
                </div>

                {/* Status */}
                <span className={`text-xs px-3 py-1 rounded-full font-medium flex-shrink-0 ${STATUS_COLORS[c.status] || ""}`}>
                  {c.status}
                </span>

                {/* Report link */}
                <Link
                  href={`/dashboard/candidates/${c.id}`}
                  onClick={(e) => e.stopPropagation()}
                  className="text-gray-500 hover:text-indigo-400 text-sm transition-colors flex-shrink-0"
                >
                  Report →
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
