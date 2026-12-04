"""
Test for missing file error handling (Task 8.1).

Validates that the server:
- Exits with non-zero code when started with non-existent file path
- Includes the file path in the error message
- Fails fast at startup (Requirement 1.3)
"""

import subprocess
import sys
from pathlib import Path

# Test data directory
TEST_DIR = Path(__file__).parent
SERVER_PATH = TEST_DIR.parent / "server.py"


class TestMissingFileError:
    """Tests for missing file error handling (Task 8.1)."""
    
    def test_server_exits_with_error_on_missing_file(self):
        """
        Test that server exits with non-zero code when file doesn't exist.
        
        Validates Requirement 1.3: IF the file is missing THEN THE SYSTEM SHALL
        return an error that names the path. It SHALL NOT crash silently.
        """
        # Create a path to a file that definitely doesn't exist
        nonexistent_file = TEST_DIR / "this_file_does_not_exist_12345.json"
        
        # Ensure the file doesn't exist
        assert not nonexistent_file.exists(), "Test file should not exist"
        
        # Attempt to start server with non-existent file
        result = subprocess.run(
            [sys.executable, str(SERVER_PATH), "--data", str(nonexistent_file)],
            capture_output=True,
            text=True,
            timeout=5  # Server should fail fast, not hang
        )
        
        # Verify server exits with non-zero code
        assert result.returncode != 0, \
            f"Server should exit with non-zero code, got {result.returncode}"
        
        # Verify error message includes the file path
        stderr_output = result.stderr
        assert str(nonexistent_file) in stderr_output or nonexistent_file.name in stderr_output, \
            f"Error message should include file path. Got stderr: {stderr_output}"
        
        # Verify error message mentions file not found
        assert "not found" in stderr_output.lower() or "filenotfounderror" in stderr_output.lower(), \
            f"Error message should mention file not found. Got stderr: {stderr_output}"
    
    def test_server_fails_fast_on_missing_file(self):
        """
        Test that server fails immediately at startup, not during tool invocation.
        
        Validates the fail-fast pattern described in design: "All file validation
        happens at startup (fail-fast pattern)".
        """
        import time
        
        # Create a path to a file that definitely doesn't exist
        nonexistent_file = TEST_DIR / "another_missing_file_67890.json"
        assert not nonexistent_file.exists()
        
        # Start server and measure how quickly it fails
        start_time = time.time()
        result = subprocess.run(
            [sys.executable, str(SERVER_PATH), "--data", str(nonexistent_file)],
            capture_output=True,
            text=True,
            timeout=5
        )
        elapsed_time = time.time() - start_time
        
        # Server should fail within 2 seconds (fail-fast)
        assert elapsed_time < 2.0, \
            f"Server should fail fast (within 2s), took {elapsed_time:.2f}s"
        
        # Should still exit with error code
        assert result.returncode != 0
        assert str(nonexistent_file) in result.stderr or nonexistent_file.name in result.stderr
    
    def test_error_message_clarity(self):
        """
        Test that error message is clear and actionable.
        
        Validates that the error message helps users understand what went wrong
        and includes enough information to fix the problem.
        """
        nonexistent_file = TEST_DIR / "missing_measurement_data.json"
        assert not nonexistent_file.exists()
        
        result = subprocess.run(
            [sys.executable, str(SERVER_PATH), "--data", str(nonexistent_file)],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        stderr_output = result.stderr
        
        # Error message should contain:
        # 1. The word "Error" or "error"
        assert "error" in stderr_output.lower(), \
            f"Error message should contain 'error'. Got: {stderr_output}"
        
        # 2. The file path
        assert str(nonexistent_file) in stderr_output or nonexistent_file.name in stderr_output, \
            f"Error message should contain file path. Got: {stderr_output}"
        
        # 3. Indication that file was not found
        assert any(phrase in stderr_output.lower() for phrase in ["not found", "does not exist", "filenotfound"]), \
            f"Error message should indicate file not found. Got: {stderr_output}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
