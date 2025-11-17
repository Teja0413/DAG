# System Relationship DAG Health Check API

A comprehensive Python API that manages system components using Directed Acyclic Graphs (DAG) and provides health monitoring through asynchronous checks.

## Features

- **JSON to DAG Conversion**: Parse system relationships from JSON and build a DAG structure
- **BFS Traversal**: Traverse the graph using breadth-first search algorithm
- **Asynchronous Health Checks**: Check component health efficiently using async operations
- **System Health Reporting**: Display overall system health in table format
- **Graph Visualization**: Optional visualization of the system graph with failed components highlighted in red
- **REST API**: FastAPI endpoints for easy integration

## Project Structure

```
dag-apii/
├── src/
│   ├── __init__.py
│   ├── dag_builder.py         # DAG construction from JSON
│   ├── bfs_traversal.py       # BFS algorithm implementation
│   ├── health_checker.py      # Async health checking
│   ├── health_reporter.py     # Health status reporting
│   ├── graph_visualizer.py    # Graph visualization
│   └── api.py                 # FastAPI endpoints
├── data/
│   └── system_config.json     # Sample system relationships
├── output/
│   └── graph.png              # Generated graph visualization
├── tests/
│   └── test_api.py            # Test cases
├── requirements.txt
└── README.md
```

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/dag-apii.git
cd dag-apii

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Prepare System Configuration

Create `data/system_config.json`:

```json
{
  "nodes": [
    {"id": "api_gateway", "name": "API Gateway", "url": "http://localhost:8000/health"},
    {"id": "auth_service", "name": "Auth Service", "url": "http://localhost:8001/health"},
    {"id": "user_service", "name": "User Service", "url": "http://localhost:8002/health"},
    {"id": "database", "name": "Database", "url": "http://localhost:5432/health"},
    {"id": "cache", "name": "Cache", "url": "http://localhost:6379/health"}
  ],
  "edges": [
    {"from": "api_gateway", "to": "auth_service"},
    {"from": "api_gateway", "to": "user_service"},
    {"from": "auth_service", "to": "database"},
    {"from": "user_service", "to": "database"},
    {"from": "user_service", "to": "cache"}
  ]
}
```

### 2. Run the API

```bash
uvicorn src.api:app --reload --port 8000
```

### 3. API Endpoints

#### Check System Health
```bash
curl http://localhost:8000/api/health
```

#### Get Health Report
```bash
curl http://localhost:8000/api/health/report
```

#### Generate Graph Visualization
```bash
curl http://localhost:8000/api/graph/visualize
```

#### Perform BFS Traversal
```bash
curl http://localhost:8000/api/graph/bfs
```

## Example API Responses

### Health Check Response
```json
{
  "overall_status": "degraded",
  "components": [
    {
      "id": "api_gateway",
      "name": "API Gateway",
      "status": "healthy",
      "response_time_ms": 45
    },
    {
      "id": "auth_service",
      "name": "Auth Service",
      "status": "healthy",
      "response_time_ms": 120
    },
    {
      "id": "database",
      "name": "Database",
      "status": "unhealthy",
      "error": "Connection timeout"
    }
  ]
}
```

## Testing

```bash
pytest tests/ -v
pytest tests/ -v --cov=src
```

## Development

### Running Locally

```bash
# Terminal 1 - Start API
python -m uvicorn src.api:app --reload

# Terminal 2 - Run tests
pytest tests/ -v --watch
```

### Adding New Components

Update `data/system_config.json` with new nodes and edges following the schema.

## Features in Detail

### 1. DAG Builder (`src/dag_builder.py`)
- Parses JSON configuration
- Validates acyclic structure
- Builds NetworkX DiGraph

### 2. BFS Traversal (`src/bfs_traversal.py`)
- Implements breadth-first search
- Returns nodes in level order
- Supports filtering and callbacks

### 3. Health Checker (`src/health_checker.py`)
- Asynchronous HTTP health checks
- Configurable timeouts
- Retry logic with exponential backoff

### 4. Health Reporter (`src/health_reporter.py`)
- Generates health status table
- Calculates overall system status
- Exports reports in multiple formats

### 5. Graph Visualizer (`src/graph_visualizer.py`)
- Visualizes DAG structure
- Highlights failed components in red
- Exports as PNG/SVG

## Architecture

```
JSON Config → DAG Builder → BFS Traversal → Health Checker → Reporter → API Response
                                                                    ↓
                                          Graph Visualizer (Optional)
```

## Performance Considerations

- Uses async/await for concurrent health checks
- Caches graph structure for repeated queries
- Batch health checks by level
- Configurable timeouts and retries

## License

MIT

## Contributing

Contributions welcome! Please follow PEP 8 style guide.

## Support

For issues and questions, please open a GitHub issue.
