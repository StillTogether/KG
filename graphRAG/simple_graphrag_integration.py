#!/usr/bin/env python3
"""
Simple GraphRAG Integration Solution

Directly reads GraphRAG output knowledge graph data and uses LLM for Q&A.
This is a simpler, more reliable integration solution that doesn't depend on GraphRAG's complex APIs.
"""

import os
import pandas as pd
import json
from typing import Dict, Any, List, Optional
from pathlib import Path
import openai
from openai import OpenAI

class SimpleGraphRAGService:
    """Simple GraphRAG Service"""
    
    def __init__(self, graphrag_root: str = "./graphrag/my_graphrag", api_key: Optional[str] = None):
        """
        Initialize the service
        
        Args:
            graphrag_root: GraphRAG project root directory
            api_key: OpenAI API key
        """
        self.graphrag_root = Path(graphrag_root)
        self.output_dir = self.graphrag_root / "output"
        
        # Validate project
        if not self._validate_project():
            raise ValueError(f"Invalid GraphRAG project: {graphrag_root}")
        
        # Initialize OpenAI client
        self.client = self._init_openai_client(api_key)
        
        # Load data
        self.entities_df = None
        self.relationships_df = None
        self.communities_df = None
        self.reports_df = None
        
        self._load_data()
    
    def _validate_project(self) -> bool:
        """Validate project structure"""
        required_files = [
            self.output_dir / "entities.parquet",
            self.output_dir / "relationships.parquet"
        ]
        return all(f.exists() for f in required_files)
    
    def _init_openai_client(self, api_key: Optional[str] = None) -> OpenAI:
        """Initialize OpenAI client"""
        if not api_key:
            # Try to get from environment variables
            api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GRAPHRAG_API_KEY")
            
            # Try to get from .env file
            if not api_key:
                env_file = self.graphrag_root / ".env"
                if env_file.exists():
                    with open(env_file, 'r') as f:
                        for line in f:
                            if line.startswith("GRAPHRAG_API_KEY="):
                                api_key = line.split("=", 1)[1].strip().strip('"\'')
                                break
        
        if not api_key:
            raise ValueError("OpenAI API key not found. Please set OPENAI_API_KEY environment variable or pass api_key parameter")
        
        # Check for custom base_url
        base_url = os.getenv("OPENAI_API_BASE") or os.getenv("GRAPHRAG_API_BASE")
        
        if base_url:
            return OpenAI(api_key=api_key, base_url=base_url)
        else:
            return OpenAI(api_key=api_key)
    
    def _load_data(self):
        """Load GraphRAG output data"""
        try:
            # Load entities
            entities_file = self.output_dir / "entities.parquet"
            if entities_file.exists():
                self.entities_df = pd.read_parquet(entities_file)
            
            # Load relationships
            relationships_file = self.output_dir / "relationships.parquet"
            if relationships_file.exists():
                self.relationships_df = pd.read_parquet(relationships_file)
            
            # Load communities
            communities_file = self.output_dir / "communities.parquet"
            if communities_file.exists():
                self.communities_df = pd.read_parquet(communities_file)
            
            # Load community reports
            reports_file = self.output_dir / "community_reports.parquet"
            if reports_file.exists():
                self.reports_df = pd.read_parquet(reports_file)
                
        except Exception as e:
            print(f"Data loading warning: {e}")
    
    def _get_relevant_entities(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Get relevant entities"""
        if self.entities_df is None:
            return []
        
        # Simple keyword matching
        query_lower = query.lower()
        relevant_entities = []
        
        for _, entity in self.entities_df.iterrows():
            title = str(entity.get('title', '')).lower()
            description = str(entity.get('description', '')).lower()
            
            # Calculate relevance score (simple keyword matching)
            score = 0
            for word in query_lower.split():
                if word in title:
                    score += 3
                if word in description:
                    score += 1
            
            if score > 0:
                relevant_entities.append({
                    'title': entity.get('title', ''),
                    'description': entity.get('description', ''),
                    'type': entity.get('type', ''),
                    'score': score
                })
        
        # Sort by score and return top_k
        relevant_entities.sort(key=lambda x: x['score'], reverse=True)
        return relevant_entities[:top_k]
    
    def _get_relevant_relationships(self, entities: List[str], top_k: int = 10) -> List[Dict[str, Any]]:
        """Get relevant relationships"""
        if self.relationships_df is None:
            return []
        
        relevant_relationships = []
        entity_set = set(entities)
        
        for _, rel in self.relationships_df.iterrows():
            source = rel.get('source', '')
            target = rel.get('target', '')
            
            if source in entity_set or target in entity_set:
                relevant_relationships.append({
                    'source': source,
                    'target': target,
                    'description': rel.get('description', ''),
                    'weight': rel.get('weight', 1.0)
                })
        
        return relevant_relationships[:top_k]
    
    def _get_community_context(self, query: str) -> str:
        """Get community context"""
        if self.reports_df is None:
            return ""
        
        # Simply select the first community report as global context
        if len(self.reports_df) > 0:
            first_report = self.reports_df.iloc[0]
            content = first_report.get('full_content', '')
            if content:
                return content[:2000]  # Limit length
        
        return ""
    
    def _build_context(self, query: str, method: str = "local") -> str:
        """Build query context"""
        if method == "global":
            # Global query: use community reports
            context = self._get_community_context(query)
            if context:
                return f"Answer the question based on the following knowledge base content:\n\n{context}\n\n"
        else:
            # Local query: use relevant entities and relationships
            relevant_entities = self._get_relevant_entities(query)
            
            if not relevant_entities:
                return "Answer the question based on the knowledge base content.\n\n"
            
            # Get relevant relationships
            entity_titles = [e['title'] for e in relevant_entities]
            relevant_relationships = self._get_relevant_relationships(entity_titles)
            
            # Build context
            context_parts = ["Answer the question based on the following knowledge base content:\n"]
            
            # Add entity information
            context_parts.append("Relevant entities:")
            for entity in relevant_entities[:5]:  # Limit quantity
                context_parts.append(f"- {entity['title']}: {entity['description']}")
            
            # Add relationship information
            if relevant_relationships:
                context_parts.append("\nRelevant relationships:")
                for rel in relevant_relationships[:5]:  # Limit quantity
                    context_parts.append(f"- {rel['source']} -> {rel['target']}: {rel['description']}")
            
            context_parts.append("\n")
            return "\n".join(context_parts)
        
        return ""
    
    def query(self, question: str, method: str = "auto", model: str = "gpt-3.5-turbo") -> Dict[str, Any]:
        """
        Query the knowledge base
        
        Args:
            question: User question
            method: Query method ("global", "local", "auto")
            model: Model to use
            
        Returns:
            Query result
        """
        try:
            # Choose method
            if method == "auto":
                method = self._choose_method(question)
            
            # Build context
            context = self._build_context(question, method)
            
            # Build prompt
            system_prompt = """You are an intelligent assistant based on knowledge graphs. Please answer user questions accurately based on the provided knowledge base content.

Rules:
1. Only answer based on the provided knowledge base content
2. If there is no relevant information in the knowledge base, please state clearly
3. Answers should be accurate, concise, and well-organized
4. You can cite specific entities and relationships to support your answer"""

            user_prompt = f"{context}\nQuestion: {question}"
            
            # Call LLM
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=1000,
                temperature=0.1
            )
            
            answer = response.choices[0].message.content
            
            return {
                "success": True,
                "answer": answer,
                "method": method,
                "question": question,
                "metadata": {
                    "model": model,
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "method": method,
                "question": question
            }
    
    def _choose_method(self, question: str) -> str:
        """Choose query method"""
        question_lower = question.lower()
        
        global_keywords = [
            "总结", "概述", "整体", "全面", "所有", "总体", "综合", "全局",
            "summary", "overview", "overall", "comprehensive", "all", "general"
        ]
        
        if any(keyword in question_lower for keyword in global_keywords):
            return "global"
        else:
            return "local"
    
    def get_project_info(self) -> Dict[str, Any]:
        """Get project information"""
        try:
            info = {
                "project_path": str(self.graphrag_root),
                "entities_count": len(self.entities_df) if self.entities_df is not None else 0,
                "relationships_count": len(self.relationships_df) if self.relationships_df is not None else 0,
                "communities_count": len(self.communities_df) if self.communities_df is not None else 0,
                "reports_count": len(self.reports_df) if self.reports_df is not None else 0,
                "available_methods": ["global", "local", "auto"]
            }
            
            # Read stats file
            stats_file = self.output_dir / "stats.json"
            if stats_file.exists():
                with open(stats_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
                    info["build_stats"] = stats
            
            return info
            
        except Exception as e:
            return {
                "project_path": str(self.graphrag_root),
                "error": f"Unable to get project information: {str(e)}"
            }

class SimpleGraphRAGChatBot:
    """Simple chatbot"""
    
    def __init__(self, graphrag_root: str = "./graphrag/my_graphrag", api_key: Optional[str] = None):
        self.service = SimpleGraphRAGService(graphrag_root, api_key)
        self.conversation_history = []
    
    def chat(self, user_input: str, method: str = "auto") -> str:
        """Chat interface"""
        # Record user input
        self.conversation_history.append({
            "role": "user",
            "content": user_input
        })
        
        # Query
        result = self.service.query(user_input, method)
        
        if result["success"]:
            response = result["answer"]
            
            # Add method hint
            if result["method"] == "global":
                response += "\n\n💡 *Comprehensive answer based on overall knowledge base*"
            else:
                response += "\n\n💡 *Specific answer based on relevant entities and relationships*"
        else:
            response = f"Sorry, I cannot answer this question. Error: {result['error']}"
        
        # Record response
        self.conversation_history.append({
            "role": "assistant",
            "content": response
        })
        
        return response
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history.clear()
    
    def get_history(self) -> List[Dict[str, str]]:
        """Get conversation history"""
        return self.conversation_history.copy()

# Usage example
def demo():
    """Demo usage"""
    print("Simple GraphRAG Integration Demo")
    print("=" * 30)
    
    try:
        # Initialize service
        service = SimpleGraphRAGService("./graphrag/my_graphrag")
        
        # Get project information
        info = service.get_project_info()
        print(f"Project information:")
        print(f"- Entities count: {info.get('entities_count', 'N/A')}")
        print(f"- Relationships count: {info.get('relationships_count', 'N/A')}")
        print(f"- Communities count: {info.get('communities_count', 'N/A')}")
        print()
        
        # Example queries
        questions = [
            ("What is RAG?", "local"),
            ("Summarize the main content", "global"),
            ("What are the features of GraphRAG?", "auto")
        ]
        
        for question, method in questions:
            print(f"Question: {question} (Method: {method})")
            result = service.query(question, method)
            
            if result["success"]:
                print(f"Answer: {result['answer']}")
                print(f"Actual method: {result['method']}")
                print(f"Token usage: {result['metadata']['total_tokens']}")
            else:
                print(f"Error: {result['error']}")
            
            print("-" * 50)
            
    except Exception as e:
        print(f"Demo failed: {e}")
        print("Please ensure:")
        print("1. GraphRAG project is properly initialized")
        print("2. OPENAI_API_KEY environment variable is set")
        print("3. Knowledge graph is built (graphrag index)")

def interactive_chat():
    """Interactive chat"""
    print("GraphRAG Interactive Chat")
    print("Type 'quit' to exit, 'clear' to clear history")
    print()
    
    try:
        chatbot = SimpleGraphRAGChatBot("./graphrag/my_graphrag")
        
        while True:
            user_input = input("You: ").strip()
            
            if user_input.lower() == 'quit':
                break
            elif user_input.lower() == 'clear':
                chatbot.clear_history()
                print("Conversation history cleared")
                continue
            elif not user_input:
                continue
            
            response = chatbot.chat(user_input)
            print(f"Assistant: {response}")
            print()
            
    except KeyboardInterrupt:
        print("\nGoodbye!")
    except Exception as e:
        print(f"Chat failed: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "chat":
        interactive_chat()
    else:
        demo()