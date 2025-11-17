"""
Test suite for DAG API
"""

import pytest
import asyncio
import json
from pathlib import Path
import tempfile

from src.dag_builder import DAGBuilder, SystemConfig
from src.bfs_traversal import BFSTraversal
from src.health_checker import HealthChecker, HealthStatus
from src.health_reporter import HealthReporter


# Sample configuration for testing
SAMPLE_CONFIG = {
    "nodes": [
        {"id": "api", "name": "API", "url": "http://localhost:8000/health"},
        {"id": "auth", "name": "Auth", "url": "http://localhost:8001/health"},
        {"id": "db", "name": "Database", "url": "http://localhost:5432/health"},
        {"id": "cache", "name": "Cache", "url": "http://localhost:6379/health"}
    ],
    "edges": [
        {"from": "api", "to": "auth"},
        {"from": "auth", "to": "db"},
        {"from": "api", "to": "cache"}
    ]
}


class TestDAGBuilder:
    """Test DAG builder functionality"""
    
    def test_build_from_dict(self):
        """Test building DAG from dictionary"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        
        assert graph.number_of_nodes() == 4
        assert graph.number_of_edges() == 3
    
    def test_validate_acyclic(self):
        """Test that cyclic graphs are rejected"""
        builder = DAGBuilder()
        cyclic_config = {
            "nodes": [
                {"id": "a", "name": "A", "url": "http://localhost/a"},
                {"id": "b", "name": "B", "url": "http://localhost/b"},
                {"id": "c", "name": "C", "url": "http://localhost/c"}
            ],
            "edges": [
                {"from": "a", "to": "b"},
                {"from": "b", "to": "c"},
                {"from": "c", "to": "a"}  # Creates cycle
            ]
        }
        
        with pytest.raises(ValueError, match="contains cycles"):
            builder.build_from_dict(cyclic_config)
    
    def test_get_root_nodes(self):
        """Test finding root nodes"""
        builder = DAGBuilder()
        builder.build_from_dict(SAMPLE_CONFIG)
        
        root_nodes = builder.get_root_nodes()
        assert "api" in root_nodes
    
    def test_get_leaf_nodes(self):
        """Test finding leaf nodes"""
        builder = DAGBuilder()
        builder.build_from_dict(SAMPLE_CONFIG)
        
        leaf_nodes = builder.get_leaf_nodes()
        assert "db" in leaf_nodes or "cache" in leaf_nodes
    
    def test_get_successors(self):
        """Test getting successor nodes"""
        builder = DAGBuilder()
        builder.build_from_dict(SAMPLE_CONFIG)
        
        successors = builder.get_successors("api")
        assert "auth" in successors
        assert "cache" in successors
    
    def test_get_predecessors(self):
        """Test getting predecessor nodes"""
        builder = DAGBuilder()
        builder.build_from_dict(SAMPLE_CONFIG)
        
        predecessors = builder.get_predecessors("db")
        assert "auth" in predecessors
    
    def test_invalid_node_reference(self):
        """Test that invalid node references are caught"""
        builder = DAGBuilder()
        invalid_config = {
            "nodes": [
                {"id": "a", "name": "A", "url": "http://localhost/a"}
            ],
            "edges": [
                {"from": "a", "to": "nonexistent"}
            ]
        }
        
        with pytest.raises(ValueError, match="not found"):
            builder.build_from_dict(invalid_config)


class TestBFSTraversal:
    """Test BFS traversal functionality"""
    
    def test_basic_traversal(self):
        """Test basic BFS traversal"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        order = bfs.traverse()
        assert len(order) == 4
        assert "api" in order
    
    def test_traversal_by_level(self):
        """Test BFS traversal grouped by level"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        levels = bfs.traverse_by_level()
        assert len(levels) > 0
        assert "api" in levels[0]
    
    def test_topological_sort(self):
        """Test topological sort"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        topo_order = bfs.get_topological_sort()
        assert len(topo_order) == 4
        assert topo_order[0] == "api"
    
    def test_get_paths(self):
        """Test finding paths between nodes"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        paths = bfs.get_paths("api", "db")
        assert len(paths) > 0
    
    def test_get_distance(self):
        """Test finding distance between nodes"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        distance = bfs.get_distance("api", "auth")
        assert distance == 1
    
    def test_no_path_exists(self):
        """Test when no path exists between nodes"""
        builder = DAGBuilder()
        graph = builder.build_from_dict(SAMPLE_CONFIG)
        bfs = BFSTraversal(graph)
        
        distance = bfs.get_distance("db", "api")
        assert distance == -1


class TestHealthChecker:
    """Test health checker functionality"""
    
    @pytest.mark.asyncio
    async def test_health_check_creation(self):
        """Test health check result creation"""
        async with HealthChecker(timeout=2.0) as checker:
            # Test that checker initializes properly
            assert checker.timeout == 2.0
            assert checker.retries == 2
    
    def test_get_overall_status_all_healthy(self):
        """Test overall status when all components are healthy"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            ),
            HealthCheckResult(
                component_id="b",
                component_name="B",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            )
        ]
        
        overall = HealthChecker.get_overall_status(results)
        assert overall == HealthStatus.HEALTHY
    
    def test_get_overall_status_mixed(self):
        """Test overall status with mixed health states"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            ),
            HealthCheckResult(
                component_id="b",
                component_name="B",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat(),
                error="Timeout"
            )
        ]
        
        overall = HealthChecker.get_overall_status(results)
        assert overall == HealthStatus.DEGRADED


class TestHealthReporter:
    """Test health reporter functionality"""
    
    def test_reporter_initialization(self):
        """Test reporter initialization"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            )
        ]
        
        reporter = HealthReporter(results)
        assert len(reporter.health_checks) == 1
    
    def test_get_summary(self):
        """Test generating summary"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            )
        ]
        
        reporter = HealthReporter(results)
        summary = reporter.get_summary()
        
        assert summary["total_components"] == 1
        assert summary["healthy_count"] == 1
        assert summary["overall_status"] == "healthy"
    
    def test_get_table_format(self):
        """Test generating table format report"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            )
        ]
        
        reporter = HealthReporter(results)
        table = reporter.get_table_format()
        
        assert isinstance(table, str)
        assert "Component ID" in table
    
    def test_export_to_json(self):
        """Test exporting to JSON"""
        from src.health_checker import HealthCheckResult
        from datetime import datetime
        
        results = [
            HealthCheckResult(
                component_id="a",
                component_name="A",
                status=HealthStatus.HEALTHY,
                response_time_ms=100.0,
                timestamp=datetime.utcnow().isoformat()
            )
        ]
        
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "report.json"
            reporter = HealthReporter(results)
            reporter.export_to_json_file(str(filepath))
            
            assert filepath.exists()
            with open(filepath) as f:
                data = json.load(f)
                assert "summary" in data
                assert "components" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
