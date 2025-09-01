import pandas as pd
import os

# Set output directory path
output_dir = "./graphrag/my_graphrag/output"

def view_entities():
    """View entity information"""
    entities_path = os.path.join(output_dir, "entities.parquet")
    if os.path.exists(entities_path):
        df = pd.read_parquet(entities_path)
        print("=== Entity Information ===")
        print(f"Total entities: {len(df)}")
        print("\nEntity examples:")
        print(df[['title', 'type', 'description']].head(10))
        return df
    else:
        print("entities.parquet file does not exist")
        return None

def view_relationships():
    """View relationship information"""
    relationships_path = os.path.join(output_dir, "relationships.parquet")
    if os.path.exists(relationships_path):
        df = pd.read_parquet(relationships_path)
        print("\n=== Relationship Information ===")
        print(f"Total relationships: {len(df)}")
        print("\nRelationship examples:")
        print(df[['source', 'target', 'description']].head(10))
        return df
    else:
        print("relationships.parquet file does not exist")
        return None

def view_communities():
    """View community information"""
    communities_path = os.path.join(output_dir, "communities.parquet")
    if os.path.exists(communities_path):
        df = pd.read_parquet(communities_path)
        print("\n=== Community Information ===")
        print(f"Total communities: {len(df)}")
        print("\nCommunity examples:")
        print(df[['title', 'level']].head(10))
        return df
    else:
        print("communities.parquet file does not exist")
        return None

if __name__ == "__main__":
    entities_df = view_entities()
    relationships_df = view_relationships()
    communities_df = view_communities()