"use client";

import { useState, useEffect } from "react";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Job {
  id: string;
  title: string;
  required_skills: string[];
  is_active: boolean;
  created_at: string;
}

export default function DashboardPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API}/jobs/`)
      .then((r) => r.json())
      .then((data) => {
        setJobs(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Navbar */}
      <nav className="border-b border-white/10 px-8 py-4 flex items-center justify-between">
        <span className="font-bold text-xl text-indigo-400">Kaliber</span>
        <Link
          href="/dashboard/jobs/new"
          className="px-5 py-2 bg-indigo-500 hover:bg-indigo-600 rounded-lg text-sm font-medium transition-all"
        >
          + Post Job
        </Link>
      </nav>

      <div className="max-w-6xl mx-auto px-8 py-12">
        <h1 className="text-3xl font-bold mb-2">Dashboard</h1>
        <p className="text-gray-400 mb-8">All active job postings</p>

        {loading ? (
          <div className="grid grid-cols-3 gap-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-40 rounded-xl bg-white/5 animate-pulse" />
            ))}
          </div>
        ) : jobs.length === 0 ? (
          <div className="text-center py-24 border border-dashed border-white/10 rounded-2xl">
            <p className="text-gray-500 mb-4">No jobs yet</p>
            <Link href="/dashboard/jobs/new" className="text-indigo-400 underline">
              Create your first job →
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {jobs.map((job) => (
              <Link
                key={job.id}
                href={`/dashboard/jobs/${job.id}`}
                className="group p-6 rounded-2xl bg-white/5 border border-white/10 hover:border-indigo-500/50 hover:bg-white/8 transition-all"
              >
                <h2 className="text-lg font-semibold mb-3 group-hover:text-indigo-400 transition-colors">
                  {job.title}
                </h2>
                <div className="flex flex-wrap gap-2 mb-4">
                  {job.required_skills.slice(0, 4).map((s) => (
                    <span
                      key={s}
                      className="text-xs px-2 py-0.5 bg-indigo-500/20 text-indigo-300 rounded-full"
                    >
                      {s}
                    </span>
                  ))}
                  {job.required_skills.length > 4 && (
                    <span className="text-xs px-2 py-0.5 bg-white/10 text-gray-400 rounded-full">
                      +{job.required_skills.length - 4}
                    </span>
                  )}
                </div>
                <p className="text-gray-500 text-xs">
                  Created {new Date(job.created_at).toLocaleDateString()}
                </p>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
