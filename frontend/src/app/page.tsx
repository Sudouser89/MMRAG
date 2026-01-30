"use client";
import ChatInterface from "@/components/ChatInterface";
import IngestionPanel from "@/components/IngestionPanel";
import MentalModelGraph from "@/components/MentalModelGraph";
import { useEffect, useState } from "react";
import { checkHealth } from "@/lib/api";

export default function Home() {
  const [isConnected, setIsConnected] = useState(false);
  const [contextNodes, setContextNodes] = useState<any[] | undefined>(undefined);
  const [contextEdges, setContextEdges] = useState<any[] | undefined>(undefined);

  const handleContextUpdate = (nodes: any[], edges: any[]) => {
    setContextNodes(nodes);
    setContextEdges(edges);
  };

  useEffect(() => {
    // Initial check
    checkHealth().then(setIsConnected);

    // Poll every 5 seconds
    const interval = setInterval(() => {
      checkHealth().then(setIsConnected);
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  return (
    <main className="container mx-auto p-6 md:p-12 space-y-8">

      {/* Header */}
      <header className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-4xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-cyan-400">
            Mental Model RAG
          </h1>
          <p className="text-slate-400 mt-2">Interactive Belief & Inference System</p>
        </div>
        <div className={`flex items-center gap-2 px-4 py-2 rounded-full text-xs font-bold border ${isConnected ? 'bg-green-500/10 border-green-500/20 text-green-400' : 'bg-red-500/10 border-red-500/20 text-red-400'}`}>
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-red-400'} animate-pulse`} />
          {isConnected ? "SYSTEM ONLINE" : "SYSTEM OFFLINE"}
        </div>
      </header>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

        {/* Left Column: Chat & Ingestion (6 cols) */}
        <div className="lg:col-span-6 space-y-6">
          <IngestionPanel />
          <ChatInterface onContextUpdate={handleContextUpdate} />
        </div>

        {/* Right Column: Visualization (6 cols) */}
        <div className="lg:col-span-6 h-full">
          <MentalModelGraph externalNodes={contextNodes} externalEdges={contextEdges} />
        </div>
      </div>

    </main>
  );
}
