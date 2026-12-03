"""
MCP Protocol Integration Smoke Test

This test verifies end-to-end MCP protocol communication by:
1. Starting the server as a subprocess with a sample measurement file
2. Sending actual MCP protocol messages over stdio
3. Invoking the get_measured_inputs tool via MCP protocol
4. Verifying the response contains the expected parsed JSON data
5. Cleaning up the subprocess

This is a true integration test that validates the complete MCP server
functionality including protocol handling, stdio transport, and tool execution.
"""

import json
import subprocess
import sys
from pathlib import Path
import time

# Test data directory
TEST_DIR = Path(__file__).parent
SERVER_PATH = TEST_DIR.parent / "server.py"
SAMPLE_FILE = TEST_DIR / "sample_measurement.json"


class TestMCPIntegration:
    """Integration smoke test for MCP protocol communication."""
    
    def test_mcp_protocol_smoke_test(self):
        """
        End-to-end integration test: start server, invoke tool via MCP, verify response.
        
        This test validates Requirements 1.1, 2.1, and 3.2 by:
        - Starting the server with a real measurement file
        - Communicating using the actual MCP protocol over stdio
        - Invoking get_measured_inputs and verifying the response
        """
        # Verify sample file exists
        assert SAMPLE_FILE.exists(), f"Sample measurement file not found: {SAMPLE_FILE}"
        
        # Start server subprocess with sample measurement file
        # Use sys.executable to ensure we use the same Python interpreter
        process = subprocess.Popen(
            [sys.executable, str(SERVER_PATH), "--data", str(SAMPLE_FILE)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1  # Line buffered
        )
        
        try:
            # Give server a moment to start up and load the file
            time.sleep(0.5)
            
            # Verify process started successfully
            assert process.poll() is None, "Server process failed to start"
            
            # First, we need to initialize the MCP session
            # Send initialize request
            initialize_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "test-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            process.stdin.write(json.dumps(initialize_request) + "\n")
            process.stdin.flush()
            
            # Read initialize response
            init_response = process.stdout.readline()
            assert init_response, "No initialize response received"
            init_data = json.loads(init_response)
            assert "result" in init_data, f"Initialize failed: {init_data}"
            
            # Construct MCP protocol message to invoke the tool
            # MCP uses JSON-RPC 2.0 format for tool invocation
            tool_request = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "get_measured_inputs",
                    "arguments": {}
                }
            }
            
            # Send the request to server stdin
            request_json = json.dumps(tool_request) + "\n"
            process.stdin.write(request_json)
            process.stdin.flush()
            
            # Read response from server stdout
            # The server should respond with a JSON-RPC response containing the tool result
            response_line = process.stdout.readline()
            
            # Parse the response
            assert response_line, "No response received from server"
            response = json.loads(response_line)
            
            # Verify MCP protocol response structure
            assert "jsonrpc" in response, "Response missing jsonrpc field"
            assert response["jsonrpc"] == "2.0", "Invalid JSON-RPC version"
            assert "id" in response, "Response missing id field"
            assert response["id"] == 2, "Response id mismatch"
            
            # Verify no error in response
            assert "error" not in response, f"Server returned error: {response.get('error')}"
            assert "result" in response, "Response missing result field"
            
            # Extract the tool result (the measurement data)
            result = response["result"]
            
            # MCP wraps tool results in a content array with text type
            assert isinstance(result, dict), "Result is not a dictionary"
            assert "content" in result, "Result missing 'content' field"
            assert isinstance(result["content"], list), "Result content is not a list"
            assert len(result["content"]) > 0, "Result content is empty"
            
            # Extract the text content (which is the JSON string)
            content_item = result["content"][0]
            assert content_item["type"] == "text", "Content type is not 'text'"
            json_text = content_item["text"]
            
            # Parse the JSON string to get the actual measurement data
            data = json.loads(json_text)
            
            # Verify the data contains parsed JSON data from sample_measurement.json
            assert isinstance(data, dict), "Data is not a dictionary"
            
            # Verify expected structure and values from sample file
            assert "rig" in data, "Data missing 'rig' field"
            assert "central_mass_kg" in data, "Data missing 'central_mass_kg' field"
            assert "orbiting_ball_mass_kg" in data, "Data missing 'orbiting_ball_mass_kg' field"
            assert "membrane_profile" in data, "Data missing 'membrane_profile' field"
            assert "initial_conditions" in data, "Data missing 'initial_conditions' field"
            
            # Verify specific values match the sample file
            assert data["central_mass_kg"] == 1.0, "central_mass_kg value mismatch"
            assert data["orbiting_ball_mass_kg"] == 2.0, "orbiting_ball_mass_kg value mismatch"
            assert data["rig"]["ring_outer_diameter_m"] == 3.0, "ring_outer_diameter_m value mismatch"
            assert data["rig"]["ring_inner_diameter_m"] == 4.0, "ring_inner_diameter_m value mismatch"
            assert data["rig"]["ring_thickness_m"] == 5.0, "ring_thickness_m value mismatch"
            
            # Verify initial conditions
            ic = data["initial_conditions"]
            assert ic["x0_m"] == 6.0, "x0_m value mismatch"
            assert ic["y0_m"] == 7.0, "y0_m value mismatch"
            assert ic["vx0_m_s"] == 8.0, "vx0_m_s value mismatch"
            assert ic["vy0_m_s"] == 9.0, "vy0_m_s value mismatch"
            
            print("✓ MCP protocol integration test passed")
            print(f"✓ Server correctly served measurement data via MCP protocol")
            print(f"✓ Response validated: {len(data)} top-level keys")
            
        finally:
            # Clean up: terminate the subprocess
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            
            # Close all pipes
            if process.stdin:
                process.stdin.close()
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
