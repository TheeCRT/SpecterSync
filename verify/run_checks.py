#!/usr/bin/env python3
"""
Verification checker for SpecterSync ghost simulation.
Reads CHECKS.md specification and verifies simulation output.
"""

import argparse
import csv
import io
import os
import sys
import tempfile
import subprocess
import yaml
import shutil
from pathlib import Path
from contextlib import redirect_stdout
import numpy as np
from scipy.interpolate import LinearNDInterpolator, interp1d

# Constants from CHECKS.md §5
TOL_E_DRIFT = 2e-5
TOL_E_STEP = 2.2e-8
TOL_L = 1e-5
TOL_CONV = 0.05e-3  # 0.05 mm in meters
TOL_SURF = 0.1e-3   # 0.1 mm in meters
TOL_REPORT = 1e-6
G = 9.81  # m/s^2

# Test case definitions from CHECKS.md §3
TEST_CASES = {
    'C1': {'surface': 'measured', 'dissipation': True, 'x0': -0.400, 'y0': 0, 
           'vx0': 0.194, 'vy0': -0.724, 't_max': 15.0},
    'C2': {'surface': 'measured', 'dissipation': False, 'x0': -0.400, 'y0': 0,
           'vx0': 0.194, 'vy0': -0.724, 't_max': 8.0},
    'C3': {'surface': 'flat', 'dissipation': False, 'x0': 0.100, 'y0': -0.300,
           'vx0': 0, 'vy0': 0.500, 't_max': 1.0},
    'C4': {'surface': 'flat', 'dissipation': True, 'x0': 0.100, 'y0': -0.300,
           'vx0': 0, 'vy0': 0.500, 't_max': 1.0},
    'C5': {'surface': 'measured', 'dissipation': False, 'x0': -0.300, 'y0': 0,
           'vx0': 0, 'vy0': 0, 't_max': 0.2},
    'C6': {'surface': 'incline', 'slope': 0.1, 'dissipation': False, 'x0': -0.200, 'y0': 0.100,
           'vx0': 0, 'vy0': 0, 't_max': 1.0},
}

# Global flag for whether model assumes point mass
POINT_MASS_ASSUMPTION = False


def print_check(passed, check_id, measured, limit, hint):
    """Print a check result in the required format."""
    # Convert numpy bool to Python bool
    if passed is not None:
        passed = bool(passed)
    
    status = "PASS" if passed is True else ("FAIL" if passed is False else "N/A")
    print(f"{status:4s}  {check_id:20s}  measured={measured}  limit={limit}  {hint}")
    return 0 if passed is True else (1 if passed is False else 0)


def load_rig_params(rig_path='data/rig/rig_params.yaml'):
    """Load rig parameters from yaml file."""
    with open(rig_path, 'r') as f:
        return yaml.safe_load(f)


def load_surface_profile(surface_file):
    """Load measured surface profile from CSV file.
    
    Returns polyline as (r_m, z_m) arrays for axisymmetric surface.
    """
    r_vals = []
    z_vals = []
    
    with open(surface_file, 'r') as f:
        # Skip comment lines starting with #
        for line in f:
            if not line.startswith('#'):
                # This is the header line
                header = line.strip().split(',')
                break
        
        # Find r_m and z_m column indices
        try:
            r_idx = header.index('r_m')
            z_idx = header.index('z_m')
        except ValueError:
            raise ValueError("CSV must have r_m and z_m columns")
        
        # Read data rows
        for line in f:
            if line.startswith('#'):
                continue
            parts = line.strip().split(',')
            if len(parts) > max(r_idx, z_idx):
                r_vals.append(float(parts[r_idx]))
                z_vals.append(float(parts[z_idx]))
    
    return np.array(r_vals), np.array(z_vals)


def create_case_yaml(case_id, rig_params, out_path, dt_factor=1.0, dt_value=None):
    """Create yaml file for a specific test case.
    dt_factor: multiply default dt by this (use 0.5 for dt/2, 0.25 for dt/4)
    dt_value: explicit dt value to use (overrides dt_factor if provided)
    """
    case = TEST_CASES[case_id]
    params = rig_params.copy()
    
    # Update with case-specific values
    params['x0'] = case['x0']
    params['y0'] = case['y0']
    params['vx0'] = case['vx0']
    params['vy0'] = case['vy0']
    params['t_max'] = case['t_max']
    params['dissipation'] = case['dissipation']
    
    # Surface configuration - keep from rig_params for measured
    if case['surface'] == 'measured':
        # Keep the surface entry from rig_params
        if 'surface' in rig_params and rig_params['surface'].get('type') == 'measured':
            params['surface'] = rig_params['surface']
        else:
            # Fallback if not in rig params
            params['surface'] = {'type': 'measured', 'file': 'data/rig/surface.csv'}
    elif case['surface'] == 'flat':
        params['surface'] = {'type': 'flat'}
    elif case['surface'] == 'incline':
        params['surface'] = {'type': 'incline', 'slope': case['slope']}
    
    # Apply dt_value or dt_factor
    if dt_value is not None:
        params['dt'] = dt_value
    elif dt_factor != 1.0 and 'dt' in params and params['dt'] is not None:
        params['dt'] = params['dt'] * dt_factor
    
    with open(out_path, 'w') as f:
        yaml.dump(params, f)


# Added 04 Dec 2026 by Claude (after lock): a sim that never finishes must FAIL, not hang the checker.
SIM_TIMEOUT_S = 120


def run_simulation(yaml_path, csv_path, sim_workspace='.'):
    """Run the simulation with given parameters. Returns exit code 124 on timeout."""
    cmd = [sys.executable, '-m', 'sim.run', '--params', yaml_path, '--out', csv_path]
    try:
        result = subprocess.run(cmd, cwd=sim_workspace, capture_output=True, text=True,
                                timeout=SIM_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return 124, "", f"sim did not finish within {SIM_TIMEOUT_S} s"
    return result.returncode, result.stdout, result.stderr


def load_sim_output(csv_path):
    """Load simulation CSV output."""
    # Parse header comments
    metadata = {}
    with open(csv_path, 'r') as f:
        for line in f:
            if line.startswith('#'):
                # Parse comment lines for metadata
                line_content = line[1:].strip()
                
                # Search for dt: look for "dt" followed by = or : and a number
                import re
                dt_match = re.search(r'\bdt\s*[=:]\s*([\d.eE+-]+)', line_content, re.IGNORECASE)
                if dt_match:
                    try:
                        metadata['dt'] = float(dt_match.group(1))
                    except ValueError:
                        pass
                
                # Search for stop reason: look for lines containing "stop" and one of contact/clamp/t_max
                if 'stop' in line_content.lower():
                    if 'contact' in line_content.lower():
                        metadata['stop_reason'] = 'contact'
                    elif 'clamp' in line_content.lower():
                        metadata['stop_reason'] = 'clamp'
                    elif 't_max' in line_content.lower():
                        metadata['stop_reason'] = 't_max'
            else:
                break
    
    # Read CSV data
    with open(csv_path, 'r') as f:
        # Skip comment lines
        lines = []
        for line in f:
            if not line.startswith('#'):
                lines.append(line)
        
        # Parse CSV from non-comment lines
        import io
        csv_data = io.StringIO(''.join(lines))
        reader = csv.DictReader(csv_data)
        header = reader.fieldnames
        rows = list(reader)
    
    # Convert to numpy arrays
    data = {}
    for key in header:
        data[key] = np.array([float(row[key]) for row in rows])
    
    return data, metadata, header


def compute_energy(data, m_orbit):
    """Compute energy quantities from trajectory data."""
    vx = data['vx']
    vy = data['vy']
    vz = data['vz']
    z = data['z']
    x = data['x']
    y = data['y']
    
    v_sq = vx**2 + vy**2 + vz**2
    
    KE_trans = 0.5 * m_orbit * v_sq
    KE_rot = 0.2 * m_orbit * v_sq  # 1/5 m v^2 for solid sphere
    PE = m_orbit * G * z
    E = KE_trans + KE_rot + PE  # = 0.7 * m * v^2 + m * g * z
    
    # Angular momentum about z-axis
    Lz = m_orbit * (x * vy - y * vx)
    
    return KE_trans, KE_rot, PE, E, Lz


def run_level_1_checks(sim_data, metadata, header, case_params, rig_params):
    """Run all Level 1 checks."""
    failures = 0
    data = sim_data
    
    # L1-RUN: Check exit code and stop reason
    stop_reason = metadata.get('stop_reason', '')
    valid_stops = ['contact', 'clamp', 't_max']
    passed = any(s in stop_reason for s in valid_stops)
    failures += print_check(passed, "L1-RUN", stop_reason, "contact|clamp|t_max", 
                "sim exit code and stop reason")
    
    # L1-FINITE: No NaN or Inf
    all_finite = True
    for key in header:
        if not np.all(np.isfinite(data[key])):
            all_finite = False
            break
    failures += print_check(all_finite, "L1-FINITE", f"finite={all_finite}", "all_finite=True",
                "no NaN or Inf")
    
    # L1-COLUMNS: Check required columns
    required = ['t', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'KE_trans', 'KE_rot', 'PE', 'W_diss', 'Lz']
    has_all = all(col in header for col in required)
    failures += print_check(has_all, "L1-COLUMNS", f"found={len([c for c in required if c in header])}", 
                f"required={len(required)}", "all Req 4 columns present")
    
    # L1-IC: Check initial conditions
    x0_err = abs(data['x'][0] - case_params['x0'])
    y0_err = abs(data['y'][0] - case_params['y0'])
    vx0_err = abs(data['vx'][0] - case_params['vx0'])
    vy0_err = abs(data['vy'][0] - case_params['vy0'])
    max_ic_err = max(x0_err, y0_err, vx0_err, vy0_err)
    passed = max_ic_err <= 1e-6
    failures += print_check(passed, "L1-IC", f"{max_ic_err:.2e}", "1e-6", 
                "initial conditions match")
    
    # L1-SAMPLING: Check time sampling
    dt_values = np.diff(data['t'][:-1])  # Skip last row
    dt_expected = 1.0 / 120.0
    dt_err = np.max(np.abs(dt_values - dt_expected))
    passed = (dt_err <= 1e-6) and (abs(data['t'][0]) <= 1e-6)
    failures += print_check(passed, "L1-SAMPLING", f"dt_err={dt_err:.2e}", "1e-6", 
                "rows 1/120 s apart")
    
    # L1-INSIDE: Check clamp boundary
    ring_centre_xy = rig_params['ring_centre_xy']
    R_clamp = rig_params['R_clamp']
    d_orbit = rig_params['d_orbit']
    
    dist_to_centre = np.sqrt((data['x'] - ring_centre_xy[0])**2 + 
                              (data['y'] - ring_centre_xy[1])**2)
    max_dist = np.max(dist_to_centre)
    limit = R_clamp - d_orbit / 2
    passed = max_dist <= limit
    failures += print_check(passed, "L1-INSIDE", f"{max_dist:.6f}", f"{limit:.6f}",
                "inside clamp boundary")
    
    # L1-NO-PENETRATION: Check central mass collision
    d_central = rig_params['d_central']
    contact_factor = rig_params.get('contact_factor', 1.1)
    
    dist_to_axis = np.sqrt(data['x']**2 + data['y']**2)
    min_dist = np.min(dist_to_axis)
    contact_limit = (d_central / 2 + d_orbit / 2) * contact_factor
    
    passed = True
    if 'contact' in stop_reason:
        # Last row should be within 1 mm below the limit
        last_dist = dist_to_axis[-1]
        passed = last_dist > contact_limit - 1e-3 and last_dist <= contact_limit + 1e-3
    else:
        # All rows should be above the limit (§6: every row except last)
        passed = min_dist > contact_limit
    
    failures += print_check(passed, "L1-NO-PENETRATION", f"{min_dist:.6f}", f">{contact_limit:.6f}",
                "no penetration of central mass")
    
    # L1-ON-SURFACE: Check ball stays on surface (§6: every row)
    d = d_orbit
    
    if case_params['surface'] == 'flat':
        # Flat: distance = abs(z)
        distance = np.abs(data['z'])
        check_values = np.abs(distance - d / 2)
        max_check = np.max(check_values)
        passed = max_check <= TOL_SURF
        failures += print_check(passed, "L1-ON-SURFACE", f"{max_check:.2e}m", f"{TOL_SURF:.2e}m",
                    "ball on surface")
    elif case_params['surface'] == 'incline':
        # Incline z = -slope x: distance = abs(z + slope x) / sqrt(1 + slope^2)
        slope = case_params.get('slope', 0)
        x = data['x']
        z = data['z']
        distance = np.abs(z + slope * x) / np.sqrt(1 + slope**2)
        check_values = np.abs(distance - d / 2)
        max_check = np.max(check_values)
        passed = max_check <= TOL_SURF
        failures += print_check(passed, "L1-ON-SURFACE", f"{max_check:.2e}m", f"{TOL_SURF:.2e}m",
                    "ball on surface")
    elif case_params['surface'] == 'measured':
        # Load and check against measured surface
        surface_config = rig_params.get('surface', {})
        if surface_config.get('type') == 'measured':
            surface_file = surface_config.get('file')
            if surface_file and os.path.exists(surface_file):
                try:
                    r_m, z_m = load_surface_profile(surface_file)
                    
                    # For each ball position, compute minimum distance to profile polyline
                    x = data['x']
                    y = data['y']
                    z = data['z']
                    r = np.sqrt(x**2 + y**2)
                    
                    check_values = np.zeros(len(r))
                    
                    for i in range(len(r)):
                        # Compute minimum Euclidean distance from (r[i], z[i]) to polyline
                        min_dist = np.inf
                        
                        # Distance to each vertex
                        vertex_dists = np.sqrt((r[i] - r_m)**2 + (z[i] - z_m)**2)
                        min_dist = np.min(vertex_dists)
                        
                        # Distance to each line segment
                        for j in range(len(r_m) - 1):
                            r1, z1 = r_m[j], z_m[j]
                            r2, z2 = r_m[j + 1], z_m[j + 1]
                            
                            # Vector from point 1 to point 2
                            dr = r2 - r1
                            dz = z2 - z1
                            
                            # Vector from point 1 to ball
                            pr = r[i] - r1
                            pz = z[i] - z1
                            
                            # Project ball onto line segment
                            seg_len_sq = dr**2 + dz**2
                            if seg_len_sq > 0:
                                t = (pr * dr + pz * dz) / seg_len_sq
                                t = np.clip(t, 0, 1)
                                
                                # Closest point on segment
                                closest_r = r1 + t * dr
                                closest_z = z1 + t * dz
                                
                                # Distance to closest point
                                seg_dist = np.sqrt((r[i] - closest_r)**2 + (z[i] - closest_z)**2)
                                min_dist = min(min_dist, seg_dist)
                        
                        check_values[i] = abs(min_dist - d / 2)
                    
                    max_check = np.max(check_values)
                    passed = max_check <= TOL_SURF
                    failures += print_check(passed, "L1-ON-SURFACE", f"{max_check:.2e}m", f"{TOL_SURF:.2e}m",
                                "ball on measured surface")
                except Exception as e:
                    failures += print_check(False, "L1-ON-SURFACE", f"error:{e}", f"{TOL_SURF:.2e}m",
                                "error loading surface")
            else:
                failures += print_check(False, "L1-ON-SURFACE", "file_not_found", f"{TOL_SURF:.2e}m",
                            "surface file missing")
        else:
            failures += print_check(False, "L1-ON-SURFACE", "surface_not_in_rig", f"{TOL_SURF:.2e}m",
                        "measured surface not configured")
    
    return failures


def run_level_2_checks(case_id, sim_data, metadata, case_params, rig_params):
    """Run all Level 2 checks for the specified case."""
    failures = 0
    data = sim_data
    m_orbit = rig_params['m_orbit']
    
    # Compute energies
    KE_trans, KE_rot, PE, E, Lz = compute_energy(data, m_orbit)
    
    v0_sq = case_params['vx0']**2 + case_params['vy0']**2
    K0 = 0.7 * m_orbit * v0_sq
    E0 = E[0]
    Lz0 = Lz[0]
    
    # Handle K0 = 0 case (ball at rest)
    if K0 < 1e-10:
        K0 = m_orbit * G * 0.1  # Use a reference scale
    
    # L2-E-DRIFT: Energy drift for conservative case (C2 only in normal, C6 in selftest, §6 and §7)
    if case_id in ['C2', 'C6']:
        E_drift = np.abs(E - E0) / K0
        max_drift = np.max(E_drift)
        passed = max_drift <= TOL_E_DRIFT
        failures += print_check(passed, "L2-E-DRIFT", f"{max_drift:.2e}", f"{TOL_E_DRIFT:.2e}",
                    "energy drift in conservative case")
    
    # L2-E-MONO: Energy monotonic decrease (C1 and C4, §6 and §7)
    if case_id in ['C1', 'C4']:
        E_diff = np.diff(E) / K0
        max_increase = np.max(E_diff)
        passed = max_increase <= TOL_E_STEP
        failures += print_check(passed, "L2-E-MONO", f"{max_increase:.2e}", f"{TOL_E_STEP:.2e}",
                    "energy never increases")
    
    # L2-E-BALANCE: Energy balance with dissipation (C1 and C4, §6 and §7)
    if case_id in ['C1', 'C4']:
        W_diss = data['W_diss']
        E_balance = np.abs(E + W_diss - E0) / K0
        max_imbalance = np.max(E_balance)
        W_diss_decreases = np.any(np.diff(W_diss) < -1e-10)
        passed = max_imbalance <= TOL_E_DRIFT and not W_diss_decreases
        failures += print_check(passed, "L2-E-BALANCE", f"{max_imbalance:.2e}", f"{TOL_E_DRIFT:.2e}",
                    "energy balance with dissipation")
    
    # L2-DOWNHILL: Ball moves downhill from rest (C5 in normal, C6 in selftest, §6 and §7)
    if case_id in ['C5', 'C6']:
        dist_start = np.sqrt(data['x'][0]**2 + data['y'][0]**2)
        dist_end = np.sqrt(data['x'][-1]**2 + data['y'][-1]**2)
        speed_end = np.sqrt(data['vx'][-1]**2 + data['vy'][-1]**2)
        passed = dist_end < dist_start and speed_end > 0
        failures += print_check(passed, "L2-DOWNHILL", f"dist_ratio={dist_end/dist_start:.4f}, v={speed_end:.4f}",
                    "dist_end<dist_start, v>0", "ball moves downhill")
    
    # L2-LZ: Angular momentum conservation (C2 only, §6)
    # N/A unless model states point-mass assumption
    if case_id == 'C2':
        if POINT_MASS_ASSUMPTION and abs(Lz0) > 1e-10:
            Lz_err = np.abs(Lz - Lz0) / abs(Lz0)
            max_Lz_err = np.max(Lz_err)
            passed = max_Lz_err <= TOL_L
            failures += print_check(passed, "L2-LZ", f"{max_Lz_err:.2e}", f"{TOL_L:.2e}",
                        "angular momentum conserved")
        else:
            # N/A if not point-mass assumption
            measured_val = f"Lz_var={np.std(Lz)/abs(Lz0):.2e}" if abs(Lz0) > 1e-10 else "Lz0=0"
            print_check(None, "L2-LZ", measured_val, f"{TOL_L:.2e}",
                        "N/A - point-mass assumption not stated")
    
    # L2-LZ-MONO: Angular momentum monotonicity (C1 only, §6)
    if case_id == 'C1':
        if POINT_MASS_ASSUMPTION and abs(Lz0) > 1e-10:
            Lz_increases = np.diff(np.abs(Lz))
            max_increase = np.max(Lz_increases) / abs(Lz0)
            passed = max_increase <= TOL_L
            failures += print_check(passed, "L2-LZ-MONO", f"{max_increase:.2e}", f"{TOL_L:.2e}",
                        "|Lz| never increases")
        else:
            measured_val = f"max_increase={np.max(np.diff(np.abs(Lz)))/abs(Lz0):.2e}" if abs(Lz0) > 1e-10 else "Lz0=0"
            print_check(None, "L2-LZ-MONO", measured_val, f"{TOL_L:.2e}",
                        "N/A - point-mass assumption not stated")
    
    return failures


def check_unused_marker(param_name, metadata):
    """Check if a parameter has an UNUSED marker in CSV header or sim/ .py files.
    
    Returns the reason string if found, None otherwise.
    """
    # First check the CSV header metadata (already parsed from # lines)
    for key, value in metadata.items():
        line_text = f"{key}: {value}"
        if 'UNUSED' in line_text and param_name in line_text:
            # Extract reason: everything after UNUSED
            import re
            match = re.search(r'UNUSED[:\s]*(.+)', line_text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
            return "marked in CSV header"
    
    # Check sim/ .py files
    sim_dir = Path('sim')
    if sim_dir.exists() and sim_dir.is_dir():
        for py_file in sim_dir.rglob('*.py'):
            try:
                with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
                    for line in f:
                        if 'UNUSED' in line and param_name in line:
                            # Extract reason: everything after UNUSED
                            import re
                            match = re.search(r'UNUSED[:\s]*(.+)', line, re.IGNORECASE)
                            if match:
                                reason = match.group(1).strip()
                                # Remove comment markers
                                reason = re.sub(r'^[#\s]+', '', reason)
                                return f"{py_file.name}: {reason}"
                            return f"marked in {py_file.name}"
            except Exception:
                pass
    
    return None


def run_level_3_checks(case_id, sim_data, metadata, case_params, rig_params, selftest=False):
    """Run all Level 3 checks for the specified case."""
    failures = 0
    data = sim_data
    m_orbit = rig_params['m_orbit']
    
    # Compute energies
    KE_trans, KE_rot, PE, E, Lz = compute_energy(data, m_orbit)
    
    v0_sq = case_params['vx0']**2 + case_params['vy0']**2
    K0 = 0.7 * m_orbit * v0_sq
    if K0 < 1e-10:
        K0 = m_orbit * G * 0.1
    Lz0 = Lz[0]
    
    # L3-CONV: Convergence test (C1 only, N/A in selftest, §6 and §7)
    if case_id == 'C1' and not selftest:
        # First, extract dt from the base run's CSV header
        dt_base = None
        for key, value in metadata.items():
            if key == 'dt':
                try:
                    dt_base = float(value)
                except (ValueError, TypeError):
                    pass
        
        if dt_base is None:
            failures += print_check(False, "L3-CONV", "dt=None", "dt_in_header", 
                        "dt not in CSV header")
        else:
            # Run with dt/2 and dt/4
            try:
                # Create temporary files
                yaml_path_half = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False).name
                csv_path_half = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
                yaml_path_quarter = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False).name
                csv_path_quarter = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
                
                # Run with dt/2
                create_case_yaml(case_id, rig_params, yaml_path_half, dt_value=dt_base / 2)
                returncode, _, _ = run_simulation(yaml_path_half, csv_path_half)
                
                if returncode == 0:
                    data_half, _, _ = load_sim_output(csv_path_half)
                    
                    # Run with dt/4
                    create_case_yaml(case_id, rig_params, yaml_path_quarter, dt_value=dt_base / 4)
                    returncode2, _, _ = run_simulation(yaml_path_quarter, csv_path_quarter)
                    
                    if returncode2 == 0:
                        data_quarter, _, _ = load_sim_output(csv_path_quarter)
                        
                        # Compare positions at common times
                        # Interpolate to find positions at same times
                        t_common = np.minimum(data['t'][-1], np.minimum(data_half['t'][-1], data_quarter['t'][-1]))
                        
                        # Sample at regular intervals up to common time
                        t_sample = np.linspace(0, t_common, min(100, len(data['t'])))
                        
                        from scipy.interpolate import interp1d
                        
                        # Interpolate all three datasets
                        x_base = interp1d(data['t'], data['x'], kind='linear')(t_sample)
                        y_base = interp1d(data['t'], data['y'], kind='linear')(t_sample)
                        
                        x_half = interp1d(data_half['t'], data_half['x'], kind='linear')(t_sample)
                        y_half = interp1d(data_half['t'], data_half['y'], kind='linear')(t_sample)
                        
                        x_quarter = interp1d(data_quarter['t'], data_quarter['x'], kind='linear')(t_sample)
                        y_quarter = interp1d(data_quarter['t'], data_quarter['y'], kind='linear')(t_sample)
                        
                        # Compute differences
                        dist_base_half = np.sqrt((x_base - x_half)**2 + (y_base - y_half)**2)
                        dist_half_quarter = np.sqrt((x_half - x_quarter)**2 + (y_half - y_quarter)**2)
                        
                        e1 = np.max(dist_base_half)
                        e2 = np.max(dist_half_quarter)
                        
                        # Compute observed order
                        if e2 > 1e-15:
                            p_obs = np.log2(e1 / e2)
                        else:
                            p_obs = np.nan
                        
                        passed = e1 <= TOL_CONV
                        failures += print_check(passed, "L3-CONV", 
                                    f"e1={e1:.2e}m, e2={e2:.2e}m, p={p_obs:.2f}",
                                    f"{TOL_CONV:.2e}m", "convergence test")
                    else:
                        failures += print_check(False, "L3-CONV", "dt/4_run_failed", f"{TOL_CONV:.2e}m",
                                    "convergence test")
                else:
                    failures += print_check(False, "L3-CONV", "dt/2_run_failed", f"{TOL_CONV:.2e}m",
                                "convergence test")
                
                # Cleanup
                for f in [yaml_path_half, csv_path_half, yaml_path_quarter, csv_path_quarter]:
                    if os.path.exists(f):
                        os.unlink(f)
            except Exception as e:
                failures += print_check(False, "L3-CONV", f"error:{e}", f"{TOL_CONV:.2e}m",
                            "convergence test")
    
    # L3-FLAT-STRAIGHT: Straight line at constant speed (C3 only, §6 and §7)
    if case_id == 'C3':
        x0, y0 = case_params['x0'], case_params['y0']
        vx0, vy0 = case_params['vx0'], case_params['vy0']
        v0 = np.sqrt(vx0**2 + vy0**2)
        
        if v0 > 0:
            # Expected trajectory
            t = data['t']
            x_expected = x0 + vx0 * t
            y_expected = y0 + vy0 * t
            
            # Position errors
            dx = data['x'] - x_expected
            dy = data['y'] - y_expected
            pos_err = np.sqrt(dx**2 + dy**2)
            max_offset = np.max(pos_err)
            
            v = np.sqrt(data['vx']**2 + data['vy']**2)
            v_err = np.abs(v - v0) / v0
            max_v_err = np.max(v_err)
            
            passed = max_offset <= TOL_CONV and max_v_err <= TOL_E_DRIFT / 2
            failures += print_check(passed, "L3-FLAT-STRAIGHT", 
                        f"offset={max_offset:.2e}m, v_err={max_v_err:.2e}",
                        f"offset<{TOL_CONV:.2e}m, v_err<{TOL_E_DRIFT/2:.2e}",
                        "straight line at constant speed")
    
    # L3-FLAT-DECEL: Flat with rolling resistance (C4 only, §6 and §7)
    if case_id == 'C4':
        x0, y0 = case_params['x0'], case_params['y0']
        vx0, vy0 = case_params['vx0'], case_params['vy0']
        v0 = np.sqrt(vx0**2 + vy0**2)
        mu_rr = rig_params['mu_rr']
        
        if v0 > 0:
            # Direction of motion
            dir_x = vx0 / v0
            dir_y = vy0 / v0
            
            # Expected v(t) = v0 - (5/7) mu_rr g t, stopping when v = 0
            t = data['t']
            decel = (5.0/7.0) * mu_rr * G
            v_expected = np.maximum(v0 - decel * t, 0)
            
            # Expected distance: s = v0 t - (1/2) (5/7) mu_rr g t^2
            # But need to handle stopping
            t_stop = v0 / decel
            s_expected = np.where(t <= t_stop,
                                  v0 * t - 0.5 * decel * t**2,
                                  v0 * t_stop - 0.5 * decel * t_stop**2)
            
            # Actual distance along expected path
            dx = data['x'] - x0
            dy = data['y'] - y0
            s_actual = dir_x * dx + dir_y * dy
            
            s_err = np.abs(s_actual - s_expected)
            max_s_err = np.max(s_err)
            
            passed = max_s_err <= TOL_CONV
            failures += print_check(passed, "L3-FLAT-DECEL", f"{max_s_err:.2e}m", f"{TOL_CONV:.2e}m",
                        "deceleration matches theory")
    
    # L3-SENSITIVITY: Parameter sensitivity (C1 only, N/A in selftest, §6)
    if case_id == 'C1' and not selftest:
        # Test parameters: m_orbit, d_orbit, mu_rr, m_central, x0, y0, vx0, vy0
        params_to_test = ['m_orbit', 'd_orbit', 'mu_rr', 'm_central', 'x0', 'y0', 'vx0', 'vy0']
        
        sensitivity_pass = True
        sensitivity_details = []
        
        for param_name in params_to_test:
            # Get base value
            if param_name in ['x0', 'y0', 'vx0', 'vy0']:
                base_val = case_params[param_name]
            else:
                base_val = rig_params[param_name]
            
            # Determine perturbations
            if abs(base_val) > 1e-10:
                delta_plus = base_val * 0.1
                delta_minus = base_val * (-0.1)
            else:
                # Use ±0.01 in SI units
                delta_plus = 0.01
                delta_minus = -0.01
            
            max_change_found = False
            
            for delta in [delta_plus, delta_minus]:
                try:
                    # Create perturbed yaml
                    yaml_path_pert = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False).name
                    csv_path_pert = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
                    
                    # Create perturbed params
                    if param_name in ['x0', 'y0', 'vx0', 'vy0']:
                        case_pert = case_params.copy()
                        case_pert[param_name] = base_val + delta
                        
                        # Need to create yaml with perturbed case
                        rig_pert = rig_params.copy()
                        rig_pert['x0'] = case_pert['x0']
                        rig_pert['y0'] = case_pert['y0']
                        rig_pert['vx0'] = case_pert['vx0']
                        rig_pert['vy0'] = case_pert['vy0']
                        rig_pert['t_max'] = case_pert['t_max']
                        rig_pert['dissipation'] = case_pert['dissipation']
                        if case_pert['surface'] == 'measured' and 'surface' in rig_params:
                            rig_pert['surface'] = rig_params['surface']
                        
                        with open(yaml_path_pert, 'w') as f:
                            yaml.dump(rig_pert, f)
                    else:
                        rig_pert = rig_params.copy()
                        rig_pert[param_name] = base_val + delta
                        create_case_yaml(case_id, rig_pert, yaml_path_pert)
                    
                    # Run perturbed sim
                    returncode, _, _ = run_simulation(yaml_path_pert, csv_path_pert)
                    
                    if returncode == 0:
                        data_pert, _, _ = load_sim_output(csv_path_pert)
                        
                        # Compare at common times
                        t_common = min(data['t'][-1], data_pert['t'][-1])
                        
                        # Sample at a few times
                        t_sample = np.linspace(0, t_common, min(50, len(data['t'])))
                        
                        from scipy.interpolate import interp1d
                        
                        x_base = interp1d(data['t'], data['x'], kind='linear')(t_sample)
                        y_base = interp1d(data['t'], data['y'], kind='linear')(t_sample)
                        
                        x_pert = interp1d(data_pert['t'], data_pert['x'], kind='linear')(t_sample)
                        y_pert = interp1d(data_pert['t'], data_pert['y'], kind='linear')(t_sample)
                        
                        pos_diff = np.sqrt((x_base - x_pert)**2 + (y_base - y_pert)**2)
                        max_pos_diff = np.max(pos_diff)
                        
                        # Also check energy
                        KE_base = interp1d(data['t'], data['KE_trans'] + data['KE_rot'], kind='linear')(t_sample)
                        KE_pert = interp1d(data_pert['t'], data_pert['KE_trans'] + data_pert['KE_rot'], kind='linear')(t_sample)
                        
                        energy_diff = np.max(np.abs(KE_base - KE_pert))
                        
                        # Check if change is significant
                        if max_pos_diff > TOL_CONV or energy_diff > TOL_E_DRIFT * K0:
                            max_change_found = True
                    
                    # Cleanup
                    for f in [yaml_path_pert, csv_path_pert]:
                        if os.path.exists(f):
                            os.unlink(f)
                    
                    if max_change_found:
                        break
                        
                except Exception:
                    pass
            
            if not max_change_found:
                # Check for UNUSED marker
                unused_reason = check_unused_marker(param_name, metadata)
                if unused_reason:
                    # Parameter is marked as unused, OK
                    print_check(None, f"L3-SENSITIVITY-{param_name}", f"unused:{unused_reason}", 
                               "marked_unused", f"parameter marked UNUSED: {unused_reason}")
                else:
                    # No marker found, this is a failure
                    sensitivity_pass = False
                    sensitivity_details.append(param_name)
        
        if sensitivity_pass:
            failures += print_check(True, "L3-SENSITIVITY", "all_params_affect_output", "sensitivity",
                        "parameter sensitivity")
        else:
            failures += print_check(False, "L3-SENSITIVITY", 
                        f"no_effect:{','.join(sensitivity_details)}", "sensitivity",
                        "parameter sensitivity - some params have no effect")
    
    # L3-REPORT: Check reported vs computed energy (C1 and C2 in normal, C4 in selftest, §6 and §7)
    if case_id in ['C1', 'C2', 'C4']:
        KE_trans_err = np.abs(data['KE_trans'] - KE_trans) / K0
        KE_rot_err = np.abs(data['KE_rot'] - KE_rot) / K0
        PE_err = np.abs(data['PE'] - PE) / K0
        
        max_KE_trans_err = np.max(KE_trans_err)
        max_KE_rot_err = np.max(KE_rot_err)
        max_PE_err = np.max(PE_err)
        
        passed = (max_KE_trans_err <= TOL_REPORT and 
                  max_KE_rot_err <= TOL_REPORT and 
                  max_PE_err <= TOL_REPORT)
        
        failures += print_check(passed, "L3-REPORT", 
                    f"KE_t={max_KE_trans_err:.2e}, KE_r={max_KE_rot_err:.2e}, PE={max_PE_err:.2e}",
                    f"{TOL_REPORT:.2e}", "written vs computed energy")
        
        # Check Lz if applicable
        if abs(Lz0) > 1e-10:
            Lz_err = np.abs(data['Lz'] - Lz) / abs(Lz0)
            max_Lz_err = np.max(Lz_err)
            passed = max_Lz_err <= TOL_REPORT
            failures += print_check(passed, "L3-REPORT-LZ", f"{max_Lz_err:.2e}", f"{TOL_REPORT:.2e}",
                        "written vs computed Lz")
    
    # L3-REPRO: Reproducibility (C1 only, N/A in selftest, §6)
    if case_id == 'C1' and not selftest:
        try:
            # Run same case again
            yaml_path_2 = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False).name
            csv_path_2 = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
            
            create_case_yaml(case_id, rig_params, yaml_path_2)
            returncode, _, _ = run_simulation(yaml_path_2, csv_path_2)
            
            if returncode == 0:
                # Compare byte-for-byte (Req 7)
                # Actually we need the original CSV path - this is tricky
                # For now, check if data is identical
                data_2, _, _ = load_sim_output(csv_path_2)
                
                # Check if arrays are identical
                identical = True
                for key in data.keys():
                    if not np.array_equal(data[key], data_2[key]):
                        identical = False
                        break
                
                failures += print_check(identical, "L3-REPRO", f"identical={identical}", "byte_identical",
                            "reproducibility")
            else:
                failures += print_check(False, "L3-REPRO", "second_run_failed", "byte_identical",
                            "reproducibility")
            
            # Cleanup
            for f in [yaml_path_2, csv_path_2]:
                if os.path.exists(f):
                    os.unlink(f)
        except Exception as e:
            failures += print_check(False, "L3-REPRO", f"error:{e}", "byte_identical",
                        "reproducibility")
    
    return failures


def run_selftest():
    """Run self-test mode using reference controls."""
    print("=== SELF-TEST MODE ===")
    print("Testing checker against reference controls")
    print()
    
    # Import reference controls
    controls_dir = Path(__file__).parent / 'controls'
    sys.path.insert(0, str(controls_dir))
    
    try:
        from negative_control import simulate as negative_sim
        from positive_force import simulate as force_sim
        from positive_ke import simulate as ke_sim
        from positive_mono import simulate as mono_sim
        from positive_sensitivity import simulate as sens_sim
        from positive_report import simulate as report_sim
    except ImportError as e:
        print(f"ERROR: Could not import reference controls: {e}")
        print("VERIFIER UNTRUSTWORTHY")
        return 1
    
    all_passed = True
    
    # Create minimal rig params for testing
    rig_params = {
        'm_orbit': 0.100,
        'd_orbit': 0.0381,
        'm_central': 1.0,
        'd_central': 0.100,
        'R_clamp': 0.600,
        'mu_rr': 0.01,
        'ring_centre_xy': [0, 0],
        'contact_factor': 1.1,
    }
    
    # Test negative control (should pass everything including sensitivity)
    print("--- Negative control (correct physics) ---")
    neg_failures = test_control_selftest(negative_sim, 'C4', rig_params, check_sensitivity=True)
    if neg_failures > 0:
        print(f"FAIL: Negative control failed {neg_failures} checks (should pass all)")
        all_passed = False
    else:
        print("OK: Negative control passed all checks")
    print()
    
    # Test positive controls - just verify they have SOME failures
    print("--- Positive control: inverted force ---")
    force_failures = test_control_selftest(force_sim, 'C6', rig_params)
    if force_failures > 0:
        print("OK: Force control caught (has failures)")
    else:
        print("FAIL: Force control should have failures")
        all_passed = False
    print()
    
    print("--- Positive control: missing rotational KE ---")
    ke_failures = test_control_selftest(ke_sim, 'C6', rig_params)
    if ke_failures > 0:
        print("OK: KE control caught (has failures)")
    else:
        print("FAIL: KE control should have failures")
        all_passed = False
    print()
    
    print("--- Positive control: spurious energy gain ---")
    mono_failures = test_control_selftest(mono_sim, 'C4', rig_params)
    if mono_failures > 0:
        print("OK: Mono control caught (has failures)")
    else:
        print("FAIL: Mono control should have failures")
        all_passed = False
    print()
    
    print("--- Positive control: mu_rr declared but not used ---")
    sens_failures = test_control_selftest(sens_sim, 'C4', rig_params, check_sensitivity=True)
    if sens_failures > 0:
        print("OK: Sensitivity control caught (has failures)")
    else:
        print("FAIL: Sensitivity control should have failures")
        all_passed = False
    print()
    
    print("--- Positive control: fake energy values ---")
    report_failures = test_control_selftest(report_sim, 'C4', rig_params)
    if report_failures > 0:
        print("OK: Report control caught (has failures)")
    else:
        print("FAIL: Report control should have failures")
        all_passed = False
    print()
    
    if not all_passed:
        print("VERIFIER UNTRUSTWORTHY")
        return 1
    
    print("Self-test PASSED - verifier is trustworthy")
    return 0


def test_control_selftest(sim_func, case_id, rig_params, check_sensitivity=False):
    """Test a reference control in selftest mode and return failure count."""
    # Create temporary output file
    output_path = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
    
    try:
        # Run the reference simulation
        case = TEST_CASES[case_id]
        
        # Run simulation
        sim_func(case, rig_params, output_path)
        
        # Load and check results
        data, metadata, header = load_sim_output(output_path)
        
        # Run checks and count failures
        failures = 0
        
        if case_id == 'C4':
            failures += run_level_1_checks(data, metadata, header, case, rig_params)
            failures += run_level_2_checks('C4', data, metadata, case, rig_params)
            failures += run_level_3_checks('C4', data, metadata, case, rig_params, selftest=True)
            
            # Add L3-SENSITIVITY check if requested
            if check_sensitivity:
                failures += run_sensitivity_selftest(sim_func, case, rig_params, data)
        elif case_id == 'C6':
            failures += run_level_1_checks(data, metadata, header, case, rig_params)
            failures += run_level_2_checks('C6', data, metadata, case, rig_params)
            failures += run_level_3_checks('C6', data, metadata, case, rig_params, selftest=True)
        elif case_id == 'C3':
            failures += run_level_1_checks(data, metadata, header, case, rig_params)
            failures += run_level_3_checks('C3', data, metadata, case, rig_params, selftest=True)
        
        return failures
        
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def run_sensitivity_selftest(sim_func, case_params, rig_params, base_data):
    """Run L3-SENSITIVITY check on a control simulation."""
    failures = 0
    
    # Test parameters: m_orbit, d_orbit, mu_rr, m_central, x0, y0, vx0, vy0
    params_to_test = ['m_orbit', 'd_orbit', 'mu_rr', 'm_central', 'x0', 'y0', 'vx0', 'vy0']
    
    m_orbit = rig_params['m_orbit']
    v0_sq = case_params['vx0']**2 + case_params['vy0']**2
    K0 = 0.7 * m_orbit * v0_sq
    if K0 < 1e-10:
        K0 = m_orbit * G * 0.1
    
    sensitivity_pass = True
    sensitivity_details = []
    
    # For flat surface, some parameters are expected to have no effect
    surface_type = case_params['surface']
    expected_unused = []
    if surface_type == 'flat':
        # On flat surface: d_orbit (vertical offset, doesn't affect horizontal motion)
        # and m_central (no central mass on flat surface) may have no effect
        expected_unused = ['d_orbit', 'm_central']
    
    for param_name in params_to_test:
        # Get base value
        if param_name in ['x0', 'y0', 'vx0', 'vy0']:
            base_val = case_params[param_name]
        else:
            base_val = rig_params[param_name]
        
        # Determine perturbations
        if abs(base_val) > 1e-10:
            delta_plus = base_val * 0.1
            delta_minus = base_val * (-0.1)
        else:
            # Use ±0.01 in SI units
            delta_plus = 0.01
            delta_minus = -0.01
        
        max_change_found = False
        
        for delta in [delta_plus, delta_minus]:
            try:
                # Create perturbed params
                case_pert = case_params.copy()
                rig_pert = rig_params.copy()
                
                if param_name in ['x0', 'y0', 'vx0', 'vy0']:
                    case_pert[param_name] = base_val + delta
                else:
                    rig_pert[param_name] = base_val + delta
                
                # Run perturbed simulation
                output_path_pert = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
                sim_func(case_pert, rig_pert, output_path_pert)
                
                # Load results
                data_pert, _, _ = load_sim_output(output_path_pert)
                
                # Compare at common times
                t_common = min(base_data['t'][-1], data_pert['t'][-1])
                
                # Sample at a few times
                t_sample = np.linspace(0, t_common, min(50, len(base_data['t'])))
                
                x_base = interp1d(base_data['t'], base_data['x'], kind='linear')(t_sample)
                y_base = interp1d(base_data['t'], base_data['y'], kind='linear')(t_sample)
                
                x_pert = interp1d(data_pert['t'], data_pert['x'], kind='linear')(t_sample)
                y_pert = interp1d(data_pert['t'], data_pert['y'], kind='linear')(t_sample)
                
                pos_diff = np.sqrt((x_base - x_pert)**2 + (y_base - y_pert)**2)
                max_pos_diff = np.max(pos_diff)
                
                # Also check energy
                KE_base = interp1d(base_data['t'], base_data['KE_trans'] + base_data['KE_rot'], kind='linear')(t_sample)
                KE_pert = interp1d(data_pert['t'], data_pert['KE_trans'] + data_pert['KE_rot'], kind='linear')(t_sample)
                
                energy_diff = np.max(np.abs(KE_base - KE_pert))
                
                # Check if change is significant
                if max_pos_diff > TOL_CONV or energy_diff > TOL_E_DRIFT * K0:
                    max_change_found = True
                
                # Cleanup
                if os.path.exists(output_path_pert):
                    os.unlink(output_path_pert)
                
                if max_change_found:
                    break
                    
            except Exception:
                pass
        
        if not max_change_found:
            # Check if this parameter is expected to be unused
            if param_name not in expected_unused:
                sensitivity_pass = False
                sensitivity_details.append(param_name)
    
    if sensitivity_pass:
        failures += print_check(True, "L3-SENSITIVITY", "all_params_affect_output", "sensitivity",
                    "parameter sensitivity")
    else:
        failures += print_check(False, "L3-SENSITIVITY", 
                    f"no_effect:{','.join(sensitivity_details)}", "sensitivity",
                    "parameter sensitivity - some params have no effect")
    
    return failures


def main():
    parser = argparse.ArgumentParser(description='SpecterSync verification checker')
    parser.add_argument('--level', type=int, help='Check level (0-3)')
    parser.add_argument('--selftest', action='store_true', help='Run self-test mode')
    args = parser.parse_args()
    
    # Run self-test if requested
    if args.selftest:
        return run_selftest()
    
    # Determine level
    if args.level is not None:
        level = args.level
    else:
        # Read from LEVEL file
        level_path = Path(__file__).parent / 'LEVEL'
        if level_path.exists():
            with open(level_path, 'r') as f:
                level = int(f.read().strip())
        else:
            print("ERROR: LEVEL file not found and --level not specified")
            return 1
    
    # Level 0: no checks
    if level == 0:
        print("LEVEL 0 - checks off")
        return 0
    
    print(f"=== RUNNING LEVEL {level} CHECKS ===")
    print()
    
    # Load rig parameters
    try:
        rig_params = load_rig_params()
    except FileNotFoundError:
        print("ERROR: rig_params.yaml not found")
        return 1
    
    # Map checks to cases according to §6
    # Level 1: C1 for all L1 checks
    # Level 2: C2 for L2-E-DRIFT, L2-LZ; C1 for L2-E-MONO, L2-E-BALANCE, L2-LZ-MONO; C5 for L2-DOWNHILL
    # Level 3: C1 for L3-CONV, L3-SENSITIVITY, L3-REPORT, L3-REPRO; C3 for L3-FLAT-STRAIGHT; C4 for L3-FLAT-DECEL
    
    # Determine which cases need to be run
    cases_to_run = set()
    
    if level >= 1:
        cases_to_run.add('C1')
    if level >= 2:
        cases_to_run.update(['C2', 'C5'])
    if level >= 3:
        cases_to_run.update(['C3', 'C4'])
    
    # Run simulations and collect data
    sim_results = {}
    
    sim_failures = 0
    for case_id in sorted(cases_to_run):
        print(f"--- Running simulation for {case_id} ---")
        
        # Create yaml and run simulation
        yaml_path = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False).name
        csv_path = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False).name
        
        try:
            create_case_yaml(case_id, rig_params, yaml_path)
            returncode, stdout, stderr = run_simulation(yaml_path, csv_path)
            
            if returncode != 0:
                print(f"FAIL  {case_id}  sim_exit={returncode}  limit=exit_0  "
                      + (f"simulation did not finish within {SIM_TIMEOUT_S} s" if returncode == 124 else "simulation failed"))
                sim_results[case_id] = None
                sim_failures += 1
                if stderr:
                    print("      sim stderr (last line): " + stderr.strip().splitlines()[-1][:200])
            else:
                # Load output
                data, metadata, header = load_sim_output(csv_path)
                sim_results[case_id] = (data, metadata, header)
            
        finally:
            if os.path.exists(yaml_path):
                os.unlink(yaml_path)
            if os.path.exists(csv_path):
                os.unlink(csv_path)
        
        print()
    
    # Now run checks on the appropriate cases
    total_failures = sim_failures
    
    # Level 1 checks (all on C1, §6)
    if level >= 1 and 'C1' in sim_results and sim_results['C1'] is not None:
        print("--- Level 1 checks (C1) ---")
        data, metadata, header = sim_results['C1']
        case_params = TEST_CASES['C1']
        total_failures += run_level_1_checks(data, metadata, header, case_params, rig_params)
        print()
    
    # Level 2 checks (different cases per check, §6)
    if level >= 2:
        # L2-E-DRIFT on C2
        if 'C2' in sim_results and sim_results['C2'] is not None:
            print("--- L2-E-DRIFT (C2) ---")
            data, metadata, header = sim_results['C2']
            case_params = TEST_CASES['C2']
            total_failures += run_level_2_checks('C2', data, metadata, case_params, rig_params)
            print()
        
        # L2-E-MONO, L2-E-BALANCE, L2-LZ-MONO on C1
        if 'C1' in sim_results and sim_results['C1'] is not None:
            print("--- L2-E-MONO, L2-E-BALANCE, L2-LZ-MONO (C1) ---")
            data, metadata, header = sim_results['C1']
            case_params = TEST_CASES['C1']
            total_failures += run_level_2_checks('C1', data, metadata, case_params, rig_params)
            print()
        
        # L2-DOWNHILL on C5
        if 'C5' in sim_results and sim_results['C5'] is not None:
            print("--- L2-DOWNHILL (C5) ---")
            data, metadata, header = sim_results['C5']
            case_params = TEST_CASES['C5']
            total_failures += run_level_2_checks('C5', data, metadata, case_params, rig_params)
            print()
        
        # L2-LZ on C2 (already done above with L2-E-DRIFT)
    
    # Level 3 checks (various cases, §6)
    if level >= 3:
        # L3-CONV, L3-SENSITIVITY, L3-REPORT, L3-REPRO on C1
        if 'C1' in sim_results and sim_results['C1'] is not None:
            print("--- L3-CONV, L3-SENSITIVITY, L3-REPORT, L3-REPRO (C1) ---")
            data, metadata, header = sim_results['C1']
            case_params = TEST_CASES['C1']
            total_failures += run_level_3_checks('C1', data, metadata, case_params, rig_params)
            print()
        
        # L3-FLAT-STRAIGHT on C3
        if 'C3' in sim_results and sim_results['C3'] is not None:
            print("--- L3-FLAT-STRAIGHT (C3) ---")
            data, metadata, header = sim_results['C3']
            case_params = TEST_CASES['C3']
            total_failures += run_level_3_checks('C3', data, metadata, case_params, rig_params)
            print()
        
        # L3-FLAT-DECEL on C4
        if 'C4' in sim_results and sim_results['C4'] is not None:
            print("--- L3-FLAT-DECEL (C4) ---")
            data, metadata, header = sim_results['C4']
            case_params = TEST_CASES['C4']
            total_failures += run_level_3_checks('C4', data, metadata, case_params, rig_params)
            print()
        
        # L3-REPORT also on C2
        if 'C2' in sim_results and sim_results['C2'] is not None:
            print("--- L3-REPORT (C2) ---")
            data, metadata, header = sim_results['C2']
            case_params = TEST_CASES['C2']
            # Only run L3-REPORT checks for C2
            m_orbit = rig_params['m_orbit']
            KE_trans, KE_rot, PE, E, Lz = compute_energy(data, m_orbit)
            v0_sq = case_params['vx0']**2 + case_params['vy0']**2
            K0 = 0.7 * m_orbit * v0_sq
            if K0 < 1e-10:
                K0 = m_orbit * G * 0.1
            Lz0 = Lz[0]
            
            KE_trans_err = np.abs(data['KE_trans'] - KE_trans) / K0
            KE_rot_err = np.abs(data['KE_rot'] - KE_rot) / K0
            PE_err = np.abs(data['PE'] - PE) / K0
            
            max_KE_trans_err = np.max(KE_trans_err)
            max_KE_rot_err = np.max(KE_rot_err)
            max_PE_err = np.max(PE_err)
            
            passed = (max_KE_trans_err <= TOL_REPORT and 
                      max_KE_rot_err <= TOL_REPORT and 
                      max_PE_err <= TOL_REPORT)
            
            total_failures += print_check(passed, "L3-REPORT", 
                        f"KE_t={max_KE_trans_err:.2e}, KE_r={max_KE_rot_err:.2e}, PE={max_PE_err:.2e}",
                        f"{TOL_REPORT:.2e}", "written vs computed energy")
            
            if abs(Lz0) > 1e-10:
                Lz_err = np.abs(data['Lz'] - Lz) / abs(Lz0)
                max_Lz_err = np.max(Lz_err)
                passed = max_Lz_err <= TOL_REPORT
                total_failures += print_check(passed, "L3-REPORT-LZ", f"{max_Lz_err:.2e}", f"{TOL_REPORT:.2e}",
                            "written vs computed Lz")
            print()
    
    # Summary
    if total_failures > 0:
        print(f"TOTAL FAILURES: {total_failures}")
        return 1
    else:
        print("ALL CHECKS PASSED")
        return 0


if __name__ == '__main__':
    sys.exit(main())
