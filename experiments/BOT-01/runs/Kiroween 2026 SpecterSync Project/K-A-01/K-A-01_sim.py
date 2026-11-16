"""
Marble Rolling Around a Gravity Well Simulation

Simulates a marble rolling around a heavy ball placed on a stretched fabric,
demonstrating gravitational orbital mechanics.

Frame: 1m x 1m
Marble diameter: 6mm (0.006m)
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Circle

# Physical constants and setup
FRAME_SIZE = 1.0  # meters
MARBLE_RADIUS = 0.003  # 6mm diameter = 3mm radius
HEAVY_BALL_RADIUS = 0.05  # 5cm radius for visualization
HEAVY_BALL_MASS = 10.0  # arbitrary units
G = 0.15  # gravitational constant (adjusted for visible effect)

# Time step for simulation
DT = 0.005  # seconds
TOTAL_TIME = 30  # seconds

class GravityWellSimulation:
    def __init__(self, initial_pos, initial_vel):
        """
        Initialize the simulation
        
        Args:
            initial_pos: [x, y] initial position of marble (meters)
            initial_vel: [vx, vy] initial velocity of marble (m/s)
        """
        self.heavy_ball_pos = np.array([FRAME_SIZE/2, FRAME_SIZE/2])
        self.marble_pos = np.array(initial_pos, dtype=float)
        self.marble_vel = np.array(initial_vel, dtype=float)
        
        # History for plotting trajectory
        self.trajectory = [self.marble_pos.copy()]
        self.times = [0]
        
    def gravitational_force(self):
        """Calculate gravitational force on marble"""
        # Vector from marble to heavy ball
        r_vec = self.heavy_ball_pos - self.marble_pos
        r = np.linalg.norm(r_vec)
        
        # Avoid singularity at center
        if r < HEAVY_BALL_RADIUS + MARBLE_RADIUS:
            r = HEAVY_BALL_RADIUS + MARBLE_RADIUS
            
        # F = G * M * m / r^2, but we normalize mass of marble to 1
        force_magnitude = G * HEAVY_BALL_MASS / (r ** 2)
        force_direction = r_vec / r
        
        return force_magnitude * force_direction
    
    def step(self, dt):
        """Update marble position and velocity"""
        # Calculate acceleration from gravitational force
        force = self.gravitational_force()
        acceleration = force  # marble mass = 1
        
        # Update velocity and position (Euler method)
        self.marble_vel += acceleration * dt
        self.marble_pos += self.marble_vel * dt
        
        # Check for collision with heavy ball
        r = np.linalg.norm(self.heavy_ball_pos - self.marble_pos)
        if r < HEAVY_BALL_RADIUS + MARBLE_RADIUS:
            # Simple elastic collision - reflect velocity
            normal = (self.marble_pos - self.heavy_ball_pos) / r
            self.marble_vel = self.marble_vel - 2 * np.dot(self.marble_vel, normal) * normal
            # Push marble outside collision zone
            self.marble_pos = self.heavy_ball_pos + normal * (HEAVY_BALL_RADIUS + MARBLE_RADIUS + 0.001)
        
        # Check for frame boundaries
        if self.marble_pos[0] < 0 or self.marble_pos[0] > FRAME_SIZE or \
           self.marble_pos[1] < 0 or self.marble_pos[1] > FRAME_SIZE:
            return False  # Marble left the frame
            
        self.trajectory.append(self.marble_pos.copy())
        return True
    
    def run_simulation(self, duration):
        """Run the simulation for a given duration"""
        num_steps = int(duration / DT)
        for i in range(num_steps):
            if not self.step(DT):
                print(f"Marble left the frame at t={i*DT:.2f}s")
                break
            self.times.append(i * DT)
        
        self.trajectory = np.array(self.trajectory)
        return self.trajectory

def create_gravity_well_surface():
    """Create a mesh showing the gravity well deformation"""
    x = np.linspace(0, FRAME_SIZE, 50)
    y = np.linspace(0, FRAME_SIZE, 50)
    X, Y = np.meshgrid(x, y)
    
    # Calculate "depth" of gravity well at each point
    r = np.sqrt((X - FRAME_SIZE/2)**2 + (Y - FRAME_SIZE/2)**2)
    # Avoid division by zero
    r = np.maximum(r, HEAVY_BALL_RADIUS)
    # Well depth proportional to 1/r
    Z = -0.3 * HEAVY_BALL_MASS * G / r
    
    return X, Y, Z

def plot_static_trajectory(sim):
    """Create a static plot of the complete trajectory"""
    fig = plt.figure(figsize=(12, 5))
    
    # 2D trajectory plot
    ax1 = fig.add_subplot(121)
    ax1.set_xlim(0, FRAME_SIZE)
    ax1.set_ylim(0, FRAME_SIZE)
    ax1.set_aspect('equal')
    ax1.set_xlabel('X Position (m)')
    ax1.set_ylabel('Y Position (m)')
    ax1.set_title('Marble Trajectory (Top View)')
    ax1.grid(True, alpha=0.3)
    
    # Draw heavy ball
    heavy_ball = Circle(sim.heavy_ball_pos, HEAVY_BALL_RADIUS, 
                        color='darkred', alpha=0.8, label='Heavy Ball')
    ax1.add_patch(heavy_ball)
    
    # Draw trajectory
    trajectory = np.array(sim.trajectory)
    ax1.plot(trajectory[:, 0], trajectory[:, 1], 'b-', linewidth=1, alpha=0.6, label='Trajectory')
    
    # Mark start and end positions
    ax1.plot(trajectory[0, 0], trajectory[0, 1], 'go', markersize=8, label='Start')
    ax1.plot(trajectory[-1, 0], trajectory[-1, 1], 'ro', markersize=8, label='End')
    
    ax1.legend()
    
    # 3D gravity well visualization
    ax2 = fig.add_subplot(122, projection='3d')
    X, Y, Z = create_gravity_well_surface()
    ax2.plot_surface(X, Y, Z, cmap='viridis', alpha=0.6)
    
    # Plot trajectory on the gravity well
    trajectory_z = -0.3 * HEAVY_BALL_MASS * G / np.maximum(
        np.linalg.norm(trajectory - sim.heavy_ball_pos, axis=1),
        HEAVY_BALL_RADIUS
    )
    ax2.plot(trajectory[:, 0], trajectory[:, 1], trajectory_z, 
             'r-', linewidth=2, label='Marble Path')
    
    ax2.set_xlabel('X Position (m)')
    ax2.set_ylabel('Y Position (m)')
    ax2.set_zlabel('Well Depth')
    ax2.set_title('Gravity Well (3D View)')
    
    plt.tight_layout()
    return fig

def create_animation(sim):
    """Create an animation of the marble motion"""
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.set_xlim(0, FRAME_SIZE)
    ax.set_ylim(0, FRAME_SIZE)
    ax.set_aspect('equal')
    ax.set_xlabel('X Position (m)')
    ax.set_ylabel('Y Position (m)')
    ax.set_title('Marble Rolling Around Gravity Well')
    ax.grid(True, alpha=0.3)
    
    # Draw heavy ball
    heavy_ball = Circle(sim.heavy_ball_pos, HEAVY_BALL_RADIUS, 
                        color='darkred', alpha=0.8)
    ax.add_patch(heavy_ball)
    
    # Draw marble
    marble = Circle(sim.trajectory[0], MARBLE_RADIUS*2, color='blue', alpha=0.8)
    ax.add_patch(marble)
    
    # Trajectory line
    trajectory = np.array(sim.trajectory)
    line, = ax.plot([], [], 'b-', linewidth=1, alpha=0.4)
    
    # Time text
    time_text = ax.text(0.02, 0.98, '', transform=ax.transAxes, 
                        verticalalignment='top')
    
    def init():
        line.set_data([], [])
        return line, marble, time_text
    
    def animate(frame):
        # Update marble position
        marble.center = sim.trajectory[frame]
        
        # Update trajectory line
        line.set_data(trajectory[:frame+1, 0], trajectory[:frame+1, 1])
        
        # Update time
        time_text.set_text(f'Time: {sim.times[frame]:.2f}s')
        
        return line, marble, time_text
    
    # Animate every 5th frame for smoother playback
    frames = range(0, len(sim.trajectory), 5)
    anim = FuncAnimation(fig, animate, init_func=init, frames=frames, 
                        interval=50, blit=True, repeat=True)
    
    return fig, anim

# Example simulations
def run_examples():
    """Run several example scenarios"""
    
    print("=" * 60)
    print("GRAVITY WELL SIMULATION")
    print("=" * 60)
    print(f"Frame size: {FRAME_SIZE}m x {FRAME_SIZE}m")
    print(f"Marble diameter: {MARBLE_RADIUS*2*1000}mm")
    print(f"Heavy ball radius: {HEAVY_BALL_RADIUS*100}cm")
    print()
    
    # Scenario 1: Circular-ish orbit
    print("Scenario 1: Near-circular orbit")
    print("-" * 60)
    initial_pos1 = [0.3, 0.5]  # Start to the left of center
    initial_vel1 = [0, 0.55]     # Tangential velocity (adjusted)
    
    sim1 = GravityWellSimulation(initial_pos1, initial_vel1)
    sim1.run_simulation(TOTAL_TIME)
    print(f"Total trajectory points: {len(sim1.trajectory)}")
    print(f"Simulation duration: {sim1.times[-1]:.2f}s")
    print()
    
    # Scenario 2: Elliptical orbit
    print("Scenario 2: Elliptical orbit")
    print("-" * 60)
    initial_pos2 = [0.25, 0.5]
    initial_vel2 = [0.1, 0.65]   # More elliptical (adjusted)
    
    sim2 = GravityWellSimulation(initial_pos2, initial_vel2)
    sim2.run_simulation(TOTAL_TIME)
    print(f"Total trajectory points: {len(sim2.trajectory)}")
    print(f"Simulation duration: {sim2.times[-1]:.2f}s")
    print()
    
    # Scenario 3: Spiral inward (low initial velocity)
    print("Scenario 3: Spiral trajectory")
    print("-" * 60)
    initial_pos3 = [0.35, 0.5]
    initial_vel3 = [0, 0.4]      # Low velocity - will spiral in (adjusted)
    
    sim3 = GravityWellSimulation(initial_pos3, initial_vel3)
    sim3.run_simulation(TOTAL_TIME)
    print(f"Total trajectory points: {len(sim3.trajectory)}")
    print(f"Simulation duration: {sim3.times[-1]:.2f}s")
    print()
    
    # Create plots
    print("Creating visualizations...")
    
    # Plot all three scenarios
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    scenarios = [
        (sim1, "Near-circular Orbit", axes[0]),
        (sim2, "Elliptical Orbit", axes[1]),
        (sim3, "Spiral Trajectory", axes[2])
    ]
    
    for sim, title, ax in scenarios:
        ax.set_xlim(0, FRAME_SIZE)
        ax.set_ylim(0, FRAME_SIZE)
        ax.set_aspect('equal')
        ax.set_xlabel('X Position (m)')
        ax.set_ylabel('Y Position (m)')
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        
        # Draw heavy ball
        heavy_ball = Circle(sim.heavy_ball_pos, HEAVY_BALL_RADIUS, 
                            color='darkred', alpha=0.8)
        ax.add_patch(heavy_ball)
        
        # Draw trajectory
        trajectory = np.array(sim.trajectory)
        ax.plot(trajectory[:, 0], trajectory[:, 1], 'b-', linewidth=1, alpha=0.6)
        
        # Mark start
        ax.plot(trajectory[0, 0], trajectory[0, 1], 'go', markersize=8)
        
    plt.tight_layout()
    plt.savefig('l:\\Kiroween 2026 Project\\SpecterSync\\gravity_well_trajectories.png', dpi=150)
    print("Saved: gravity_well_trajectories.png")
    plt.close()
    
    # Create detailed view of scenario 1
    fig1 = plot_static_trajectory(sim1)
    plt.savefig('l:\\Kiroween 2026 Project\\SpecterSync\\gravity_well_detailed.png', dpi=150)
    print("Saved: gravity_well_detailed.png")
    plt.close()
    
    print("\nSimulation complete! Check the generated PNG files.")
    
    return sim1, sim2, sim3

if __name__ == "__main__":
    run_examples()
