"""
Dynamics module for gravity well simulation.

Implements equations of motion for a rolling ball on a curved surface
with gravity and optional dissipation.

ASSUMPTIONS:
1. Air drag: neglected. Reynolds number Re = ρ v d / μ ≈ (1.2 kg/m³)(1 m/s)(0.00635 m)/(1.8e-5 Pa·s) ≈ 400.
   Drag coefficient C_d ≈ 0.47 for a sphere. Drag force F_d = 0.5 ρ C_d A v² ≈ 0.5(1.2)(0.47)(π(0.003175)²)(1)² ≈ 9e-6 N.
   Gravitational force m g ≈ (0.001 kg)(9.8 m/s²) ≈ 0.01 N. Ratio F_d/F_g ≈ 9e-4, negligible.

2. Membrane dynamics: neglected. Membrane response time τ_membrane ≈ sqrt(ρ_membrane A / k) where A is area,
   k is effective spring constant. For spandex with ρ ≈ 1000 kg/m³, thickness ~1 mm, area ~1 m²,
   k ≈ E A / L ≈ (1e6 Pa)(1e-3 m²)/(1 m) ≈ 1000 N/m, τ ≈ sqrt(1·1/1000) ≈ 0.03 s.
   Ball orbital period T ≈ 2π r / v ≈ 2π(0.3 m)/(0.5 m/s) ≈ 4 s. Ratio τ/T ≈ 0.008, membrane follows quasi-statically.

3. Local dent around orbiting ball: neglected. Mass ratio m_orbit/m_central ≈ 0.001/0.2 ≈ 0.005.
   Dent depth scales with mass, so local perturbation to surface is ~0.5% of main well depth.
   Main well depth ≈ 50 mm, so dent ≈ 0.25 mm << ball diameter 6.35 mm.

4. Spin-orbit coupling (gyroscopic effects): neglected. For a sphere rolling on a curved surface,
   the spin angular momentum can couple to orbital motion through torques from the normal force gradient.
   Characteristic coupling time τ_gyro ≈ I/(m g r) where r is curvature radius.
   For r ≈ 0.3 m, τ_gyro ≈ (0.4 m_orbit r_ball²)/(m_orbit g r) ≈ 0.4 r_ball²/(g r) ≈ 0.4(0.003175)²/(9.8·0.3) ≈ 1.4e-6 s.
   This is much smaller than orbital period ~4 s, so gyroscopic effects are negligible.

5. Contact deformation (Hertz contact): neglected. For steel on spandex/membrane, contact patch radius
   a ≈ (3 F R / (4 E*))^(1/3) where F ≈ m g, R ≈ r_ball, E* is effective modulus.
   For steel ball (E ≈ 200 GPa) on compliant membrane (E ≈ 1 MPa), E* ≈ 1 MPa.
   a ≈ (3·0.01·0.003175/(4·1e6))^(1/3) ≈ (2.4e-11)^(1/3) ≈ 2.9e-4 m = 0.29 mm.
   This is small compared to ball radius 3.175 mm, so treating contact as a point is acceptable.

6. Relativistic effects: neglected. Maximum velocity v_max ≈ sqrt(2 g h) where h ≈ 0.05 m is well depth,
   v_max ≈ sqrt(2·9.8·0.05) ≈ 1 m/s. Ratio v/c ≈ 1/(3e8) ≈ 3e-9, completely negligible.

7. Rolling resistance coefficient mu_rr: TO_CALIBRATE. Initial estimate mu_rr ≈ 0.001 based on
   steel on smooth surfaces. Plausible range: [0.0001, 0.01]. This will be calibrated against
   measured decay times from ground truth footage.

8. The ball ROLLS without slipping. This is enforced through the rolling constraint v_contact = 0,
   which relates translational velocity to angular velocity: v = ω × r_ball × n̂ where n̂ is the
   surface normal direction. Rotational kinetic energy KE_rot = 0.5 I ω² is included in energy balance.
"""

import numpy as np
from scipy import integrate


class Dynamics:
    """
    Equations of motion for a ball rolling on a curved surface.
    
    State vector (independent coordinates): [x, y, vx, vy, theta_x, theta_y, W_diss]
    - (x, y): ball center position in sim frame (meters)
    - (vx, vy): horizontal velocity components (m/s)
    - (theta_x, theta_y): rotation angles about x and y axes (radians)
    - W_diss: cumulative dissipated work (Joules)
    
    The z coordinate and vz are computed from surface constraints:
    - z = z_surface(x, y)
    - vz = (∂z/∂x) vx + (∂z/∂y) vy
    
    This ensures the ball stays exactly on the surface to machine precision.
    """
    
    def __init__(self, params, surface):
        """
        Initialize dynamics with parameters and surface.
        
        Args:
            params: RigParams instance
            surface: Surface instance
        """
        self.params = params
        self.surface = surface
        self.g = 9.81  # m/s²
        
        # Ball properties
        self.m = params.m_orbit
        self.r_orbit = params.d_orbit / 2.0
        
        # Moment of inertia for solid sphere: I = (2/5) m r²
        self.I = 0.4 * self.m * self.r_orbit**2
        
        # Well axis position in sim frame
        # Per requirements.md: "Sim frame: origin on the well axis at the ring plane"
        # So the well axis is at the origin (0, 0)
        self.well_axis_xy = (0.0, 0.0)
        
        # Dissipation
        self.dissipation_enabled = params.dissipation
        self.mu_rr = params.mu_rr
    
    def derivatives(self, t: float, y: np.ndarray) -> np.ndarray:
        """
        Compute dy/dt for the ODE solver.
        
        State vector uses independent coordinates:
        [x, y, vx, vy, theta_x, theta_y, W_diss]
        
        z and vz are computed from surface constraints.
        
        EQUATIONS OF MOTION (derived from Lagrangian with surface constraint):
        
        The ball center is constrained to the surface: z = z(x, y)
        
        Taking time derivatives:
        v_z = (∂z/∂x) v_x + (∂z/∂y) v_y
        a_z = (∂z/∂x) a_x + (∂z/∂y) a_y + v_x² (∂²z/∂x²) + 2 v_x v_y (∂²z/∂x∂y) + v_y² (∂²z/∂y²)
        
        Newton's second law in 3D with rolling constraint (effective mass m·α where α = 7/5):
        m α a_3D = F_grav + F_rr + N n̂
        
        where N is the normal force (reaction force from surface).
        
        Eliminating N by projecting perpendicular to n̂, we get equations for a_x and a_y
        that automatically satisfy the surface constraint.
        
        The correct equations in (x, y) coordinates are:
        m α a_x = F_x - n_x (F·n̂)/n_z + (m/n_z)[v_x² (∂²z/∂x²) + 2 v_x v_y (∂²z/∂x∂y) + v_y² (∂²z/∂y²)] n_x
        m α a_y = F_y - n_y (F·n̂)/n_z + (m/n_z)[v_x² (∂²z/∂x²) + 2 v_x v_y (∂²z/∂x∂y) + v_y² (∂²z/∂y²)] n_y
        
        where F = F_grav + F_rr is the total applied force.
        
        Args:
            t: Time in seconds
            y: State vector [x, y, vx, vy, theta_x, theta_y, W_diss]
            
        Returns:
            Derivative vector [vx, vy, ax, ay, omega_x, omega_y, dW_diss_dt]
        """
        # Extract state (only independent coordinates)
        x, y_pos, vx, vy, theta_x, theta_y, W_diss = y
        
        # The state (x, y) represents the ball CENTER position in the horizontal plane.
        # The surface object represents the surface the ball CENTER moves on (offset surface).
        # This is at normal distance r_ball from the measured contact surface.
        
        # Get ball center height and gradient
        z = self.surface.height(x, y_pos)
        dz_dx, dz_dy = self.surface.gradient(x, y_pos)
        
        # Velocity constraint from surface: vz = (∂z/∂x)vx + (∂z/∂y)vy
        vz = dz_dx * vx + dz_dy * vy
        
        # Compute surface normal (pointing away from surface)
        # For surface z = f(x,y), normal is (-∂f/∂x, -∂f/∂y, 1) normalized
        normal_x = -dz_dx
        normal_y = -dz_dy
        normal_z = 1.0
        normal_mag = np.sqrt(normal_x**2 + normal_y**2 + normal_z**2)
        
        # Normalized surface normal
        n_x = normal_x / normal_mag
        n_y = normal_y / normal_mag
        n_z = normal_z / normal_mag
        
        # Total applied force (gravity + rolling resistance)
        # Gravity
        F_x = 0.0
        F_y = 0.0
        F_z = -self.m * self.g
        
        # Rolling resistance (opposes tangential velocity)
        if self.dissipation_enabled and self.mu_rr > 0:
            # Tangential velocity
            v_dot_n = vx * n_x + vy * n_y + vz * n_z
            v_tang_x = vx - v_dot_n * n_x
            v_tang_y = vy - v_dot_n * n_y
            v_tang_z = vz - v_dot_n * n_z
            v_tang_mag = np.sqrt(v_tang_x**2 + v_tang_y**2 + v_tang_z**2)
            
            if v_tang_mag > 1e-10:
                # Rolling resistance force: F_rr = -mu_rr m g (v_tang / |v_tang|)
                F_rr_mag = self.mu_rr * self.m * self.g
                F_x += -F_rr_mag * v_tang_x / v_tang_mag
                F_y += -F_rr_mag * v_tang_y / v_tang_mag
                F_z += -F_rr_mag * v_tang_z / v_tang_mag
        
        # For a rolling ball on a surface, the effective mass factor is (1 + I/(m r²))
        # This comes from the kinetic energy: KE = (1/2) m v² + (1/2) I ω²
        # With rolling constraint ω = v/r, we get KE = (1/2) m v² (1 + I/(m r²))
        # For a solid sphere, I = (2/5) m r², so the factor is (1 + 2/5) = 7/5
        alpha = 1.0 + self.I / (self.m * self.r_orbit**2)  # = 7/5 for solid sphere
        
        # Compute second derivatives of surface for the centrifugal term
        # Use analytical hessian from surface (much faster and more accurate than finite differences)
        d2z_dx2, d2z_dy2, d2z_dxdy = self.surface.hessian(x, y_pos)
        
        # Centrifugal term from constraint: v² · ∇(∇z)
        centrifugal = vx * vx * d2z_dx2 + 2 * vx * vy * d2z_dxdy + vy * vy * d2z_dy2
        
        # Build right-hand sides for the 2x2 system
        # Note: n_x/n_z = -dz_dx, n_y/n_z = -dz_dy
        # From m α a_x = F_x + (n_x/n_z)[m α a_z - F_z]
        # Substituting n_x/n_z = -dz_dx gives: F_x + dz_dx * F_z - m α dz_dx * C
        RHS_x = F_x + dz_dx * F_z - self.m * alpha * dz_dx * centrifugal
        RHS_y = F_y + dz_dy * F_z - self.m * alpha * dz_dy * centrifugal
        
        # Solve the 2x2 system for (a_x, a_y):
        # m α [ 1+(dz/dx)²      (dz/dx)(dz/dy) ] [ a_x ]   [ RHS_x ]
        #     [ (dz/dx)(dz/dy)  1+(dz/dy)²      ] [ a_y ] = [ RHS_y ]
        #
        # Determinant: det = 1 + (dz/dx)² + (dz/dy)² = normal_mag²
        # Solution by Cramer's rule:
        det = normal_mag * normal_mag
        
        ax = ((1.0 + dz_dy * dz_dy) * RHS_x - dz_dx * dz_dy * RHS_y) / (self.m * alpha * det)
        ay = (-dz_dx * dz_dy * RHS_x + (1.0 + dz_dx * dz_dx) * RHS_y) / (self.m * alpha * det)
        
        # Angular velocity from rolling constraint: ω = (n̂ × v_tang) / r
        # Tangential velocity
        v_dot_n = vx * n_x + vy * n_y + vz * n_z
        v_tang_x = vx - v_dot_n * n_x
        v_tang_y = vy - v_dot_n * n_y
        v_tang_z = vz - v_dot_n * n_z
        v_tang_mag = np.sqrt(v_tang_x**2 + v_tang_y**2 + v_tang_z**2)
        
        # Angular velocity: ω = (n̂ × v_tang) / r
        omega_x = (n_y * v_tang_z - n_z * v_tang_y) / self.r_orbit
        omega_y = (n_z * v_tang_x - n_x * v_tang_z) / self.r_orbit
        # omega_z not needed for state vector
        
        # Dissipated power: P = mu_rr * m * g * |v_tangential|
        # This is the power dissipated by rolling resistance
        if self.dissipation_enabled and self.mu_rr > 0:
            dW_diss_dt = self.mu_rr * self.m * self.g * v_tang_mag
        else:
            dW_diss_dt = 0.0
        
        # Return derivatives of independent coordinates
        return np.array([vx, vy, ax, ay, omega_x, omega_y, dW_diss_dt])
    
    def energy_and_momentum(self, y: np.ndarray) -> dict:
        """
        Compute energy and angular momentum for a given state.
        
        Args:
            y: State vector [x, y, vx, vy, theta_x, theta_y, W_diss]
            
        Returns:
            Dictionary with keys:
            - KE_trans: translational kinetic energy (J)
            - KE_rot: rotational kinetic energy (J)
            - PE: gravitational potential energy (J)
            - Lz: angular momentum about well axis (J·s)
            - W_diss: cumulative dissipated work (J)
        """
        x, y_pos, vx, vy, theta_x, theta_y, W_diss = y
        
        # Ball center position from offset surface
        z = self.surface.height(x, y_pos)
        dz_dx, dz_dy = self.surface.gradient(x, y_pos)
        
        # Velocity constraint
        vz = dz_dx * vx + dz_dy * vy
        
        # Surface normal
        normal_x = -dz_dx
        normal_y = -dz_dy
        normal_z = 1.0
        normal_mag = np.sqrt(normal_x**2 + normal_y**2 + normal_z**2)
        n_x = normal_x / normal_mag
        n_y = normal_y / normal_mag
        n_z = normal_z / normal_mag
        
        # Translational kinetic energy
        KE_trans = 0.5 * self.m * (vx**2 + vy**2 + vz**2)
        
        # Rotational kinetic energy
        # We need to compute ω from the rolling constraint
        
        # Tangential velocity
        v_perp = vx * n_x + vy * n_y + vz * n_z
        v_tang_x = vx - v_perp * n_x
        v_tang_y = vy - v_perp * n_y
        v_tang_z = vz - v_perp * n_z
        
        # Angular velocity from rolling constraint
        omega_x = (n_y * v_tang_z - n_z * v_tang_y) / self.r_orbit
        omega_y = (n_z * v_tang_x - n_x * v_tang_z) / self.r_orbit
        omega_z = (n_x * v_tang_y - n_y * v_tang_x) / self.r_orbit
        
        # Rotational kinetic energy: KE_rot = 0.5 I ω²
        omega_mag_sq = omega_x**2 + omega_y**2 + omega_z**2
        KE_rot = 0.5 * self.I * omega_mag_sq
        
        # Gravitational potential energy (reference at z = 0)
        PE = self.m * self.g * z
        
        # Angular momentum about well axis (z-component)
        # Lz = r × p + I ω_z where r is position relative to well axis
        dx_well = x - self.well_axis_xy[0]
        dy_well = y_pos - self.well_axis_xy[1]
        
        # Orbital angular momentum: L_orb = r × p = r × m v
        L_orb_z = dx_well * (self.m * vy) - dy_well * (self.m * vx)
        
        # Spin angular momentum about z axis
        L_spin_z = self.I * omega_z
        
        # Total Lz
        Lz = L_orb_z + L_spin_z
        
        return {
            'KE_trans': KE_trans,
            'KE_rot': KE_rot,
            'PE': PE,
            'Lz': Lz,
            'W_diss': W_diss
        }


# Physics verification: Every parameter check
# - m_orbit: used in self.m (line 112), forces (line 157), PE (line 266)
# - d_orbit: used in self.r_orbit (line 115), I calculation (line 118), rolling constraint (lines 230-232)
# - mu_rr: used in rolling resistance (line 203)
# - dissipation: used to enable/disable rolling resistance (line 198)
# - surface: used throughout in height() and gradient() calls
# - g: used in gravitational force (line 182), normal force (line 194), PE (line 266)
# - well_axis_xy: used in Lz calculation (lines 270-271)
#
# Parameters from RigParams NOT used in dynamics (used elsewhere):
# - m_central, d_central: used in termination.py for contact detection
# - R_clamp, ring_centre_xy: used in termination.py for clamp detection
# - x0, y0, vx0, vy0: used in integrator.py for initial conditions
# - dt, t_max, output_rate_hz, contact_factor: used in integrator.py
# - export: used in output.py for ghost export