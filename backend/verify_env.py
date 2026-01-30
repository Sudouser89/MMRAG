import socket
import requests
import sys

def check_port(host, port, service_name):
    try:
        with socket.create_connection((host, port), timeout=3):
            print(f"[OK] {service_name} is running on port {port}")
            return True
    except OSError:
        print(f"[ERR] {service_name} is NOT running on port {port}")
        return False

def check_http(url, service_name):
    try:
        requests.get(url, timeout=3)
        print(f"[OK] {service_name} HTTP API is reachable")
        return True
    except Exception:
        print(f"[ERR] {service_name} HTTP API is NOT reachable at {url}")
        return False

def check_imports():
    print("\nChecking Python Libraries...")
    try:
        import neo4j
        print("[OK] neo4j driver installed")
    except ImportError:
        print("[ERR] neo4j driver MISSING")

    try:
        import llama_index.core
        print("[OK] llama-index installed")
    except ImportError:
        print("[ERR] llama-index MISSING")
    
    try:
        import uvicorn
        print("[OK] uvicorn installed")
    except ImportError:
        print("[ERR] uvicorn MISSING")

def main():
    print("--- Environment Verification ---")
    
    # Check External Services
    neo4j_ok = check_port("localhost", 7687, "Neo4j Bolt")
    ollama_ok = check_http("http://localhost:11434", "Ollama")

    # Check Libraries
    check_imports()

    if neo4j_ok and ollama_ok:
        print("\n🎉 ALL SYSTEMS GO! You can start the backend.")
    else:
        print("\n⚠️  Some services are missing. Please check the logs above.")

if __name__ == "__main__":
    main()
