"use client";
import { useState, useRef } from "react";
import { ingestData, uploadFile, getIngestStatus } from "@/lib/api";
import { Upload, CheckCircle, AlertCircle, FileText, FileUp, Loader2 } from "lucide-react";
import clsx from "clsx";
import { Progress } from "@/components/ui/progress";

export default function IngestionPanel() {
    const [mode, setMode] = useState<"text" | "file">("text");
    const [text, setText] = useState("");
    const [file, setFile] = useState<File | null>(null);
    const [source, setSource] = useState("");
    const [status, setStatus] = useState<"idle" | "loading" | "success" | "error" | "processing">("idle");
    const [msg, setMsg] = useState("");

    // Progress State
    const [progress, setProgress] = useState(0);
    const [eta, setEta] = useState<number | null>(null);
    const [processed, setProcessed] = useState(0);
    const [total, setTotal] = useState(0);

    const handleIngest = async () => {
        if (mode === "text" && !text) return;
        if (mode === "file" && !file) return;

        setStatus("loading");
        setProgress(0);
        setMsg("Starting ingestion...");

        try {
            let res;
            if (mode === "text") {
                res = await ingestData(text, source || "user_paste");
            } else {
                res = await uploadFile(file!);
            }

            // Start Polling for Progress
            const taskId = res.task_id;
            setStatus("processing");

            const interval = setInterval(async () => {
                try {
                    const statusRes = await getIngestStatus(taskId);

                    setProgress(statusRes.progress);
                    setEta(statusRes.eta_seconds);
                    setProcessed(statusRes.processed_chunks);
                    setTotal(statusRes.total_chunks);

                    if (statusRes.status === "completed") {
                        clearInterval(interval);
                        setStatus("success");
                        setMsg(`Success! Processed ${statusRes.processed_chunks} chunks.`);
                        setText("");
                        setFile(null);
                    } else if (statusRes.status === "failed") {
                        clearInterval(interval);
                        setStatus("error");
                        setMsg(`Failed: ${statusRes.error}`);
                    }
                } catch (e) {
                    console.error("Polling error", e);
                }
            }, 1000);

        } catch (e) {
            setStatus("error");
            setMsg("Failed to start ingestion.");
        }
    };

    return (
        <div className="glass-panel rounded-xl p-6 transition-all hover:border-white/20">
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                    <div className="p-2 bg-indigo-500/20 rounded-lg text-indigo-400">
                        <Upload size={20} />
                    </div>
                    <h2 className="text-xl font-semibold text-white">Ingest Data</h2>
                </div>

                {/* Tabs */}
                <div className="flex gap-1 bg-black/20 p-1 rounded-lg">
                    <button
                        onClick={() => setMode("text")}
                        className={clsx("p-2 rounded-md transition-all text-xs font-medium flex items-center gap-1",
                            mode === "text" ? "bg-indigo-600 text-white shadow-lg" : "text-slate-400 hover:text-white")}
                    >
                        <FileText size={14} /> Text
                    </button>
                    <button
                        onClick={() => setMode("file")}
                        className={clsx("p-2 rounded-md transition-all text-xs font-medium flex items-center gap-1",
                            mode === "file" ? "bg-indigo-600 text-white shadow-lg" : "text-slate-400 hover:text-white")}
                    >
                        <FileUp size={14} /> File
                    </button>
                </div>
            </div>

            <div className="space-y-4">
                {mode === "text" ? (
                    <textarea
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        placeholder="Paste chat logs, notes, or articles..."
                        className="premium-input w-full h-32 resize-none font-mono text-xs"
                    />
                ) : (
                    <div className="h-32 border-2 border-dashed border-white/10 rounded-xl flex flex-col items-center justify-center text-slate-400 hover:border-indigo-500/50 hover:bg-white/5 transition-all cursor-pointer relative">
                        <input
                            type="file"
                            onChange={(e) => setFile(e.target.files?.[0] || null)}
                            className="absolute inset-0 opacity-0 cursor-pointer"
                            accept=".txt,.md,.log"
                        />
                        <FileUp size={24} className="mb-2 opacity-50" />
                        <span className="text-sm">{file ? file.name : "Click to Upload .txt File"}</span>
                    </div>
                )}

                <div className="flex gap-4">
                    <input
                        type="text"
                        value={source}
                        onChange={(e) => setSource(e.target.value)}
                        placeholder={mode === "file" ? "Source Name (Auto-filled)" : "Source Name (Optional)"}
                        className="premium-input flex-1"
                        disabled={mode === "file"}
                    />
                    <button
                        onClick={handleIngest}
                        disabled={status === "loading" || status === "processing" || (mode === "text" ? !text : !file)}
                        className="premium-button"
                    >
                        {status === "loading" || status === "processing" ? "Processing..." : "Ingest"}
                    </button>
                </div>

                {/* Status & Progress Bar */}
                {status !== "idle" && (
                    <div className="space-y-2">
                        <div className={clsx("flex items-center gap-2 text-sm", {
                            "text-green-400": status === "success",
                            "text-red-400": status === "error",
                            "text-indigo-400": status === "loading" || status === "processing"
                        })}>
                            {status === "success" && <CheckCircle size={16} />}
                            {status === "error" && <AlertCircle size={16} />}
                            {status === "processing" && <Loader2 size={16} className="animate-spin" />}
                            <span>{msg}</span>
                        </div>

                        {status === "processing" && (
                            <div className="space-y-1">
                                <Progress value={progress} className="h-2" />
                                <div className="flex justify-between text-xs text-slate-500 font-mono">
                                    <span>{progress}% ({processed}/{total} chunks)</span>
                                    {eta !== null && <span>ETA: ~{eta}s</span>}
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
