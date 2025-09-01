import pandas as pd
import os
from neo4j import GraphDatabase
import json

class Neo4jExporter:
    def __init__(self, uri="neo4j+s://a873f2cc.databases.neo4j.io", user="neo4j", password="hcdNb66R6cawXlZ6lsUkiYktY4iv9np69pt23gmTUHQ"):
        """Initialize Neo4j connection"""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        """Close connection"""
        self.driver.close()
    
    def clear_database(self):
        """Clear database"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared")
    
    def create_entities(self, entities_df):
        """Create entity nodes"""
        with self.driver.session() as session:
            for _, entity in entities_df.iterrows():
                query = """
                CREATE (e:Entity {
                    title: $title,
                    type: $type,
                    description: $description
                })
                """
                session.run(query, 
                           title=entity['title'],
                           type=entity.get('type', ''),
                           description=entity.get('description', ''))
            print(f"Created {len(entities_df)} entity nodes")
    
    def create_relationships(self, relationships_df):
        """Create relationships"""
        with self.driver.session() as session:
            for _, rel in relationships_df.iterrows():
                query = """
                MATCH (a:Entity {title: $source})
                MATCH (b:Entity {title: $target})
                CREATE (a)-[r:RELATED_TO {
                    description: $description,
                    weight: $weight
                }]->(b)
                """
                session.run(query,
                           source=rel['source'],
                           target=rel['target'],
                           description=rel.get('description', ''),
                           weight=rel.get('weight', 1.0))
            print(f"Created {len(relationships_df)} relationships")
    
    def get_graph_stats(self):
        """Get graph statistics"""
        with self.driver.session() as session:
            # Node count
            node_count = session.run("MATCH (n) RETURN count(n) as count").single()['count']
            # Relationship count
            rel_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()['count']
            # Most important nodes (by degree)
            top_nodes = session.run("""
                MATCH (n:Entity)
                RETURN n.title as title, 
                       COUNT { (n)--() } as degree
                ORDER BY degree DESC
                LIMIT 5
            """).data()
            
            print(f"\nNeo4j Graph Statistics:")
            print(f"Node count: {node_count}")
            print(f"Relationship count: {rel_count}")
            print(f"\nMost important nodes:")
            for node in top_nodes:
                print(f"  {node['title']}: degree {node['degree']}")

def export_graphrag_to_neo4j():
    """Export GraphRAG data to Neo4j"""
    output_dir = "./graphrag/my_graphrag/output"
    
    # Read data
    try:
        entities_df = pd.read_parquet(os.path.join(output_dir, "entities.parquet"))
        relationships_df = pd.read_parquet(os.path.join(output_dir, "relationships.parquet"))
    except Exception as e:
        print(f"Failed to read parquet files: {e}")
        return
    
    # Connect to Neo4j (Neo4j service must be running)
    try:
        exporter = Neo4jExporter()
        
        # Clear database
        exporter.clear_database()
        
        # Import data
        exporter.create_entities(entities_df)
        exporter.create_relationships(relationships_df)
        
        # Show statistics
        exporter.get_graph_stats()
        
        exporter.close()
        print("\nExport completed!")
        
    except Exception as e:
        print(f"Failed to connect to Neo4j: {e}")
        print("Please ensure:")
        print("1. Neo4j service is running")
        print("2. Connection parameters are correct")
        print("3. Neo4j driver is installed: pip install neo4j")

def generate_cypher_queries():
    """Generate useful Cypher query examples"""
    queries = {
        "View all entity types": "MATCH (n:Entity) RETURN DISTINCT n.type, count(*) as count ORDER BY count DESC",
        
        "Find most important entities": """
        MATCH (n:Entity)
        RETURN n.title, n.description, COUNT { (n)--() } as connections
        ORDER BY connections DESC
        LIMIT 10
        """,
        
        "Find neighbors of specific entity": """
        MATCH (n:Entity {title: 'RAG'})-[r]-(neighbor)
        RETURN neighbor.title, r.description, type(r)
        """,
        
        "Find shortest path": """
        MATCH path = shortestPath((a:Entity {title: 'RAG'})-[*]-(b:Entity {title: 'LLM'}))
        RETURN path
        """,
        
        "Community detection": """
        CALL gds.louvain.stream('myGraph')
        YIELD nodeId, communityId
        RETURN gds.util.asNode(nodeId).title as title, communityId
        ORDER BY communityId
        """
    }
    
    print("\n=== Useful Cypher Queries ===")
    for desc, query in queries.items():
        print(f"\n{desc}:")
        print(query)

if __name__ == "__main__":
    print("GraphRAG to Neo4j Export Tool")
    print("=" * 50)
    
    choice = input("Choose operation:\n1. Export to Neo4j\n2. Show Cypher query examples\nPlease select (1/2): ")
    
    if choice == "1":
        export_graphrag_to_neo4j()
    elif choice == "2":
        generate_cypher_queries()
    else:
        print("Invalid selection")