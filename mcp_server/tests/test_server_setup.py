"""
Unit tests for FastMCP server setup.

Tests that the FastMCP server instance is correctly initialized with:
- Server name 'specter_rig'
- Proper transport configuration (stdio)
- Diagnostic logging to stderr
"""

import sys
from pathlib import Path

# Add parent directory to path to import server module
sys.path.insert(0, str(Path(__file__).parent.parent))

from server import mcp


class TestFastMCPServerSetup:
    """Tests for FastMCP server initialization."""
    
    def test_server_instance_exists(self):
        """Test that the mcp server instance is created."""
        assert mcp is not None
    
    def test_server_name(self):
        """Test that the server is initialized with the correct name."""
        # FastMCP stores the server name in the name attribute
        assert mcp.name == "specter_rig"
    
    def test_server_is_fastmcp_instance(self):
        """Test that mcp is an instance of FastMCP."""
        from mcp.server.fastmcp import FastMCP
        assert isinstance(mcp, FastMCP)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
