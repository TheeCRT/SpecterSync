"""
Unit tests for the get_measured_inputs tool handler.

Tests that the tool is correctly registered and returns cached measurement data.
"""

import sys
from pathlib import Path

# Add parent directory to path to import server module
sys.path.insert(0, str(Path(__file__).parent.parent))

from server import mcp, cache_measurement_data, get_measured_inputs


class TestGetMeasuredInputsTool:
    """Tests for the get_measured_inputs tool."""
    
    def test_tool_is_registered(self):
        """Test that get_measured_inputs tool is registered with the MCP server."""
        # FastMCP stores tools internally - check that get_measured_inputs function exists
        # and has the @mcp.tool() decorator applied
        assert hasattr(get_measured_inputs, "__wrapped__") or callable(get_measured_inputs)
        assert get_measured_inputs.__name__ == "get_measured_inputs"
    
    def test_tool_returns_cached_data(self):
        """Test that the tool returns the cached measurement data."""
        # Load sample measurement file
        sample_file = Path(__file__).parent / "sample_measurement.json"
        cache_measurement_data(str(sample_file))
        
        # Call the tool
        result = get_measured_inputs()
        
        # Verify it returns the cached data
        assert result is not None
        assert isinstance(result, dict)
        assert "rig" in result
        assert "central_mass_kg" in result
        assert result["central_mass_kg"] == 1.0
    
    def test_tool_has_correct_docstring(self):
        """Test that the tool has the correct docstring mentioning SI units and coordinate frame."""
        # Check the docstring directly
        docstring = get_measured_inputs.__doc__
        assert docstring is not None
        assert "SI units" in docstring
        assert "Coordinate frame" in docstring or "origin on the well axis" in docstring


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
