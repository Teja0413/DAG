"""
Health Checker Module - Asynchronous health checking for system components
"""

import asyncio
import aiohttp
import time
from typing import Dict, List, Any, Optional
from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime


class HealthStatus(str, Enum):
    """Health status enum"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a health check for a component"""
    component_id: str
    component_name: str
    status: HealthStatus
    response_time_ms: float
    timestamp: str
    error: Optional[str] = None
    status_code: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


class HealthChecker:
    """Asynchronous health checker for system components"""
    
    def __init__(self, timeout: float = 5.0, retries: int = 2):
        """
        Initialize health checker
        
        Args:
            timeout: Request timeout in seconds
            retries: Number of retries for failed checks
        """
        self.timeout = timeout
        self.retries = retries
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        """Context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if self.session:
            await self.session.close()
    
    async def check_health(self, component_id: str, component_name: str, 
                          url: str) -> HealthCheckResult:
        """
        Check health of a single component
        
        Args:
            component_id: Unique component identifier
            component_name: Human-readable component name
            url: Health check endpoint URL
            
        Returns:
            HealthCheckResult object
        """
        if not self.session:
            raise RuntimeError("Session not initialized. Use async with statement.")
        
        start_time = time.time()
        last_error = None
        status_code = None
        
        for attempt in range(self.retries):
            try:
                async with self.session.get(
                    url, 
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    response_time_ms = (time.time() - start_time) * 1000
                    status_code = response.status
                    
                    if response.status == 200:
                        return HealthCheckResult(
                            component_id=component_id,
                            component_name=component_name,
                            status=HealthStatus.HEALTHY,
                            response_time_ms=response_time_ms,
                            timestamp=datetime.utcnow().isoformat(),
                            status_code=status_code
                        )
                    else:
                        last_error = f"HTTP {response.status}"
                        
            except asyncio.TimeoutError:
                last_error = "Request timeout"
            except aiohttp.ClientError as e:
                last_error = f"Connection error: {str(e)}"
            except Exception as e:
                last_error = f"Error: {str(e)}"
            
            # Wait before retry (exponential backoff)
            if attempt < self.retries - 1:
                await asyncio.sleep(0.5 * (2 ** attempt))
        
        # All retries failed
        response_time_ms = (time.time() - start_time) * 1000
        return HealthCheckResult(
            component_id=component_id,
            component_name=component_name,
            status=HealthStatus.UNHEALTHY,
            response_time_ms=response_time_ms,
            timestamp=datetime.utcnow().isoformat(),
            error=last_error,
            status_code=status_code
        )
    
    async def check_multiple(self, components: List[Dict[str, str]]) -> List[HealthCheckResult]:
        """
        Check health of multiple components concurrently
        
        Args:
            components: List of dicts with 'id', 'name', and 'url' keys
            
        Returns:
            List of HealthCheckResult objects
        """
        tasks = [
            self.check_health(comp["id"], comp["name"], comp["url"])
            for comp in components
        ]
        return await asyncio.gather(*tasks)
    
    async def check_by_levels(self, components: List[Dict[str, str]], 
                             levels: List[List[str]]) -> Dict[int, List[HealthCheckResult]]:
        """
        Check health of components level by level
        
        Args:
            components: List of dicts with 'id', 'name', and 'url' keys
            levels: List of levels, each containing component IDs
            
        Returns:
            Dictionary mapping level index to list of HealthCheckResult objects
        """
        results = {}
        component_map = {comp["id"]: comp for comp in components}
        
        for level_idx, level_nodes in enumerate(levels):
            level_components = [
                component_map[node_id] for node_id in level_nodes
                if node_id in component_map
            ]
            results[level_idx] = await self.check_multiple(level_components)
        
        return results
    
    @staticmethod
    def get_overall_status(health_checks: List[HealthCheckResult]) -> HealthStatus:
        """
        Calculate overall system health status
        
        Args:
            health_checks: List of HealthCheckResult objects
            
        Returns:
            Overall system HealthStatus
        """
        if not health_checks:
            return HealthStatus.UNKNOWN
        
        healthy_count = sum(1 for h in health_checks if h.status == HealthStatus.HEALTHY)
        total_count = len(health_checks)
        healthy_ratio = healthy_count / total_count
        
        if healthy_ratio == 1.0:
            return HealthStatus.HEALTHY
        elif healthy_ratio >= 0.5:
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.UNHEALTHY
    
    @staticmethod
    def get_summary_stats(health_checks: List[HealthCheckResult]) -> Dict[str, Any]:
        """
        Get summary statistics from health checks
        
        Args:
            health_checks: List of HealthCheckResult objects
            
        Returns:
            Dictionary with summary statistics
        """
        if not health_checks:
            return {}
        
        response_times = [h.response_time_ms for h in health_checks]
        
        return {
            "total_components": len(health_checks),
            "healthy": sum(1 for h in health_checks if h.status == HealthStatus.HEALTHY),
            "unhealthy": sum(1 for h in health_checks if h.status == HealthStatus.UNHEALTHY),
            "degraded": sum(1 for h in health_checks if h.status == HealthStatus.DEGRADED),
            "unknown": sum(1 for h in health_checks if h.status == HealthStatus.UNKNOWN),
            "avg_response_time_ms": sum(response_times) / len(response_times),
            "min_response_time_ms": min(response_times),
            "max_response_time_ms": max(response_times),
        }


async def run_health_check(components: List[Dict[str, str]], 
                          timeout: float = 5.0) -> List[HealthCheckResult]:
    """
    Convenience function to run health checks
    
    Args:
        components: List of component dicts with 'id', 'name', and 'url'
        timeout: Request timeout in seconds
        
    Returns:
        List of HealthCheckResult objects
    """
    async with HealthChecker(timeout=timeout) as checker:
        return await checker.check_multiple(components)
