import numpy as np

# Gravitational Constant (sets the strength of gravity)
G = 1.0 

class Body:
    def __init__(self, position, velocity, mass):
        """
        Sets up a single star with its physical traits. There are many stars, 
        """
        self.position = np.array(position, dtype=float)
        self.velocity = np.array(velocity, dtype=float)
        self.acceleration = np.zeros(3, dtype=float)
        self.mass = float(mass)

    def reset_acceleration(self):
        """Clears out the old pull before calculating the new pull."""
        self.acceleration = np.zeros(3, dtype=float)

    def add_force(self, force):
        """Pushes the star based on the force applied to it."""
        self.acceleration += force / self.mass

    def update(self, dt):
        """Moves the star forward in time by one clock tick (dt)."""
        self.velocity += self.acceleration * dt
        self.position += self.velocity * dt

def calculate_gravity(body1, body2):
    """
    Calculates the gravitational pull between two stars 
    and applies it to both.
    """
    # 1. Get the direction vector between the two stars
    displacement = body2.position - body1.position
    
    # 2. Calculate the straight-line distance
    distance = np.linalg.norm(displacement)
    
    # 3. Softening factor keeps the math stable if they get too close
    softening = 0.1 
    
    # 4. Calculate how strong the gravity pull is
    force_magnitude = (G * body1.mass * body2.mass) / (distance**2 + softening**2)
    
    # 5. Create a clean direction vector
    direction = displacement / (distance + 1e-9)
    
    # 6. Create the final 3D force vector
    force_vector = force_magnitude * direction
    
    # 7. Pull both stars toward each other
    body1.add_force(force_vector)
    body2.add_force(-force_vector)