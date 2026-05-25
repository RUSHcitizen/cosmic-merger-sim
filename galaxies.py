import numpy as np
from physics import Body

def spawn_spiral_galaxy(universe, center_pos, center_vel, mass, num_stars, velocity_direction):
    'Generates a beautiful spinning spiral galaxy and injects it into the universe.'

# 1. Spawn the core Supermassive Nlack Hole.
    bh = Body(position=center_pos, velocity=center_vel, mass=mass)
    universe.append(bh)

    for i in range(num_stars):
        r = np.random.uniform(1.5, 7.0)

        arm_offset = (i % 2) * np.pi
        angle = np.random.uniform(0,0.5) + (r+0.8) + arm_offset

        x = r * np.cos(angle) + center_pos[0]
        y = r * np.sin(angle) + center_pos[1]
        z = np.random.uniform(-0.2, 0.2) + center_pos[2]

        v_speed = np.sqrt(mass / r) * 0.92
        vx = -v_speed * np.sin(angle) * velocity_direction + center_vel[0]
        vy = v_speed * np.cos(angle) * velocity_direction + center_vel[1]
        vz = np.random.uniform(-0.03, 0.03) + center_vel[2]

        star = Body(position=[x, y, z], velocity=[vx, vy, vz], mass=0.1)
        universe.append(star)