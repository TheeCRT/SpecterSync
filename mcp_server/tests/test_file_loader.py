"""
Unit tests for file loading functionality.

Tests the load_measurement_file function to ensure it correctly:
- Loads valid JSON files
- Raises FileNotFoundError for missing files (with path in message)
- Raises json.JSONDecodeError for invalid JSON
- Caches data correctly in module-level variable
"""

import json
import pytest
import tempfile
from pathlib import Path
import sys

# Add parent directory to path to import server module
sys.path.insert(0, str(Path(__file__).parent.parent))

from server import load_measurement_file, cache_measurement_data, get_cached_measurement_data, _measurement_data


class TestLoadMeasurementFile:
    """Tests for load_measurement_file function."""
    
    def test_load_valid_json_file(self):
        """Test loading a valid JSON file returns parsed content."""
        # Create a temporary JSON file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            test_data = {
                "rig": {"radius": 0.5},
                "mass": 0.198,
                "profile": [1, 2, 3]
            }
            json.dump(test_data, f)
            temp_path = f.name
        
        try:
            # Load the file
            result = load_measurement_file(temp_path)
            
            # Verify content matches
            assert result == test_data
            assert result["rig"]["radius"] == 0.5
            assert result["mass"] == 0.198
            assert result["profile"] == [1, 2, 3]
        finally:
            # Clean up
            Path(temp_path).unlink()
    
    def test_missing_file_raises_file_not_found_error(self):
        """Test that missing file raises FileNotFoundError with path in message."""
        nonexistent_path = "l:/nonexistent/path/to/file.json"
        
        with pytest.raises(FileNotFoundError) as exc_info:
            load_measurement_file(nonexistent_path)
        
        # Verify the path is in the error message
        assert nonexistent_path in str(exc_info.value)
        assert "Measurement file not found" in str(exc_info.value)
    
    def test_invalid_json_raises_json_decode_error(self):
        """Test that invalid JSON raises json.JSONDecodeError."""
        # Create a temporary file with invalid JSON
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("{ invalid json content }")
            temp_path = f.name
        
        try:
            with pytest.raises(json.JSONDecodeError) as exc_info:
                load_measurement_file(temp_path)
            
            # Verify the path is in the error message
            assert temp_path in str(exc_info.value)
            assert "Invalid JSON" in str(exc_info.value)
        finally:
            # Clean up
            Path(temp_path).unlink()
    
    def test_empty_json_object(self):
        """Test loading an empty JSON object works correctly."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({}, f)
            temp_path = f.name
        
        try:
            result = load_measurement_file(temp_path)
            assert result == {}
        finally:
            Path(temp_path).unlink()


class TestCacheMeasurementData:
    """Tests for cache_measurement_data function."""
    
    def test_cache_stores_data(self):
        """Test that cache_measurement_data loads and stores data in module variable."""
        # Create a temporary JSON file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            test_data = {"test": "value", "number": 42}
            json.dump(test_data, f)
            temp_path = f.name
        
        try:
            # Cache the data
            cache_measurement_data(temp_path)
            
            # Verify data is cached
            cached = get_cached_measurement_data()
            assert cached == test_data
            assert cached["test"] == "value"
            assert cached["number"] == 42
        finally:
            # Clean up
            Path(temp_path).unlink()
    
    def test_cache_raises_on_missing_file(self):
        """Test that cache_measurement_data propagates FileNotFoundError."""
        with pytest.raises(FileNotFoundError) as exc_info:
            cache_measurement_data("l:/nonexistent/file.json")
        
        assert "Measurement file not found" in str(exc_info.value)
    
    def test_cache_raises_on_invalid_json(self):
        """Test that cache_measurement_data propagates json.JSONDecodeError."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("not valid json at all!")
            temp_path = f.name
        
        try:
            with pytest.raises(json.JSONDecodeError):
                cache_measurement_data(temp_path)
        finally:
            Path(temp_path).unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
