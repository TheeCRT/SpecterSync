"""
Assumptions and Chosen Values:
1. Standard Gravity (g): 9.80665 m/s^2.
2. Fabric Mechanics: The fabric is modeled as a uniform elastic membrane with a constant 
   isotropic tension (T). It deforms under both the central point mass and its own distributed 
   mass (190 g/m^2).
3. Tension Calibration (T): The depth h = -0.023 m is assumed to occur at the contact 
   radius of the central ball (r_c = 0.018256 m), avoiding the mathematical point-mass 
   singularity at r = 0. Solving the surface equation yields T = 49.76 N/m.
4. Kinematics of Small Ball: We assume the ball undergoes perfect rolling without slipping. 
   For a solid sphere, rotational kinetic energy increases the effective translational mass 
   by a factor of 7/5. (Rolling friction and air resistance: 0 N).
5. Small Ball Mass Effect: The 0.90 g mass is negligible compared to the 199 g central 
   ball and 149 g total fabric mass. Its local deformation of the fabric is ignored; it 
   acts as a pure test particle on a static surface.
"""

import numpy as np
from scipy.integrate import solve_ivp

def main():
    # Parameters
    g = 9.80665            # m/s^2
    R = 0.500              # m
    M = 0.199              # kg
    rho = 0.190            # kg/m^2
    h = -0.023             # m
    
    D_c = 0.036512         # m
    r_c = D_c / 2          # m
    
    D_s = 0.006            # m
    r_s = D_s / 2          # m
    
    # Calculate constant Tension (T)
    # The shape z(r) balances the upward vertical component of tension with the downward 
    # weight of the central mass and the fabric enclosed by radius r.
    K = (rho / 4) * (r_c**2 - R**2) + (M / (2 * np.pi)) * np.log(r_c / R)
    T = g * K / h
    
    # Surface geometry functions
    def z_prime(r):
        return (g / T) * ((rho / 2) * r + M / (2 * np.pi * r))
        
    def z_prime_prime(r):
        return (g / T) * ((rho / 2) - M / (2 * np.pi * r**2))
        
    # Equations of motion (Cartesian to avoid coordinate singularity)
    def eom(t, state):
        x, y, vx, vy = state
        r = np.sqrt(x**2 + y**2)
        
        # Stop derivatives if numerically inside the central point
        if r < 1e-5:
            return [0, 0, 0, 0]
            
        zp = z_prime(r)
        zpp = z_prime_prime(r)
        
        # Partial derivatives of z with respect to x and y
        zx = zp * x / r
        zy = zp * y / r
        zxx = zpp * (x/r)**2 + (zp/r) * (y/r)**2
        zyy = zpp * (y/r)**2 + (zp/r) * (x/r)**2
        zxy = (zpp - zp/r) * (x*y / r**2)
        
        zdot = zx * vx + zy * vy
        
        # Mass matrix (incorporates vertical velocity dependence via the chain rule)
        M_mat = np.array([
            [1 + zx**2, zx * zy],
            [zx * zy, 1 + zy**2]
        ])
        
        # Generalized force vector (includes gravity projection and geometric velocity terms)
        F_vec = np.array([
            -(5/7) * g * zx - zdot * (zxx * vx + zxy * vy),
            -(5/7) * g * zy - zdot * (zxy * vx + zyy * vy)
        ])
        
        # Solve the linear system M_mat * a = F_vec for accelerations
        a = np.linalg.solve(M_mat, F_vec)
        return [vx, vy, a[0], a[1]]

    # Event to stop integration when the small ball hits the central ball
    def collision(t, state):
        x, y, vx, vy = state
        r = np.sqrt(x**2 + y**2)
        return r - (r_c + r_s)
    
    collision.terminal = True
    
    # Initial Conditions
    state0 = [0.200, 0.000, 0.000, 0.140]
    
    # Solve Initial Value Problem
    sol = solve_ivp(eom, [0.0, 10.0], state0, method='RK45', 
                    events=collision, dense_output=True, 
                    rtol=1e-8, atol=1e-8)
                    
    # Generate the strict 0.01s sampling grid up to termination
    t_end = sol.t[-1]
    n_steps = int(np.floor(t_end / 0.01))
    t_out = np.array([i * 0.01 for i in range(n_steps + 1)])
    
    # Cap at exactly 10.0s max
    t_out = t_out[t_out <= 10.0]
    
    states = sol.sol(t_out)
    
    # Output to stdout
    print("t,x,y")
    for i in range(len(t_out)):
        print(f"{t_out[i]:.2f},{states[0, i]:.6f},{states[1, i]:.6f}")

if __name__ == '__main__':
    main()