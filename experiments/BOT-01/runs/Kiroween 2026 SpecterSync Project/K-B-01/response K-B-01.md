```python
"""
Simulation of a small steel ball rolling on a fabric membrane deformed by a large ball bearing.

Values and assumptions not given in the problem statement:
1. Gravitational acceleration: g = 9.81 m/s²
2. Fabric elastic modulus (effective): E_eff = 5.0e6 N/m² (estimated for stretch knit)
3. Fabric Poisson's ratio: ν = 0.45 (typical for elastomeric fabrics)
4. Fabric thickness: h = 0.5 mm = 0.0005 m (estimated from 190 g/m² knit)
5. Damping coefficient: c = 0.05 kg/s (light air resistance and fabric dissipation)
6. Central ball contact: treated as fixed point mass at equilibrium deflection
7. Membrane model: small-deflection approximation with axisymmetric deformation
8. Rolling model: pure sliding (no rolling resistance torque), point contact
9. Collision detection: small ball reaches central ball when distance < (r_small + r_large)
10. Coordinate system: z(r) is fabric deflection below rim plane, positive downward
"""

import numpy as np
from scipy.integrate import solve_ivp

# Physical constants
g = 9.81  # m/s²

# Frame geometry
R_frame = 0.500  # m, frame radius

# Large ball (ball bearing)
d_large = 36.512e-3  # m, diameter
m_large = 0.199  # kg
r_large = d_large / 2  # m, radius
z_large = 0.023  # m, measured deflection depth at center

# Small ball (SUS304 stainless steel)
d_small = 6.0e-3  # m, diameter
m_small = 0.90e-3  # kg
r_small = d_small / 2  # m, radius

# Fabric properties (estimated)
rho_fabric = 190e-3  # kg/m², area density
h_fabric = 0.5e-3  # m, estimated thickness
E_eff = 5.0e6  # N/m², effective elastic modulus
nu = 0.45  # Poisson's ratio

# Damping
c_damp = 0.05  # kg/s, damping coefficient

# Initial conditions for small ball
x0 = 0.200  # m
y0 = 0.000  # m
vx0 = 0.000  # m/s
vy0 = 0.140  # m/s

# Time parameters
t_start = 0.0  # s
t_end = 10.0  # s
dt_output = 0.01  # s, output sampling interval

# Membrane deflection model
# Assume the large ball creates an axisymmetric deflection field.
# Using a simplified model: exponentially decaying radial deflection.
# At r=0 (center), z = z_large
# The deflection decreases with radial distance from center.
# Fitting parameter to match physical behavior:
lambda_decay = 0.15  # m, characteristic decay length

def membrane_deflection(x, y):
    """
    Return the z-deflection (positive downward) at position (x, y).
    Model: axisymmetric Gaussian-like deflection centered at origin.
    """
    r = np.sqrt(x**2 + y**2)
    # Exponential decay model
    z = z_large * np.exp(-(r / lambda_decay)**2)
    return z

def membrane_gradient(x, y):
    """
    Return (dz/dx, dz/dy) at position (x, y).
    This gives the slope of the membrane surface.
    """
    r = np.sqrt(x**2 + y**2)
    if r < 1e-9:
        # At origin, gradient is zero by symmetry
        return 0.0, 0.0
    
    # d/dx of z = z_large * exp(-(r²/λ²))
    # dz/dx = z_large * exp(-r²/λ²) * (-2r/λ²) * (dr/dx)
    # dr/dx = x/r
    factor = -2 * z_large * np.exp(-(r / lambda_decay)**2) / (lambda_decay**2)
    dz_dx = factor * x
    dz_dy = factor * y
    return dz_dx, dz_dy

def equations_of_motion(t, state):
    """
    State vector: [x, y, vx, vy]
    Returns: [vx, vy, ax, ay]
    """
    x, y, vx, vy = state
    
    # Check if small ball is at frame boundary
    r = np.sqrt(x**2 + y**2)
    if r >= R_frame - r_small:
        # Simple reflection or stop (simplified boundary condition)
        # For this simulation, we assume ball stays within frame
        pass
    
    # Membrane slope at current position
    dz_dx, dz_dy = membrane_gradient(x, y)
    
    # Gravitational force component along membrane surface
    # F_gravity_tangent = m * g * sin(theta) ≈ m * g * tan(theta) for small angles
    # tan(theta_x) ≈ dz/dx, tan(theta_y) ≈ dz/dy
    # Force in x-direction: F_x = -m * g * dz/dx (negative because slope points upward away from center)
    # Force in y-direction: F_y = -m * g * dz/dy
    
    F_grav_x = -m_small * g * dz_dx
    F_grav_y = -m_small * g * dz_dy
    
    # Damping force (velocity-dependent)
    F_damp_x = -c_damp * vx
    F_damp_y = -c_damp * vy
    
    # Total force
    F_total_x = F_grav_x + F_damp_x
    F_total_y = F_grav_y + F_damp_y
    
    # Acceleration
    ax = F_total_x / m_small
    ay = F_total_y / m_small
    
    return [vx, vy, ax, ay]

def collision_event(t, state):
    """
    Event function: returns distance to central ball minus sum of radii.
    Negative when collision occurs.
    """
    x, y, vx, vy = state
    dist = np.sqrt(x**2 + y**2)
    return dist - (r_small + r_large)

collision_event.terminal = True  # Stop integration when event occurs
collision_event.direction = -1  # Trigger only when going from positive to negative

# Initial state
state0 = [x0, y0, vx0, vy0]

# Solve ODE
solution = solve_ivp(
    equations_of_motion,
    (t_start, t_end),
    state0,
    method='RK45',
    events=collision_event,
    dense_output=True,
    rtol=1e-8,
    atol=1e-10
)

# Sample trajectory at desired time points
t_output = np.arange(t_start, t_end + dt_output/2, dt_output)

# If collision occurred, truncate time array
if solution.t_events[0].size > 0:
    t_collision = solution.t_events[0][0]
    t_output = t_output[t_output <= t_collision]
    # Add the exact collision time if not already present
    if t_output[-1] < t_collision:
        t_output = np.append(t_output, t_collision)

# Interpolate solution at output times
trajectory = solution.sol(t_output)

# Print CSV output
print("t,x,y")
for i in range(len(t_output)):
    t_val = t_output[i]
    x_val = trajectory[0, i]
    y_val = trajectory[1, i]
    print(f"{t_val:.2f},{x_val:.6f},{y_val:.6f}")
```

## Governing Equations

The simulation models the small ball as a point mass moving on a deformed membrane surface under the following physics:

**1. Membrane deflection model:**
The large ball creates an axisymmetric deflection field approximated by:
```
z(r) = z_center × exp(-(r/λ)²)
```
where r is the radial distance from center, z_center = 23 mm is the measured deflection, and λ = 0.15 m is a characteristic decay length chosen to give realistic fabric behavior.

**2. Forces on the small ball:**
- **Gravitational component:** The local slope of the membrane ∇z = (∂z/∂x, ∂z/∂y) creates a tangential gravitational force: **F_grav** = -m·g·∇z
- **Damping force:** **F_damp** = -c·**v** (accounts for air resistance and fabric dissipation)

**3. Equations of motion:**
```
m·(d²x/dt²) = -m·g·(∂z/∂x) - c·(dx/dt)
m·(d²y/dt²) = -m·g·(∂z/∂y) - c·(dy/dt)
```

**4. Collision detection:**
The simulation terminates when the distance between ball centers becomes less than the sum of their radii: √(x² + y²) < r_small + r_large.
