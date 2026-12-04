"""
Termination condition checking for gravity well simulation.

Provides event functions for scipy.integrate.solve_ivp to detect:
1. Contact with central mass
2. Contact with clamp ring
3. Maximum simulation time reached
"""

import numpy as np


class TerminationChecker:
    """
    Checks termination conditions during integration.
    
    Provides event functions that return 0 when a stop condition is met.
    All events are terminal (stop integration when triggered).
    """
    
    def __init__(self, params):
        """
        Initialize termination checker with parameters.
        
        Args:
            params: RigParams instance
        """
        self.params = params
        
        # Well axis position in sim frame
        # Per requirements.md: "Sim frame: origin on the well axis at the ring plane"
        # So the well axis is at the origin (0, 0)
        self.well_axis_xy = (0.0, 0.0)
        
        # Ring centre position in sim frame
        self.ring_centre_xy = params.ring_centre_xy
        
        # Contact distance: when ball center reaches this distance from well axis
        # contact_distance = (d_central/2 + d_orbit/2) * contact_factor
        self.contact_distance = (
            (params.d_central / 2.0 + params.d_orbit / 2.0) * params.contact_factor
        )
        
        # Clamp distance: when ball edge reaches this distance from ring centre
        # Ball edge is at r = r_center - d_orbit/2 from ring centre
        # Clamp is at R_clamp, so condition is r_center = R_clamp - d_orbit/2
        self.clamp_distance = params.R_clamp - params.d_orbit / 2.0
        
        # Maximum time
        self.t_max = params.t_max
    
    def contact_event(self, t: float, y: np.ndarray) -> float:
        """
        Event function for contact with central mass.
        
        Returns 0 when ball center reaches contact distance from well axis.
        
        Args:
            t: Time in seconds
            y: State vector [x, y, vx, vy, theta_x, theta_y, W_diss] (only x, y used)
            
        Returns:
            Distance from contact threshold (negative = contact)
        """
        x, y_pos = y[0], y[1]
        
        # Distance from well axis
        dx = x - self.well_axis_xy[0]
        dy = y_pos - self.well_axis_xy[1]
        r_to_well = np.sqrt(dx**2 + dy**2)
        
        # Return difference: positive when far, zero at contact, negative when past
        return r_to_well - self.contact_distance
    
    def clamp_event(self, t: float, y: np.ndarray) -> float:
        """
        Event function for contact with clamp ring.
        
        Returns 0 when ball center reaches clamp distance from ring centre.
        
        Args:
            t: Time in seconds
            y: State vector [x, y, vx, vy, theta_x, theta_y, W_diss] (only x, y used)
            
        Returns:
            Distance from clamp threshold (negative = beyond clamp)
        """
        x, y_pos = y[0], y[1]
        
        # Distance from ring centre
        dx = x - self.ring_centre_xy[0]
        dy = y_pos - self.ring_centre_xy[1]
        r_to_centre = np.sqrt(dx**2 + dy**2)
        
        # Return difference: positive when inside, zero at clamp, negative when past
        return self.clamp_distance - r_to_centre
    
    def tmax_event(self, t: float, y: np.ndarray) -> float:
        """
        Event function for maximum time reached.
        
        Returns 0 when t reaches t_max.
        
        Args:
            t: Time in seconds
            y: State vector [x, y, vx, vy, theta_x, theta_y, W_diss] (only x, y used)
            
        Returns:
            Time remaining (negative = past t_max)
        """
        return self.t_max - t
    
    def classify_stop(self, t_final: float, y_final: np.ndarray) -> str:
        """
        Determine which stop condition was met.
        
        Args:
            t_final: Final time in seconds
            y_final: Final state vector
            
        Returns:
            One of: "contact", "clamp", "t_max"
        """
        x, y_pos = y_final[0], y_final[1]
        
        # Check contact condition
        dx_well = x - self.well_axis_xy[0]
        dy_well = y_pos - self.well_axis_xy[1]
        r_to_well = np.sqrt(dx_well**2 + dy_well**2)
        
        # Check clamp condition
        dx_ring = x - self.ring_centre_xy[0]
        dy_ring = y_pos - self.ring_centre_xy[1]
        r_to_centre = np.sqrt(dx_ring**2 + dy_ring**2)
        
        # Determine which condition is closest to being met
        # Use small tolerance for numerical comparison
        tol = 1e-6
        
        if abs(r_to_well - self.contact_distance) < tol:
            return "contact"
        elif abs(r_to_centre - self.clamp_distance) < tol:
            return "clamp"
        elif abs(t_final - self.t_max) < tol:
            return "t_max"
        
        # Fallback: check which threshold was crossed
        if r_to_well <= self.contact_distance:
            return "contact"
        elif r_to_centre >= self.clamp_distance:
            return "clamp"
        else:
            return "t_max"


# Mark event functions as terminal
TerminationChecker.contact_event.terminal = True
TerminationChecker.clamp_event.terminal = True
TerminationChecker.tmax_event.terminal = True

# Mark event direction (we want to detect when crossing from positive to negative)
TerminationChecker.contact_event.direction = -1  # Detect decreasing (approaching contact)
TerminationChecker.clamp_event.direction = -1    # Detect decreasing (approaching clamp)
TerminationChecker.tmax_event.direction = -1     # Detect decreasing (time advancing)