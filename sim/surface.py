"""
Surface geometry module for gravity well simulation.

Provides z(x, y) and gradient(x, y) for the membrane surface.
Supports both flat and measured (interpolated) surfaces.
"""

from abc import ABC, abstractmethod
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline


class Surface(ABC):
    """Abstract base class for surface geometry."""
    
    @abstractmethod
    def height(self, x: float, y: float) -> float:
        """
        Return z coordinate at (x, y) in sim frame.
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            z coordinate in meters
        """
        pass
    
    @abstractmethod
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """
        Return (dz/dx, dz/dy) at (x, y).
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            Tuple of (dz/dx, dz/dy) in dimensionless units
        """
        pass
    
    @abstractmethod
    def description(self) -> str:
        """Return human-readable surface description for CSV header."""
        pass
    
    def hessian(self, x: float, y: float) -> tuple[float, float, float]:
        """
        Return second derivatives (d²z/dx², d²z/dy², d²z/dxdy) at (x, y).
        
        Default implementation uses finite differences. Subclasses with analytical
        derivatives should override for better performance and accuracy.
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            Tuple of (d²z/dx², d²z/dy², d²z/dxdy)
        """
        h = 1e-6  # meters
        dz_dx_plus, _ = self.gradient(x + h, y)
        dz_dx_minus, _ = self.gradient(x - h, y)
        _, dz_dy_plus = self.gradient(x, y + h)
        _, dz_dy_minus = self.gradient(x, y - h)
        _, dz_dy_at_xplus = self.gradient(x + h, y)
        dz_dx, dz_dy = self.gradient(x, y)
        
        d2z_dx2 = (dz_dx_plus - dz_dx_minus) / (2 * h)
        d2z_dy2 = (dz_dy_plus - dz_dy_minus) / (2 * h)
        d2z_dxdy = (dz_dy_at_xplus - dz_dy) / h
        
        return (d2z_dx2, d2z_dy2, d2z_dxdy)


class FlatSurface(Surface):
    """Flat surface at z = 0."""
    
    def height(self, x: float, y: float) -> float:
        """Return z = 0 everywhere."""
        return 0.0
    
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """Return zero gradient everywhere."""
        return (0.0, 0.0)
    
    def hessian(self, x: float, y: float) -> tuple[float, float, float]:
        """Return zero second derivatives everywhere."""
        return (0.0, 0.0, 0.0)
    
    def description(self) -> str:
        """Return description of flat surface."""
        return "flat surface, z = 0"


class MeasuredSurface(Surface):
    """
    Measured surface with cubic spline interpolation.
    
    Loads radial profile z(r) from CSV and interpolates to get z(x, y).
    Surface is axially symmetric about the well axis.
    
    Uses C² continuous cubic splines (natural boundary conditions) to ensure
    smooth second derivatives, which is critical for accurate curvature terms
    in the equations of motion.
    
    This represents the CONTACT surface (where the ball touches the membrane).
    """
    
    def __init__(self, profile_path: str, well_axis_xy: tuple[float, float]):
        """
        Initialize measured surface from profile CSV.
        
        Args:
            profile_path: Path to CSV file with columns r_m, z_m
            well_axis_xy: (x, y) coordinates of well axis in sim frame
            
        Raises:
            FileNotFoundError: If profile file does not exist
            ValueError: If profile data is invalid
        """
        self.profile_path = Path(profile_path)
        self.well_axis_xy = well_axis_xy
        
        if not self.profile_path.exists():
            raise FileNotFoundError(f"Profile file not found: {profile_path}")
        
        # Load profile data
        r_data = []
        z_data = []
        
        with open(self.profile_path, 'r') as f:
            for line in f:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                parts = line.split(',')
                if len(parts) < 2:
                    continue
                
                try:
                    r = float(parts[0])
                    z = float(parts[1])
                    r_data.append(r)
                    z_data.append(z)
                except ValueError:
                    continue
        
        if len(r_data) < 2:
            raise ValueError(
                f"Profile file must contain at least 2 valid data points, "
                f"got {len(r_data)}"
            )
        
        # Convert to numpy arrays
        r_array = np.array(r_data)
        z_array = np.array(z_data)
        
        # Validate monotonic r values
        if not np.all(np.diff(r_array) > 0):
            raise ValueError("Profile r values must be strictly increasing")
        
        # Create cubic spline interpolator (C² continuous) for z(r)
        # Using 'natural' boundary condition (zero second derivative at endpoints)
        # provides smooth behavior and avoids spurious oscillations
        self.z_interp = CubicSpline(r_array, z_array, bc_type='natural')
        self.dz_dr_interp = self.z_interp.derivative(nu=1)
        
        self.r_min = r_array[0]
        self.r_max = r_array[-1]
    
    def height(self, x: float, y: float) -> float:
        """
        Return z coordinate at (x, y) using radial interpolation.
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            z coordinate in meters
        """
        # Compute radial distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y - self.well_axis_xy[1]
        r = np.sqrt(dx**2 + dy**2)
        
        # Clamp to interpolation range
        r = np.clip(r, self.r_min, self.r_max)
        
        return float(self.z_interp(r))
    
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """
        Return (dz/dx, dz/dy) using chain rule with radial derivative.
        
        For axially symmetric surface z(r):
        dz/dx = (dz/dr) * (dr/dx) = (dz/dr) * (x - x_well) / r
        dz/dy = (dz/dr) * (dr/dy) = (dz/dr) * (y - y_well) / r
        
        At r = 0, gradient is (0, 0) by symmetry.
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            Tuple of (dz/dx, dz/dy)
        """
        # Compute radial distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y - self.well_axis_xy[1]
        r = np.sqrt(dx**2 + dy**2)
        
        # Handle r = 0 case (gradient is zero by symmetry)
        if r < 1e-12:
            return (0.0, 0.0)
        
        # Clamp to interpolation range
        r_clamped = np.clip(r, self.r_min, self.r_max)
        
        # Get dz/dr from interpolator
        dz_dr = float(self.dz_dr_interp(r_clamped))
        
        # Apply chain rule
        dz_dx = dz_dr * dx / r
        dz_dy = dz_dr * dy / r
        
        return (dz_dx, dz_dy)
    
    def description(self) -> str:
        """Return description including file path and interpolation method."""
        return f"measured surface, {self.profile_path}, cubic spline interpolation"


class AxiCenterSurface(Surface):
    """
    Ball center surface for an axisymmetric measured contact surface.
    
    For a ball rolling on an axisymmetric contact surface z_contact(r), the ball center
    follows a surface z_center(r_center) where the center is at normal distance r_ball
    from the contact surface.
    
    Physics: At contact point (r_m, z_m) on the measured surface, the ball center sits at:
        position_center = position_contact + r_ball * n̂
    where n̂ is the outward unit normal.
    
    For an axisymmetric surface:
        n̂ = (-dz/dr, 0, 1) / sqrt(1 + (dz/dr)²)  in cylindrical coords
    
    So:
        r_center = r_contact - r_ball * (dz/dr) / sqrt(1 + (dz/dr)²)
        z_center = z_contact + r_ball / sqrt(1 + (dz/dr)²)
    
    This class builds the center surface profile (r_center, z_center) from the measured
    contact profile (r_contact, z_contact) at initialization, then provides fast interpolation
    with analytical derivatives for height() and gradient().
    """
    
    def __init__(self, contact_surface: MeasuredSurface, ball_radius: float):
        """
        Build ball center surface from axisymmetric contact surface.
        
        Args:
            contact_surface: MeasuredSurface representing contact surface z_m(r_m)
            ball_radius: Ball radius (normal offset distance)
        """
        self.contact_surface = contact_surface
        self.r_ball = ball_radius
        self.well_axis_xy = contact_surface.well_axis_xy
        
        # Get contact surface profile data
        # We need to invert r_center(r_contact) to get the mapping
        # Strategy: sample the contact profile densely, compute (r_center, z_center) pairs,
        # then build an interpolator for z_center(r_center)
        
        # Sample contact profile from r_min to r_max
        r_contact = np.linspace(
            contact_surface.r_min, 
            contact_surface.r_max, 
            1000  # Dense sampling for accuracy
        )
        
        z_contact = np.array([contact_surface.z_interp(r) for r in r_contact])
        dz_dr_contact = np.array([contact_surface.dz_dr_interp(r) for r in r_contact])
        
        # Compute normal at each contact point
        # n̂ = (-dz/dr, 0, 1) / sqrt(1 + (dz/dr)²) in cylindrical coords
        normal_mag = np.sqrt(1.0 + dz_dr_contact**2)
        
        # Ball center position: r_center = r_contact + r_ball * n_r
        #                      z_center = z_contact + r_ball * n_z
        # where n_r = -dz/dr / normal_mag, n_z = 1 / normal_mag
        r_center = r_contact - ball_radius * dz_dr_contact / normal_mag
        z_center = z_contact + ball_radius / normal_mag
        
        # The r_center values may not be monotonic (surface can fold over in center space)
        # but for our measured profile with reasonable slopes, they should be
        # Check and sort if needed
        if not np.all(np.diff(r_center) > 0):
            # If not monotonic, we have a problem - but let's try to handle it
            # by sorting and removing duplicates
            sort_idx = np.argsort(r_center)
            r_center = r_center[sort_idx]
            z_center = z_center[sort_idx]
            
            # Remove duplicates (keep first occurrence)
            unique_mask = np.concatenate([[True], np.diff(r_center) > 1e-12])
            r_center = r_center[unique_mask]
            z_center = z_center[unique_mask]
        
        # Build interpolators for center surface
        # Use cubic spline (C² continuous) for z_center(r_center)
        # This ensures smooth second derivatives, critical for curvature terms
        # in the equations of motion
        self.z_center_interp = CubicSpline(r_center, z_center, bc_type='natural')
        # Derivative dz_center/dr_center is computed analytically from the interpolator
        self.dz_center_dr_interp = self.z_center_interp.derivative(nu=1)
        # Second derivative for curvature calculations
        self.d2z_center_dr2_interp = self.z_center_interp.derivative(nu=2)
        
        self.r_min = r_center[0]
        self.r_max = r_center[-1]
    
    def height(self, x: float, y: float) -> float:
        """
        Return z coordinate of ball center at (x, y).
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            z coordinate of ball center in meters
        """
        # Compute radial distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y - self.well_axis_xy[1]
        r = np.sqrt(dx**2 + dy**2)
        
        # Clamp to interpolation range
        r = np.clip(r, self.r_min, self.r_max)
        
        return float(self.z_center_interp(r))
    
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """
        Return (dz/dx, dz/dy) of ball center surface using analytical derivatives.
        
        For axisymmetric surface z(r) where r = sqrt(x² + y²):
        dz/dx = (dz/dr) * (dr/dx) = (dz/dr) * x / r
        dz/dy = (dz/dr) * (dr/dy) = (dz/dr) * y / r
        
        At r = 0, gradient is (0, 0) by symmetry.
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            Tuple of (dz/dx, dz/dy)
        """
        # Compute radial distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y - self.well_axis_xy[1]
        r = np.sqrt(dx**2 + dy**2)
        
        # Handle r = 0 case
        if r < 1e-12:
            return (0.0, 0.0)
        
        # Clamp to interpolation range
        r_clamped = np.clip(r, self.r_min, self.r_max)
        
        # Get dz/dr from interpolator (analytical derivative)
        dz_dr = float(self.dz_center_dr_interp(r_clamped))
        
        # Apply chain rule
        dz_dx = dz_dr * dx / r
        dz_dy = dz_dr * dy / r
        
        return (dz_dx, dz_dy)
    
    def hessian(self, x: float, y: float) -> tuple[float, float, float]:
        """
        Return second derivatives (d²z/dx², d²z/dy², d²z/dxdy) using analytical formulas.
        
        For axisymmetric surface z(r):
        d²z/dx² = (d²z/dr²)(x/r)² + (dz/dr)(y²/r³)
        d²z/dy² = (d²z/dr²)(y/r)² + (dz/dr)(x²/r³)
        d²z/dxdy = (d²z/dr²)(xy/r²) - (dz/dr)(xy/r³)
        
        At r = 0, all second derivatives are zero by symmetry (for smooth profiles).
        
        Args:
            x: x coordinate in meters
            y: y coordinate in meters
            
        Returns:
            Tuple of (d²z/dx², d²z/dy², d²z/dxdy)
        """
        # Compute radial distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y - self.well_axis_xy[1]
        r = np.sqrt(dx**2 + dy**2)
        
        # Handle r = 0 case
        if r < 1e-12:
            return (0.0, 0.0, 0.0)
        
        # Clamp to interpolation range
        r_clamped = np.clip(r, self.r_min, self.r_max)
        
        # Get first and second derivatives from interpolators
        dz_dr = float(self.dz_center_dr_interp(r_clamped))
        d2z_dr2 = float(self.d2z_center_dr2_interp(r_clamped))
        
        # Apply chain rule formulas
        # d²z/dx² = (d²z/dr²)(dr/dx)² + (dz/dr)(d²r/dx²)
        # where dr/dx = x/r and d²r/dx² = y²/r³
        r_inv = 1.0 / r
        r_inv3 = r_inv * r_inv * r_inv
        
        d2z_dx2 = d2z_dr2 * (dx * dx * r_inv * r_inv) + dz_dr * (dy * dy * r_inv3)
        d2z_dy2 = d2z_dr2 * (dy * dy * r_inv * r_inv) + dz_dr * (dx * dx * r_inv3)
        d2z_dxdy = d2z_dr2 * (dx * dy * r_inv * r_inv) - dz_dr * (dx * dy * r_inv3)
        
        return (d2z_dx2, d2z_dy2, d2z_dxdy)
    
    def description(self) -> str:
        """Return description of center surface."""
        return f"ball center surface (r_ball={self.r_ball:.6f}m) from {self.contact_surface.description()}"


class OffsetSurface(Surface):
    """
    Simple vertical offset surface (for flat base only).
    
    For a flat contact surface at z=0, the ball center surface is simply z = r_ball.
    This is a degenerate case of the offset surface where the base has zero gradient everywhere.
    """
    
    def __init__(self, base_surface: Surface, offset_distance: float):
        """
        Initialize offset surface.
        
        Args:
            base_surface: Must be FlatSurface
            offset_distance: Normal distance (ball radius)
        """
        if not isinstance(base_surface, FlatSurface):
            raise ValueError(
                "OffsetSurface only supports FlatSurface. "
                "For measured surfaces, use AxiCenterSurface."
            )
        self.base_surface = base_surface
        self.r = offset_distance
    
    def height(self, x: float, y: float) -> float:
        """Return constant height z = r everywhere."""
        return self.r
    
    def gradient(self, x: float, y: float) -> tuple[float, float]:
        """Return zero gradient everywhere."""
        return (0.0, 0.0)
    
    def hessian(self, x: float, y: float) -> tuple[float, float, float]:
        """Return zero second derivatives everywhere."""
        return (0.0, 0.0, 0.0)
    
    def description(self) -> str:
        """Return description of offset surface."""
        return f"flat ball center surface at z={self.r:.6f}m"


def create_surface(params, workspace_root: Path = None) -> Surface:
    """
    Factory function to create surface from parameters.
    
    Creates the surface that the BALL CENTER moves on.
    The measured profile is the contact surface; the ball center surface
    is built by offsetting at normal distance r_ball from it.
    
    For axisymmetric measured surfaces, uses AxiCenterSurface which builds
    the center profile once at initialization, providing fast analytical derivatives.
    
    For flat surfaces, uses simple OffsetSurface (constant height).
    
    Args:
        params: RigParams instance
        workspace_root: Optional workspace root path for resolving relative paths
        
    Returns:
        Surface instance representing the ball center surface
        
    Raises:
        ValueError: If surface type is invalid
        FileNotFoundError: If measured surface file not found
    """
    surface_type = params.surface['type']
    r_ball = params.d_orbit / 2.0
    
    if surface_type == 'flat':
        # For flat contact surface, ball center is at z = r_ball (constant)
        return OffsetSurface(FlatSurface(), r_ball)
    
    elif surface_type == 'measured':
        # Get well axis position in sim frame
        # Per requirements.md: "Sim frame: origin on the well axis at the ring plane"
        # So the well axis is at the origin (0, 0)
        well_axis_xy = (0.0, 0.0)
        
        # Resolve profile file path
        profile_file = Path(params.surface['file'])
        
        if not profile_file.is_absolute() and workspace_root is not None:
            profile_file = workspace_root / profile_file
        
        # Create contact surface, then build ball center surface
        # Use AxiCenterSurface which pre-computes the center profile for speed
        contact_surface = MeasuredSurface(str(profile_file), well_axis_xy)
        return AxiCenterSurface(contact_surface, r_ball)
    
    else:
        raise ValueError(
            f"Invalid surface type: {surface_type}. "
            f"Must be 'flat' or 'measured'."
        )