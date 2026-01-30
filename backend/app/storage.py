import os
from typing import List
from llama_index.core import VectorStoreIndex, Document, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.graph_stores.neo4j import Neo4jGraphStore
from llama_index.core import Settings
import chromadb
from neo4j import GraphDatabase
from .schema import MentalModelExtraction, Entity, Relationship

class HybridStorage:
    def __init__(self):
        # Initialize ChromaDB
        chroma_client = chromadb.PersistentClient(path=os.getenv("CHROMA_DB_PATH", "./data/chroma"))
        chroma_collection = chroma_client.get_or_create_collection("rag_chunks")
        self.vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        self.storage_context = StorageContext.from_defaults(vector_store=self.vector_store)
        
        # Initialize Neo4j Driver (Direct driver for custom Cypher queries)
        self.neo4j_driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "password"))
        )
        
        # Load Index wrapper around Vector Store
        self.index = VectorStoreIndex.from_vector_store(
            self.vector_store,
            storage_context=self.storage_context,
            embed_model=Settings.embed_model
        )

    def save_chunks_to_vector(self, chunks: List[str], metadata: List[dict]):
        """
        Saves raw text chunks to vector store for retrieval.
        """
        documents = [
            Document(text=chunk, metadata=meta) 
            for chunk, meta in zip(chunks, metadata)
        ]
        # Insert documents into the index (and thus ChromaDB)
        self.index.insert_nodes(documents)

    def get_index(self):
        return self.index


    def save_model_to_graph(self, extraction: MentalModelExtraction, source_id: str):
        """
        Writes the structured extraction to Neo4j.
        """
        with self.neo4j_driver.session() as session:
            # 1. Merge Entities
            for entity in extraction.entities:
                session.run(
                    """
                    MERGE (e:Entity {name: $name})
                    SET e.type = $type, e.description = $desc
                    """,
                    name=entity.name, type=entity.type.value, desc=entity.description
                )

            # 2. Merge Relationships
            for rel in extraction.relationships:
                query = """
                MATCH (a:Entity {name: $source})
                MATCH (b:Entity {name: $target})
                MERGE (a)-[r:RELATION {type: $rel_type}]->(b)
                SET r += $attributes
                """
                session.run(
                    query,
                    source=rel.source, 
                    target=rel.target, 
                    rel_type=rel.relation, 
                    attributes=rel.attributes
                )
            
            # 3. Create Fact Nodes and link to Entities (Deduplicated)
            for fact in extraction.facts:
                session.run(
                    """
                    MERGE (f:Fact {content: $content})
                    SET f.confidence = $conf, f.source = $src
                    WITH f
                    MATCH (e:Entity) WHERE e.name IN $entities
                    MERGE (f)-[:MENTIONS]->(e)
                    """,
                    content=fact.content, 
                    conf=fact.confidence.value, 
                    src=fact.source_chunk_id,
                    entities=fact.entities
                )

    def get_graph_data(self):
        """
        Retrieves all nodes and relationships for React Flow visualization.
        """
        with self.neo4j_driver.session() as session:
            # Fetch Entities
            result_nodes = session.run("MATCH (n) RETURN n")
            nodes = []
            for record in result_nodes:
                node = record["n"]
                # Determine basic style based on labels
                labels = list(node.labels)
                color = "#6366f1" # Default Indigo
                if "Fact" in labels:
                    color = "#1e293b" # Slate
                    # Text wrapping logic for labels could be done here or in frontend
                    # We will output a slightly longer label and use frontend css to wrap
                    content = node.get('content', '')
                    label_text = f"Fact: {content[:60]}..." if len(content) > 60 else f"Fact: {content}"
                    width = 250
                elif "Entity" in labels:
                    color = "#4f46e5" # Indigo 600
                    label_text = node.get("name", "Unknown")
                    width = 180
                else:
                    label_text = str(node.id)
                    width = 150

                nodes.append({
                    "id": str(node.element_id), # Neo4j 5.x uses element_id
                    "data": {"label": label_text, "details": dict(node)},
                    # Random position initially, let frontend handle layout or Dagre
                    "position": {"x": 0, "y": 0}, 
                    "style": {
                        "background": color, 
                        "color": "white", 
                        "border": "1px solid #ffffff20", 
                        "width": width,
                        "fontSize": "12px",
                        "textAlign": "center",
                        "padding": "10px",
                        "borderRadius": "8px",
                    }
                })

            # Fetch Relationships
            result_rels = session.run("MATCH ()-[r]->() RETURN r, startNode(r) as start, endNode(r) as end")
            edges = []
            for record in result_rels:
                rel = record["r"]
                start = record["start"]
                end = record["end"]
                
                edges.append({
                    "id": str(rel.element_id),
                    "source": str(start.element_id),
                    "target": str(end.element_id),
                    "label": rel.type,
                    "animated": True,
                    "style": {"stroke": "#94a3b8"}
                })

            return {"nodes": nodes, "edges": edges}

    def get_subgraph(self, node_names: List[str]):
        """
        Retrieves the subgraph (1-hop neighbors) for a given list of node names/IDs.
        """
        if not node_names:
            return {"nodes": [], "edges": []}

        with self.neo4j_driver.session() as session:
            # Match 1-hop neighbors
            query = """
            MATCH (n) WHERE n.name IN $names OR n.id IN $names OR elementId(n) IN $names
            OPTIONAL MATCH (n)-[r]-(m)
            RETURN n, r, m
            """
            result = session.run(query, names=node_names)
            
            nodes_dict = {}
            edges_dict = {}
            
            for record in result:
                n = record["n"]
                r = record["r"]
                m = record["m"]
                
                # Add central node
                if n.element_id not in nodes_dict:
                    nodes_dict[n.element_id] = n
                
                # Add neighbor and edge
                if r is not None and m is not None:
                    if m.element_id not in nodes_dict:
                        nodes_dict[m.element_id] = m
                    
                    if r.element_id not in edges_dict:
                        edges_dict[r.element_id] = {
                            "id": str(r.element_id),
                            "source": str(r.start_node.element_id),
                            "target": str(r.end_node.element_id),
                            "label": r.type,
                            "animated": True,
                            "style": {"stroke": "#f59e0b", "strokeWidth": 2} # Amber highlight
                        }
            
            # Format Nodes
            formatted_nodes = []
            for element_id, node in nodes_dict.items():
                labels = list(node.labels)
                color = "#6366f1"
                width = 150
                label_text = str(node.id)

                if "Fact" in labels:
                    color = "#1e293b"
                    content = node.get('content', '')
                    label_text = f"Fact: {content[:60]}..." if len(content) > 60 else f"Fact: {content}"
                    width = 250
                elif "Entity" in labels:
                    color = "#4f46e5"
                    label_text = node.get("name", "Unknown")
                    width = 180

                formatted_nodes.append({
                    "id": str(element_id),
                    "data": {"label": label_text, "details": dict(node)},
                    "position": {"x": 0, "y": 0}, # Frontend handles layout
                    "style": {
                        "background": color, 
                        "color": "white", 
                        "border": "1px solid #f59e0b", # Highlight border
                        "width": width,
                        "fontSize": "12px",
                        "textAlign": "center",
                        "padding": "10px",
                        "borderRadius": "8px",
                    }
                })
                
            return {"nodes": formatted_nodes, "edges": list(edges_dict.values())}

    def close(self):
        self.neo4j_driver.close()
