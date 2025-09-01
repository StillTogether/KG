import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import os
from matplotlib import rcParams

# Set font for better display
rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False

def create_network_graph():
    """Create network graph visualization"""
    output_dir = "./graphrag/my_graphrag/output"
    
    # Read data
    entities_df = pd.read_parquet(os.path.join(output_dir, "entities.parquet"))
    relationships_df = pd.read_parquet(os.path.join(output_dir, "relationships.parquet"))
    
    # Create network graph
    G = nx.Graph()
    
    # Add nodes (entities)
    for _, entity in entities_df.iterrows():
        G.add_node(entity['title'], 
                  type=entity.get('type', ''),
                  description=entity.get('description', '')[:100] + '...')
    
    # Add edges (relationships)
    for _, rel in relationships_df.iterrows():
        if rel['source'] in G.nodes and rel['target'] in G.nodes:
            G.add_edge(rel['source'], rel['target'], 
                      description=rel.get('description', '')[:50] + '...')
    
    # Create visualization
    plt.figure(figsize=(15, 10))
    
    # Use spring layout
    pos = nx.spring_layout(G, k=3, iterations=50)
    
    # Draw nodes
    nx.draw_networkx_nodes(G, pos, 
                          node_color='lightblue', 
                          node_size=1000, 
                          alpha=0.7)
    
    # Draw edges
    nx.draw_networkx_edges(G, pos, 
                          edge_color='gray', 
                          alpha=0.5, 
                          width=1)
    
    # Draw labels
    nx.draw_networkx_labels(G, pos, 
                           font_size=8, 
                           font_weight='bold')
    
    plt.title("GraphRAG Knowledge Graph Visualization", fontsize=16, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    
    # Save image
    plt.savefig('knowledge_graph.png', dpi=300, bbox_inches='tight')
    print("Knowledge graph saved as knowledge_graph.png")
    
    # Show statistics
    print(f"\nGraph Statistics:")
    print(f"Nodes: {G.number_of_nodes()}")
    print(f"Edges: {G.number_of_edges()}")
    print(f"Average degree: {sum(dict(G.degree()).values()) / G.number_of_nodes():.2f}")
    
    return G

def show_top_entities():
    """Show most important entities"""
    output_dir = "./graphrag/my_graphrag/output"
    entities_df = pd.read_parquet(os.path.join(output_dir, "entities.parquet"))
    relationships_df = pd.read_parquet(os.path.join(output_dir, "relationships.parquet"))
    
    # Calculate connection count for each entity
    entity_connections = {}
    for _, rel in relationships_df.iterrows():
        entity_connections[rel['source']] = entity_connections.get(rel['source'], 0) + 1
        entity_connections[rel['target']] = entity_connections.get(rel['target'], 0) + 1
    
    # Sort and show top 10
    top_entities = sorted(entity_connections.items(), key=lambda x: x[1], reverse=True)[:10]
    
    print("\n=== Most Important Entities (sorted by connection count) ===")
    for entity, connections in top_entities:
        entity_info = entities_df[entities_df['title'] == entity]
        if not entity_info.empty:
            desc = entity_info.iloc[0]['description'][:100] + '...'
            print(f"{entity} (connections: {connections})")
            print(f"  Description: {desc}\n")

if __name__ == "__main__":
    try:
        G = create_network_graph()
        show_top_entities()
    except Exception as e:
        print(f"Error during visualization: {e}")
        print("Please ensure necessary dependencies are installed: pip install matplotlib networkx")