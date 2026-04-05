"use client";

import { useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function UploadPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [done, setDone] = useState(false);

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    const dropped = Array.from(e.dataTransfer.files).filter((f) =>
      ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"].includes(f.type)
    );
    setFiles((prev) => [...prev, ...dropped]);
  }, []);

  const onFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) setFiles((prev) => [...prev, ...Array.from(e.target.files!)]);
  };

  const handleUpload = async () => {
    if (!files.length) return;
    setUploading(true);

    const form = new FormData();
    files.forEach((f) => form.append("files", f));

    try {
      await fetch(`${API}/jobs/${id}/resumes`, { method: "POST", body: form });
      setDone(true);
      setTimeout(() => router.push(`/dashboard/jobs/${id}`), 1500);
    } catch {
      alert("Upload failed. Please retry.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-950 text-white flex flex-col items-center justify-center px-6">
      <div className="w-full max-w-xl">
        <h1 className="text-3xl font-bold mb-2">Upload Resumes</h1>
        <p className="text-gray-400 mb-8">PDF or DOCX files. Claude will parse them automatically.</p>

        {/* Drop zone */}
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={onDrop}
          className="border-2 border-dashed border-white/20 hover:border-indigo-500 rounded-2xl p-12 text-center transition-colors cursor-pointer"
          onClick={() => document.getElementById("file-input")?.click()}
        >
          <input
            id="file-input"
            type="file"
            multiple
            accept=".pdf,.docx"
            className="hidden"
            onChange={onFileInput}
          />
          <p className="text-4xl mb-3">📄</p>
          <p className="text-gray-300 font-medium">Drop resumes here or click to browse</p>
          <p className="text-gray-500 text-sm mt-1">PDF, DOCX supported</p>
        </div>

        {/* File list */}
        {files.length > 0 && (
          <ul className="mt-6 space-y-2">
            {files.map((f, i) => (
              <li
                key={i}
                className="flex items-center justify-between bg-white/5 rounded-xl px-4 py-3"
              >
                <span className="text-sm text-gray-300 truncate">{f.name}</span>
                <button
                  onClick={() => setFiles(files.filter((_, j) => j !== i))}
                  className="text-gray-500 hover:text-red-400 ml-2"
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}

        <button
          onClick={handleUpload}
          disabled={!files.length || uploading}
          className="w-full mt-6 py-4 bg-indigo-500 hover:bg-indigo-600 disabled:opacity-40 rounded-xl font-semibold text-lg transition-all"
        >
          {done ? "✓ Uploaded!" : uploading ? "Uploading..." : `Upload ${files.length} Resume${files.length !== 1 ? "s" : ""}`}
        </button>
      </div>
    </div>
  );
}
