# MCP Server Tests

This directory contains comprehensive tests for the SpecterSync MCP server.

## Test Files

### Integration Tests

- **`test_mcp_integration.py`** - End-to-end MCP protocol smoke test
  - Starts the server as a subprocess
  - Communicates via actual MCP protocol over stdio
  - Verifies tool invocation and response parsing
  - Validates Requirements 1.1, 2.1, 3.2

### Unit Tests

- **`test_file_loader.py`** - File loading and caching functionality
- **`test_server_setup.py`** - FastMCP server initialization
- **`test_startup.py`** - Complete startup sequence validation
- **`test_tool_handler.py`** - Tool registration and execution

### Error Handling Tests

- **`test_missing_file_error.py`** - Validates server fails fast with missing file
- **`test_invalid_json.py`** - Validates server fails fast with invalid JSON

## Test Data

- **`sample_measurement.json`** - Sample measurement file used by all tests
  - Contains representative rig parameters, masses, and initial conditions
  - Values are plausible but not from actual measurements
  - Used to validate end-to-end protocol communication

## Running Tests

Run all tests:
```bash
pytest tests/ -v
```

Run specific test file:
```bash
pytest tests/test_mcp_integration.py -v
```

Run with output capture disabled (see print statements):
```bash
pytest tests/test_mcp_integration.py -v -s
```

## Coverage

The test suite validates:
- ✓ CLI argument parsing (Requirement 1.2)
- ✓ File loading and JSON parsing (Requirement 1.1, 1.3)
- ✓ FastMCP server initialization (Requirement 3.1)
- ✓ Tool registration and description (Requirement 2.1, 2.2)
- ✓ MCP protocol communication over stdio (Requirement 3.2)
- ✓ Error handling for missing files (Requirement 1.3)
- ✓ Error handling for invalid JSON (Requirement 1.3)
- ✓ Read-only operation (Requirement 4.1, 4.2)
