export const API_URL = "http://localhost:8000";

export async function ingestData(text: string, sourceName: string) {
    const res = await fetch(`${API_URL}/ingest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, source_name: sourceName }),
    });
    if (!res.ok) throw new Error("Ingestion failed");
    return res.json();
    if (!res.ok) throw new Error("Ingestion failed");
    return res.json();
}

export async function uploadFile(file: File) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("source_name", file.name);

    const res = await fetch(`${API_URL}/ingest/file`, {
        method: "POST",
        body: formData,
    });
    if (!res.ok) throw new Error("File upload failed");
    return res.json();
}

export async function fetchGraph() {
    const res = await fetch(`${API_URL}/graph`);
    if (!res.ok) {
        throw new Error('Graph fetch failed');
    }
    return res.json();
}

export async function queryModel(query: string) {
    const res = await fetch(`${API_URL}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
    });
    if (!res.ok) throw new Error("Query failed");
    return res.json();
}

export async function checkHealth() {
    try {
        const res = await fetch(`${API_URL}/health`);
        return res.ok;
    } catch (e) {
        return false;
    }
}

export async function getIngestStatus(taskId: string) {
    const res = await fetch(`${API_URL}/ingest/status/${taskId}`);
    if (!res.ok) throw new Error("Failed to get status");
    return res.json();
}
