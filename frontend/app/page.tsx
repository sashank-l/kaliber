import Link from "next/link";

export default function HomePage() {
  return (
    <main className="min-h-screen bg-gray-950 flex flex-col items-center justify-center text-center px-6">
      <div className="max-w-3xl">
        <div className="inline-flex items-center gap-2 bg-indigo-500/10 border border-indigo-500/30 text-indigo-400 text-sm px-4 py-1.5 rounded-full mb-8">
          ✦ AI-Powered Hiring
        </div>
        <h1 className="text-6xl font-bold text-white mb-6 leading-tight">
          Hire faster with <span className="text-indigo-400">Kaliber</span>
        </h1>
        <p className="text-xl text-gray-400 mb-12 max-w-xl mx-auto">
          From resume upload to ranked shortlist in minutes. Claude parses, screens, and interviews your candidates — automatically.
        </p>
        <div className="flex gap-4 justify-center">
          <Link
            href="/dashboard"
            className="px-8 py-4 bg-indigo-500 hover:bg-indigo-600 text-white rounded-xl font-semibold text-lg transition-all"
          >
            Open Dashboard →
          </Link>
          <Link
            href="/dashboard/jobs/new"
            className="px-8 py-4 bg-white/5 hover:bg-white/10 border border-white/10 text-white rounded-xl font-semibold text-lg transition-all"
          >
            Post a Job
          </Link>
        </div>
      </div>

      {/* Stat bar */}
      <div className="grid grid-cols-3 gap-12 mt-24 text-center">
        {[
          { stat: "15 min", label: "AI interview length" },
          { stat: "40/60", label: "Resume / Interview weight" },
          { stat: "Top 5", label: "Candidates shortlisted" },
        ].map(({ stat, label }) => (
          <div key={label}>
            <p className="text-4xl font-bold text-indigo-400">{stat}</p>
            <p className="text-gray-500 mt-1 text-sm">{label}</p>
          </div>
        ))}
      </div>
    </main>
  );
}
