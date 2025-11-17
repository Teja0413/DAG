#!/usr/bin/env python
"""
Main entry point for DAG Health API
"""

import asyncio
import argparse
import sys
from pathlib import Path
from src.dag_builder import DAGBuilder
from src.bfs_traversal import BFSTraversal
from src.health_checker import HealthChecker, run_health_check
from src.health_reporter import HealthReporter
from src.graph_visualizer import GraphVisualizer


async def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description="DAG Health Monitoring System"
    )
    parser.add_argument(
        "command",
        choices=["run-api", "check-health", "visualize", "bfs-traverse"],
        help="Command to execute"
    )
    parser.add_argument(
        "--config",
        default="data/system_config.json",
        help="Path to system configuration JSON file"
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Health check timeout in seconds"
    )
    parser.add_argument(
        "--output",
        default="output/graph.png",
        help="Output file path for visualizations"
    )
    parser.add_argument(
        "--layout",
        choices=["hierarchical", "circular", "spring"],
        default="hierarchical",
        help="Graph layout type"
    )
    parser.add_argument(
        "--detailed",
        action="store_true",
        help="Show detailed report"
    )
    
    args = parser.parse_args()
    
    # Check if config file exists
    if not Path(args.config).exists():
        print(f"Error: Config file not found: {args.config}")
        sys.exit(1)
    
    if args.command == "run-api":
        # Run FastAPI server
        import uvicorn
        print("Starting API server...")
        uvicorn.run(
            "src.api:app",
            host="0.0.0.0",
            port=8000,
            reload=True
        )
    
    elif args.command == "check-health":
        # Run health checks
        print(f"Loading configuration from {args.config}...")
        builder = DAGBuilder()
        graph = builder.load_from_file(args.config)
        
        print("Performing health checks...")
        components = [
            {"id": n.id, "name": n.name, "url": n.url}
            for n in builder.get_all_nodes()
        ]
        
        async with HealthChecker(timeout=args.timeout) as checker:
            health_checks = await checker.check_multiple(components)
        
        # Generate report
        reporter = HealthReporter(health_checks)
        reporter.print_report(detailed=args.detailed)
        
        # Save report
        Path("output").mkdir(exist_ok=True)
        reporter.export_to_json_file("output/health_report.json")
        reporter.export_to_csv("output/health_report.csv")
        print("✓ Reports saved to output/")
    
    elif args.command == "visualize":
        # Generate graph visualization
        print(f"Loading configuration from {args.config}...")
        builder = DAGBuilder()
        graph = builder.load_from_file(args.config)
        
        print("Generating graph visualization...")
        node_info = {n.id: {"name": n.name} for n in builder.get_all_nodes()}
        visualizer = GraphVisualizer(graph, node_info)
        
        Path("output").mkdir(exist_ok=True)
        
        if args.layout == "hierarchical":
            visualizer.visualize(args.output)
        elif args.layout == "circular":
            visualizer.visualize_circular(args.output)
        elif args.layout == "spring":
            visualizer.visualize_spring(args.output)
        
        print(f"✓ Graph saved to {args.output}")
    
    elif args.command == "bfs-traverse":
        # Perform BFS traversal
        print(f"Loading configuration from {args.config}...")
        builder = DAGBuilder()
        graph = builder.load_from_file(args.config)
        
        bfs = BFSTraversal(graph)
        print("\nBFS Traversal (by level):")
        levels = bfs.traverse_by_level()
        
        for level_idx, level_nodes in enumerate(levels):
            print(f"  Level {level_idx}: {', '.join(level_nodes)}")
        
        print("\nTopological Sort:")
        topo_sort = bfs.get_topological_sort()
        print(f"  {' -> '.join(topo_sort)}")
        
        print("\nGraph Statistics:")
        stats = builder.get_graph_stats()
        print(f"  Nodes: {stats['num_nodes']}")
        print(f"  Edges: {stats['num_edges']}")
        print(f"  Is DAG: {stats['is_dag']}")
        print(f"  Is Connected: {stats['is_connected']}")


if __name__ == "__main__":
    asyncio.run(main())
