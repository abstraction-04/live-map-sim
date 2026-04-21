# routing.py
import networkx as nx

def build_contracted_graph(G, clusters):
    """Constructs G' where nodes are clusters and edges are bridge connections."""
    G_prime = nx.Graph()
    
    for u, v, data in G.edges(data=True):
        c_u = clusters[u]
        c_v = clusters[v]
        
        if c_u != c_v: # Inter-cluster edge found
            g_weight = data.get("gravity", 0)
            
            if G_prime.has_edge(c_u, c_v):
                # Keep the edge with the minimum gravity between clusters
                if g_weight < G_prime[c_u][c_v]["weight"]:
                    G_prime[c_u][c_v]["weight"] = g_weight
                    G_prime[c_u][c_v]["endpoints"] = (u, v)
            else:
                G_prime.add_edge(c_u, c_v, weight=g_weight, endpoints=(u, v))
                
    return G_prime

def find_efficient_path(G, G_prime, clusters, S, T):
    """Hierarchical routing: Global search on G', local search on G."""
    c_S = clusters[S]
    c_T = clusters[T]
    
    # Base Case: Source and Target are in the same cluster
    if c_S == c_T:
        try:
            return nx.dijkstra_path(G, S, T, weight='gravity')
        except nx.NetworkXNoPath:
            return []

    # Step 1: High-level inter-cluster path on G'
    try:
        c_path = nx.dijkstra_path(G_prime, c_S, c_T, weight='weight')
    except nx.NetworkXNoPath:
        # Fallback to standard Dijkstra if G' is disconnected
        return nx.dijkstra_path(G, S, T, weight='gravity') 
    
    final_path = [S]
    current_node = S
    
    # Step 2 & 3: Iterate through clusters and stitch the physical paths
    for i in range(len(c_path) - 1):
        curr_cluster = c_path[i]
        next_cluster = c_path[i+1]
        
        # Retrieve the physical bridge junctions
        e1, e2 = G_prime[curr_cluster][next_cluster]['endpoints']
        
        # Ensure the direction of the bridge matches our path direction
        if clusters[e1] == curr_cluster:
            exit_node, entry_node = e1, e2
        else:
            exit_node, entry_node = e2, e1
            
        # Navigate from our current location to the cluster's exit node
        if current_node != exit_node:
            try:
                local_path = nx.dijkstra_path(G, current_node, exit_node, weight='gravity')
                # Append path, skipping the first node to avoid duplicates
                final_path.extend(local_path[1:]) 
            except nx.NetworkXNoPath:
                pass
                
        # Cross the bridge to the next cluster
        final_path.append(entry_node)
        current_node = entry_node
        
    # Final stretch: From the entry node of the last cluster to the Destination (T)
    if current_node != T:
        try:
            local_path = nx.dijkstra_path(G, current_node, T, weight='gravity')
            final_path.extend(local_path[1:])
        except nx.NetworkXNoPath:
            pass
            
    return final_path