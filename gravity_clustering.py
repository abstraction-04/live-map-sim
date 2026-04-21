# gravity_clustering.py
import random
import heapq
import networkx as nx

def compute_gravity(G):
    """Calculates gravity for all edges: g(A,B) = (i(A) * i(B)) / d(A,B)"""
    for u, v, data in G.edges(data=True):
        i_u = G.nodes[u].get("influence", 1.0)
        i_v = G.nodes[v].get("influence", 1.0)
        # Use physical length as distance; default to 1.0 to avoid ZeroDivision
        dist = data.get("length", 1.0) 
        if dist == 0: 
            dist = 1.0
            
        data["gravity"] = (i_u * i_v) / dist

def get_gravity_clusters(G, c_size):
    """Partitions the graph into communities based on gravity (Algorithm 1)."""
    compute_gravity(G)
    unassigned = set(G.nodes())
    clusters = {}
    c_id = 0
    
    while unassigned:
        seed = random.choice(list(unassigned))
        q = [seed]
        clusters[seed] = c_id
        current_size = 1
        unassigned.remove(seed)
        
        while q and current_size < c_size:
            curr = q.pop(0)
            heap = []
            
            for n in G.neighbors(curr):
                if n in unassigned:
                    # Max-heap priority queue based on gravity
                    # heapq in Python is min-heap, so we use negative gravity
                    gravity = G[curr][n].get("gravity", 0)
                    heapq.heappush(heap, (-gravity, n))
                    
            while heap and current_size < c_size:
                _, node = heapq.heappop(heap)
                if node in unassigned:
                    clusters[node] = c_id
                    current_size += 1
                    unassigned.remove(node)
                    q.append(node)
                    
        c_id += 1
        
    return clusters