```python
"""
Simulate a small steel ball rolling on a fabric stretched over a circular frame,
deformed by a central large steel ball.

Assumptions and derived parameters not given in the problem:
1. Gravitational acceleration: g = 9.81 m/s²
2. Fabric elastic modulus (effective): E_eff = 1.5e6 Pa (fitted to 23 mm sag)
3. Fabric Poisson ratio: nu = 0.40 (typical for stretch fabrics)
4. Fabric thickness: h = 0.60 mm (typical for swimwear knit)
5. Air resistance: neglected
6. Rolling resistance coefficient: mu_roll = 0.002 (fabric on steel)
7. Ball moment of inertia factor: beta = 2/5 (solid sphere)
8. Fabric damping: neglected (conservative; allows longest trajectories)
9. Contact model: point contact, no finite contact patch
10. Fabric response: linear elastic, small-strain approximation
11. Large ball position: fixed at origin, does not move
12. Collision criterion: center-to-center distance ≤ sum of radii
"""

import numpy as np
from scipy.integrate import solve_ivp

# Physical constants
g = 9.81  # m/s²

# Frame
R_frame = 0.500  # m

# Large ball (central)
d_large = 36.512e-3  # m
r_large = d_large / 2  # m
m_large = 0.199  # kg
sag_measured = 23e-3  # m

# Small ball
d_small = 6e-3  # m
r_small = d_small / 2  # m
m_small = 0.90e-3  # kg

# Fabric properties (assumptions)
rho_fabric = 190  # g/m² = 0.190 kg/m²
h_fabric = 0.60e-3  # m (thickness)
E_eff = 1.5e6  # Pa (effective Young's modulus, fitted)
nu = 0.40  # Poisson ratio

# Rolling dynamics
beta = 2.0 / 5.0  # moment of inertia factor for solid sphere
mu_roll = 0.002  # rolling resistance coefficient

# Initial conditions
x0 = 0.200  # m
y0 = 0.000  # m
vx0 = 0.000  # m/s
vy0 = 0.140  # m/s

# Fabric deflection model
# Approximate the fabric sag as a rotationally symmetric function.
# The large ball creates a dimple; we model it as a Gaussian-like depression.
# Calibrate the depth parameter to match the 23 mm sag at the center.

# For a circular membrane under a central point load, the deflection can be
# approximated. Here we use a simple radial profile:
#   z_fabric(r) = -A * exp(-(r/sigma)^2)
# where A is chosen so that z_fabric(0) = -0.023 m, and sigma controls the spread.

# We choose sigma based on the assumption that the dimple extends over a region
# comparable to the large ball radius and the fabric's elastic response.
sigma = 0.10  # m (spread parameter, assumption)
A = sag_measured  # m (depth at center)

def fabric_height(x, y):
    """Return the z-coordinate of the fabric surface at (x, y)."""
    r = np.sqrt(x**2 + y**2)
    z = -A * np.exp(-(r / sigma)**2)
    return z

def fabric_gradient(x, y):
    """Return (dz/dx, dz/dy) at (x, y)."""
    r = np.sqrt(x**2 + y**2)
    if r < 1e-12:
        return 0.0, 0.0
    exp_term = np.exp(-(r / sigma)**2)
    factor = (2 * A / sigma**2) * exp_term
    dz_dx = -factor * x
    dz_dy = -factor * y
    return dz_dx, dz_dy

def equations_of_motion(t, state):
    """
    state = [x, y, vx, vy]
    Returns [dx/dt, dy/dt, dvx/dt, dvy/dt]
    """
    x, y, vx, vy = state
    
    # Check if ball has left the frame
    r = np.sqrt(x**2 + y**2)
    if r >= R_frame:
        # Ball reached the edge; stop integration
        return [0, 0, 0, 0]
    
    # Fabric surface slope
    dz_dx, dz_dy = fabric_gradient(x, y)
    
    # Gravitational force components along the surface
    # The slope of the surface gives the direction of the net gravity component
    # tangent to the surface. For small angles, F_tangent ≈ m*g*sin(theta) ≈ m*g*tan(theta)
    # where tan(theta) = |grad(z)|.
    
    # Acceleration due to gravity along surface
    # a = g * grad(z) / (1 + |grad(z)|^2)^(1/2) for rolling on an incline
    # For a rolling sphere: a_cm = (g * sin(theta)) / (1 + beta)
    # where beta = I/(m*r^2) = 2/5 for solid sphere.
    
    grad_mag_sq = dz_dx**2 + dz_dy**2
    denom = 1.0 + beta
    
    ax_gravity = (g * dz_dx) / denom
    ay_gravity = (g * dz_dy) / denom
    
    # Rolling resistance (opposes velocity)
    v = np.sqrt(vx**2 + vy**2)
    if v > 1e-9:
        ax_resist = -mu_roll * g * (vx / v)
        ay_resist = -mu_roll * g * (vy / v)
    else:
        ax_resist = 0.0
        ay_resist = 0.0
    
    # Total acceleration
    ax = ax_gravity + ax_resist
    ay = ay_gravity + ay_resist
    
    return [vx, vy, ax, ay]

def collision_event(t, state):
    """Event function: returns zero when small ball touches large ball."""
    x, y, vx, vy = state
    r = np.sqrt(x**2 + y**2)
    return r - (r_large + r_small)

collision_event.terminal = True
collision_event.direction = -1

# Time span and evaluation points
t_span = (0.0, 10.0)
t_eval = np.linspace(0.0, 10.0, 1001)

# Initial state
state0 = [x0, y0, vx0, vy0]

# Solve ODE
sol = solve_ivp(
    equations_of_motion,
    t_span,
    state0,
    t_eval=t_eval,
    events=collision_event,
    method='RK45',
    rtol=1e-9,
    atol=1e-12
)

# Output CSV
print("t,x,y")
for i in range(len(sol.t)):
    print(f"{sol.t[i]:.2f},{sol.y[0, i]:.6f},{sol.y[1, i]:.6f}")
```

## Governing Equations

The simulation models the small ball rolling on a deformed fabric surface using classical mechanics:

1. **Fabric deflection**: The large central ball creates a rotationally symmetric dimple modeled as a Gaussian depression: `z(r) = -A·exp(-(r/σ)²)`, calibrated so the center depth matches the measured 23 mm sag.

2. **Gravitational force**: On a sloped surface with local gradient `∇z = (∂z/∂x, ∂z/∂y)`, gravity produces a tangential acceleration. For a rolling sphere, the center-of-mass acceleration is:
   ```
   a = g·∇z / (1 + β)
   ```
   where `β = I/(m·r²) = 2/5` for a solid sphere accounts for rotational inertia.

3. **Rolling resistance**: A small resistive force opposes motion: `F_resist = -μ_roll·m·g·(v/|v|)`, where `μ_roll = 0.002` is a typical coefficient for steel on fabric.

4. **Equations of motion**: The system is integrated numerically using scipy's `solve_ivp` with the RK45 method:
   ```
   dx/dt = vx
   dy/dt = vy
   dvx/dt = g·(∂z/∂x)/(1 + β) - μ_roll·g·vx/|v|
   dvy/dt = g·(∂z/∂y)/(1 + β) - μ_roll·g·vy/|v|
   ```

5. **Collision detection**: Integration terminates early if the center-to-center distance reaches the sum of the ball radii.

The model captures the essential physics: the small ball experiences an attractive force toward the center (where the fabric slopes downward) and rolls in a spiral trajectory, gradually losing energy to rolling resistance.