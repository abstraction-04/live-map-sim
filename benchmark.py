# benchmark.py
import googlemaps
import osmnx as ox
import networkx as nx

import config

# Initialize client
gmaps = googlemaps.Client(key=config.GOOGLE_MAPS_API_KEY)

def compare_route_quality(G, S, T, my_efficient_path):
    """
    Compares the calculated Gravity Path against Google Maps Ground Truth.
    """
    print("\n--- Route Benchmarking ---")
    
    # 1. Calculate My Algorithm's Distance
    try:
        # Sum the physical lengths of all edges in the generated path
        my_distance_meters = sum(ox.utils_graph.get_route_edge_attributes(G, my_efficient_path, 'length'))
    except Exception as e:
        print(f"Error calculating local distance: {e}")
        return
        
    # 2. Get coordinates for Google API
    s_lat, s_lon = G.nodes[S]['y'], G.nodes[S]['x']
    t_lat, t_lon = G.nodes[T]['y'], G.nodes[T]['x']
    
    # 3. Query Google Maps
    print("Querying Google Maps API for baseline...")
    try:
        g_result = gmaps.directions(
            (s_lat, s_lon), 
            (t_lat, t_lon), 
            mode="driving"
        )
    except Exception as e:
        print(f"Google Maps API call failed: {e}")
        return
    
    if not g_result:
        print("Google Maps could not find a driving route between these coordinates.")
        return
        
    # Extract Google metrics
    g_distance_meters = g_result[0]['legs'][0]['distance']['value']
    g_eta_seconds = g_result[0]['legs'][0]['duration']['value']
    
    # 4. Compute Loss Metric
    distance_difference = my_distance_meters - g_distance_meters
    
    # Prevent division by zero if source and target are virtually identical
    if g_distance_meters > 0:
        distance_loss_pct = (distance_difference / g_distance_meters) * 100
    else:
        distance_loss_pct = 0.0

    print(f"Google Baseline : {g_distance_meters:,.0f} meters (ETA: {g_eta_seconds} seconds)")
    print(f"Gravity Routing : {my_distance_meters:,.0f} meters")
    print(f"Distance Loss   : {distance_loss_pct:+.2f}%")
    
    if distance_loss_pct <= 5.50:
        print("Status: EXCELLENT (Aligns with research paper target of ~5.48% loss)")
    elif distance_loss_pct > 15.0:
        print("Status: SUBOPTIMAL (Consider tuning cluster size or thresholding)")
    else:
        print("Status: ACCEPTABLE")