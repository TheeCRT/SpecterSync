"""
MCP Server for SpecterSync Measured Inputs

Provides read-only access to measured physical rig parameters through the
MCP protocol. Loads and caches measurement data at startup, then serves it
on demand via the get_measured_inputs tool.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

# Module-level cache for measurement data
_measurement_data: Optional[dict] = None

# Initialize FastMCP server instance with name 'specter_rig'
# The server communicates over stdio (stdin/stdout) for MCP protocol messages
# All diagnostic logs are sent to stderr only
mcp = FastMCP("specter_rig")


def parse_args() -> str:
    """
    Parse command-line arguments.
    
    Returns:
        str: Absolute path to measurement file
        
    Raises:
        SystemExit: If --data argument is missing
    """
    parser = argparse.ArgumentParser(
        description="MCP server for SpecterSync measured rig inputs"
    )
    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Path to measurement JSON file"
    )
    
    args = parser.parse_args()
    
    # Convert to absolute path
    measurement_path = Path(args.data).resolve()
    
    return str(measurement_path)


def load_measurement_file(path: str) -> dict:
    """
    Load and parse the measurement file.
    
    Reads the JSON file at the specified path, parses it, and returns the
    content as a dictionary. This function is called once at startup to
    cache the measurement data in memory.
    
    Args:
        path: Absolute path to measurement JSON file
        
    Returns:
        dict: Parsed JSON content
        
    Raises:
        FileNotFoundError: If file does not exist at path
        json.JSONDecodeError: If file is not valid JSON
    """
    file_path = Path(path)
    
    # Check if file exists and raise FileNotFoundError with path in message
    if not file_path.exists():
        raise FileNotFoundError(f"Measurement file not found: {path}")
    
    # Read and parse JSON file
    with open(file_path, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            # Re-raise with the path information
            raise json.JSONDecodeError(
                f"Invalid JSON in measurement file {path}: {e.msg}",
                e.doc,
                e.pos
            ) from e
    
    return data


def cache_measurement_data(path: str) -> None:
    """
    Load measurement file and cache it in module-level variable.
    
    Args:
        path: Absolute path to measurement JSON file
        
    Raises:
        FileNotFoundError: If file does not exist at path
        json.JSONDecodeError: If file is not valid JSON
    """
    global _measurement_data
    _measurement_data = load_measurement_file(path)


def get_cached_measurement_data() -> dict:
    """
    Get the cached measurement data.
    
    Returns:
        dict: Cached measurement data
        
    Raises:
        RuntimeError: If measurement data has not been loaded yet
    """
    if _measurement_data is None:
        raise RuntimeError("Measurement data not loaded. Call cache_measurement_data first.")
    return _measurement_data


@mcp.tool()
def get_measured_inputs() -> dict:
    """
    Returns measured physical parameters of the SpecterSync rig. All values are in SI units. Coordinate frame: origin on the well axis at the ring plane, z up, x/y parallel to the tracking frame.
    
    Returns:
        dict: Complete measurement data including rig geometry, masses, membrane profile,
              and initial conditions for recorded runs. All values in SI units.
    """
    return get_cached_measurement_data()


def main():
    """
    Main entry point for the MCP server.
    
    Implements the complete startup sequence (Task 5):
    1. Parse CLI arguments to get measurement file path
    2. Load and cache measurement file (fail fast if errors)
    3. Start FastMCP server
    4. Run server event loop
    
    All file validation happens at startup (fail-fast pattern).
    If the measurement file is missing or invalid, the server exits immediately
    with a descriptive error message. Once started successfully, the server
    handles MCP protocol messages and serves cached measurement data via the
    get_measured_inputs tool.
    """
    try:
        # Step 1: Parse command-line arguments to get measurement file path
        measurement_path = parse_args()
        
        # Step 2: Load and cache measurement file (fail fast if errors)
        print(f"Loading measurement file: {measurement_path}", file=sys.stderr)
        cache_measurement_data(measurement_path)
        print("Measurement file loaded successfully", file=sys.stderr)
        
        # Step 3 & 4: Start FastMCP server and run server event loop
        # The server uses stdio transport by default
        # Protocol messages go to stdout, diagnostics go to stderr
        # mcp.run() starts the event loop and blocks until shutdown
        print("Starting MCP server 'specter_rig'", file=sys.stderr)
        mcp.run()
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in measurement file: {e.msg}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Unexpected error during startup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
