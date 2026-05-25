import math
import random
import numpy as np
import moderngl
import pyglet
from pyglet import gl

# ==========================================
# 1. MAC-SPECIFIC HARDWARE CONTEXT
# ==========================================
# CRITICAL FIX: Force macOS to use the modern OpenGL Core Profile to prevent black screens
config = gl.Config(major_version=3, minor_version=3, forward_compatible=True, depth_size=24, double_buffer=True)

window = pyglet.window.Window(width=1280, height=720, caption="Cosmic Merger (Fixed View)", resizable=True, config=config)
ctx = moderngl.create_context()

# Orbital Camera Tracking
cam_rot_x = 25.0
cam_rot_y = -45.0
cam_dist = 60.0
time_scale = 1.0

fps_display = pyglet.window.FPSDisplay(window=window)
hud_batch = pyglet.graphics.Batch()
info_label = pyglet.text.Label(
    "Click & Drag: Rotate View | Scroll: Zoom | 1-3: Speed | R: Reset",
    font_name="Courier New", font_size=12, color=(200, 200, 200, 200),
    x=10, y=10, batch=hud_batch
)

@window.event
def on_mouse_drag(x, y, dx, dy, buttons, modifiers):
    global cam_rot_x, cam_rot_y
    if buttons & pyglet.window.mouse.LEFT:
        cam_rot_y += dx * 0.4
        cam_rot_x -= dy * 0.4
        cam_rot_x = max(-89.9, min(89.9, cam_rot_x))

@window.event
def on_mouse_scroll(x, y, scroll_x, scroll_y):
    global cam_dist
    cam_dist -= scroll_y * 3.0
    cam_dist = max(5.0, min(250.0, cam_dist)) 

@window.event
def on_key_press(symbol, modifiers):
    global time_scale, cam_rot_x, cam_rot_y, cam_dist
    if symbol == pyglet.window.key._1: time_scale = 0.2  
    if symbol == pyglet.window.key._2: time_scale = 1.0  
    if symbol == pyglet.window.key._3: time_scale = 3.0  
    if symbol == pyglet.window.key.R:
        cam_rot_x, cam_rot_y, cam_dist = 25.0, -45.0, 60.0

# ==========================================
# 2. GENERATE GALAXIES 
# ==========================================
num_stars_per_galaxy = 1250 
G = 1.0

cores_pos = np.array([
    [-15.0, 0.0, -5.0],  
    [15.0, 0.0, 5.0]     
], dtype='f4')

cores_vel = np.array([
    [1.5, 0.0, 0.8],    
    [-1.5, 0.0, -0.8]   
], dtype='f4')

cores_mass = np.array([35000.0, 35000.0], dtype='f4')

stars_pos = []
stars_vel = []
stars_col = []

def generate_spiral_disk(core_idx, color_core, color_arm):
    center = cores_pos[core_idx]
    core_v = cores_vel[core_idx]
    mass = cores_mass[core_idx]
    
    for i in range(num_stars_per_galaxy):
        r = random.uniform(1.5, 18.0)
        angle = random.uniform(0, math.pi * 2)
        arm_offset = (i % 2) * math.pi
        angle += (r * 0.3) + arm_offset
        
        x = r * math.cos(angle)
        y = random.gauss(0.0, 0.5) * (1.0 if r < 4.0 else 0.2) 
        z = r * math.sin(angle)
        
        v_mag = math.sqrt(G * mass / r)
        vx = -v_mag * math.sin(angle) + core_v[0]
        vy = random.uniform(-0.1, 0.1) + core_v[1]
        vz = v_mag * math.cos(angle) + core_v[2]
        
        t = min(1.0, r / 15.0)
        c = [color_core[j] + (color_arm[j] - color_core[j]) * t for j in range(3)]
        
        stars_pos.append([x + center[0], y + center[1], z + center[2]])
        stars_vel.append([vx, vy, vz])
        stars_col.append(c)

generate_spiral_disk(0, [1.0, 0.9, 0.6], [1.0, 0.3, 0.0])
generate_spiral_disk(1, [0.6, 1.0, 1.0], [0.0, 0.4, 1.0])

stars_pos = np.array(stars_pos, dtype='f4')
stars_vel = np.array(stars_vel, dtype='f4')
stars_col = np.array(stars_col, dtype='f4')

# ==========================================
# 3. GPU SHADERS 
# ==========================================
prog = ctx.program(
    vertex_shader='''
        #version 330
        in vec3 in_pos;
        in vec3 in_color;
        uniform mat4 mvp;
        out vec3 v_color;
        void main() {
            gl_Position = mvp * vec4(in_pos, 1.0);
            v_color = in_color;
            // Larger base size to ensure visibility on Mac screens
            gl_PointSize = clamp(350.0 / max(gl_Position.w, 0.1), 2.0, 15.0); 
        }
    ''',
    fragment_shader='''
        #version 330
        in vec3 v_color;
        out vec4 f_color;
        void main() {
            vec2 pt = gl_PointCoord - vec2(0.5);
            float dist_sq = dot(pt, pt);
            if(dist_sq > 0.25) discard;
            float alpha = 1.0 - (dist_sq * 4.0);
            f_color = vec4(v_color * alpha, alpha * 0.85);
        }
    '''
)

vbo_pos = ctx.buffer(stars_pos.tobytes())
vbo_col = ctx.buffer(stars_col.tobytes())

vao = ctx.vertex_array(prog, [
    (vbo_pos, '3f', 'in_pos'),
    (vbo_col, '3f', 'in_color')
])

# ==========================================
# 4. LIGHTWEIGHT GRAVITY ENGINE
# ==========================================
def update_physics(dt_frame):
    global cores_pos, cores_vel, stars_pos, stars_vel
    dt = 0.005 * time_scale
    if dt == 0.0: return
    
    diff = cores_pos[1] - cores_pos[0]
    dist_sq = np.sum(diff**2) + 2.0
    force_mag = (G * cores_mass[0] * cores_mass[1]) / dist_sq
    direction = diff / np.sqrt(dist_sq)
    
    accel_0 = (direction * force_mag) / cores_mass[0]
    accel_1 = (-direction * force_mag) / cores_mass[1]
    
    cores_vel[0] += accel_0 * dt
    cores_vel[1] += accel_1 * dt
    cores_pos += cores_vel * dt
    
    accel_stars = np.zeros_like(stars_pos)
    
    for i in range(2): 
        diffs = cores_pos[i] - stars_pos
        dists_sq = np.sum(diffs**2, axis=1) + 1.5
        forces = (G * cores_mass[i]) / dists_sq
        dirs = diffs / np.sqrt(dists_sq)[:, np.newaxis]
        accel_stars += dirs * forces[:, np.newaxis]

    stars_vel += accel_stars * dt
    stars_pos += stars_vel * dt
    
    vbo_pos.write(stars_pos.tobytes())

pyglet.clock.schedule_interval(update_physics, 1/60.0)

# ==========================================
# 5. MATRIX MATH & RENDERING (FIXED)
# ==========================================
def get_matrices(width, height):
    fov = math.radians(60.0)
    aspect = width / max(1, height)
    near, far = 0.1, 1000.0
    f = 1.0 / math.tan(fov / 2.0)
    
    # Mathematical Row-Major Projection Matrix
    proj = np.array([
        [f/aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, -(far+near)/(far-near), -(2*far*near)/(far-near)],
        [0, 0, -1, 0]
    ], dtype='f4')
    
    # Mathematical View Translation (Corrected)
    view = np.identity(4, dtype='f4')
    view[2, 3] = -cam_dist 
    
    # Mathematical Rotations
    rx = math.radians(cam_rot_x)
    rot_x = np.array([
        [1, 0, 0, 0],
        [0, math.cos(rx), -math.sin(rx), 0],
        [0, math.sin(rx), math.cos(rx), 0],
        [0, 0, 0, 1]
    ], dtype='f4')
    
    ry = math.radians(cam_rot_y)
    rot_y = np.array([
        [math.cos(ry), 0, math.sin(ry), 0],
        [0, 1, 0, 0],
        [-math.sin(ry), 0, math.cos(ry), 0],
        [0, 0, 0, 1]
    ], dtype='f4')
    
    # Multiply all matrices together in row-major
    mvp = proj @ view @ rot_x @ rot_y
    
    # Convert exactly to column-major once for the GPU
    return mvp.T

@window.event
def on_draw():
    window.clear()
    ctx.clear(0.01, 0.01, 0.02, 1.0) 
    
    ctx.enable(moderngl.PROGRAM_POINT_SIZE)
    ctx.enable(moderngl.BLEND)
    ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE) 
    
    mvp = get_matrices(window.width, window.height)
    prog['mvp'].write(mvp.tobytes())
    
    vao.render(moderngl.POINTS)
    
    ctx.disable(moderngl.BLEND)
    ctx.screen.use()
    hud_batch.draw()
    fps_display.draw()

pyglet.app.run()