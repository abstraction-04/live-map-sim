# traffic_api.py
import requests
import random
import networkx as nx
from concurrent.futures import ThreadPoolExecutor

def fetch_flow(lat, lon, api_key):
    """Fetches real-time traffic flow data from TomTom API."""
    url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
    params = {"key": api_key, "point": f"{lat},{lon}"}
    try:
        r = requests.get(url, params=params, timeout=5)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None

def compute_influence(flow_json):
    """Calculates node influence based on congestion."""
    if not flow_json: 
        return 1.0
    try:
        data = flow_json["flowSegmentData"]
        # Influence (i) scales with congestion (free speed / current speed)
        congestion_ratio = data["freeFlowSpeed"] / max(data["currentSpeed"], 1)
        return float(congestion_ratio * 10)
    except Exception:
        return 1.0

def update_live_traffic(G, api_key, max_calls):
    """Updates the influence attribute for a sample of nodes in the graph."""
    print("Fetching live traffic data...")
    
    # Sample nodes to avoid hitting API rate limits
    sampled_nodes = random.sample(list(G.nodes), min(len(G.nodes), max_calls))

    def process_node(node):
        lat, lon = G.nodes[node]["y"], G.nodes[node]["x"]
        influence = compute_influence(fetch_flow(lat, lon, api_key))
        return node, influence

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(process_node, sampled_nodes))

    for node, influence in results:
        G.nodes[node]["influence"] = influence
        # Propagate influence to immediate neighbors for smoothing
        for neighbor in G.neighbors(node):
            G.nodes[neighbor]["influence"] = influence
            
    print("Live traffic update complete.")