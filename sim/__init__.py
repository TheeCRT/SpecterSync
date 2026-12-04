"""
SpecterSync Physics Simulation Module

This module simulates a steel ball rolling on a stretched spandex membrane 
deformed by a central mass. The simulation models the infalling spiral orbit 
scenario for overlay visualization on real experimental footage.

Physical constants and core imports are defined at module level.
"""

import numpy as np
import scipy
from scipy import integrate, interpolate

# Physical constants (SI units)
g = 9.80665  # gravitational acceleration, m/s^2

__version__ = "1.0.0"
__all__ = ["g"]
