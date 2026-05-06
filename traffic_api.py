# traffic_api.py
import requests
import random
import networkx as nx
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import config

def load_cache():
    """Loads the TomTom API cache from disk if it is still valid."""
    if os.path.exists(config.CACHE_FILE):
        if time.time() - os.path.getmtime(config.CACHE_FILE) < config.CACHE_EXPIRY_SECONDS:
            try:
                with open(config.CACHE_FILE, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_cache(cache_data):
    """Saves the current state of the cache to disk."""
    with open(config.CACHE_FILE, 'w') as f:
        json.dump(cache_data, f)

# Initialize the cache in memory when the module loads
flow_cache = load_cache()

def fetch_flow_cached(lat, lon, api_key):
    """Fetches traffic data, checking the local cache first."""
    # Round coordinates to 4 decimal places to group nearby requests
    coord_key = f"{round(lat, 4)}_{round(lon, 4)}"
    
    if coord_key in flow_cache:
        return flow_cache[coord_key]
    
    url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
    params = {"key": api_key, "point": f"{lat},{lon}"}
    
    try:
        r = requests.get(url, params=params, timeout=5)
        if r.status_code == 200:
            data = r.json()
            flow_cache[coord_key] = data 
            save_cache(flow_cache)       
            return data
    except Exception:
        pass
    
    return None

def compute_influence(flow_json):
    if not flow_json: 
        return config.DEFAULT_INFLUENCE
    try:
        data = flow_json["flowSegmentData"]
        congestion_ratio = data["freeFlowSpeed"] / max(data["currentSpeed"], 1)
        return float(congestion_ratio * 10)
    except Exception:
        return config.DEFAULT_INFLUENCE

def update_live_traffic(G, api_key, max_calls):
    print("Fetching live traffic data (using cache where possible)...")
    
    sampled_nodes = random.sample(list(G.nodes), min(len(G.nodes), max_calls))

    def process_node(node):
        lat, lon = G.nodes[node]["y"], G.nodes[node]["x"]
        influence = compute_influence(fetch_flow_cached(lat, lon, api_key))
        return node, influence

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(process_node, sampled_nodes))

    for node, influence in results:
        G.nodes[node]["influence"] = influence
        for neighbor in G.neighbors(node):
            G.nodes[neighbor]["influence"] = influence
            
    print("Live traffic update complete.")