"""
FastAPI Application - REST API for DAG Health Monitoring System
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncio
import os
from pathlib import Path

from .dag_builder import DAGBuilder
from .bfs_traversal import BFSTraversal
from .health_checker import HealthChecker, HealthCheckResult
from .health_reporter import HealthReporter
from .graph_visualizer import GraphVisualizer


# Initialize FastAPI app
app = FastAPI(
    title="DAG Health Monitoring API",
    description="System relationship DAG with health monitoring and visualization",
    version="1.0.0"
)

# Global variables
dag_builder: Optional[DAGBuilder] = None
bfs_traversal: Optional[BFSTraversal] = None
health_checks: List[HealthCheckResult] = []


# Request/Response models
class HealthCheckRequest(BaseModel):
    """Request model for health check"""
    timeout: float = 5.0
    include_graph: bool = False


class BFSRequest(BaseModel):
    """Request model for BFS traversal"""
    start_nodes: Optional[List[str]] = None
    by_level: bool = False


class VisualizationRequest(BaseModel):
    """Request model for graph visualization"""
    layout: str = "hierarchical"  # hierarchical, circular, spring
    save_path: Optional[str] = None


@app.on_event("startup")
async def startup_event():
    """Initialize DAG on startup"""
    global dag_builder, bfs_traversal
    
    config_path = "data/system_config.json"
    if not Path(config_path).exists():
        raise RuntimeError(f"Config file not found: {config_path}")
    
    dag_builder = DAGBuilder()
    graph = dag_builder.load_from_file(config_path)
    bfs_traversal = BFSTraversal(graph)
    
    print("✓ DAG loaded successfully")
    stats = dag_builder.get_graph_stats()
    print(f"  Nodes: {stats['num_nodes']}, Edges: {stats['num_edges']}")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "DAG Health Monitoring API",
        "docs": "/docs",
        "version": "1.0.0"
    }


@app.get("/api/graph/info")
async def get_graph_info():
    """Get information about the DAG"""
    if not dag_builder:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        stats = dag_builder.get_graph_stats()
        nodes = [{"id": n.id, "name": n.name} for n in dag_builder.get_all_nodes()]
        edges = [{"from": e[0], "to": e[1]} for e in dag_builder.get_edges()]
        
        return {
            "status": "success",
            "stats": stats,
            "nodes": nodes,
            "edges": edges
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/health")
async def check_health(request: HealthCheckRequest):
    """
    Perform health check on all components
    
    Returns health status for each component and overall system health
    """
    if not dag_builder:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    global health_checks
    
    try:
        # Prepare components list
        components = [
            {
                "id": node.id,
                "name": node.name,
                "url": node.url
            }
            for node in dag_builder.get_all_nodes()
        ]
        
        # Perform health checks
        async with HealthChecker(timeout=request.timeout) as checker:
            health_checks = await checker.check_multiple(components)
        
        # Create reporter
        reporter = HealthReporter(health_checks)
        summary = reporter.get_summary()
        
        response = {
            "status": "success",
            "summary": summary,
            "components": [h.to_dict() for h in health_checks]
        }
        
        if request.include_graph:
            response["graph"] = {
                "nodes": [{"id": n.id, "name": n.name} for n in dag_builder.get_all_nodes()],
                "edges": [{"from": e[0], "to": e[1]} for e in dag_builder.get_edges()]
            }
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/health/report")
async def get_health_report(detailed: bool = False):
    """
    Get health report in JSON format
    
    Uses latest health check results
    """
    if not health_checks:
        raise HTTPException(status_code=400, detail="No health checks performed yet")
    
    try:
        reporter = HealthReporter(health_checks)
        
        if detailed:
            return {
                "status": "success",
                "report": reporter.get_json_format(),
                "table": reporter.get_detailed_table_format()
            }
        else:
            return {
                "status": "success",
                "summary": reporter.get_summary(),
                "failed_components": [
                    h.to_dict() for h in reporter.get_failed_components()
                ]
            }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/graph/bfs")
async def perform_bfs(request: BFSRequest):
    """
    Perform breadth-first search traversal on the graph
    
    Returns nodes in BFS order
    """
    if not bfs_traversal:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        if request.by_level:
            levels = bfs_traversal.traverse_by_level(request.start_nodes)
            return {
                "status": "success",
                "traversal_type": "by_level",
                "levels": levels
            }
        else:
            order = bfs_traversal.traverse(request.start_nodes)
            return {
                "status": "success",
                "traversal_type": "flat",
                "order": order
            }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/graph/topological-sort")
async def get_topological_sort():
    """Get topological sort of the DAG"""
    if not bfs_traversal:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        topo_sort = bfs_traversal.get_topological_sort()
        return {
            "status": "success",
            "topological_sort": topo_sort
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/graph/visualize")
async def visualize_graph(request: VisualizationRequest):
    """
    Generate graph visualization
    
    Supports hierarchical, circular, and spring layouts
    Highlights failed components in red
    """
    if not dag_builder or not bfs_traversal:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        # Ensure output directory exists
        Path("output").mkdir(exist_ok=True)
        
        # Create visualizer
        graph = dag_builder.get_graph()
        node_info = {n.id: {"name": n.name} for n in dag_builder.get_all_nodes()}
        visualizer = GraphVisualizer(graph, node_info)
        
        # Set health status if available
        if health_checks:
            visualizer.set_health_status(health_checks)
        
        # Generate visualization
        if request.layout == "hierarchical":
            save_path = request.save_path or "output/graph.png"
            visualizer.visualize(save_path)
        elif request.layout == "circular":
            save_path = request.save_path or "output/graph_circular.png"
            visualizer.visualize_circular(save_path)
        elif request.layout == "spring":
            save_path = request.save_path or "output/graph_spring.png"
            visualizer.visualize_spring(save_path)
        else:
            raise ValueError(f"Unknown layout: {request.layout}")
        
        return {
            "status": "success",
            "message": f"Graph visualization saved to {save_path}",
            "file_path": save_path
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/graph/image/{layout}")
async def get_graph_image(layout: str = "hierarchical"):
    """
    Get generated graph image
    
    Supported layouts: hierarchical, circular, spring
    """
    try:
        if layout == "hierarchical":
            file_path = "output/graph.png"
        elif layout == "circular":
            file_path = "output/graph_circular.png"
        elif layout == "spring":
            file_path = "output/graph_spring.png"
        else:
            raise HTTPException(status_code=400, detail=f"Unknown layout: {layout}")
        
        if not Path(file_path).exists():
            raise HTTPException(status_code=404, detail=f"Image not found. Generate it first using /api/graph/visualize")
        
        return FileResponse(file_path, media_type="image/png")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/graph/paths")
async def get_paths(start: str = Query(...), end: str = Query(...)):
    """
    Find all paths between two nodes
    
    Args:
        start: Starting node ID
        end: Ending node ID
    
    Returns:
        List of all paths from start to end
    """
    if not bfs_traversal:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        paths = bfs_traversal.get_paths(start, end)
        return {
            "status": "success",
            "start": start,
            "end": end,
            "paths_count": len(paths),
            "paths": paths
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/graph/distance")
async def get_distance(start: str = Query(...), end: str = Query(...)):
    """
    Get shortest distance between two nodes
    
    Args:
        start: Starting node ID
        end: Ending node ID
    
    Returns:
        Shortest path length
    """
    if not bfs_traversal:
        raise HTTPException(status_code=503, detail="DAG not initialized")
    
    try:
        distance = bfs_traversal.get_distance(start, end)
        if distance == -1:
            return {
                "status": "success",
                "start": start,
                "end": end,
                "distance": "No path found"
            }
        return {
            "status": "success",
            "start": start,
            "end": end,
            "distance": distance
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/health/export")
async def export_health_report(format: str = Query("json")):
    """
    Export health report in various formats
    
    Supported formats: json, csv
    """
    if not health_checks:
        raise HTTPException(status_code=400, detail="No health checks performed yet")
    
    try:
        reporter = HealthReporter(health_checks)
        
        Path("output").mkdir(exist_ok=True)
        
        if format == "json":
            filepath = "output/health_report.json"
            reporter.export_to_json_file(filepath)
        elif format == "csv":
            filepath = "output/health_report.csv"
            reporter.export_to_csv(filepath)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return {
            "status": "success",
            "message": f"Report exported to {filepath}",
            "file_path": filepath
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/download/{file_type}")
async def download_file(file_type: str):
    """
    Download generated files
    
    Supported types: graph, report_json, report_csv
    """
    try:
        if file_type == "graph":
            filepath = "output/graph.png"
            media_type = "image/png"
        elif file_type == "report_json":
            filepath = "output/health_report.json"
            media_type = "application/json"
        elif file_type == "report_csv":
            filepath = "output/health_report.csv"
            media_type = "text/csv"
        else:
            raise HTTPException(status_code=400, detail=f"Unknown file type: {file_type}")
        
        if not Path(filepath).exists():
            raise HTTPException(status_code=404, detail=f"File not found: {filepath}")
        
        return FileResponse(filepath, media_type=media_type)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
