"""
Parameter loading and validation for the gravity well simulation.

This module loads rig_params.yaml, validates all required fields, converts to SI units,
and validates parameter ranges.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import yaml


@dataclass
class RigParams:
    """Validated rig parameters in SI units."""
    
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
    dt: Optional[float]  # solver-adaptive if None
    t_max: float
    output_rate_hz: float
    contact_factor: float
    
    # Ghost export
    export: dict  # {t0_s: float, frame0: int}


def load_params(yaml_path: str) -> RigParams:
    """
    Load and validate parameters from YAML file.
    
    Args:
        yaml_path: Path to the YAML parameter file
        
    Returns:
        RigParams: Validated parameters in SI units
        
    Raises:
        ValueError: If any parameter is missing, out of range, or invalid
        FileNotFoundError: If the YAML file or referenced surface file doesn't exist
    """
    yaml_path = Path(yaml_path)
    
    if not yaml_path.exists():
        raise FileNotFoundError(f"Parameter file not found: {yaml_path}")
    
    # Load YAML
    with open(yaml_path, 'r') as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse YAML file: {e}")
    
    if data is None:
        raise ValueError("YAML file is empty")
    
    # Required fields
    required_fields = [
        'm_orbit', 'd_orbit', 'm_central', 'd_central',
        'R_clamp', 'ring_centre_xy', 'mu_rr', 'dissipation',
        'surface', 'x0', 'y0', 'vx0', 'vy0',
        'dt', 't_max', 'contact_factor', 'output_rate_hz', 'export'
    ]
    
    # Check all required fields are present
    missing = [field for field in required_fields if field not in data]
    if missing:
        raise ValueError(f"Missing required parameters: {', '.join(missing)}")
    
    # Validate and extract ball properties
    m_orbit = _validate_positive(data['m_orbit'], 'm_orbit')
    d_orbit = _validate_positive(data['d_orbit'], 'd_orbit')
    m_central = _validate_positive(data['m_central'], 'm_central')
    d_central = _validate_positive(data['d_central'], 'd_central')
    
    # Validate ring geometry
    R_clamp = _validate_positive(data['R_clamp'], 'R_clamp')
    
    ring_centre_xy = data['ring_centre_xy']
    if not isinstance(ring_centre_xy, (list, tuple)) or len(ring_centre_xy) != 2:
        raise ValueError(
            f"ring_centre_xy must be a list or tuple of 2 numbers, got: {ring_centre_xy}"
        )
    ring_centre_xy = tuple(float(v) for v in ring_centre_xy)
    
    # Validate dissipation parameters
    mu_rr = float(data['mu_rr'])
    if mu_rr < 0:
        raise ValueError(f"mu_rr must be non-negative, got: {mu_rr}")
    
    dissipation = data['dissipation']
    if not isinstance(dissipation, bool):
        raise ValueError(f"dissipation must be boolean, got: {dissipation}")
    
    # Validate surface
    surface = data['surface']
    if not isinstance(surface, dict):
        raise ValueError(f"surface must be a dict, got: {type(surface)}")
    
    if 'type' not in surface:
        raise ValueError("surface must have 'type' field")
    
    surface_type = surface['type']
    if surface_type not in ['measured', 'flat']:
        raise ValueError(
            f"surface type must be 'measured' or 'flat', got: {surface_type}"
        )
    
    if surface_type == 'measured':
        if 'file' not in surface:
            raise ValueError("surface with type='measured' must have 'file' field")
        
        # Check if surface file exists
        # Relative paths are resolved against current working directory
        surface_file = Path(surface['file'])
        if not surface_file.is_absolute():
            surface_file = surface_file.resolve()
        
        if not surface_file.exists():
            raise ValueError(
                f"Surface file not found: {surface['file']} "
                f"(resolved to: {surface_file})"
            )
    
    # Validate initial conditions
    x0 = float(data['x0'])
    y0 = float(data['y0'])
    vx0 = float(data['vx0'])
    vy0 = float(data['vy0'])
    
    # Validate integration parameters
    dt = data['dt']
    if dt is not None:
        dt = float(dt)
        if dt <= 0:
            raise ValueError(f"dt must be positive if specified, got: {dt}")
    
    t_max = _validate_positive(data['t_max'], 't_max')
    output_rate_hz = _validate_positive(data['output_rate_hz'], 'output_rate_hz')
    
    contact_factor = float(data['contact_factor'])
    if not (0 < contact_factor < 2):
        raise ValueError(
            f"contact_factor must be in range (0, 2), got: {contact_factor}"
        )
    
    # Validate export parameters
    export = data['export']
    if not isinstance(export, dict):
        raise ValueError(f"export must be a dict, got: {type(export)}")
    
    if 't0_s' not in export:
        raise ValueError("export must have 't0_s' field")
    if 'frame0' not in export:
        raise ValueError("export must have 'frame0' field")
    
    t0_s = float(export['t0_s'])
    frame0 = int(export['frame0'])
    
    if frame0 < 0:
        raise ValueError(f"export.frame0 must be non-negative, got: {frame0}")
    
    export_dict = {'t0_s': t0_s, 'frame0': frame0}
    
    # Return validated parameters
    return RigParams(
        m_orbit=m_orbit,
        d_orbit=d_orbit,
        m_central=m_central,
        d_central=d_central,
        R_clamp=R_clamp,
        ring_centre_xy=ring_centre_xy,
        mu_rr=mu_rr,
        dissipation=dissipation,
        surface=surface,
        x0=x0,
        y0=y0,
        vx0=vx0,
        vy0=vy0,
        dt=dt,
        t_max=t_max,
        output_rate_hz=output_rate_hz,
        contact_factor=contact_factor,
        export=export_dict
    )


def _validate_positive(value: float, name: str) -> float:
    """
    Validate that a parameter is positive.
    
    Args:
        value: The value to validate
        name: Parameter name for error messages
        
    Returns:
        float: The validated value
        
    Raises:
        ValueError: If value is not positive
    """
    value = float(value)
    if value <= 0:
        raise ValueError(f"{name} must be positive, got: {value}")
    return value
