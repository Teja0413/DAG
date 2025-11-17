"""
DAG Builder Module - Converts JSON system relationships into a Directed Acyclic Graph
"""

import json
import networkx as nx
from pathlib import Path
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class NodeConfig(BaseModel):
    """Configuration for a graph node (component)"""
    id: str
    name: str
    url: str


class EdgeConfig(BaseModel):
    """Configuration for a graph edge (dependency)"""
    source: str = Field(alias="from")
    target: str = Field(alias="to")
    
    class Config:
        populate_by_name = True


class SystemConfig(BaseModel):
    """System configuration model"""
    nodes: List[NodeConfig]
    edges: List[EdgeConfig]


class DAGBuilder:
    """Builder class to convert JSON to DAG (Directed Acyclic Graph)"""
    
    def __init__(self):
        self.graph: Optional[nx.DiGraph] = None
        self.nodes_map: Dict[str, NodeConfig] = {}
        
    def load_from_file(self, config_path: str) -> nx.DiGraph:
        """
        Load system configuration from JSON file and build DAG
        
        Args:
            config_path: Path to JSON configuration file
            
        Returns:
            NetworkX DiGraph object
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If configuration is invalid or has cycles
        """
        if not Path(config_path).exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
            
        with open(config_path, 'r') as f:
            config_data = json.load(f)
            
        return self.build_from_dict(config_data)
    
    def build_from_dict(self, config_dict: Dict[str, Any]) -> nx.DiGraph:
        """
        Build DAG from dictionary configuration
        
        Args:
            config_dict: Dictionary with 'nodes' and 'edges' keys
            
        Returns:
            NetworkX DiGraph object
            
        Raises:
            ValueError: If configuration is invalid or has cycles
        """
        try:
            config = SystemConfig(**config_dict)
        except Exception as e:
            raise ValueError(f"Invalid configuration: {str(e)}")
        
        # Create directed graph
        self.graph = nx.DiGraph()
        self.nodes_map = {}
        
        # Add nodes
        for node in config.nodes:
            self.graph.add_node(node.id, name=node.name, url=node.url)
            self.nodes_map[node.id] = node
        
        # Add edges
        for edge in config.edges:
            if edge.source not in self.nodes_map:
                raise ValueError(f"Source node '{edge.source}' not found in nodes")
            if edge.target not in self.nodes_map:
                raise ValueError(f"Target node '{edge.target}' not found in nodes")
                
            self.graph.add_edge(edge.source, edge.target)
        
        # Verify it's acyclic
        if not nx.is_directed_acyclic_graph(self.graph):
            raise ValueError("Graph contains cycles. A DAG must be acyclic.")
        
        return self.graph
    
    def get_graph(self) -> nx.DiGraph:
        """Get the current graph"""
        if self.graph is None:
            raise ValueError("Graph not yet built. Call load_from_file or build_from_dict first.")
        return self.graph
    
    def get_node_info(self, node_id: str) -> NodeConfig:
        """Get node information"""
        if node_id not in self.nodes_map:
            raise ValueError(f"Node '{node_id}' not found")
        return self.nodes_map[node_id]
    
    def get_all_nodes(self) -> List[NodeConfig]:
        """Get all nodes in the graph"""
        return list(self.nodes_map.values())
    
    def get_edges(self) -> List[tuple]:
        """Get all edges in the graph"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
        return list(self.graph.edges())
    
    def get_predecessors(self, node_id: str) -> List[str]:
        """Get all nodes that depend on this node (have edges to this node)"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
        return list(self.graph.predecessors(node_id))
    
    def get_successors(self, node_id: str) -> List[str]:
        """Get all nodes this node depends on"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
        return list(self.graph.successors(node_id))
    
    def get_root_nodes(self) -> List[str]:
        """Get root nodes (no incoming edges)"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
        return [node for node in self.graph.nodes() if self.graph.in_degree(node) == 0]
    
    def get_leaf_nodes(self) -> List[str]:
        """Get leaf nodes (no outgoing edges)"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
        return [node for node in self.graph.nodes() if self.graph.out_degree(node) == 0]
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """Get graph statistics"""
        if self.graph is None:
            raise ValueError("Graph not yet built")
            
        return {
            "num_nodes": self.graph.number_of_nodes(),
            "num_edges": self.graph.number_of_edges(),
            "is_dag": nx.is_directed_acyclic_graph(self.graph),
            "is_connected": nx.is_weakly_connected(self.graph),
            "root_nodes": self.get_root_nodes(),
            "leaf_nodes": self.get_leaf_nodes(),
        }
