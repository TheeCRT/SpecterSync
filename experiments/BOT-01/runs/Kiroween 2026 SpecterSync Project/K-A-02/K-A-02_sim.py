"""
Marble rolling in a fabric gravity well simulation
Simulates a 6mm marble rolling around a heavy ball creating a depression
in a 1m x 1m stretched fabric frame.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Circle

# Physical parameters
FRAME_SIZE = 1.0  # meters
MARBLE_RADIUS = 0.003  # 6mm marble = 0.006m diameter = 0.003m radius
HEAVY_BALL_RADIUS = 0.05  # 10cm diameter central ball
HEAVY_BALL_MASS = 10.0  # kg (creates significant depression)

# Simulation parameters
DT = 0.01  # time step in seconds
GRAVITY_STRENGTH = 2.0  # effective gravity strength for the fabric well
DAMPING = 0.995  # energy loss per step (fabric friction/rolling resistance)

class GravityWell:
    """Simulates the fabric depression as an effective potential well"""
    
    def __init__(self, center, mass, strength):
        self.center = np.array(center)
        self.mass = mass
        self.strength = strength
    
    def get_force(self, position):
        """Calculate force at position due to fabric depression"""
        # Vector from position to center
        r_vec = self.center - position
        r_dist = np.linalg.norm(r_vec)
        
        # Avoid singularity at center
        if r_dist < HEAVY_BALL_RADIUS:
            return np.array([0.0, 0.0])
        
        # Force proportional to 1/r (like gravity, but modeling fabric slope)
        force_magnitude = self.strength * self.mass / (r_dist ** 2)
        force_direction = r_vec / r_dist
        
        return force_magnitude * force_direction

class Marble:
    """Represents the rolling marble"""
    
    def __init__(self, position, velocity):
        self.position = np.array(position, dtype=float)
        self.velocity = np.array(velocity, dtype=float)
        self.trajectory = [self.position.copy()]
    
    def update(self, force, dt):
        """Update marble position and velocity using forces"""
        # Simple Euler integration with damping
        acceleration = force  # assuming unit mass for marble
        self.velocity += acceleration * dt
        self.velocity *= DAMPING  # apply friction/rolling resistance
        self.position += self.velocity * dt
        
        # Boundary check - marble stays in frame
        half_frame = FRAME_SIZE / 2
        if abs(self.position[0]) > half_frame:
            self.position[0] = np.sign(self.position[0]) * half_frame
            self.velocity[0] *= -0.5  # bounce with energy loss
        if abs(self.position[1]) > half_frame:
            self.position[1] = np.sign(self.position[1]) * half_frame
            self.velocity[1] *= -0.5
        
        self.trajectory.append(self.position.copy())

def run_simulation(initial_position, initial_velocity, duration=10.0):
    """Run the marble simulation"""
    
    # Create gravity well at center
    well = GravityWell(center=[0, 0], mass=HEAVY_BALL_MASS, strength=GRAVITY_STRENGTH)
    
    # Create marble
    marble = Marble(position=initial_position, velocity=initial_velocity)
    
    # Simulation loop
    num_steps = int(duration / DT)
    for _ in range(num_steps):
        force = well.get_force(marble.position)
        marble.update(force, DT)
    
    return marble.trajectory

def create_visualization():
    """Create animated visualization of marble trajectories"""
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # --- Left plot: Multiple trajectories ---
    ax1.set_xlim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax1.set_ylim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax1.set_aspect('equal')
    ax1.set_xlabel('X position (m)')
    ax1.set_ylabel('Y position (m)')
    ax1.set_title('Marble Trajectories in Gravity Well\n(1m frame, 6mm marble)')
    ax1.grid(True, alpha=0.3)
    
    # Draw frame boundary
    frame_patch = plt.Rectangle((-FRAME_SIZE/2, -FRAME_SIZE/2), FRAME_SIZE, FRAME_SIZE,
                                fill=False, edgecolor='black', linewidth=2)
    ax1.add_patch(frame_patch)
    
    # Draw heavy ball at center
    heavy_ball = Circle((0, 0), HEAVY_BALL_RADIUS, color='darkred', 
                        alpha=0.7, label='Heavy ball (10cm)')
    ax1.add_patch(heavy_ball)
    
    # Test different initial conditions
    scenarios = [
        {'pos': [0.4, 0.0], 'vel': [0.0, 0.8], 'color': 'blue', 'label': 'Tangential launch'},
        {'pos': [0.45, 0.0], 'vel': [0.0, 1.2], 'color': 'green', 'label': 'Fast orbit attempt'},
        {'pos': [0.3, 0.0], 'vel': [0.0, 0.4], 'color': 'orange', 'label': 'Slow spiral'},
        {'pos': [-0.4, 0.2], 'vel': [0.5, -0.5], 'color': 'purple', 'label': 'Diagonal approach'},
    ]
    
    all_trajectories = []
    for scenario in scenarios:
        trajectory = run_simulation(scenario['pos'], scenario['vel'], duration=15.0)
        trajectory_array = np.array(trajectory)
        ax1.plot(trajectory_array[:, 0], trajectory_array[:, 1], 
                color=scenario['color'], alpha=0.6, linewidth=1.5, label=scenario['label'])
        all_trajectories.append(trajectory_array)
    
    ax1.legend(loc='upper right', fontsize=8)
    
    # --- Right plot: Single trajectory with animation ---
    ax2.set_xlim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax2.set_ylim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax2.set_aspect('equal')
    ax2.set_xlabel('X position (m)')
    ax2.set_ylabel('Y position (m)')
    ax2.set_title('Animated Marble Motion')
    ax2.grid(True, alpha=0.3)
    
    # Draw frame and heavy ball
    frame_patch2 = plt.Rectangle((-FRAME_SIZE/2, -FRAME_SIZE/2), FRAME_SIZE, FRAME_SIZE,
                                 fill=False, edgecolor='black', linewidth=2)
    ax2.add_patch(frame_patch2)
    heavy_ball2 = Circle((0, 0), HEAVY_BALL_RADIUS, color='darkred', alpha=0.7)
    ax2.add_patch(heavy_ball2)
    
    # Use first scenario for animation
    anim_trajectory = all_trajectories[0]
    trail, = ax2.plot([], [], 'b-', alpha=0.4, linewidth=1)
    marble_patch = Circle((0, 0), MARBLE_RADIUS*15, color='blue', zorder=10)  # Scaled up for visibility
    ax2.add_patch(marble_patch)
    
    time_text = ax2.text(0.02, 0.98, '', transform=ax2.transAxes, 
                         verticalalignment='top', fontsize=10,
                         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    def init():
        trail.set_data([], [])
        marble_patch.center = (anim_trajectory[0, 0], anim_trajectory[0, 1])
        time_text.set_text('t = 0.00 s')
        return trail, marble_patch, time_text
    
    def animate(frame):
        # Show every 5th frame for smoother animation
        idx = min(frame * 5, len(anim_trajectory) - 1)
        trail.set_data(anim_trajectory[:idx, 0], anim_trajectory[:idx, 1])
        marble_patch.center = (anim_trajectory[idx, 0], anim_trajectory[idx, 1])
        time_text.set_text(f't = {idx * DT:.2f} s')
        return trail, marble_patch, time_text
    
    anim = FuncAnimation(fig, animate, init_func=init,
                        frames=len(anim_trajectory)//5, interval=20, blit=True)
    
    plt.tight_layout()
    plt.savefig('marble_gravity_well_trajectories.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: marble_gravity_well_trajectories.png")
    
    # --- Create depth profile visualization ---
    fig2, ax3 = plt.subplots(figsize=(10, 6))
    
    # Create 2D grid for potential well visualization
    x = np.linspace(-FRAME_SIZE/2, FRAME_SIZE/2, 100)
    y = np.linspace(-FRAME_SIZE/2, FRAME_SIZE/2, 100)
    X, Y = np.meshgrid(x, y)
    
    # Calculate "depth" of fabric depression
    R = np.sqrt(X**2 + Y**2)
    R = np.maximum(R, HEAVY_BALL_RADIUS)  # Avoid singularity
    Z = -GRAVITY_STRENGTH * HEAVY_BALL_MASS / R  # Negative because it's a depression
    
    # Create contour plot
    contour = ax3.contourf(X, Y, Z, levels=20, cmap='viridis_r')
    ax3.contour(X, Y, Z, levels=10, colors='white', alpha=0.3, linewidths=0.5)
    plt.colorbar(contour, ax=ax3, label='Effective potential depth')
    
    # Overlay trajectories
    for i, (scenario, traj) in enumerate(zip(scenarios, all_trajectories)):
        ax3.plot(traj[:, 0], traj[:, 1], 
                color=scenario['color'], linewidth=2, alpha=0.8)
    
    # Draw heavy ball
    heavy_ball3 = Circle((0, 0), HEAVY_BALL_RADIUS, color='red', 
                        edgecolor='white', linewidth=2, zorder=10)
    ax3.add_patch(heavy_ball3)
    
    ax3.set_xlim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax3.set_ylim(-FRAME_SIZE/2, FRAME_SIZE/2)
    ax3.set_aspect('equal')
    ax3.set_xlabel('X position (m)')
    ax3.set_ylabel('Y position (m)')
    ax3.set_title('Fabric Depression (Potential Well) with Marble Trajectories')
    ax3.grid(True, alpha=0.3, color='white')
    
    plt.tight_layout()
    plt.savefig('marble_gravity_well_depth.png', dpi=150, bbox_inches='tight')
    print("✓ Saved: marble_gravity_well_depth.png")
    
    plt.show()

if __name__ == "__main__":
    print("=" * 60)
    print("Marble in Gravity Well Simulation")
    print("=" * 60)
    print(f"Frame size: {FRAME_SIZE} m x {FRAME_SIZE} m")
    print(f"Marble diameter: {MARBLE_RADIUS * 2 * 1000} mm")
    print(f"Heavy ball diameter: {HEAVY_BALL_RADIUS * 2 * 100} cm")
    print(f"Time step: {DT} s")
    print(f"Damping factor: {DAMPING} (models rolling resistance)")
    print("=" * 60)
    print("\nRunning simulation...")
    
    create_visualization()
    
    print("\nSimulation complete!")
    print("\nPhysics Notes:")
    print("- The marble experiences force toward the center (1/r² law)")
    print("- Damping simulates rolling friction on fabric")
    print("- Different initial velocities create spirals, orbits, or capture")
    print("- Blue trajectory: tangential launch → partial orbit then spiral")
    print("- Green trajectory: fast launch → wider orbit with gradual decay")
    print("- Orange trajectory: slow launch → tight spiral inward")
    print("- Purple trajectory: diagonal approach → complex wobbling path")
