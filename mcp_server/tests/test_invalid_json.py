"""
Test invalid JSON error handling (Task 8.2).

**Validates: Requirements 1.3**

Verifies that the server properly handles malformed JSON files by:
- Creating a file with invalid JSON content
- Attempting to start the server with the invalid file
- Verifying the server exits with non-zero code
- Verifying the error message includes JSON parse error details
"""

import subprocess
import sys
from pathlib import Path
import tempfile
import os

# Test data directory
TEST_DIR = Path(__file__).parent
SERVER_PATH = TEST_DIR.parent / "server.py"


class TestInvalidJsonErrorHandling:
    """Tests for invalid JSON error handling at server startup."""
    
    def test_invalid_json_causes_startup_failure(self):
        """
        Test that server exits with error when JSON file is malformed.
        
        **Validates: Requirements 1.3**
        
        Creates a temporary file with invalid JSON content, attempts to start
        the server, and verifies:
        1. Server exits with non-zero code
        2. Error message mentions JSON parse error
        3. Error message includes the file path
        """
        # Create a temporary file with invalid JSON content
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False,
            encoding='utf-8'
        ) as f:
            # Write malformed JSON (missing closing brace, invalid syntax)
            f.write('{\n  "rig": {\n    "ring_outer_diameter_m": 3.0,\n')
            temp_path = f.name
        
        try:
            # Attempt to start the server with the invalid JSON file
            result = subprocess.run(
                [sys.executable, str(SERVER_PATH), "--data", temp_path],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # Verify server exits with non-zero code
            assert result.returncode != 0, \
                f"Expected non-zero exit code, got {result.returncode}"
            
            # Combine stdout and stderr for error message checking
            error_output = result.stdout + result.stderr
            
            # Verify error message includes JSON parse error
            assert "Invalid JSON" in error_output or "JSON" in error_output, \
                f"Expected JSON error message in output, got: {error_output}"
            
            # Verify error message includes the file path
            assert temp_path in error_output or Path(temp_path).name in error_output, \
                f"Expected file path in error message, got: {error_output}"
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_invalid_json_with_trailing_comma(self):
        """
        Test another type of JSON error: trailing comma.
        
        **Validates: Requirements 1.3**
        
        Verifies that the server properly handles JSON files with syntax errors
        like trailing commas, which are common mistakes.
        """
        # Create a temporary file with trailing comma (invalid in strict JSON)
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False,
            encoding='utf-8'
        ) as f:
            # Write JSON with trailing comma after last item
            f.write('{\n  "rig": {\n    "diameter": 1.0,\n  },\n}')
            temp_path = f.name
        
        try:
            # Attempt to start the server
            result = subprocess.run(
                [sys.executable, str(SERVER_PATH), "--data", temp_path],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # Verify server exits with non-zero code
            assert result.returncode != 0, \
                f"Expected non-zero exit code for trailing comma, got {result.returncode}"
            
            # Verify error message indicates JSON problem
            error_output = result.stdout + result.stderr
            assert "Invalid JSON" in error_output or "JSON" in error_output or "Error" in error_output, \
                f"Expected error message in output, got: {error_output}"
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_empty_file_causes_json_error(self):
        """
        Test that an empty file (not valid JSON) is handled properly.
        
        **Validates: Requirements 1.3**
        
        An empty file is not valid JSON and should trigger an error.
        """
        # Create a temporary empty file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False,
            encoding='utf-8'
        ) as f:
            # Write nothing (empty file)
            temp_path = f.name
        
        try:
            # Attempt to start the server
            result = subprocess.run(
                [sys.executable, str(SERVER_PATH), "--data", temp_path],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # Verify server exits with non-zero code
            assert result.returncode != 0, \
                f"Expected non-zero exit code for empty file, got {result.returncode}"
            
            # Verify error message indicates problem
            error_output = result.stdout + result.stderr
            assert "Invalid JSON" in error_output or "JSON" in error_output or "Error" in error_output, \
                f"Expected error message in output, got: {error_output}"
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_text_file_causes_json_error(self):
        """
        Test that a plain text file (not JSON) is handled properly.
        
        **Validates: Requirements 1.3**
        
        A file containing plain text instead of JSON should trigger an error.
        """
        # Create a temporary file with plain text
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False,
            encoding='utf-8'
        ) as f:
            # Write plain text instead of JSON
            f.write('This is not JSON, just plain text.')
            temp_path = f.name
        
        try:
            # Attempt to start the server
            result = subprocess.run(
                [sys.executable, str(SERVER_PATH), "--data", temp_path],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # Verify server exits with non-zero code
            assert result.returncode != 0, \
                f"Expected non-zero exit code for plain text file, got {result.returncode}"
            
            # Verify error message indicates JSON problem
            error_output = result.stdout + result.stderr
            assert "Invalid JSON" in error_output or "JSON" in error_output or "Error" in error_output, \
                f"Expected error message in output, got: {error_output}"
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
