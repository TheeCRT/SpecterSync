# Design Document

## Overview
This document describes the design of a physics simulation for a steel ball rolling on a stretched spandex membrane deformed by a central mass. The simulation implements a 3D mechanical system with rolling motion, gravitational potential energy, and optional dissipation.

## Architecture

### Module Structure
```
sim/
├── __init__.py
├── run.py              # CLI entry point, argument parsing, orchestration
├── params.py           # Parameter loading, validation, unit conversion
├── surface.py          # Surface interpolation and geometry
├── dynamics.py         # Equations of motion, force calculation
├── integrator.py       # ODE integration wrapper
├── termination.py      # Stop condition checking
└── output.py           # CSV writing with header generation
```

### Data Flow
1. `run.py` reads command-line arguments (--params, --out, --export-ghost)
2. `params.py` loads and validates the YAML parameter file
3. `surface.py` constructs the surface interpolator from the profile CSV
4. `dynamics.py` constructs the equations of motion
5. `integrator.py` runs the ODE solver with termination checks
6. `output.py` writes the main CSV and optional ghost CSV

## Component Design

### 1. Parameter Loading (`params.py`)

**Purpose:** Load `rig_params.yaml`, validate all required fields, convert to SI units.

**Interface:**
```python
class RigParams:
    # Ball properties
    m_orbit: float
    d_orbit: float
    m_central: float
    d_central: float
    
    # Ring geometry
    R_clamp: float
    ring_centre_xy: tuple[float, float]
    
    # Dissipation
    mu_rr: float
    dissipation: bool
    
    # Surface
    surface: dict  # {type: "measured" | "flat", file: str (if measured)}
    
    # Initial conditions (sim frame)
    x0: float
    y0: float
    vx0: float
    vy0: float
    
    # Integration
    dt: float | None  # solver-adaptive if None
    t_max: float
    output_rate_hz: float
    contact_factor: float
    
    # Ghost export
    export: dict  # {t0_s: float, frame0: int}

def load_params(yaml_path: str) -> RigParams:
    """Load and validate parameters from YAML."""
```

**Validation:**
- All required fields present
- Positive masses and diameters
- R_clamp > 0
- 0 < contact_factor < 2 (reasonable range)
- t_max > 0
- output_rate_hz > 0
- If surface.type == "measured", surface.file must exist
- Raise descriptive ValueError for any violation

### 2. Surface Geometry (`surface.py`)

**Purpose:** Provide z(x, y) and ∇z(x, y) for the membrane surface.

**Interface:**
```python
class Surface:
    def height(self, x: float, y: float) -> float:
        """Return z coordinate at (x, y) in sim frame."""
    
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """Return (dz/dx, dz/dy) at (x, y)."""
    
    def description(self) -> str:
        """Return human-readable surface description for CSV header."""

def create_surface(params: RigParams) -> Surface:
    """Factory function based on params.surface['type']."""
```

**Implementation:**

For `type: flat`:
- `height(x, y) = 0`
- `gradient(x, y) = (0, 0)`

For `type: measured`:
1. Load `r_m, z_m` from CSV (skip comment lines starting with `#`)
2. Create `scipy.interpolate.PchipInterpolator(r_m, z_m)` for z(r)
3. For arbitrary (x, y):
   - Compute r = sqrt((x - x_well)^2 + (y - y_well)^2) where (x_well, y_well) = -ring_centre_xy
   - z = interpolator(r)
   - dz/dr from interpolator derivative
   - dz/dx = (dz/dr) * (x - x_well) / r
   - dz/dy = (dz/dr) * (y - y_well) / r
4. Handle r = 0: gradient is (0, 0) by symmetry

**Interpolation:** PCHIP (Piecewise Cubic Hermite Interpolating Polynomial) guarantees C1 continuity (continuous first derivative).

### 3. Dynamics (`dynamics.py`)

**Purpose:** Compute accelerations from state.

**State Vector:**
```
y = [x, y, z, vx, vy, vz, theta_x, theta_y]
```
where theta_x, theta_y are the ball's rotation angles about x and y axes.

**Equations of Motion:**

The ball is constrained to roll on the surface:
1. Position constraint: z = z_surface(x, y)
2. Velocity constraint: vz = (∂z/∂x) vx + (∂z/∂y) vy
3. Rolling constraint: v_tangent = ω × r, where r = radius vector from contact to center

**Force balance:**
- Gravitational: F_grav = -m g ẑ
- Normal: F_N = N n̂, where n̂ is surface normal
- Rolling resistance (if dissipation=True): F_rr = -mu_rr m g (v_tangent / |v_tangent|)

**Normal force:** From constraint that ball stays on surface:
N = m (g - a_z_constraint) / n_z

where a_z_constraint enforces z = z_surface and n_z is the z-component of surface normal.

**Rotational dynamics:** For a sphere, I = (2/5) m r^2. Rolling constraint gives:
ω = (v_tangent × n̂) / r

**Interface:**
```python
class Dynamics:
    def __init__(self, params: RigParams, surface: Surface):
        self.params = params
        self.surface = surface
        self.g = 9.80665  # m/s^2
        self.r_orbit = params.d_orbit / 2
        self.I = 0.4 * params.m_orbit * self.r_orbit**2
    
    def derivatives(self, t: float, y: np.ndarray) -> np.ndarray:
        """Compute dy/dt from state y."""
    
    def energy_and_momentum(self, y: np.ndarray) -> dict:
        """Return KE_trans, KE_rot, PE, Lz for a state."""
```

**Coordinate system for well axis:**
- Well axis is at (x_well, y_well) = -ring_centre_xy in sim frame
- Lz computed about this axis

### 4. Integration (`integrator.py`)

**Purpose:** Solve ODE with termination checks.

**Interface:**
```python
class IntegrationResult:
    t: np.ndarray
    states: np.ndarray  # shape (n_steps, 8)
    energies: list[dict]  # one per step
    stop_reason: str
    integrator_name: str
    dt_used: float | str  # "adaptive" or fixed value

def integrate(
    dynamics: Dynamics,
    params: RigParams,
    termination: TerminationChecker
) -> IntegrationResult:
    """Run ODE solver from initial conditions to termination."""
```

**Integrator choice:**
- Use `scipy.integrate.solve_ivp` with `method='DOP853'` (Dormand-Prince 8th order Runge-Kutta)
- If params.dt is not None, use `max_step=params.dt` for fixed-step output
- Output at intervals of 1/output_rate_hz

**Termination:**
- Use `solve_ivp` events for all three stop conditions
- Event functions return 0 when condition is met
- Set `terminal=True` to stop integration

### 5. Termination (`termination.py`)

**Purpose:** Check stop conditions at every solver step.

**Interface:**
```python
class TerminationChecker:
    def __init__(self, params: RigParams):
        self.params = params
        self.x_well = -params.ring_centre_xy[0]
        self.y_well = -params.ring_centre_xy[1]
    
    def contact_event(self, t: float, y: np.ndarray) -> float:
        """Event function for contact. Returns 0 at contact."""
    
    def clamp_event(self, t: float, y: np.ndarray) -> float:
        """Event function for clamp. Returns 0 at clamp."""
    
    def tmax_event(self, t: float, y: np.ndarray) -> float:
        """Event function for t_max. Returns 0 at t_max."""
    
    def classify_stop(self, t_final: float, y_final: np.ndarray) -> str:
        """Return "contact", "clamp", or "t_max"."""
```

**Event functions:**
1. Contact: return `r_to_well - contact_distance`, where:
   - r_to_well = sqrt((x - x_well)^2 + (y - y_well)^2)
   - contact_distance = (d_central/2 + d_orbit/2) * contact_factor
2. Clamp: return `R_clamp - d_orbit/2 - r_to_centre`, where:
   - r_to_centre = sqrt((x - ring_centre_xy[0])^2 + (y - ring_centre_xy[1])^2)
3. t_max: return `t_max - t`

### 6. Output (`output.py`)

**Purpose:** Write CSV with header and data rows.

**Main Output Format:**
```
# Parameter: m_orbit = 0.00104 kg
# Parameter: d_orbit = 0.00635 m
# Parameter: m_central = 0.1982 kg
# ...
# Surface: measured, data/profile/profile_take1.csv, PCHIP interpolation
# Integrator: DOP853, dt = adaptive (or 0.00833 s if fixed)
# Stop reason: contact
# Git commit: <hash>
t,x,y,z,vx,vy,vz,KE_trans,KE_rot,PE,W_diss,Lz
0.000000000000000e+00,...
8.333333333333333e-03,...
...
```

All floats formatted with `%.15e` (exponential notation, 15 decimal places).

**Ghost Output Format:**
```
frame,t_s,x_mm,y_mm,z_mm
605,5.041666666666667,-376.584,96.577,-68.123
606,5.050000000000000,-372.448,91.234,-67.891
...
```

**Interface:**
```python
def write_output(
    path: str,
    params: RigParams,
    surface: Surface,
    result: IntegrationResult,
    git_hash: str
) -> None:
    """Write main CSV output."""

def write_ghost(
    path: str,
    params: RigParams,
    result: IntegrationResult
) -> None:
    """Write ghost CSV. Raises if file exists."""
```

**Git hash:** Obtained via `subprocess.run(['git', 'rev-parse', 'HEAD'])`

### 7. Main Entry Point (`run.py`)

**Purpose:** CLI interface and orchestration.

**Usage:**
```bash
python -m sim.run --params data/rig/rig_params.yaml --out runs/test/output.csv [--export-ghost E1]
```

**Flow:**
1. Parse arguments
2. Load parameters
3. Create surface
4. Create dynamics
5. Create termination checker
6. Integrate
7. Write main output
8. If --export-ghost: write ghost output

**Error handling:**
- Catch all exceptions, print clear error messages
- Exit with code 1 on any error
- Exit with code 0 on success

## Physics Model

### Assumptions and Neglected Effects

**Included:**
1. Gravitational acceleration g = 9.80665 m/s^2 (uniform)
2. Surface geometry from measurement
3. Rolling constraint (no slip)
4. Rotational kinetic energy
5. Rolling resistance proportional to normal force

**Neglected (with justification):**
1. **Air drag:** Re ~ 10^3, C_d v^2 ~ 10^-5 m/s^2 << g
2. **Membrane dynamics:** Ball transit time ~ 1 s >> fabric wave speed / L_well ~ 10 ms
3. **Local dent from orbiting ball:** F/F_central ~ m_orbit/m_central ~ 0.005, negligible deformation
4. **Spin-roll coupling:** Ball is spherically symmetric, no Magnus effect for rolling
5. **Contact deformation:** Hertzian contact radius ~ 0.1 mm << d_orbit
6. **Relativistic effects:** v_max ~ 1 m/s, v/c ~ 10^-9

## Energy and Angular Momentum Tracking

**Kinetic Energy:**
- Translational: KE_trans = (1/2) m (vx^2 + vy^2 + vz^2)
- Rotational: KE_rot = (1/2) I (ωx^2 + ωy^2)

**Potential Energy:**
- PE = m g z

**Dissipated Work:**
- W_diss = integral of F_rr · v dt
- Computed incrementally: dW = F_rr |v| dt

**Angular Momentum:**
- Lz = m (x vẙ - y vx̂) + I ωz, where (x̂, ŷ) are relative to well axis

**Conservation checks:**
- If dissipation=False: E_total = KE_trans + KE_rot + PE should be constant
- If dissipation=True: E_total + W_diss should be constant
- Lz should be approximately constant (small violations due to rolling resistance not being perfectly central)

## Verification Strategy

### Unit Tests
- params.py: load valid YAML, reject invalid YAML, reject missing fields
- surface.py: flat surface returns z=0, measured surface loads CSV correctly, gradient is consistent with height
- termination.py: event functions cross zero at correct states

### Integration Tests
- Run with flat surface, no dissipation: energy conserved to < 1e-6 relative
- Run with measured surface, no dissipation: energy conserved to < 1e-4 relative (numerical integration error)
- Run with dissipation: W_diss > 0, E_total + W_diss conserved to < 1e-4 relative
- Contact stop: final distance equals contact_distance
- Clamp stop: final distance equals R_clamp - d_orbit/2

### Output Verification
- CSV is valid: loadable by pandas.read_csv
- All numbers have >= 15 significant digits: check with regex
- Header contains all required metadata
- Ghost file: frame and t_s progress correctly

## Reproducibility

**Sources of non-determinism:**
1. Random number generation: none used
2. Floating-point operations: deterministic on same architecture
3. File I/O order: not relevant (single-threaded)
4. System time: not written to output

**Guarantees:**
- Same input file → same output file (byte-identical)
- ODE solver is deterministic for fixed tolerances
- No dependence on wall-clock time or hostname

## Performance

**Expected runtime:** < 10 seconds for 15-second simulation at 120 Hz output

**Bottlenecks:**
- Surface interpolation called at every RHS evaluation: use vectorization in scipy
- Energy calculation per output row: negligible overhead

**Memory:** State vector is 8 floats, output array is ~ 1800 rows × 12 columns ~ 150 KB

## Open Questions
(none)

## Implementation Order
1. params.py + tests
2. surface.py + tests (flat first, then measured)
3. dynamics.py (without dissipation)
4. termination.py + tests
5. integrator.py
6. output.py (main CSV only)
7. run.py (without --export-ghost)
8. Add dissipation to dynamics.py
9. Add --export-ghost to output.py and run.py
10. Integration tests and energy conservation checks
