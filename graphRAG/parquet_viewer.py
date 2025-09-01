import pandas as pd
import os
import json

def view_parquet_info(file_path):
    """View basic information of parquet file"""
    if not os.path.exists(file_path):
        print(f"File does not exist: {file_path}")
        return None
    
    try:
        df = pd.read_parquet(file_path)
        print(f"\n=== {os.path.basename(file_path)} ===")
        print(f"Rows: {len(df)}")
        print(f"Columns: {len(df.columns)}")
        print(f"File size: {os.path.getsize(file_path) / 1024:.2f} KB")
        
        print("\nColumn information:")
        for col in df.columns:
            dtype = df[col].dtype
            non_null = df[col].count()
            print(f"  {col}: {dtype} ({non_null}/{len(df)} non-null)")
        
        print(f"\nFirst 3 rows:")
        print(df.head(3).to_string())
        
        return df
    except Exception as e:
        print(f"Error reading file: {e}")
        return None

def convert_to_csv(parquet_path, csv_path=None):
    """Convert parquet file to CSV"""
    if csv_path is None:
        csv_path = parquet_path.replace('.parquet', '.csv')
    
    try:
        df = pd.read_parquet(parquet_path)
        df.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"Converted to CSV: {csv_path}")
        return csv_path
    except Exception as e:
        print(f"Conversion failed: {e}")
        return None

def convert_to_json(parquet_path, json_path=None):
    """Convert parquet file to JSON"""
    if json_path is None:
        json_path = parquet_path.replace('.parquet', '.json')
    
    try:
        df = pd.read_parquet(parquet_path)
        df.to_json(json_path, orient='records', indent=2, ensure_ascii=False)
        print(f"Converted to JSON: {json_path}")
        return json_path
    except Exception as e:
        print(f"Conversion failed: {e}")
        return None

def main():
    output_dir = "./graphrag/my_graphrag/output"
    parquet_files = [
        "entities.parquet",
        "relationships.parquet", 
        "communities.parquet",
        "community_reports.parquet",
        "documents.parquet",
        "text_units.parquet"
    ]
    
    print("GraphRAG Parquet File Viewer")
    print("=" * 50)
    
    for filename in parquet_files:
        file_path = os.path.join(output_dir, filename)
        view_parquet_info(file_path)
    
    # Ask if user wants to convert files
    print("\n" + "=" * 50)
    choice = input("Do you want to convert any file to CSV or JSON? (y/n): ").lower()
    
    if choice == 'y':
        print("\nAvailable files:")
        for i, filename in enumerate(parquet_files, 1):
            file_path = os.path.join(output_dir, filename)
            if os.path.exists(file_path):
                print(f"{i}. {filename}")
        
        try:
            file_idx = int(input("Select file number: ")) - 1
            format_choice = input("Conversion format (csv/json): ").lower()
            
            if 0 <= file_idx < len(parquet_files):
                file_path = os.path.join(output_dir, parquet_files[file_idx])
                if format_choice == 'csv':
                    convert_to_csv(file_path)
                elif format_choice == 'json':
                    convert_to_json(file_path)
                else:
                    print("Invalid format selection")
            else:
                print("Invalid file number")
        except ValueError:
            print("Please enter a valid number")

if __name__ == "__main__":
    main()