"use client";
import { useState, useRef, useEffect } from "react";
import { queryModel } from "@/lib/api";
import { Send, Cpu, User } from "lucide-react";
import clsx from "clsx";

interface Message {
    role: "user" | "bot";
    content: string;
}

interface ChatInterfaceProps {
    onContextUpdate?: (nodes: any[], edges: any[]) => void;
}

export default function ChatInterface({ onContextUpdate }: ChatInterfaceProps) {
    const [query, setQuery] = useState("");
    const [history, setHistory] = useState<Message[]>([
        { role: "bot", content: "I am ready to reason about your mental model. Upload data or ask a question." }
    ]);
    const [loading, setLoading] = useState(false);
    const endRef = useRef<HTMLDivElement>(null);

    const handleSend = async () => {
        if (!query) return;
        const q = query;
        setQuery("");
        setHistory((prev) => [...prev, { role: "user", content: q }]);
        setLoading(true);

        try {
            const res = await queryModel(q);
            setHistory((prev) => [...prev, { role: "bot", content: res.response }]);

            // Context Awareness: Update Graph if context provided
            if (res.context_graph && onContextUpdate) {
                onContextUpdate(res.context_graph.nodes, res.context_graph.edges);
            }
        } catch (e) {
            setHistory((prev) => [...prev, { role: "bot", content: "Error: Could not reason." }]);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        endRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [history]);

    return (
        <div className="glass-panel rounded-xl p-6 h-[600px] flex flex-col">
            <div className="flex items-center gap-3 mb-4 pb-4 border-b border-white/10">
                <div className="p-2 bg-indigo-500/20 rounded-lg text-indigo-400">
                    <Cpu size={20} />
                </div>
                <h2 className="text-xl font-semibold text-white">Reasoning Engine</h2>
            </div>

            <div className="flex-1 overflow-y-auto space-y-4 pr-2 mb-4 scrollbar-thin scrollbar-thumb-white/10">
                {history.map((msg, i) => (
                    <div key={i} className={clsx("flex gap-3", {
                        "justify-end": msg.role === "user",
                        "justify-start": msg.role === "bot"
                    })}>
                        <div className={clsx("max-w-[80%] rounded-2xl p-4 text-sm leading-relaxed shadow-sm", {
                            "bg-indigo-600 text-white rounded-br-none": msg.role === "user",
                            "bg-white/10 text-slate-200 rounded-bl-none": msg.role === "bot"
                        })}>
                            <div className="whitespace-pre-wrap">{msg.content}</div>
                        </div>
                    </div>
                ))}
                {loading && (
                    <div className="flex gap-2 text-indigo-400 text-xs items-center animate-pulse">
                        <Cpu size={12} />
                        <span>Thinking (Two-Pass Reasoning)...</span>
                    </div>
                )}
                <div ref={endRef} />
            </div>

            <div className="flex gap-2">
                <input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSend()}
                    placeholder="Ask a question..."
                    className="premium-input flex-1"
                />
                <button onClick={handleSend} disabled={loading} className="premium-button p-3">
                    <Send size={18} />
                </button>
            </div>
        </div>
    );
}
