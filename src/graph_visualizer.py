"""
Graph Visualizer Module - Visualize DAG with health status
"""

import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from typing import List, Dict, Optional
from .health_checker import HealthCheckResult, HealthStatus


class GraphVisualizer:
    """Visualize DAG with health status"""
    
    def __init__(self, graph: nx.DiGraph, node_info: Dict[str, Dict] = None):
        """
        Initialize visualizer
        
        Args:
            graph: NetworkX DiGraph object
            node_info: Dict mapping node IDs to node information
        """
        self.graph = graph
        self.node_info = node_info or {}
        self.health_status_map: Dict[str, HealthStatus] = {}
    
    def set_health_status(self, health_checks: List[HealthCheckResult]) -> None:
        """
        Set health status from health check results
        
        Args:
            health_checks: List of HealthCheckResult objects
        """
        self.health_status_map = {
            h.component_id: h.status 
            for h in health_checks
        }
    
    def get_node_color(self, node_id: str) -> str:
        """
        Get node color based on health status
        
        Args:
            node_id: Node ID
            
        Returns:
            Color string
        """
        status = self.health_status_map.get(node_id, HealthStatus.UNKNOWN)
        
        if status == HealthStatus.HEALTHY:
            return "#90EE90"  # Light green
        elif status == HealthStatus.UNHEALTHY:
            return "#FF6B6B"  # Light red
        elif status == HealthStatus.DEGRADED:
            return "#FFD700"  # Gold
        else:
            return "#D3D3D3"  # Light gray
    
    def visualize(self, filepath: str = "output/graph.png", figsize: tuple = (14, 10)) -> None:
        """
        Generate and save graph visualization
        
        Args:
            filepath: Path to save the visualization
            figsize: Figure size as (width, height)
        """
        plt.figure(figsize=figsize)
        
        # Use hierarchical layout for DAG
        pos = self._get_hierarchical_layout()
        
        # Draw nodes
        node_colors = [self.get_node_color(node) for node in self.graph.nodes()]
        node_labels = {
            node: self.node_info.get(node, {}).get("name", node)
            for node in self.graph.nodes()
        }
        
        nx.draw_networkx_nodes(
            self.graph, pos,
            node_color=node_colors,
            node_size=2000,
            alpha=0.9
        )
        
        # Draw edges
        nx.draw_networkx_edges(
            self.graph, pos,
            edge_color="gray",
            arrows=True,
            arrowsize=20,
            arrowstyle="->",
            connectionstyle="arc3,rad=0.1",
            width=2
        )
        
        # Draw labels
        nx.draw_networkx_labels(
            self.graph, pos,
            labels=node_labels,
            font_size=9,
            font_weight="bold"
        )
        
        # Create legend
        self._create_legend()
        
        plt.title("System Component Graph - Health Status", fontsize=16, fontweight="bold")
        plt.axis("off")
        plt.tight_layout()
        
        # Save figure
        plt.savefig(filepath, dpi=300, bbox_inches="tight")
        print(f"Graph saved to {filepath}")
        plt.close()
    
    def _get_hierarchical_layout(self) -> Dict:
        """
        Get hierarchical layout for DAG nodes
        
        Returns:
            Dictionary mapping node IDs to (x, y) positions
        """
        # Use topological sort to determine levels
        try:
            topo_order = list(nx.topological_sort(self.graph))
        except nx.NetworkXError:
            # If not DAG, use spring layout
            return nx.spring_layout(self.graph, seed=42)
        
        # Assign levels based on longest path from root
        levels = {}
        for node in topo_order:
            # Find longest path to this node
            max_level = 0
            for predecessor in self.graph.predecessors(node):
                max_level = max(max_level, levels.get(predecessor, 0) + 1)
            levels[node] = max_level
        
        # Organize nodes by level
        level_nodes = {}
        for node, level in levels.items():
            if level not in level_nodes:
                level_nodes[level] = []
            level_nodes[level].append(node)
        
        # Create positions
        pos = {}
        max_level = max(levels.values()) if levels else 0
        
        for level, nodes in level_nodes.items():
            num_nodes = len(nodes)
            for i, node in enumerate(nodes):
                x = (i - num_nodes / 2) * 2
                y = -(level * 3)  # Negative y to have root at top
                pos[node] = (x, y)
        
        return pos
    
    def _create_legend(self) -> None:
        """Create legend for the graph"""
        healthy_patch = mpatches.Patch(color="#90EE90", label="Healthy")
        degraded_patch = mpatches.Patch(color="#FFD700", label="Degraded")
        unhealthy_patch = mpatches.Patch(color="#FF6B6B", label="Unhealthy")
        unknown_patch = mpatches.Patch(color="#D3D3D3", label="Unknown")
        
        plt.legend(
            handles=[healthy_patch, degraded_patch, unhealthy_patch, unknown_patch],
            loc="upper left",
            fontsize=10
        )
    
    def visualize_circular(self, filepath: str = "output/graph_circular.png") -> None:
        """
        Generate circular layout visualization
        
        Args:
            filepath: Path to save the visualization
        """
        plt.figure(figsize=(12, 12))
        
        pos = nx.circular_layout(self.graph)
        
        # Draw nodes
        node_colors = [self.get_node_color(node) for node in self.graph.nodes()]
        node_labels = {
            node: self.node_info.get(node, {}).get("name", node)
            for node in self.graph.nodes()
        }
        
        nx.draw_networkx_nodes(
            self.graph, pos,
            node_color=node_colors,
            node_size=2000,
            alpha=0.9
        )
        
        # Draw edges
        nx.draw_networkx_edges(
            self.graph, pos,
            edge_color="gray",
            arrows=True,
            arrowsize=20,
            width=2
        )
        
        # Draw labels
        nx.draw_networkx_labels(
            self.graph, pos,
            labels=node_labels,
            font_size=9,
            font_weight="bold"
        )
        
        self._create_legend()
        
        plt.title("System Component Graph (Circular) - Health Status", 
                 fontsize=16, fontweight="bold")
        plt.axis("off")
        plt.tight_layout()
        
        plt.savefig(filepath, dpi=300, bbox_inches="tight")
        print(f"Graph saved to {filepath}")
        plt.close()
    
    def visualize_spring(self, filepath: str = "output/graph_spring.png") -> None:
        """
        Generate spring layout visualization
        
        Args:
            filepath: Path to save the visualization
        """
        plt.figure(figsize=(12, 12))
        
        pos = nx.spring_layout(self.graph, k=2, iterations=50, seed=42)
        
        # Draw nodes
        node_colors = [self.get_node_color(node) for node in self.graph.nodes()]
        node_labels = {
            node: self.node_info.get(node, {}).get("name", node)
            for node in self.graph.nodes()
        }
        
        nx.draw_networkx_nodes(
            self.graph, pos,
            node_color=node_colors,
            node_size=2000,
            alpha=0.9
        )
        
        # Draw edges
        nx.draw_networkx_edges(
            self.graph, pos,
            edge_color="gray",
            arrows=True,
            arrowsize=20,
            width=2
        )
        
        # Draw labels
        nx.draw_networkx_labels(
            self.graph, pos,
            labels=node_labels,
            font_size=9,
            font_weight="bold"
        )
        
        self._create_legend()
        
        plt.title("System Component Graph (Spring Layout) - Health Status", 
                 fontsize=16, fontweight="bold")
        plt.axis("off")
        plt.tight_layout()
        
        plt.savefig(filepath, dpi=300, bbox_inches="tight")
        print(f"Graph saved to {filepath}")
        plt.close()
