"""
BFS Traversal Module - Breadth-First Search implementation for DAG
"""

from typing import List, Dict, Any, Callable, Optional
from collections import deque
import networkx as nx


class BFSTraversal:
    """Breadth-First Search traversal for DAG"""
    
    def __init__(self, graph: nx.DiGraph):
        """
        Initialize BFS traversal
        
        Args:
            graph: NetworkX DiGraph object
        """
        self.graph = graph
    
    def traverse(self, start_nodes: Optional[List[str]] = None) -> List[str]:
        """
        Perform BFS traversal on the graph
        
        Args:
            start_nodes: List of starting node IDs. If None, uses root nodes.
            
        Returns:
            List of node IDs in BFS order
        """
        if start_nodes is None:
            start_nodes = [node for node in self.graph.nodes() 
                          if self.graph.in_degree(node) == 0]
        
        if not start_nodes:
            # If no root nodes, start from first node
            start_nodes = [list(self.graph.nodes())[0]]
        
        visited = set()
        queue = deque(start_nodes)
        result = []
        
        for node in start_nodes:
            visited.add(node)
        
        while queue:
            node = queue.popleft()
            result.append(node)
            
            # Add successors to queue
            for successor in self.graph.successors(node):
                if successor not in visited:
                    visited.add(successor)
                    queue.append(successor)
        
        return result
    
    def traverse_by_level(self, start_nodes: Optional[List[str]] = None) -> List[List[str]]:
        """
        Perform BFS and group nodes by level
        
        Args:
            start_nodes: List of starting node IDs. If None, uses root nodes.
            
        Returns:
            List of lists, where each inner list contains nodes at that level
        """
        if start_nodes is None:
            start_nodes = [node for node in self.graph.nodes() 
                          if self.graph.in_degree(node) == 0]
        
        if not start_nodes:
            start_nodes = [list(self.graph.nodes())[0]]
        
        visited = set(start_nodes)
        levels = [start_nodes]
        
        while True:
            current_level = levels[-1]
            next_level = []
            
            for node in current_level:
                for successor in self.graph.successors(node):
                    if successor not in visited:
                        visited.add(successor)
                        next_level.append(successor)
            
            if not next_level:
                break
            
            levels.append(next_level)
        
        return levels
    
    def traverse_with_callback(self, callback: Callable[[str], Any], 
                              start_nodes: Optional[List[str]] = None) -> List[Any]:
        """
        Perform BFS with a callback function on each node
        
        Args:
            callback: Function to call on each node
            start_nodes: List of starting node IDs. If None, uses root nodes.
            
        Returns:
            List of callback results
        """
        traversal_order = self.traverse(start_nodes)
        results = []
        
        for node in traversal_order:
            try:
                result = callback(node)
                results.append(result)
            except Exception as e:
                results.append({"node": node, "error": str(e)})
        
        return results
    
    def get_paths(self, start_node: str, end_node: str) -> List[List[str]]:
        """
        Find all paths from start to end node using BFS
        
        Args:
            start_node: Starting node ID
            end_node: Ending node ID
            
        Returns:
            List of paths (each path is a list of node IDs)
        """
        try:
            return list(nx.all_simple_paths(self.graph, start_node, end_node))
        except nx.NetworkXNoPath:
            return []
        except nx.NodeNotFound as e:
            raise ValueError(f"Node not found in graph: {str(e)}")
    
    def get_topological_sort(self) -> List[str]:
        """
        Get topological sort of the DAG
        
        Returns:
            List of node IDs in topological order
        """
        try:
            return list(nx.topological_sort(self.graph))
        except nx.NetworkXError as e:
            raise ValueError(f"Graph is not a DAG: {str(e)}")
    
    def get_node_level(self, node_id: str, start_nodes: Optional[List[str]] = None) -> int:
        """
        Get the level of a node in BFS tree
        
        Args:
            node_id: Node ID to find level for
            start_nodes: List of starting node IDs. If None, uses root nodes.
            
        Returns:
            Level of the node (0-indexed from start nodes)
        """
        levels = self.traverse_by_level(start_nodes)
        
        for level_idx, level_nodes in enumerate(levels):
            if node_id in level_nodes:
                return level_idx
        
        raise ValueError(f"Node '{node_id}' not found in graph")
    
    def get_distance(self, start_node: str, end_node: str) -> int:
        """
        Get shortest distance between two nodes
        
        Args:
            start_node: Starting node ID
            end_node: Ending node ID
            
        Returns:
            Shortest path length
        """
        try:
            return nx.shortest_path_length(self.graph, start_node, end_node)
        except (nx.NetworkXNoPath, nx.NodeNotFound) as e:
            return -1
    
    def get_neighbors_by_distance(self, node_id: str, distance: int) -> List[str]:
        """
        Get all nodes at a specific distance from given node
        
        Args:
            node_id: Node ID to start from
            distance: Distance (hops) to search
            
        Returns:
            List of node IDs at the specified distance
        """
        neighbors = []
        
        for target_node in self.graph.nodes():
            d = self.get_distance(node_id, target_node)
            if d == distance:
                neighbors.append(target_node)
        
        return neighbors
