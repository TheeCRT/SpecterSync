# Design Document: MCP Measured Inputs Server

## Overview

The MCP Measured Inputs Server is a lightweight Python-based MCP (Model Context Protocol) server that provides read-only access to measured physical rig parameters for the SpecterSync project. The server exposes a single tool that returns all measured inputs from a JSON file, allowing Kiro to access calibrated physical parameters without directly reading files from the workspace.

This server follows a simple request-response pattern: it receives the measurement file path at startup, validates it, and serves its content on demand through a single MCP tool. The server is intentionally minimal - it performs no computation, transformation, or file system operations beyond reading the designated measurement file.

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Kiro Agent                          │
│  (invokes get_measured_inputs tool via MCP protocol)       │
└────────────────────────┬────────────────────────────────────┘
                         │ stdio (MCP protocol)
                         │
┌────────────────────────▼────────────────────────────────────┐
│              MCP Server: specter_rig                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐  │
│  │  FastMCP Server Runtime                             │  │
│  │  - Handles MCP protocol over stdio                  │  │
│  │  - Registers tool: get_measured_inputs              │  │
│  └─────────────────┬───────────────────────────────────┘  │
│                    │                                        │
│  ┌─────────────────▼───────────────────────────────────┐  │
│  │  Tool Handler                                       │  │
│  │  - Reads cached measurement file content           │  │
│  │  - Returns JSON object                             │  │
│  └─────────────────┬───────────────────────────────────┘  │
│                    │                                        │
│  ┌─────────────────▼───────────────────────────────────┐  │
│  │  File Loader (startup only)                        │  │
│  │  - Parses --data CLI argument                      │  │
│  │  - Validates file existence                        │  │
│  │  - Parses JSON content                             │  │
│  │  - Caches content in memory                        │  │
│  └─────────────────┬───────────────────────────────────┘  │
└────────────────────┼────────────────────────────────────────┘
                     │
                     │ file read (startup only)
                     │
        ┌────────────▼─────────────┐
        │  Measurement File        │
        │  (external JSON)         │
        └──────────────────────────┘
```

### Deployment Model

The server runs as a child process of Kiro, configured via `.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "specter_rig": {
      "command": "<full path to python.exe>",
      "args": [
        "<repo>/mcp_server/server.py",
        "--data",
        "<measurement file>"
      ]
    }
  }
}
```

## Components and Interfaces

### Component 1: FastMCP Server

**Responsibility:** Handles MCP protocol communication over stdio and registers the tool.

**Implementation:**
- Uses `mcp` library (version >=1.2, <2) with FastMCP
- Listens on stdin for MCP protocol messages
- Sends responses to stdout (protocol messages only)
- Logs diagnostics to stderr

**Interface:**
- Input: MCP protocol messages on stdin
- Output: MCP protocol messages on stdout
- Logging: stderr

### Component 2: CLI Argument Parser

**Responsibility:** Extracts the measurement file path from command-line arguments.

**Implementation:**
- Uses Python's `argparse` module
- Required argument: `--data <path>`
- No default value, no fallback

**Interface:**
```python
def parse_args() -> str:
    """
    Parse command-line arguments.
    
    Returns:
        str: Absolute path to measurement file
        
    Raises:
        SystemExit: If --data argument is missing
    """
```

### Component 3: File Loader

**Responsibility:** Loads and validates the measurement file at startup.

**Implementation:**
- Runs once at server initialization
- Reads the file specified by `--data`
- Parses JSON content
- Caches the parsed object in memory
- Validates file existence and JSON format

**Interface:**
```python
def load_measurement_file(path: str) -> dict:
    """
    Load and parse the measurement file.
    
    Args:
        path: Absolute path to measurement JSON file
        
    Returns:
        dict: Parsed JSON content
        
    Raises:
        FileNotFoundError: If file does not exist at path
        json.JSONDecodeError: If file is not valid JSON
    """
```

### Component 4: Tool Handler

**Responsibility:** Implements the `get_measured_inputs` tool.

**Implementation:**
- Returns the cached measurement data
- No parameters required
- No file I/O during tool execution (data is cached at startup)

**Tool Definition:**
- **Name:** `get_measured_inputs`
- **Description:** "Returns measured physical parameters of the SpecterSync rig. All values are in SI units. Coordinate frame: origin on the well axis at the ring plane, z up, x/y parallel to the tracking frame."
- **Input Schema:** No parameters
- **Output Schema:** JSON object (structure defined by measurement file)

**Interface:**
```python
@mcp.tool()
def get_measured_inputs() -> dict:
    """
    Get measured inputs from the rig.
    
    Returns all measured physical parameters including rig geometry,
    masses, membrane profile, and initial conditions for recorded runs.
    
    Returns:
        dict: Complete measurement data in SI units
    """
```

## Data Models

### Measurement File Structure

The server treats the measurement file as an opaque JSON object. It does not validate the internal structure - that responsibility belongs to the measurement file creator and the consuming simulation code.

### Error Response Model

When errors occur, the server returns MCP error responses with descriptive messages:

```python
{
  "error": {
    "code": -32603,  # Internal error
    "message": "Failed to load measurement file: [specific error]",
    "data": {
      "path": "/absolute/path/to/file",
      "error_type": "FileNotFoundError|JSONDecodeError"
    }
  }
}
```

## Error Handling

### Startup Errors

**Missing File:**
- **Trigger:** File specified by `--data` does not exist
- **Action:** Log error to stderr with full path, exit with non-zero code
- **Message format:** `Error: Measurement file not found: {path}`

**Invalid JSON:**
- **Trigger:** File exists but contains invalid JSON
- **Action:** Log error to stderr with file path and JSON error details, exit with non-zero code
- **Message format:** `Error: Invalid JSON in measurement file {path}: {json_error}`

**Missing --data Argument:**
- **Trigger:** Server started without `--data` argument
- **Action:** argparse prints usage to stderr, exits with code 2
- **Message format:** Standard argparse error message

### Runtime Errors

**MCP Protocol Errors:**
- **Trigger:** Malformed MCP messages received
- **Action:** FastMCP library handles these internally, returns protocol-level errors
- **Logging:** FastMCP logs to stderr

**Tool Invocation:**
- **Trigger:** `get_measured_inputs` called after successful startup
- **Action:** Returns cached data (no error possible if startup succeeded)
- **Fallback:** If cached data is somehow unavailable, return error response

### Error Handling Strategy

1. **Fail fast at startup:** All file validation happens during initialization. If the measurement file is invalid, the server exits immediately.

2. **No runtime file I/O:** After successful startup, the tool handler only accesses in-memory cached data, eliminating file-related errors during operation.

3. **Clear error messages:** All errors include the file path and specific failure reason to aid troubleshooting.

4. **Separation of concerns:** Protocol errors are handled by FastMCP, file errors are handled by the file loader, and tool logic errors (none expected) would be handled by the tool handler.

## Testing Strategy

### Property-Based Testing: Not Applicable

This server is infrastructure code that wraps file I/O and MCP protocol handling. Property-based testing is not appropriate because:
- The core behavior is reading a file and returning its content (I/O operation, not pure function)
- The server is a thin wrapper around external libraries (FastMCP, JSON parser)
- No complex business logic or transformations exist

Instead, testing will focus on:
- **Integration smoke test** to verify basic functionality
- **Error path coverage** with invalid inputs

### Integration Tests

**MCP Protocol Smoke Test:**
- Start server with sample measurement file
- Invoke `get_measured_inputs` tool
- Verify response contains parsed JSON data

**Startup Error Tests:**
- Start server with missing file path, verify startup failure
- Start server with invalid JSON file, verify startup failure

## Integration with Kiro

### Configuration

The server is registered in `.kiro/settings/mcp.json`. The `mcp_server/README.md` file provides configuration instructions:

```markdown
# SpecterSync Rig MCP Server

## Registration

Add to `.kiro/settings/mcp.json`:

{
  "mcpServers": {
    "specter_rig": {
      "command": "<full path to python.exe>",
      "args": [
        "<repo>/mcp_server/server.py",
        "--data",
        "<measurement file>"
      ]
    }
  }
}

Replace paths with your actual Python interpreter, workspace location, and measurement file path.
```

### Usage in Kiro Sessions

When Kiro needs rig parameters:

1. Kiro invokes the `get_measured_inputs` tool (no parameters)
2. Server returns the complete measurement JSON
3. Kiro uses the returned data to pass parameters to simulation code

**Example invocation:**
```python
# Kiro calls:
result = await mcp.call_tool("specter_rig", "get_measured_inputs", {})

# result contains the full content of the measurement file
```

### Lifecycle

- **Startup:** Kiro starts the server as a child process when beginning a session
- **Runtime:** Server remains running, responding to tool calls on demand
- **Shutdown:** Kiro terminates the server when the session ends

## Implementation Notes

### Technology Choices

**Python:** Required by tech stack rules, available in developer environment, good library support for MCP.

**FastMCP:** Simplifies MCP server implementation, handles protocol details, provides clean decorator-based tool registration.

**argparse:** Standard library, robust CLI argument parsing, good error messages.

**json module:** Standard library, sufficient for parsing trusted measurement files.

### Performance Considerations

**Memory:** The entire measurement file is cached in memory. Expected file size is small (<100 KB), so memory usage is negligible.

**Startup time:** File loading adds minimal overhead (<100ms for typical file sizes).

**Tool execution:** Returns cached data with no I/O, response time is minimal (<1ms).

### Security Considerations

**Read-only:** Server never writes files, cannot modify the workspace.

**Limited scope:** Only reads the single file specified at startup, no directory traversal.

**No remote access:** Communication is local via stdio, no network exposure.

**Input validation:** File path comes from trusted Kiro configuration, not user input during runtime.

### Limitations

**Static data:** Measurement file is read once at startup. Changes to the file require server restart.

**No validation:** Server does not validate the internal structure of measurement data. Invalid parameter values will only be caught by simulation code.

**Single file:** Server can only expose one measurement file per instance. Multiple files require multiple server instances.

## File Structure

```
mcp_server/
├── server.py          # Main server implementation
├── README.md          # Configuration and usage instructions
└── __init__.py        # (optional) Python package marker
```

## Dependencies

**Runtime:**
- Python 3.8+
- mcp >=1.2,<2

Create `mcp_server/requirements.txt`:
```
mcp>=1.2,<2
```

Note: Version 2.x renamed FastMCP, so this pinning ensures compatibility.

## Deployment Checklist

- [ ] Python 3.8+ installed
- [ ] `mcp` library installed (`pip install "mcp>=1.2,<2"`)
- [ ] `server.py` created in `mcp_server/`
- [ ] `README.md` created with configuration instructions
- [ ] Server tested with sample measurement file
- [ ] Configuration added to `.kiro/settings/mcp.json`
- [ ] Server verified to start from Kiro
- [ ] Tool invocation tested in Kiro session
