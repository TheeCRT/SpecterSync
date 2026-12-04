# SpecterSync Rig MCP Server

A lightweight Model Context Protocol (MCP) server that provides Kiro with read-only access to measured physical parameters of the SpecterSync rig.

## Overview

This server exposes a single tool, `get_measured_inputs`, which returns all measured rig parameters from a JSON file. The server enables Kiro to access calibrated physical data (rig geometry, masses, membrane profile, initial conditions) without directly reading files from the workspace.

**Key features:**
- Single tool interface: `get_measured_inputs` (no parameters required)
- Read-only access to measurement data
- File loaded once at startup and cached in memory
- All values in SI units
- Coordinate frame: origin on well axis at ring plane, z up, x/y parallel to tracking frame

## Installation

### Prerequisites

- Python 3.8 or later
- pip package manager

### Install Dependencies

```bash
cd mcp_server
pip install -r requirements.txt
```

This installs the `mcp` library (version >=1.2, <2) required for the server.

## Configuration

### Step 1: Prepare Your Measurement File

Create a JSON file containing your measured rig parameters. This file should be stored **outside the repository** to avoid committing it to version control.

Example location: `C:\SpecterSync_Data\measurements.json`

The server treats the measurement file as an opaque JSON object and returns its complete content. The structure is defined by your specific measurement needs.

### Step 2: Register the Server in Kiro

Add the server configuration to `.kiro/settings/mcp.json` in your workspace:

```json
{
  "mcpServers": {
    "specter_rig": {
      "command": "<PYTHON_PATH>",
      "args": [
        "<REPO_PATH>/mcp_server/server.py",
        "--data",
        "<MEASUREMENT_FILE_PATH>"
      ]
    }
  }
}
```

### Step 3: Replace Placeholders

Replace the following placeholders with your actual paths:

#### `<PYTHON_PATH>`

The full absolute path to your Python executable.

**How to find it:**
```bash
# Windows (PowerShell)
(Get-Command python).Path

# Windows (Command Prompt)
where python

# Linux/Mac
which python3
```

**Example values:**
- Windows: `"C:\\Users\\YourName\\AppData\\Local\\Programs\\Python\\Python311\\python.exe"`
- Linux: `"/usr/bin/python3"`
- Mac: `"/usr/local/bin/python3"`

#### `<REPO_PATH>`

The absolute path to your SpecterSync repository root.

**Example values:**
- Windows: `"L:\\Kiroween 2026 Project\\SpecterSync"`
- Linux: `"/home/yourname/projects/SpecterSync"`
- Mac: `"/Users/yourname/projects/SpecterSync"`

**Important:** Use double backslashes (`\\`) in Windows paths within JSON, or use forward slashes (`/`).

#### `<MEASUREMENT_FILE_PATH>`

The absolute path to your measurement JSON file.

**Example values:**
- Windows: `"C:\\SpecterSync_Data\\measurements.json"`
- Linux: `"/home/yourname/data/measurements.json"`
- Mac: `"/Users/yourname/data/measurements.json"`

### Complete Example

**Windows:**
```json
{
  "mcpServers": {
    "specter_rig": {
      "command": "C:\\Users\\YourName\\AppData\\Local\\Programs\\Python\\Python311\\python.exe",
      "args": [
        "L:\\Kiroween 2026 Project\\SpecterSync\\mcp_server\\server.py",
        "--data",
        "C:\\SpecterSync_Data\\measurements.json"
      ]
    }
  }
}
```

**Linux/Mac:**
```json
{
  "mcpServers": {
    "specter_rig": {
      "command": "/usr/bin/python3",
      "args": [
        "/home/yourname/projects/SpecterSync/mcp_server/server.py",
        "--data",
        "/home/yourname/data/measurements.json"
      ]
    }
  }
}
```

## Usage in Kiro

Once configured, Kiro can access the measurement data by invoking the `get_measured_inputs` tool:

```python
# Kiro invokes the tool (no parameters needed)
result = mcp.call_tool("specter_rig", "get_measured_inputs", {})

# result contains the complete content of your measurement file
```

The server returns the measurement file content as a JSON object. Use the returned data to pass parameters to your simulation code.

## Server Behavior

### Startup

When Kiro starts the server:
1. The server parses the `--data` command-line argument
2. It reads and validates the measurement file
3. It parses the JSON content and caches it in memory
4. If any step fails, the server exits with an error message

**Common startup errors:**

| Error | Cause | Solution |
|-------|-------|----------|
| `Measurement file not found: <path>` | File doesn't exist at specified path | Verify the path in `mcp.json` is correct |
| `Invalid JSON in measurement file` | File contains malformed JSON | Check JSON syntax with a validator |
| `error: the following arguments are required: --data` | Missing `--data` argument | Verify `args` array in `mcp.json` includes `"--data"` and the file path |

### Runtime

After successful startup:
- The server responds to `get_measured_inputs` tool calls instantly (data is cached)
- No file I/O occurs during tool execution
- The server only reads the measurement file once at startup

**Note:** If you update the measurement file, restart Kiro to reload the data.

### Shutdown

Kiro automatically terminates the server when the session ends.

## Troubleshooting

### Server won't start

**Check Python path:**
```bash
# Run this command to verify Python works
<PYTHON_PATH> --version
```

**Check measurement file:**
```bash
# Verify file exists
# Windows:
Test-Path "<MEASUREMENT_FILE_PATH>"

# Linux/Mac:
ls -l "<MEASUREMENT_FILE_PATH>"
```

**Validate JSON syntax:**
```bash
python -m json.tool "<MEASUREMENT_FILE_PATH>"
```

### Server starts but Kiro can't find the tool

Verify the server name in your invocation matches the configuration:
- Configuration: `"specter_rig"` in `mcp.json`
- Invocation: First argument to `call_tool` must be `"specter_rig"`

### Path issues on Windows

If you see errors with backslashes, try one of these:
1. Use double backslashes: `"C:\\Users\\..."`
2. Use forward slashes: `"C:/Users/..."`
3. Use raw strings if configuring programmatically: `r"C:\Users\..."`

## Technical Details

**Protocol:** stdio-based MCP (Model Context Protocol)  
**Transport:** Standard input/output  
**Logging:** Error and diagnostic messages go to stderr  
**Tool count:** Exactly one tool (`get_measured_inputs`)  
**Parameters:** None required  
**Output format:** JSON object  
**Security:** Read-only, no write operations  

## Limitations

- **Static data:** The measurement file is read once at startup. Changes require a server restart.
- **Single file:** Each server instance exposes one measurement file.
- **No validation:** The server doesn't validate the internal structure of measurement data.
- **No trajectory data:** This server only provides rig parameters, not tracked trajectories.

## Support

If you encounter issues:
1. Check that all paths in `mcp.json` are absolute and correctly escaped
2. Verify Python and the `mcp` library are installed
3. Test the measurement file with `python -m json.tool`
4. Check Kiro's error logs for startup failure messages

## File Structure

```
mcp_server/
├── server.py          # Main server implementation
├── requirements.txt   # Python dependencies
├── README.md          # This file
└── __init__.py        # Python package marker
```

## Dependencies

See `requirements.txt`:
```
mcp>=1.2,<2
```

Version constraint ensures compatibility with FastMCP API (version 2.x renamed the FastMCP class).
