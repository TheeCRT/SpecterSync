"""
ODE integration wrapper for gravity well simulation.

Wraps scipy.integrate.solve_ivp with appropriate settings for the rolling ball
dynamics, including event detection for termination conditions.
"""

from dataclasses import dataclass
import numpy as np
from scipy.integrate import solve_ivp


@dataclass
class IntegrationResult:
    """
    Container for integration results.
    
    Attributes:
        t: Array of output times (seconds)
        states: Array of state vectors, shape (n_steps, 7)
                [x, y, vx, vy, theta_x, theta_y, W_diss]
        energies: List of energy/momentum dicts, one per time step
        stop_reason: One of "contact", "clamp", "t_max"
        integrator_name: Name of integration method used
        dt_used: Time step used ("adaptive" or fixed value in seconds)
        W_diss: Cumulative dissipated work at each time step (J)
    """
    t: np.ndarray
    states: np.ndarray
    energies: list
    stop_reason: str
    integrator_name: str
    dt_used: float | str
    W_diss: np.ndarray


def integrate(dynamics, params, termination):
    """
    Run ODE integration from initial conditions to termination.
    
    Args:
        dynamics: Dynamics instance with derivatives() method
        params: RigParams instance
        termination: TerminationChecker instance
        
    Returns:
        IntegrationResult with all trajectory data
    """
    # Construct initial state vector (independent coordinates only)
    x0 = params.x0
    y0 = params.y0
    
    # Initial velocity
    vx0 = params.vx0
    vy0 = params.vy0
    
    # Initial rotation angles (ball starts with zero rotation)
    theta_x0 = 0.0
    theta_y0 = 0.0
    
    # Initial dissipated work
    W_diss0 = 0.0
    
    y0_vec = np.array([x0, y0, vx0, vy0, theta_x0, theta_y0, W_diss0])
    
    # Time span
    t_span = (0.0, params.t_max)
    
    # Output times at specified rate, ensuring we don't exceed t_max
    dt_output = 1.0 / params.output_rate_hz
    # Use arange but clip to ensure no times exceed t_max
    t_eval_raw = np.arange(0.0, params.t_max + dt_output, dt_output)
    t_eval = t_eval_raw[t_eval_raw <= params.t_max]
    
    # Integration settings
    method = 'DOP853'  # Dormand-Prince 8th order Runge-Kutta
    
    # Set tolerances for reproducibility (from physics verification rules)
    # Target: numerical error 100x below physics tolerances (TOL_E_DRIFT = 2e-5)
    # so results don't depend on machine precision
    rtol = 1e-10
    atol = 1e-13
    
    # Optional fixed max step
    max_step = params.dt if params.dt is not None else np.inf
    
    # Event functions
    events = [
        termination.contact_event,
        termination.clamp_event,
        termination.tmax_event
    ]
    
    # Run integration
    sol = solve_ivp(
        fun=dynamics.derivatives,
        t_span=t_span,
        y0=y0_vec,
        method=method,
        t_eval=t_eval,
        events=events,
        max_step=max_step,
        rtol=rtol,
        atol=atol,
        dense_output=False
    )
    
    if not sol.success:
        raise RuntimeError(f"Integration failed: {sol.message}")
    
    # Extract results
    t_out = sol.t
    y_out = sol.y.T  # Transpose to shape (n_steps, 7)
    
    # Compute energies for each time step
    energies = []
    for i in range(len(t_out)):
        energy_dict = dynamics.energy_and_momentum(y_out[i])
        energies.append(energy_dict)
    
    # Extract W_diss from state vector (last column)
    W_diss = y_out[:, 6]
    
    # Determine stop reason
    stop_reason = termination.classify_stop(t_out[-1], y_out[-1])
    
    # Determine dt_used
    if params.dt is not None:
        dt_used = params.dt
    else:
        dt_used = "adaptive"
    
    return IntegrationResult(
        t=t_out,
        states=y_out,
        energies=energies,
        stop_reason=stop_reason,
        integrator_name=method,
        dt_used=dt_used,
        W_diss=W_diss
    )