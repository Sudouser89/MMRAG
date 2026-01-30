import requests
import time
import json

BASE_URL = "http://localhost:8000"

def test_pipeline():
    # 1. Health Check
    try:
        print("Checking Health...")
        res = requests.get(f"{BASE_URL}/health")
        if res.status_code == 200:
            print("[OK] Backend Online:", res.json())
        else:
            print("[ERR] Backend Error:", res.status_code)
            return
    except Exception as e:
        print("[ERR] Could not connect to backend. Is uvicorn running?")
        print(e)
        return

    # 2. Ingest Data
    chat_log = """
    [10:00] Alice: I strictly believe that we should use typed languages for everything.
    [10:05] Bob: Even for scripts?
    [10:06] Alice: Yes, especially for scripts. It prevents so many bugs.
    [10:07] Bob: I prefer Python for speed, but I get your point.
    """
    
    print("\nIngesting Data (This triggers LLM extraction)...")
    try:
        res = requests.post(f"{BASE_URL}/ingest", json={"text": chat_log, "source_name": "test_chat"})
        if res.status_code == 200:
            print("[OK] Ingestion Success:", res.json())
        else:
            print("[ERR] Ingestion Failed:", res.text)
            return
    except Exception as e:
        print("[ERR] Ingestion Exception:", e)

    # 3. Query
    query = "Does Alice like dynamic languages?"
    print(f"\nQuerying: '{query}' (Triggers Reasoning Engine)...")
    try:
        res = requests.post(f"{BASE_URL}/query", json={"query": query})
        if res.status_code == 200:
            print("[OK] Query Response:\n", res.json()['response'])
        else:
            print("[ERR] Query Failed:", res.text)
    except Exception as e:
        print("[ERR] Query Exception:", e)

if __name__ == "__main__":
    # Wait a moment for server to cold start if needed
    time.sleep(2)
    test_pipeline()
