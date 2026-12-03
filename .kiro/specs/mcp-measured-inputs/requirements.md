# Requirements Document

## Introduction
A small MCP server that gives Kiro the measured inputs of the SpecterSync rig (rig
parameters, membrane profile, initial state of the recorded run, export offsets). The ghost
sim gets every measured value through this tool. The data file stays outside the repo and
holds no tracked trajectory.

## Glossary
- **Measurement file**: a JSON file prepared by the project owner. Its path is given to the
  server at start-up.
- **MCP**: Model Context Protocol. Kiro starts the server and talks to it over stdio.

## Requirements

### Requirement 1: Serve the measured inputs
**User Story:** As the ghost-sim developer, I want one tool that returns every measured
input, so that the sim never needs to read files outside the workspace.

#### Acceptance Criteria
1. WHEN the tool get_measured_inputs is called THE SYSTEM SHALL return the full content of
   the measurement file as a JSON object, unchanged.
2. THE SYSTEM SHALL take the path of the measurement file from the command-line argument
   `--data <path>`. It SHALL NOT hard-code a path or fall back to a default file.
3. IF the file is missing or is not valid JSON THEN THE SYSTEM SHALL return an error that
   names the path. It SHALL NOT crash silently.

### Requirement 2: Tool definition
**User Story:** As Kiro, I want a single, clearly named tool, so that I know what to call.

#### Acceptance Criteria
1. THE SYSTEM SHALL register as the MCP server `specter_rig` with exactly one tool,
   `get_measured_inputs`, which takes no input.
2. THE tool description SHALL say: SI units, sim frame (origin on the well axis at the ring
   plane, z up, x/y parallel to the tracking frame).

### Requirement 3: Transport and library
**User Story:** As the project owner, I want the server to start reliably from Kiro on
Windows.

#### Acceptance Criteria
1. THE SYSTEM SHALL be written in Python and use the `mcp` library, version >=1.2 and <2,
   with FastMCP.
2. THE SYSTEM SHALL talk over stdio and SHALL NOT print anything to stdout except protocol
   messages. Logs go to stderr.

### Requirement 4: Read-only
**User Story:** As the project owner, I want the server to expose nothing but the
measurement file.

#### Acceptance Criteria
1. THE SYSTEM SHALL NOT write, create or delete any file.
2. THE SYSTEM SHALL NOT expose any file other than the measurement file, and SHALL NOT list
   directories.

### Requirement 5: Location and docs
**User Story:** As a judge reading the repo, I want to find the server and know how to run it.

#### Acceptance Criteria
1. THE SYSTEM SHALL live in `mcp_server/server.py`.
2. THE SYSTEM SHALL include `mcp_server/README.md` showing how to register it in
   `.kiro/settings/mcp.json`, with placeholder paths only.

## Out of scope
- The measurement file itself. It is owned by the project owner and kept outside the repo
  during the recorded runs.
- Any tool that returns tracked trajectories.
