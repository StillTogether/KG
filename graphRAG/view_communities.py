import pandas as pd
import os

def view_community_reports():
    """View community reports"""
    output_dir = "./graphrag/my_graphrag/output"
    reports_path = os.path.join(output_dir, "community_reports.parquet")
    
    if os.path.exists(reports_path):
        df = pd.read_parquet(reports_path)
        print("=== Community Reports ===")
        print(f"Total communities: {len(df)}")
        
        for i, row in df.iterrows():
            print(f"\n--- Community {i} ---")
            print(f"Title: {row.get('title', 'N/A')}")
            print(f"Level: {row.get('level', 'N/A')}")
            if 'full_content' in row:
                content = row['full_content'][:500] + '...' if len(str(row['full_content'])) > 500 else row['full_content']
                print(f"Content summary: {content}")
            print("-" * 50)
    else:
        print("community_reports.parquet file does not exist")

if __name__ == "__main__":
    view_community_reports()