Python

```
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
```

### Governing Equations Explanation

The system is modeled using Lagrangian mechanics, accounting for the constraint that the ball remains on the deformed 2D surface $z(x,y)$ and rolls without slipping.

  

1. **Surface Geometry:** The stretched fabric obeys Poisson's equation. By balancing the uniform tension $T$ against the weight of the central ball $M$ and the distributed weight of the fabric $\rho$, the exact shape outside the central contact radius is derived as:
    
      
    
    $$z(r) = \frac{g}{T} \left( \frac{\rho}{4}(r^2 - R^2) + \frac{M}{2\pi} \ln\left(\frac{r}{R}\right) \right)$$
    
2. **Kinetic & Potential Energy:** The rolling solid sphere possesses a total kinetic energy $T_{kin} = \frac{7}{10} m (\dot{x}^2 + \dot{y}^2 + \dot{z}^2)$, making its effective translational mass $\frac{7}{5} m$. Potential energy is strictly $U = mgz$.
    
      
    
3. **Equations of Motion:** Differentiating the Lagrangian $\mathcal{L} = T_{kin} - U$ yields a coupled system of equations for $\ddot{x}$ and $\ddot{y}$ that incorporate the varying surface slope and curvature dynamically. The Cartesian formulation maps gracefully onto numerical ODE solvers by generating a $2 \times 2$ mass matrix dependent on local gradient components $(z_x, z_y)$, perfectly avoiding coordinate singularities found in the polar equivalents.




### Thinking steps

**Defined gravity well analogy**

Defined the system as analogous to orbital mechanics, but with a specific gravitational potential, providing a base understanding for the Python script and its underlying physics.

**Defined logarithmic surface function**

Defined the surface deformation z(r) as A * ln(r/R) with A ≈ 0.006948 m, using the central mass's deformation depth and boundary condition, resulting in a logarithmic potential.

**Defined effective Lagrangian**

Defined the rolling ball's effective Lagrangian as L≈107​m(x˙2+y˙​2)−mgAln(r/R), simplifying by assuming a negligible vertical velocity component, with A derived from boundary depth constraints.

**Defined simplified logarithmic fabric model**

Simplified the fabric model to z(r)=Aln(r/R) outside the ball, where A depends on the measured depth beneath the ball and the ball radius, resulting in a 1/r potential.

**Analyzed orbit parameters**

Calculated the effective centripetal acceleration and total energy to determine that the ball will not hit the central ball, deriving an orbital periapsis of approximately 0.05 to 0.1, before running simulation.

**Defined fabric deformation parameters**

Defined A in the model as -0.023 / ln(0.018256/R), using the measured 23 mm depth and the ball's radius as boundary values, and simplified the equations of motion assuming rolling without slipping, small slope approximation, and standard gravity.

**Refined fabric deformation model**

Defined the fabric deformation equation as z(r)=Tg​(4ρ​(r2−R2)+2πM​lnRr​) to incorporate the fabric's mass, leading to a modified potential, and validated it with the force balance, using the given mass and density values.

**Calculated fabric tension**

Calculated the fabric's tension as approximately 49.756 N/m by plugging the given mass, density, radius, and depth into the fabric deformation model.

Modeling the ball's restoring force

**Derived exact rolling equations**

Derived exact equations of motion for a rolling ball on an arbitrary surface, considering the effect of the vertical velocity and the modified Lagrangian mechanics, including the calculation of the maximum restoring force.

**Derived precise Cartesian equations**

Derived the precise Cartesian equations of motion for the rolling ball by applying the Euler-Lagrange formalism to the Lagrangian, considering the complete form of the ball's kinetic energy and potential energy terms, as well as the fabric deformation terms.

**Defined full model parameters**

Defined all model parameters, including constants, derived values, functions of x and y, the ODE system equations, the collision condition, initial conditions, and time span to produce a full simulation.

**Refined solution algorithm**

Evaluated that the correct output requires filtering from the solution data because `solve_ivp` with `t_eval` includes a potential event time that is outside of the 0.01s sampling grid, deciding to print only the points contained in the grid up to that time.

**Ensured precise simulation output**

Ensured the simulation outputs data points exactly on a 0.01-second grid up to the collision time by evaluating with a dense output, filtering the output array, and then implementing the proper filtering of collision times to ensure precise output.

**Confirmed model stability**

Confirmed that the code is numerically stable near the singularity by ensuring that r never goes below 0.021, and by verifying the sign in the restoring force's equations.

**Defined simulation assumptions**

Defined all assumptions, including gravity, fabric shape (modeled as an elastic membrane with constant tension), and tension calibration based on depth, and detailed the ball kinematics, the small ball mass, and negligible air resistance and friction.

**Revised solution algorithm**

Revised the simulation output time vector calculation using linspace with integer steps, to ensure a 0.01-second time grid and eliminate potential floating-point precision issues in the time vector.