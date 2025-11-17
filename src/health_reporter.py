"""
Health Reporter Module - Generate health status reports in various formats
"""

from typing import List, Dict, Any
from tabulate import tabulate
from datetime import datetime
from .health_checker import HealthCheckResult, HealthStatus


class HealthReporter:
    """Generate health status reports"""
    
    def __init__(self, health_checks: List[HealthCheckResult]):
        """
        Initialize reporter with health check results
        
        Args:
            health_checks: List of HealthCheckResult objects
        """
        self.health_checks = health_checks
    
    def get_overall_status(self) -> HealthStatus:
        """Get overall system status"""
        if not self.health_checks:
            return HealthStatus.UNKNOWN
        
        healthy_count = sum(
            1 for h in self.health_checks 
            if h.status == HealthStatus.HEALTHY
        )
        total_count = len(self.health_checks)
        healthy_ratio = healthy_count / total_count
        
        if healthy_ratio == 1.0:
            return HealthStatus.HEALTHY
        elif healthy_ratio >= 0.5:
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.UNHEALTHY
    
    def get_table_format(self) -> str:
        """
        Get health report in table format
        
        Returns:
            Formatted table string
        """
        headers = ["Component ID", "Component Name", "Status", "Response Time (ms)", 
                   "Error"]
        rows = []
        
        for check in self.health_checks:
            rows.append([
                check.component_id,
                check.component_name,
                check.status.value.upper(),
                f"{check.response_time_ms:.2f}",
                check.error or "-"
            ])
        
        return tabulate(rows, headers=headers, tablefmt="grid")
    
    def get_detailed_table_format(self) -> str:
        """
        Get detailed health report in table format
        
        Returns:
            Formatted detailed table string
        """
        headers = ["Component ID", "Component Name", "Status", 
                   "Response Time (ms)", "Status Code", "Timestamp", "Error"]
        rows = []
        
        for check in self.health_checks:
            rows.append([
                check.component_id,
                check.component_name,
                check.status.value.upper(),
                f"{check.response_time_ms:.2f}",
                check.status_code or "-",
                check.timestamp,
                check.error or "-"
            ])
        
        return tabulate(rows, headers=headers, tablefmt="grid")
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary of health status
        
        Returns:
            Dictionary with summary information
        """
        healthy_count = sum(
            1 for h in self.health_checks 
            if h.status == HealthStatus.HEALTHY
        )
        unhealthy_count = sum(
            1 for h in self.health_checks 
            if h.status == HealthStatus.UNHEALTHY
        )
        degraded_count = sum(
            1 for h in self.health_checks 
            if h.status == HealthStatus.DEGRADED
        )
        unknown_count = sum(
            1 for h in self.health_checks 
            if h.status == HealthStatus.UNKNOWN
        )
        
        response_times = [h.response_time_ms for h in self.health_checks]
        
        return {
            "overall_status": self.get_overall_status().value,
            "timestamp": datetime.utcnow().isoformat(),
            "total_components": len(self.health_checks),
            "healthy_count": healthy_count,
            "unhealthy_count": unhealthy_count,
            "degraded_count": degraded_count,
            "unknown_count": unknown_count,
            "health_percentage": (healthy_count / len(self.health_checks) * 100) 
                                if self.health_checks else 0,
            "avg_response_time_ms": (
                sum(response_times) / len(response_times) 
                if response_times else 0
            ),
            "min_response_time_ms": min(response_times) if response_times else 0,
            "max_response_time_ms": max(response_times) if response_times else 0,
        }
    
    def get_json_format(self) -> Dict[str, Any]:
        """
        Get health report in JSON format
        
        Returns:
            Dictionary representing health status in JSON
        """
        return {
            "summary": self.get_summary(),
            "components": [check.to_dict() for check in self.health_checks],
        }
    
    def print_report(self, detailed: bool = False) -> None:
        """
        Print health report to console
        
        Args:
            detailed: If True, print detailed report; otherwise print summary
        """
        print("\n" + "="*80)
        print(f"SYSTEM HEALTH REPORT - {datetime.utcnow().isoformat()}")
        print("="*80)
        
        summary = self.get_summary()
        print(f"\nOverall Status: {summary['overall_status'].upper()}")
        print(f"Health Percentage: {summary['health_percentage']:.1f}%")
        print(f"Total Components: {summary['total_components']}")
        print(f"  - Healthy: {summary['healthy_count']}")
        print(f"  - Degraded: {summary['degraded_count']}")
        print(f"  - Unhealthy: {summary['unhealthy_count']}")
        print(f"  - Unknown: {summary['unknown_count']}")
        print(f"\nResponse Times (ms):")
        print(f"  - Average: {summary['avg_response_time_ms']:.2f}")
        print(f"  - Min: {summary['min_response_time_ms']:.2f}")
        print(f"  - Max: {summary['max_response_time_ms']:.2f}")
        
        print("\n" + "-"*80)
        if detailed:
            print(self.get_detailed_table_format())
        else:
            print(self.get_table_format())
        print("="*80 + "\n")
    
    def get_failed_components(self) -> List[HealthCheckResult]:
        """
        Get list of failed components
        
        Returns:
            List of failed HealthCheckResult objects
        """
        return [
            h for h in self.health_checks 
            if h.status in [HealthStatus.UNHEALTHY, HealthStatus.UNKNOWN]
        ]
    
    def get_degraded_components(self) -> List[HealthCheckResult]:
        """
        Get list of degraded components
        
        Returns:
            List of degraded HealthCheckResult objects
        """
        return [
            h for h in self.health_checks 
            if h.status == HealthStatus.DEGRADED
        ]
    
    def export_to_json_file(self, filepath: str) -> None:
        """
        Export report to JSON file
        
        Args:
            filepath: Path to export file
        """
        import json
        with open(filepath, 'w') as f:
            json.dump(self.get_json_format(), f, indent=2)
    
    def export_to_csv(self, filepath: str) -> None:
        """
        Export report to CSV file
        
        Args:
            filepath: Path to export file
        """
        import csv
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            # Write header
            writer.writerow([
                "Component ID", "Component Name", "Status", 
                "Response Time (ms)", "Error", "Timestamp"
            ])
            # Write rows
            for check in self.health_checks:
                writer.writerow([
                    check.component_id,
                    check.component_name,
                    check.status.value,
                    f"{check.response_time_ms:.2f}",
                    check.error or "",
                    check.timestamp
                ])
