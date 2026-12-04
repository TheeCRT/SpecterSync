# Implementation Plan: Ghost Simulation - Infalling Spiral

## Overview

This plan implements a physics simulation for a steel ball rolling on a stretched spandex membrane deformed by a central mass. The implementation follows a modular architecture with separate components for parameter handling, surface geometry, dynamics, integration, and output generation. The simulation must produce reproducible results and track energy conservation.

## Tasks

- [x] 1. Set up project structure and core module
  - Create `sim/` directory with `__init__.py`
  - Define module-level constants (g = 9.80665 m/s^2)
  - Set up imports for numpy and scipy
  - _Requirements: 1.4, 4.4_

- [x] 2. Implement parameter loading and validation
  - [x] 2.1 Create `sim/params.py` with RigParams class
    - Define RigParams dataclass with all required fields
    - Implement load_params() function to read YAML file
    - Parse all parameters and convert to SI units
    - Handle surface configuration (type, file path)
    - _Requirements: 1.1, 1.2, 2.1_
  
  - [ ]* 2.2 Write unit tests for parameter validation
    - Test loading valid YAML succeeds
    - Test missing required fields raise ValueError
    - Test out-of-range values (negative masses, R_clamp <= 0) raise ValueError
    - Test invalid surface types raise ValueError
    - _Requirements: 1.2_

- [ ] 3. Implement surface geometry module
  - [ ] 3.1 Create `sim/surface.py` with Surface interface
    - Define Surface abstract base class with height() and gradient() methods
    - Implement FlatSurface class (z=0, gradient=(0,0))
    - Add description() method for CSV header generation
    - _Requirements: 2.1, 2.2, 4.4_
  
  - [ ] 3.2 Implement measured surface with interpolation
    - Create MeasuredSurface class
    - Load CSV profile data (r_m, z_m) from data/profile/
    - Build scipy.interpolate.PchipInterpolator for z(r)
    - Implement height(x, y) using radial distance from well axis
    - Implement gradient(x, y) using interpolator derivative and chain rule
    - Handle r=0 case (gradient is zero by symmetry)
    - _Requirements: 2.1, 2.3_
  
  - [ ] 3.3 Create surface factory function
    - Implement create_surface(params) factory
    - Branch on params.surface['type'] to return FlatSurface or MeasuredSurface
    - Validate file exists for measured surfaces
    - _Requirements: 2.1_
  
  - [ ]* 3.4 Write unit tests for surface geometry
    - Test FlatSurface returns z=0 everywhere
    - Test MeasuredSurface loads CSV correctly
    - Test gradient is consistent with numerical derivative of height
    - Test gradient at r=0 returns (0, 0)
    - _Requirements: 2.3_

- [ ] 4. Checkpoint - Verify parameter and surface loading
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement dynamics and equations of motion
  - [ ] 5.1 Create `sim/dynamics.py` with Dynamics class
    - Define state vector: [x, y, z, vx, vy, vz, theta_x, theta_y]
    - Initialize with params and surface
    - Store g, r_orbit, moment of inertia I = 0.4 m r^2
    - Compute well axis position from ring_centre_xy
    - _Requirements: 3.1, 3.4_
  
  - [ ] 5.2 Implement derivatives() method for ODE right-hand side
    - Extract position and velocity from state vector
    - Query surface height and gradient at current position
    - Enforce position constraint: z = z_surface(x, y)
    - Compute surface normal from gradient
    - Calculate normal force from constraint acceleration
    - Apply gravitational force
    - If dissipation enabled, apply rolling resistance F_rr = -mu_rr m g (v/|v|)
    - Enforce rolling constraint for angular velocities
    - Return derivatives: [vx, vy, vz, ax, ay, az, omega_x, omega_y]
    - _Requirements: 3.1, 3.2, 3.4_
  
  - [ ] 5.3 Implement energy_and_momentum() method
    - Compute KE_trans = 0.5 m (vx^2 + vy^2 + vz^2)
    - Compute KE_rot = 0.5 I (omega_x^2 + omega_y^2)
    - Compute PE = m g z
    - Compute Lz about well axis: m (x_rel vy - y_rel vx) + I omega_z
    - Return dict with all energy and momentum components
    - _Requirements: 4.1_
  
  - [ ]* 5.4 Write unit tests for dynamics
    - Test on flat surface with no forces: ball moves in straight line
    - Test gravitational acceleration on flat surface matches g
    - Test rolling constraint: v_tangent = omega × r
    - _Requirements: 3.1_

- [ ] 6. Implement termination condition checking
  - [ ] 6.1 Create `sim/termination.py` with TerminationChecker class
    - Store params, well axis position, ring centre position
    - Compute contact_distance = (d_central/2 + d_orbit/2) * contact_factor
    - Compute clamp_distance = R_clamp - d_orbit/2
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [ ] 6.2 Implement event functions for solve_ivp
    - Create contact_event(t, y): returns r_to_well - contact_distance
    - Create clamp_event(t, y): returns clamp_distance - r_to_centre
    - Create tmax_event(t, y): returns t_max - t
    - Set terminal=True for all events
    - _Requirements: 5.1, 5.2, 5.3, 5.4_
  
  - [ ] 6.3 Implement classify_stop() method
    - Check which condition was met at final state
    - Return "contact", "clamp", or "t_max"
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [ ]* 6.4 Write unit tests for termination checker
    - Test event functions cross zero at correct distances
    - Test classify_stop correctly identifies each condition
    - _Requirements: 5.1, 5.2, 5.3_

- [ ] 7. Implement ODE integration wrapper
  - [ ] 7.1 Create `sim/integrator.py` with IntegrationResult class
    - Define IntegrationResult to hold t, states, energies, stop_reason, integrator_name, dt_used
    - _Requirements: 4.1, 4.4_
  
  - [ ] 7.2 Implement integrate() function
    - Construct initial state vector from params (x0, y0, vx0, vy0)
    - Set initial z from surface.height(x0, y0)
    - Set initial vz from surface constraint
    - Initialize theta_x=0, theta_y=0
    - Configure solve_ivp with method='DOP853'
    - Set output times at 1/output_rate_hz intervals
    - Apply max_step=params.dt if dt is not None
    - Attach all three event functions from termination checker
    - Run integration from t=0 to t=t_max
    - Compute energies for each output time step
    - Track cumulative W_diss from rolling resistance
    - Return IntegrationResult with all data
    - _Requirements: 4.1, 4.4, 7.1_
  
  - [ ]* 7.3 Write integration tests for energy conservation
    - Test flat surface, no dissipation: E_total constant to < 1e-6 relative error
    - Test measured surface, no dissipation: E_total constant to < 1e-4 relative error
    - Test with dissipation: E_total + W_diss constant to < 1e-4 relative error
    - Test dissipation: W_diss > 0 and monotonically increasing
    - _Requirements: 3.2, 3.3_

- [ ] 8. Checkpoint - Verify integration and physics
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Implement output generation
  - [ ] 9.1 Create `sim/output.py` with write_output() function
    - Generate CSV header with all parameters formatted as "# Parameter: name = value unit"
    - Include surface description from surface.description()
    - Include integrator name and dt (adaptive or fixed value)
    - Include stop reason
    - Get git commit hash via subprocess: git rev-parse HEAD
    - Write header lines starting with "#"
    - Write column names: t,x,y,z,vx,vy,vz,KE_trans,KE_rot,PE,W_diss,Lz
    - Write all data rows with %.15e format for 15 significant digits
    - Use sim frame coordinates (not rig frame)
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_
  
  - [ ] 9.2 Implement write_ghost() function
    - Check if output file already exists; if so, raise error without writing
    - Convert sim frame to rig frame: x_mm = 1000(x - ring_centre_xy[0]), y_mm = 1000(y - ring_centre_xy[1])
    - Convert z to mm: z_mm = 1000 z
    - Compute t_s = export.t0_s + t
    - Compute frame = export.frame0 + row_index
    - Write columns: frame,t_s,x_mm,y_mm,z_mm
    - Use high precision (%.15e) for all values
    - _Requirements: 6.1, 6.2, 6.3_
  
  - [ ]* 9.3 Write unit tests for output formatting
    - Test CSV is valid and loadable by pandas
    - Test all numbers have >= 15 significant digits (regex check)
    - Test header contains all required metadata
    - Test ghost file frame and t_s progress correctly
    - Test ghost file write fails if file exists
    - _Requirements: 4.3, 4.4, 6.2_

- [ ] 10. Implement CLI entry point
  - [ ] 10.1 Create `sim/run.py` with main() function
    - Parse command-line arguments: --params, --out, --export-ghost (optional)
    - Validate required arguments are provided
    - Call load_params() to load parameter file
    - Call create_surface() to build surface
    - Create Dynamics instance
    - Create TerminationChecker instance
    - Call integrate() to run simulation
    - Call write_output() to write main CSV
    - If --export-ghost provided, call write_ghost() with tag
    - Wrap in try/except to catch all errors
    - Print clear error messages on failure
    - Exit with code 1 on error, code 0 on success
    - _Requirements: 1.4, 4.4, 6.1, 7.1_
  
  - [ ] 10.2 Set up module to run as `python -m sim.run`
    - Add `if __name__ == "__main__": main()` to run.py
    - Ensure sim/__init__.py exists
    - _Requirements: 1.4_

- [ ] 11. Add ASSUMPTIONS block to output header
  - [ ] 11.1 Document neglected effects in dynamics.py
    - Create ASSUMPTIONS constant listing all neglected effects
    - For each effect, include order-of-magnitude justification
    - Include: air drag, membrane dynamics, local dent, spin-roll coupling, contact deformation, relativistic effects
    - Add ASSUMPTIONS to CSV header via output.py
    - _Requirements: 3.4_

- [ ] 12. Implement reproducibility guarantees
  - [ ] 12.1 Ensure deterministic output
    - Verify no random number generation used
    - Verify no system time written to output (remove if present)
    - Set fixed tolerances for ODE solver (rtol=1e-9, atol=1e-12)
    - _Requirements: 7.1_
  
  - [ ]* 12.2 Write reproducibility test
    - Run same parameter file twice
    - Compare output files byte-by-byte
    - Assert files are identical
    - _Requirements: 7.1_

- [ ] 13. Final integration and end-to-end testing
  - [ ] 13.1 Test complete workflow with real rig parameters
    - Run simulation with data/rig/rig_params.yaml
    - Verify output CSV is created
    - Verify all columns present and formatted correctly
    - Verify stop reason is recorded
    - Load output with pandas and check for NaN values
    - _Requirements: 1.4, 4.1, 4.4_
  
  - [ ] 13.2 Test ghost export functionality
    - Run with --export-ghost E1
    - Verify ghost CSV is created in runs/ghost/
    - Verify frame numbers start at export.frame0
    - Verify time values start at export.t0_s
    - Verify coordinates are in rig frame (mm units)
    - Test that second run with same tag fails (no overwrite)
    - _Requirements: 6.1, 6.2_
  
  - [ ]* 13.3 Test all three termination conditions
    - Create test parameters that trigger contact stop
    - Create test parameters that trigger clamp stop
    - Create test parameters that trigger t_max stop
    - Verify each records correct stop reason
    - Verify each stops at correct state (distance checks)
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [ ] 14. Final checkpoint - Complete verification
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- The simulation uses Python 3 with numpy and scipy as specified in tech stack
- All physics assumptions must be documented with order-of-magnitude justifications
- Energy conservation tests verify correctness of the dynamics implementation
- Reproducibility is guaranteed through deterministic algorithms and fixed solver tolerances
- The ghost export converts from sim frame (SI units) to rig frame (mm) for overlay visualization
- Module structure follows the design document's architecture for clean separation of concerns

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1", "3.1"] },
    { "id": 2, "tasks": ["2.2", "3.2"] },
    { "id": 3, "tasks": ["3.3", "3.4"] },
    { "id": 4, "tasks": ["5.1"] },
    { "id": 5, "tasks": ["5.2", "6.1"] },
    { "id": 6, "tasks": ["5.3", "5.4", "6.2"] },
    { "id": 7, "tasks": ["6.3", "6.4", "7.1"] },
    { "id": 8, "tasks": ["7.2"] },
    { "id": 9, "tasks": ["7.3", "9.1"] },
    { "id": 10, "tasks": ["9.2", "9.3", "11.1"] },
    { "id": 11, "tasks": ["10.1", "12.1"] },
    { "id": 12, "tasks": ["10.2", "12.2"] },
    { "id": 13, "tasks": ["13.1", "13.2", "13.3"] }
  ]
}
```
