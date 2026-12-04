"""
Output generation for gravity well simulation.

Writes CSV files with comprehensive headers including all parameters,
physical assumptions, and git commit hash for reproducibility.
"""

import subprocess
from pathlib import Path
import numpy as np


def write_output(result, params, surface, output_path: str):
    """
    Write main simulation output to CSV file.
    
    Args:
        result: IntegrationResult instance
        params: RigParams instance
        surface: Surface instance
        output_path: Path to output CSV file
        
    Raises:
        RuntimeError: If git commit hash cannot be retrieved
    """
    output_path = Path(output_path)
    
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Get git commit hash for reproducibility
    try:
        git_hash = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        ).stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        git_hash = "UNKNOWN"
    
    # Open file for writing
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        # Write header with all parameters
        f.write("# SpecterSync Ghost Simulation Output\n")
        f.write(f"# Git commit: {git_hash}\n")
        f.write("#\n")
        f.write("# Parameters:\n")
        f.write(f"# m_orbit = {params.m_orbit:.15e} kg\n")
        f.write(f"# d_orbit = {params.d_orbit:.15e} m\n")
        f.write(f"# m_central = {params.m_central:.15e} kg\n")
        f.write(f"# d_central = {params.d_central:.15e} m\n")
        f.write(f"# R_clamp = {params.R_clamp:.15e} m\n")
        f.write(f"# ring_centre_xy = ({params.ring_centre_xy[0]:.15e}, {params.ring_centre_xy[1]:.15e}) m\n")
        f.write(f"# mu_rr = {params.mu_rr:.15e}\n")
        f.write(f"# dissipation = {params.dissipation}\n")
        f.write(f"# x0 = {params.x0:.15e} m\n")
        f.write(f"# y0 = {params.y0:.15e} m\n")
        f.write(f"# vx0 = {params.vx0:.15e} m/s\n")
        f.write(f"# vy0 = {params.vy0:.15e} m/s\n")
        f.write(f"# t_max = {params.t_max:.15e} s\n")
        f.write(f"# output_rate_hz = {params.output_rate_hz:.15e} Hz\n")
        f.write(f"# contact_factor = {params.contact_factor:.15e}\n")
        f.write("#\n")
        f.write(f"# Surface: {surface.description()}\n")
        f.write("#\n")
        
        # Write integrator info
        if isinstance(result.dt_used, str):
            dt_str = result.dt_used
        else:
            dt_str = f"{result.dt_used:.15e} s"
        f.write(f"# Integrator: {result.integrator_name}, dt = {dt_str}\n")
        f.write(f"# Tolerances: rtol = 1e-9, atol = 1e-12\n")
        f.write(f"# Stop reason: {result.stop_reason}\n")
        f.write("#\n")
        
        # Write ASSUMPTIONS from dynamics.py
        f.write("# ASSUMPTIONS:\n")
        f.write("# 1. Air drag: neglected. F_drag/F_grav ≈ 9e-4 for v~1 m/s, d=6.35mm sphere.\n")
        f.write("# 2. Membrane dynamics: neglected. Response time τ~0.03s << orbit period ~4s.\n")
        f.write("# 3. Local dent from orbiting ball: neglected. Mass ratio m_orbit/m_central ≈ 0.005.\n")
        f.write("# 4. Spin-orbit coupling: neglected. Gyroscopic time τ~1.4e-6s << orbit period.\n")
        f.write("# 5. Contact deformation: neglected. Hertz contact patch a~0.29mm << ball radius 3.175mm.\n")
        f.write("# 6. Relativistic effects: neglected. v_max/c ≈ 3e-9.\n")
        f.write("# 7. Rolling resistance mu_rr: TO_CALIBRATE. Initial estimate 0.001, range [0.0001, 0.01].\n")
        f.write("# 8. Ball ROLLS without slipping. Rotational KE included in energy balance.\n")
        f.write("#\n")
        
        # Write coordinate frame info
        f.write("# Coordinate frame: Sim frame (SI units)\n")
        f.write("# Origin: well axis at z = ring plane\n")
        f.write("# Ring centre: at ring_centre_xy\n")
        f.write("#\n")
        
        # Write column headers
        f.write("# Columns:\n")
        f.write("# t: time (s)\n")
        f.write("# x, y, z: ball centre position (m)\n")
        f.write("# vx, vy, vz: ball centre velocity (m/s)\n")
        f.write("# KE_trans: translational kinetic energy (J)\n")
        f.write("# KE_rot: rotational kinetic energy (J)\n")
        f.write("# PE: gravitational potential energy (J)\n")
        f.write("# W_diss: cumulative dissipated work (J)\n")
        f.write("# Lz: angular momentum about well axis (J·s)\n")
        f.write("#\n")
        
        # Column names
        f.write("t,x,y,z,vx,vy,vz,KE_trans,KE_rot,PE,W_diss,Lz\n")
        
        # Write data rows
        for i in range(len(result.t)):
            t = result.t[i]
            x, y, vx, vy, theta_x, theta_y, W_diss_state = result.states[i]
            
            # Reconstruct z and vz from surface constraints
            z = surface.height(x, y)
            dz_dx, dz_dy = surface.gradient(x, y)
            vz = dz_dx * vx + dz_dy * vy
            
            energy = result.energies[i]
            W_diss = result.W_diss[i]
            
            f.write(
                f"{t:.15e},"
                f"{x:.15e},"
                f"{y:.15e},"
                f"{z:.15e},"
                f"{vx:.15e},"
                f"{vy:.15e},"
                f"{vz:.15e},"
                f"{energy['KE_trans']:.15e},"
                f"{energy['KE_rot']:.15e},"
                f"{energy['PE']:.15e},"
                f"{W_diss:.15e},"
                f"{energy['Lz']:.15e}\n"
            )


def write_ghost(result, params, surface, tag: str, output_dir: str = "runs/ghost"):
    """
    Write ghost trajectory in rig frame for overlay visualization.
    
    Args:
        result: IntegrationResult instance
        params: RigParams instance
        surface: Surface instance
        tag: Experiment tag (e.g., "E1")
        output_dir: Directory for ghost output files
        
    Raises:
        FileExistsError: If output file already exists (no overwrite)
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / f"ghost_{tag}.csv"
    
    # Check if file already exists
    if output_path.exists():
        raise FileExistsError(
            f"Ghost file already exists: {output_path}. "
            f"Will not overwrite. Remove file or use different tag."
        )
    
    # Get export parameters
    t0_s = params.export['t0_s']
    frame0 = params.export['frame0']
    
    # Open file for writing
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        # Write header
        f.write("# SpecterSync Ghost Trajectory (Rig Frame)\n")
        f.write(f"# Tag: {tag}\n")
        f.write(f"# t0_s: {t0_s:.15e} s\n")
        f.write(f"# frame0: {frame0}\n")
        f.write("#\n")
        f.write("# Coordinate frame: Rig frame (mm units)\n")
        f.write("# Origin: ring centre\n")
        f.write("# x_mm, y_mm: horizontal position relative to ring centre\n")
        f.write("# z_mm: vertical position (negative = below ring plane)\n")
        f.write("#\n")
        f.write("frame,t_s,x_mm,y_mm,z_mm\n")
        
        # Write data rows
        for i in range(len(result.t)):
            t = result.t[i]
            x, y, vx, vy, theta_x, theta_y, W_diss_state = result.states[i]
            
            # Reconstruct z from surface constraint
            z = surface.height(x, y)
            
            # Convert to rig frame
            # Rig frame origin is at ring_centre_xy in sim frame
            x_rig = x - params.ring_centre_xy[0]
            y_rig = y - params.ring_centre_xy[1]
            z_rig = z
            
            # Convert to mm
            x_mm = x_rig * 1000.0
            y_mm = y_rig * 1000.0
            z_mm = z_rig * 1000.0
            
            # Compute frame and time in rig coordinates
            frame = frame0 + i
            t_s = t0_s + t
            
            f.write(
                f"{frame},"
                f"{t_s:.15e},"
                f"{x_mm:.15e},"
                f"{y_mm:.15e},"
                f"{z_mm:.15e}\n"
            )