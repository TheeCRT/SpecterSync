I'll create a Python simulation of a marble rolling in a fabric gravity well, modeling the classic science museum demonstration where a heavy ball creates a depression in stretched fabric.Now let me run the simulation to generate the visualizations:The simulation ran successfully and generated the visualizations! The timeout occurred because matplotlib's `plt.show()` keeps the window open. Let me check the generated images:Perfect! Now let me create artifacts for both visualizations so you can see them:## Marble in Gravity Well Simulation Complete! 🎯

I've created a physics simulation of a 6mm marble rolling around a heavy ball in a 1m stretched fabric frame, just like the science museum demo.

### How the Marble Moves:

![Marble Trajectories](kiro-artifact://c223a473-4e0c-4fe7-a0f3-06318d824452)

The visualization shows **four different scenarios** with various initial conditions:

1. **Blue (Tangential launch)** - Marble launched sideways at medium speed → creates a partial orbit that gradually spirals inward due to friction

2. **Green (Fast orbit attempt)** - Launched with high velocity → wider circular paths that slowly decay toward the center

3. **Orange (Slow spiral)** - Gentle push → tight spiral that quickly curves toward the heavy ball

4. **Purple (Diagonal approach)** - Complex diagonal trajectory → creates a wobbling path as it navigates the well

### The Fabric Depression:

![Gravity Well Depth Map](kiro-artifact://7061f075-27ce-44e0-b78b-debfc43aaf7c)

This shows the "depth" of the fabric depression caused by the heavy ball, with all four marble paths overlaid. The darker areas represent deeper depressions where the marble experiences stronger pull toward the center.

### Physics Modeled:
- **Gravity-like force**: 1/r² attraction toward the center (like the slope of the fabric)
- **Rolling resistance**: 0.5% energy loss per timestep (realistic fabric friction)
- **Boundary collisions**: Marble bounces off frame edges with energy loss
- **6mm marble** in a **1m × 1m frame** with a **10cm heavy ball** at center

The right panel includes an animated version showing the marble's motion over time!