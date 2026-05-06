# main.py
import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt
import random

import config
import traffic_api
import gravity_clustering
import routing
import benchmark # Import the new benchmarking module

def run_simulation():
    print(f"Loading road network for {config.PLACE_NAME}...")
    
    G_raw = ox.graph_from_place(config.PLACE_NAME, network_type="drive")
    G_raw = G_raw.to_undirected()
    G = G_raw.subgraph(max(nx.connected_components(G_raw), key=len)).copy()
    nx.set_node_attributes(G, config.DEFAULT_INFLUENCE, "influence")

    # 2. Update Traffic Data (Now uses cache)
    traffic_api.update_live_traffic(G, config.TOMTOM_API_KEY, config.MAX_API_CALLS_PER_UPDATE)

    # 3. Cluster Formation
    print("\nForming clusters based on gravity...")
    clusters = gravity_clustering.get_gravity_clusters(G, c_size=config.CLUSTER_SIZE)
    G_prime = routing.build_contracted_graph(G, clusters)
    
    unique_clusters = list(set(clusters.values()))
    print(f"Total localized clusters formed: {len(unique_clusters)}")

    # 4. Pathfinding Test
    S = random.choice(list(G.nodes))
    T = random.choice(list(G.nodes))
    print(f"\nCalculating efficient path from Node {S} to Node {T}...")
    
    efficient_path = routing.find_efficient_path(G, G_prime, clusters, S, T)
    
    if not efficient_path:
        print("Could not find a valid path between these nodes.")
        return
        
    print(f"Path successfully generated. Length: {len(efficient_path)} segments.")

    # 5. Benchmarking
    benchmark.compare_route_quality(G, S, T, efficient_path)

    # 6. Visualization
    color_map = {c: [random.random() for _ in range(3)] for c in unique_clusters}
    node_colors = [color_map[clusters[n]] for n in G.nodes]

    fig, ax = ox.plot_graph_route(
        G, 
        efficient_path, 
        route_color="red", 
        route_linewidth=4,
        node_color=node_colors, 
        node_size=15, 
        edge_color="lightgray",
        bgcolor="white",
        show=False,
        close=False
    )
    plt.title(f"Gravity Routing in {config.PLACE_NAME}")
    plt.show()

if __name__ == "__main__":
    run_simulation()