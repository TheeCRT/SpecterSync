# Implementation Plan: MCP Measured Inputs Server

## Overview

This plan implements a lightweight Python MCP server that exposes measured rig parameters through a single read-only tool. The server loads a JSON measurement file at startup, caches it in memory, and serves it on demand via the `get_measured_inputs` tool. Implementation follows a fail-fast pattern: all file validation happens at startup, and runtime tool calls simply return cached data.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create `mcp_server/` directory
  - Create `mcp_server/__init__.py` as Python package marker
  - Create `mcp_server/requirements.txt` with `mcp>=1.2,<2`
  - _Requirements: 3.1_

- [x] 2. Implement CLI argument parser
  - Use `argparse` to define required `--data` argument
  - No default value or fallback
  - Return absolute path to measurement file
  - _Requirements: 1.2_

- [x] 3. Implement file loader
  - [x] 3.1 Create file loading function that runs at startup
    - Accept file path from CLI parser
    - Read file and parse JSON content
    - Cache parsed object in module-level variable
    - Raise `FileNotFoundError` if file missing (with path in message)
    - Raise `json.JSONDecodeError` if JSON invalid
    - _Requirements: 1.1, 1.3_

- [x] 4. Implement FastMCP server and tool handler
  - [x] 4.1 Set up FastMCP server instance
    - Initialize FastMCP with server name `specter_rig`
    - Configure stdio transport (no stdout prints except protocol messages)
    - Log diagnostics to stderr only
    - _Requirements: 2.1, 3.2_

  - [x] 4.2 Implement get_measured_inputs tool
    - Register tool using `@mcp.tool()` decorator
    - Tool name: `get_measured_inputs`
    - Tool description: "Returns measured physical parameters of the SpecterSync rig. All values are in SI units. Coordinate frame: origin on the well axis at the ring plane, z up, x/y parallel to the tracking frame."
    - No input parameters
    - Return cached measurement data as dict
    - _Requirements: 1.1, 2.1, 2.2, 4.1_

- [x] 5. Wire startup sequence
  - Parse CLI arguments to get measurement file path
  - Load and cache measurement file (fail fast if errors)
  - Start FastMCP server
  - Run server event loop
  - _Requirements: 1.2, 1.3, 3.2_

- [x] 6. Create configuration documentation
  - Create `mcp_server/README.md`
  - Include registration instructions for `.kiro/settings/mcp.json`
  - Show configuration structure with placeholder paths
  - Explain how to replace placeholders with actual paths
  - _Requirements: 5.2_

- [x] 7. Create integration smoke test
  - Put the test file and the sample JSON file under `mcp_server/tests/`
  - Create test file for MCP protocol integration
  - Write sample measurement JSON file for testing
  - Start server subprocess with sample file
  - Invoke `get_measured_inputs` tool via MCP protocol
  - Verify response contains parsed JSON data
  - Clean up subprocess and test files
  - _Requirements: 1.1, 2.1, 3.2_

- [x] 8. Create startup error tests
  - Put these tests and their sample files under `mcp_server/tests/`
  - [x] 8.1 Test missing file error handling
    - Attempt to start server with non-existent file path
    - Verify server exits with non-zero code
    - Verify error message includes file path
    - _Requirements: 1.3_

  - [x] 8.2 Test invalid JSON error handling
    - Create file with invalid JSON content
    - Attempt to start server with invalid file
    - Verify server exits with non-zero code
    - Verify error message includes JSON parse error
    - _Requirements: 1.3_

- [x] 9. Final checkpoint
  - Ensure all tests pass
  - Verify server can be started with sample measurement file
  - Verify tool returns expected data structure
  - Ask user if questions arise

## Notes

- Server is intentionally minimal: no computation, transformation, or file operations beyond reading the designated measurement file
- All file validation happens at startup (fail-fast pattern)
- Runtime tool calls only access cached in-memory data
- Server communicates over stdio using MCP protocol
- The measurement file structure is opaque to the server - no internal validation
- Configuration file (`.kiro/settings/mcp.json`) is not created by this implementation - users configure it manually using instructions in README.md

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2", "3.1"] },
    { "id": 2, "tasks": ["4.1"] },
    { "id": 3, "tasks": ["4.2"] },
    { "id": 4, "tasks": ["5"] },
    { "id": 5, "tasks": ["6", "7", "8.1", "8.2"] },
    { "id": 6, "tasks": ["9"] }
  ]
}
```
