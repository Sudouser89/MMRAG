"use client";
import { useState, useCallback, useEffect } from 'react';
import ReactFlow, {
    Controls,
    Background,
    applyNodeChanges,
    applyEdgeChanges,
    Node,
    Edge,
    NodeChange,
    EdgeChange,
    useNodesState,
    useEdgesState
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Network, RefreshCw, X } from "lucide-react";
import { fetchGraph } from '@/lib/api';
import dagre from 'dagre';
import clsx from 'clsx';

// Dagre Graph Setup
const dagreGraph = new dagre.graphlib.Graph();
dagreGraph.setDefaultEdgeLabel(() => ({}));

const nodeWidth = 280; // Match backend width + padding
const nodeHeight = 100;

const getLayoutedElements = (nodes: Node[], edges: Edge[], direction = 'LR') => {
    const isHorizontal = direction === 'LR';
    dagreGraph.setGraph({ rankdir: direction, ranksep: 200, nodesep: 50 }); // Increased spacing

    nodes.forEach((node) => {
        dagreGraph.setNode(node.id, { width: nodeWidth, height: nodeHeight });
    });

    edges.forEach((edge) => {
        dagreGraph.setEdge(edge.source, edge.target);
    });

    dagre.layout(dagreGraph);

    const layoutedNodes = nodes.map((node) => {
        const nodeWithPosition = dagreGraph.node(node.id);

        // Dagre gives center point, ReactFlow needs top-left
        node.position = {
            x: nodeWithPosition.x - nodeWidth / 2,
            y: nodeWithPosition.y - nodeHeight / 2,
        };

        return node;
    });

    return { nodes: layoutedNodes, edges };
};

interface MentalModelGraphProps {
    externalNodes?: Node[];
    externalEdges?: Edge[];
}

export default function MentalModelGraph({ externalNodes, externalEdges }: MentalModelGraphProps) {
    const [nodes, setNodes, onNodesChange] = useNodesState([]);
    const [edges, setEdges, onEdgesChange] = useEdgesState([]);
    const [selectedNode, setSelectedNode] = useState<Node | null>(null);

    // Initial Fetch (Full Graph)
    const refreshGraph = useCallback(async () => {
        try {
            const data = await fetchGraph();
            const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(
                data.nodes,
                data.edges
            );

            setNodes(layoutedNodes);
            setEdges(layoutedEdges);
        } catch (e) {
            console.error("Failed to fetch graph", e);
        }
    }, [setNodes, setEdges]);

    // Handle External Data Update (Context Mode)
    useEffect(() => {
        if (externalNodes && externalNodes.length > 0) {
            const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(
                externalNodes,
                externalEdges || []
            );
            setNodes(layoutedNodes);
            setEdges(layoutedEdges);
        } else {
            // Only fetch full graph if explicitly NO external data passed (on mount)
            // But we don't want to override if parent passes empty list intentionally?
            // Let's assume on mount we fetch full, but if props update, we use props.
            if (!externalNodes) {
                refreshGraph();
            }
        }
    }, [externalNodes, externalEdges, refreshGraph, setNodes, setEdges]);

    // Explicit override for "Show Full Graph" button logic if we add it later
    // For now, refreshGraph resets to full.

    const onNodeClick = (_: React.MouseEvent, node: Node) => {
        setSelectedNode(node);
    };

    return (
        <div className="glass-panel rounded-xl p-6 h-full min-h-[850px] flex flex-col relative overflow-hidden group">
            {/* Header */}
            <div className="flex items-center gap-3 mb-4 z-10 pointer-events-none">
                <div className="p-2 bg-amber-500/20 rounded-lg text-amber-400">
                    <Network size={20} />
                </div>
                <h2 className="text-xl font-semibold text-white">Mental Model Graph</h2>
                <button
                    onClick={refreshGraph}
                    className="ml-auto p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white transition-colors pointer-events-auto"
                    title="Reset to Full Graph"
                >
                    <RefreshCw size={16} />
                </button>
            </div>

            {/* Graph Area */}
            <div className="flex-1 w-full h-full rounded-lg overflow-hidden bg-black/20 border border-white/5 relative">
                <ReactFlow
                    nodes={nodes}
                    edges={edges}
                    onNodesChange={onNodesChange}
                    onEdgesChange={onEdgesChange}
                    onNodeClick={onNodeClick}
                    fitView
                    minZoom={0.1}
                    maxZoom={1.5}
                    onlyRenderVisibleElements={true}
                    nodesConnectable={false}
                    nodesDraggable={false}
                    elementsSelectable={true}
                    snapToGrid={true}
                >
                    <Background gap={20} size={1} color="#334155" />
                    <Controls className="bg-slate-800 text-white border-slate-700" />
                </ReactFlow>

                {/* Details Sidebar overlay */}
                <div className={clsx(
                    "absolute top-0 right-0 h-full w-80 bg-slate-900/95 backdrop-blur-md border-l border-white/10 p-6 transition-transform duration-300 ease-in-out z-20 overflow-y-auto",
                    selectedNode ? "translate-x-0" : "translate-x-full"
                )}>
                    {selectedNode && (
                        <div className="space-y-4">
                            <div className="flex items-center justify-between">
                                <h3 className="text-lg font-semibold text-white">Node Details</h3>
                                <button
                                    onClick={() => setSelectedNode(null)}
                                    className="p-1 hover:bg-white/10 rounded-full text-slate-400 hover:text-white"
                                >
                                    <X size={20} />
                                </button>
                            </div>

                            <div className="space-y-2">
                                <div className="text-xs font-mono text-indigo-400 uppercase tracking-wider">Type / ID</div>
                                <div className="text-sm text-slate-300 font-mono break-all">{selectedNode.id}</div>
                            </div>

                            <div className="space-y-2">
                                <div className="text-xs font-mono text-indigo-400 uppercase tracking-wider">Properties</div>
                                <div className="bg-black/30 rounded-lg p-3 text-sm text-slate-300 space-y-2">
                                    {Object.entries(selectedNode.data.details || {}).map(([key, value]: [string, any]) => (
                                        <div key={key}>
                                            <span className="text-slate-500 block text-xs">{key}</span>
                                            <span className="break-words">{String(value)}</span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            <div className="pt-4 border-t border-white/10">
                                <p className="text-xs text-slate-500 italic">
                                    Click 'Reset' to view full graph.
                                </p>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            <div className="absolute bottom-4 left-6 text-xs text-slate-500 z-10 pointer-events-none">
                * ⚡ Live Connection: {externalNodes ? "Showing Reasoning Context" : "Showing Full Knowledge Graph"}
            </div>
        </div>
    );
}
