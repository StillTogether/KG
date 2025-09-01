import pandas as pd
import os

def export_for_neo4j_csv():
    """Export GraphRAG data to Neo4j importable CSV format"""
    output_dir = "./graphrag/my_graphrag/output"
    
    try:
        # Read data
        entities_df = pd.read_parquet(os.path.join(output_dir, "entities.parquet"))
        relationships_df = pd.read_parquet(os.path.join(output_dir, "relationships.parquet"))
        
        # Prepare nodes CSV
        nodes_df = entities_df[['title', 'type', 'description']].copy()
        nodes_df.columns = ['title:ID', 'type', 'description']
        nodes_df[':LABEL'] = 'Entity'
        
        # Prepare relationships CSV
        rels_df = relationships_df[['source', 'target', 'description']].copy()
        rels_df.columns = [':START_ID', ':END_ID', 'description']
        rels_df[':TYPE'] = 'RELATED_TO'
        
        # Save CSV files
        nodes_df.to_csv('neo4j_nodes.csv', index=False, encoding='utf-8')
        rels_df.to_csv('neo4j_relationships.csv', index=False, encoding='utf-8')
        
        print("Generated Neo4j import files:")
        print("- neo4j_nodes.csv")
        print("- neo4j_relationships.csv")
        
        print(f"\nNodes count: {len(nodes_df)}")
        print(f"Relationships count: {len(rels_df)}")
        
        # Generate import command
        print("\nUse the following command to import to Neo4j:")
        print("neo4j-admin database import full \\")
        print("  --nodes=neo4j_nodes.csv \\")
        print("  --relationships=neo4j_relationships.csv \\")
        print("  neo4j")
        
    except Exception as e:
        print(f"Export failed: {e}")

if __name__ == "__main__":
    export_for_neo4j_csv()