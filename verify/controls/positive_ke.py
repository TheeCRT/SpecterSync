"""
Positive control: Rotational KE removed.
Uses a = g sin(theta) instead of (5/7) g sin(theta).
Should FAIL L2-E-DRIFT and L3-FLAT-DECEL.
"""

import numpy as np
import csv


def simulate(case_params, rig_params, output_path):
    """Simulate with incorrect acceleration (missing rotational inertia)."""
    # Extract parameters
    x0 = case_params['x0']
    y0 = case_params['y0']
    vx0 = case_params['vx0']
    vy0 = case_params['vy0']
    t_max = case_params['t_max']
    dissipation = case_params['dissipation']
    surface_type = case_params['surface']
    
    m = rig_params['m_orbit']
    d = rig_params['d_orbit']
    mu_rr = rig_params['mu_rr']
    
    g = 9.81  # m/s^2
    
    # Time stepping
    dt = 1.0 / 120.0
    dt_sim = dt / 10.0
    
    # Initial state
    x, y = x0, y0
    vx, vy = vx0, vy0
    
    if surface_type == 'flat':
        z = d / 2
        surface_slope = 0.0
    elif surface_type == 'incline':
        slope = case_params['slope']
        z = -slope * x + d / 2
        surface_slope = slope
    else:
        z = d / 2
        surface_slope = 0.0
    
    times = [0.0]
    positions = [(x, y, z)]
    velocities = [(vx, vy, 0.0)]
    energies = []
    
    v_sq = vx**2 + vy**2
    KE_trans = 0.5 * m * v_sq
    KE_rot = 0.2 * m * v_sq
    PE = m * g * z
    W_diss = 0.0
    energies.append((KE_trans, KE_rot, PE, W_diss))
    
    t = 0.0
    next_output = dt
    
    while t < t_max:
        steps = int((next_output - t) / dt_sim) + 1
        dt_step = (next_output - t) / steps
        
        for _ in range(steps):
            v = np.sqrt(vx**2 + vy**2)
            
            if v > 1e-10 or True:
                # WRONG PHYSICS: Use a = g sin(theta) instead of (5/7) g sin(theta)
                if surface_type == 'incline':
                    slope = case_params['slope']
                    # Missing 5/7 factor - sliding instead of rolling
                    # Still in correct direction (+x) but wrong magnitude
                    ax_grav = g * slope  # WRONG: should be (5/7) * g * slope
                    ay_grav = 0.0
                else:
                    ax_grav = 0.0
                    ay_grav = 0.0
                
                if dissipation:
                    if v > 1e-10:
                        # Also wrong for rolling resistance
                        a_rr = mu_rr * g  # WRONG: should be (5/7) * mu_rr * g
                        ax_rr = -a_rr * vx / v
                        ay_rr = -a_rr * vy / v
                    else:
                        ax_rr = 0.0
                        ay_rr = 0.0
                else:
                    ax_rr = 0.0
                    ay_rr = 0.0
                
                ax = ax_grav + ax_rr
                ay = ay_grav + ay_rr
                
                vx_new = vx + ax * dt_step
                vy_new = vy + ay * dt_step
                
                if dissipation and v > 1e-10:
                    v_new = np.sqrt(vx_new**2 + vy_new**2)
                    if v_new < 1e-10 or (vx_new * vx + vy_new * vy) < 0:
                        vx_new = 0.0
                        vy_new = 0.0
                
                vx = vx_new
                vy = vy_new
            
            x += vx * dt_step
            y += vy * dt_step
            
            if surface_type == 'incline':
                slope = case_params['slope']
                z = -slope * x + d / 2
            
            if dissipation:
                ds = np.sqrt((vx * dt_step)**2 + (vy * dt_step)**2)
                W_diss += mu_rr * m * g * ds
            
            t += dt_step
        
        times.append(t)
        positions.append((x, y, z))
        
        vz = 0.0
        if surface_type == 'incline':
            vz = -surface_slope * vx
        
        velocities.append((vx, vy, vz))
        
        v_sq = vx**2 + vy**2 + vz**2
        KE_trans = 0.5 * m * v_sq
        KE_rot = 0.2 * m * v_sq
        PE = m * g * z
        energies.append((KE_trans, KE_rot, PE, W_diss))
        
        next_output += dt
        
        r = np.sqrt(x**2 + y**2)
        d_central = rig_params['d_central']
        contact_factor = rig_params['contact_factor']
        contact_dist = (d_central / 2 + d / 2) * contact_factor
        
        if r <= contact_dist:
            break
        
        ring_centre = rig_params['ring_centre_xy']
        R_clamp = rig_params['R_clamp']
        r_from_centre = np.sqrt((x - ring_centre[0])**2 + (y - ring_centre[1])**2)
        if r_from_centre >= R_clamp - d / 2:
            break
    
    r = np.sqrt(x**2 + y**2)
    if r <= contact_dist:
        stop_reason = 'contact'
    elif r_from_centre >= R_clamp - d / 2:
        stop_reason = 'clamp'
    else:
        stop_reason = 't_max'
    
    with open(output_path, 'w', newline='') as f:
        f.write(f'# stop_reason: {stop_reason}\n')
        f.write(f'# units: SI, dt: {1.0/120.0} s, surface: {surface_type}\n')
        
        writer = csv.writer(f)
        writer.writerow(['t', 'x', 'y', 'z', 'vx', 'vy', 'vz', 
                        'KE_trans', 'KE_rot', 'PE', 'W_diss', 'Lz'])
        
        for i in range(len(times)):
            t = times[i]
            x, y, z = positions[i]
            vx, vy, vz = velocities[i]
            KE_trans, KE_rot, PE, W_diss = energies[i]
            Lz = m * (x * vy - y * vx)
            
            writer.writerow([
                f'{t:.15e}', f'{x:.15e}', f'{y:.15e}', f'{z:.15e}',
                f'{vx:.15e}', f'{vy:.15e}', f'{vz:.15e}',
                f'{KE_trans:.15e}', f'{KE_rot:.15e}', f'{PE:.15e}',
                f'{W_diss:.15e}', f'{Lz:.15e}'
            ])
