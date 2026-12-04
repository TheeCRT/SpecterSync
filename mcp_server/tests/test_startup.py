"""
Integration tests for server startup sequence.

Tests that the server can:
- Parse CLI arguments correctly
- Load measurement file at startup
- Handle startup errors gracefully
"""

import sys
import subprocess
from pathlib import Path
import json

# Test data directory
TEST_DIR = Path(__file__).parent


class TestServerStartup:
    """Tests for server startup sequence."""
    
    def test_server_can_import(self):
        """Test that the server module can be imported without errors."""
        # Add parent directory to path
        sys.path.insert(0, str(TEST_DIR.parent))
        
        # This should not raise any errors
        import server
        assert server.mcp is not None
    
    def test_parse_args_with_valid_path(self):
        """Test that parse_args correctly processes the --data argument."""
        sys.path.insert(0, str(TEST_DIR.parent))
        from server import parse_args
        
        # Mock sys.argv
        original_argv = sys.argv
        try:
            sys.argv = ["server.py", "--data", "test_file.json"]
            result = parse_args()
            
            # Should return absolute path
            assert result.endswith("test_file.json")
            assert Path(result).is_absolute()
        finally:
            sys.argv = original_argv
    
    def test_cache_and_retrieve_measurement_data(self):
        """Test the full startup data loading sequence."""
        sys.path.insert(0, str(TEST_DIR.parent))
        from server import cache_measurement_data, get_cached_measurement_data
        
        # Use the sample measurement file
        sample_file = TEST_DIR / "sample_measurement.json"
        assert sample_file.exists()
        
        # Cache the data
        cache_measurement_data(str(sample_file))
        
        # Retrieve and verify
        data = get_cached_measurement_data()
        assert data is not None
        assert "rig" in data
        assert "central_mass_kg" in data
        assert data["central_mass_kg"] == 1.0
    
    def test_complete_startup_sequence(self):
        """
        Test the complete startup sequence (Task 5):
        1. Parse CLI arguments to get measurement file path
        2. Load and cache measurement file (fail fast if errors)
        3. Start FastMCP server (simulated - we can't actually run mcp.run() in tests)
        4. Verify the server is ready to handle tool calls
        
        This test validates that all startup components work together correctly.
        """
        sys.path.insert(0, str(TEST_DIR.parent))
        from server import parse_args, cache_measurement_data, get_measured_inputs
        
        # Step 1: Parse CLI arguments
        original_argv = sys.argv
        try:
            sample_file = TEST_DIR / "sample_measurement.json"
            sys.argv = ["server.py", "--data", str(sample_file)]
            measurement_path = parse_args()
            
            # Verify we got an absolute path
            assert Path(measurement_path).is_absolute()
            assert measurement_path == str(sample_file.resolve())
            
            # Step 2: Load and cache measurement file
            cache_measurement_data(measurement_path)
            
            # Step 3: Verify server is ready (FastMCP server would start here)
            # We can't actually call mcp.run() in tests as it blocks, but we can
            # verify the tool is ready to be called
            
            # Step 4: Verify tool can return cached data
            result = get_measured_inputs()
            
            # Verify the data is correct
            assert result is not None
            assert isinstance(result, dict)
            assert "rig" in result
            assert "central_mass_kg" in result
            assert result["central_mass_kg"] == 1.0
            
            # Verify rig structure
            assert result["rig"]["ring_outer_diameter_m"] == 3.0
            assert result["rig"]["ring_inner_diameter_m"] == 4.0
            
        finally:
            sys.argv = original_argv


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
