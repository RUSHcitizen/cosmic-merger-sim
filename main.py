import math
import random
import numpy as np
import moderngl
import pyglet

# ==========================================
# 1. WINDOW AND INTERACTIVE 3D CAMERA SETUP
# ==========================================
window = pyglet.window.Window(width=1280, height=720, caption="Cosmic Sandbox v8.2 (Interactive Build)", resizable=True)
ctx = moderngl.create_context()

cam_yaw = -45.0  
cam_pitch = 25.0 
cam_zoom = 95.0  
time_scale = 1.0
cinematic_mode = False

disruptor_active = False
disruptor_pos = np.array([0.0, 0.0, 0.0], dtype='f4')
disruptor_timer = 0.0

total_stars_spawned = 3000
stars_devoured = 0
G = 1.0

# --- HUD BATCH ENGINE ---
hud_batch = pyglet.graphics.Batch()
fps_display = pyglet.window.FPSDisplay(window=window)

# BULLETPROOF FIX: Stripped down arguments completely to prevent initialization failure
status_label = pyglet.text.Label(
    text="SYSTEM STATUS: System Initialized",
    font_name="Courier New", font_size=12, color=(0, 255, 180, 255), x=10, y=35, batch=hud_batch
)
metrics_label = pyglet.text.Label(
    text=f"Active Stars: {total_stars_spawned} | Devoured: 0",
    font_name="Courier New", font_size=11, color=(255, 160, 60, 255), x=10, y=15, batch=hud_batch
)

controls_text = (
    "INTERACTIVE PANEL\n"
    "---------------------\n"
    "[1] Freeze Engine\n"
    "[2] Normal Speed\n"
    "[3] Hyper Speed (3x)\n"
    "[4] Inject Cyan Satellite\n"
    "[5] Inject Orange Satellite\n"
    "[6] Drop Rogue Dark Core\n"
    "[7] Wipe Extra Galaxies\n"
    "[C] Toggle Cinematic Orbit\n"
    "[R] Reset Camera Angle\n"
    "[SPACE] Deploy Shockwave\n"
    "Drag Mouse: Rotate 3D Space\n"
    "Scroll View: Zoom Lens"
)
controls_label = pyglet.text.Label(
    text=controls_text, font_name="Courier New", font_size=10, color=(240, 240, 240, 200),
    x=window.width - 250, y=220, width=240, multiline=True, batch=hud_batch
)

@window.event
def on_resize(width, height):
    controls_label.x = width - 250

@window.event
def on_mouse_drag(x, y, dx, dy, buttons, modifiers):
    global cam_yaw, cam_pitch, cinematic_mode
    if buttons & pyglet.window.mouse.LEFT:
        cinematic_mode = False 
        cam_yaw += dx * 0.3
        cam_pitch -= dy * 0.3
        cam_pitch = max(-85.0, min(85.0, cam_pitch))

@window.event
def on_mouse_scroll(x, y, scroll_x, scroll_y):
    global cam_zoom
    cam_zoom -= scroll_y * 4.0
    cam_zoom = max(20.0, min(350.0, cam_zoom))

@window.event
def on_key_press(symbol, modifiers):
    global time_scale, disruptor_active, disruptor_pos, disruptor_timer, cinematic_mode, cam_yaw, cam_pitch, cam_zoom, cores_pos, cores_vel, cores_mass
    if symbol == pyglet.window.key._1: 
        time_scale = 0.0
        status_label.text = "SYSTEM STATUS: Physics Engine Frozen [PAUSED]"
    if symbol == pyglet.window.key._2: 
        time_scale = 1.0
        status_label.text = "SYSTEM STATUS: Normal Velocity Progression"
    if symbol == pyglet.window.key._3: 
        time_scale = 3.0
        status_label.text = "SYSTEM STATUS: Overclocked Hyper-Time Acceleration"
        
    if symbol == pyglet.window.key.R: 
        cam_yaw, cam_pitch, cam_zoom, cinematic_mode = -45.0, 25.0, 95.0, False
        
    if symbol == pyglet.window.key.C:
        cinematic_mode = not cinematic_mode
        
    if symbol == pyglet.window.key._4:
        inject_satellite_galaxy([0.6, 0.9, 1.0], [0.0, 0.5, 1.0]) 
    if symbol == pyglet.window.key._5:
        inject_satellite_galaxy([1.0, 0.9, 0.7], [1.0, 0.3, 0.0]) 

    if symbol == pyglet.window.key._6:
        spawn_pos = np.array([random.uniform(-10, 10), random.uniform(-5, 5), random.uniform(-10, 10)], dtype='f4')
        spawn_vel = np.array([random.uniform(-1.0, 1.0), 0.0, random.uniform(-1.0, 1.0)], dtype='f4')
        cores_pos = np.vstack([cores_pos, spawn_pos])
        cores_vel = np.vstack([cores_vel, spawn_vel])
        cores_mass = np.append(cores_mass, 60000.0) 
        status_label.text = "🚨 WARNING: Rogue Dark Core Injected!"

    if symbol == pyglet.window.key._7:
        if len(cores_pos) > 2:
            cores_pos = cores_pos[:2]
            cores_vel = cores_vel[:2]
            cores_mass = cores_mass[:2]
            status_label.text = "SYSTEM STATUS: Satellite Cores Purged"

    if symbol == pyglet.window.key.SPACE:
        disruptor_active = True
        disruptor_timer = 1.2
        disruptor_pos = np.array([random.uniform(-15, 15), random.uniform(-4, 4), random.uniform(-15, 15)], dtype='f4')

# ==========================================
# 2. SEED INITIAL CORPOSITIONS
# ==========================================
cores_pos = np.array([[-36.0, 0.0, -3.0], [36.0, 0.0, 3.0]], dtype='f4')
cores_vel = np.array([[1.8, 0.0, 0.4], [-1.8, 0.0, -0.4]], dtype='f4')
cores_mass = np.array([35000.0, 35000.0], dtype='f4')

stars_pos, stars_vel, stars_col, stars_meta = [], [], [], []

def generate_spiral_disk(core_idx, color_core, color_arm):
    center = cores_pos[core_idx]
    core_v = cores_vel[core_idx]
    mass = cores_mass[core_idx]
    for i in range(1500):
        r = random.uniform(1.8, 18.0)
        angle = random.uniform(0, math.pi * 2) + (r * 0.32) + ((i % 2) * math.pi)
        x = r * math.cos(angle)
        y = random.gauss(0.0, 0.5) * (1.0 if r < 4.0 else 0.3)
        z = r * math.sin(angle)
        
        v_mag = math.sqrt(G * mass / r)
        vx = -v_mag * math.sin(angle) + core_v[0]
        vy = random.uniform(-0.04, 0.04) + core_v[1]
        vz = v_mag * math.cos(angle) + core_v[2]
        
        t = min(1.0, r / 16.0)
        c = [color_core[j] + (color_arm[j] - color_core[j]) * t for j in range(3)]
        stars_pos.append([x + center[0], y + center[1], z + center[2]])
        stars_vel.append([vx, vy, vz])
        stars_col.append(c)
        stars_meta.append([float(core_idx), r, 1.0]) 

generate_spiral_disk(0, [1.0, 0.9, 0.8], [1.0, 0.4, 0.0])
generate_spiral_disk(1, [0.8, 1.0, 1.0], [0.0, 0.7, 1.0])

stars_pos = np.array(stars_pos, dtype='f4')
stars_vel = np.array(stars_vel, dtype='f4')
base_colors = np.array(stars_col, dtype='f4')
stars_col = np.array(stars_col, dtype='f4') 
stars_meta = np.array(stars_meta, dtype='f4')

# ==========================================
# 3. SHADERS
# ==========================================
prog = ctx.program(
    vertex_shader='''
        #version 330
        in vec3 in_pos;
        in vec3 in_color;
        uniform float aspect;
        uniform float zoom;
        uniform vec2 rotation;
        out vec3 v_color;
        void main() {
            float cy = cos(rotation.x); float sy = sin(rotation.x);
            float cp = cos(rotation.y); float sp = sin(rotation.y);
            float x1 = in_pos.x * cy - in_pos.z * sy;
            float z1 = in_pos.x * sy + in_pos.z * cy;
            float y2 = in_pos.y * cp - z1 * sp;
            float z2 = in_pos.y * sp + z1 * cp;
            float depth = z2 + zoom;
            if (depth < 0.5) depth = 0.5;
            gl_Position = vec4((x1 / aspect) / depth, y2 / depth, z2 / 1000.0, 1.0);
            v_color = in_color;
            gl_PointSize = clamp(350.0 / depth, 5.0, 16.0); 
        }
    ''',
    fragment_shader='''
        #version 330
        in vec3 v_color;
        out vec4 f_color;
        void main() {
            vec2 pt = gl_PointCoord - vec2(0.5);
            float dist = length(pt);
            if (dist > 0.5) discard;
            float alpha = (1.0 - dist * 2.0) * 0.9;
            f_color = vec4(v_color * 1.5, alpha); 
        }
    '''
)

vbo_pos = ctx.buffer(stars_pos.tobytes())
vbo_col = ctx.buffer(stars_col.tobytes())
vao = ctx.vertex_array(prog, [(vbo_pos, '3f', 'in_pos'), (vbo_col, '3f', 'in_color')])

# ==========================================
# 4. DYNAMIC MULTI-GALAXY INJECTION ENGINE
# ==========================================
def inject_satellite_galaxy(color_core, color_arm):
    global stars_pos, stars_vel, stars_col, stars_meta, base_colors, total_stars_spawned, vbo_pos, vbo_col, vao, cores_pos, cores_vel, cores_mass
    
    spawn_pos = np.array([random.uniform(-45, 45), random.uniform(-8, 8), random.uniform(-45, 45)], dtype='f4')
    spawn_vel = np.array([random.uniform(-1.6, 1.6), random.uniform(-0.4, 0.4), random.uniform(-1.6, 1.6)], dtype='f4')
    
    new_core_idx = len(cores_pos)
    cores_pos = np.vstack([cores_pos, spawn_pos])
    cores_vel = np.vstack([cores_vel, spawn_vel])
    cores_mass = np.append(cores_mass, 9000.0) 
    
    sat_stars = 400
    new_pos, new_vel, new_col, new_meta = [], [], [], []
    
    for i in range(sat_stars):
        r = random.uniform(1.0, 7.0)
        angle = random.uniform(0, math.pi * 2) + (r * 0.4)
        x = r * math.cos(angle)
        y = random.gauss(0.0, 0.3)
        z = r * math.sin(angle)
        
        v_mag = math.sqrt(G * 9000.0 / r)
        vx = -v_mag * math.sin(angle) + spawn_vel[0]
        vy = random.uniform(-0.02, 0.02) + spawn_vel[1]
        vz = v_mag * math.cos(angle) + spawn_vel[2]
        
        c = [color_core[j] + (color_arm[j] - color_core[j]) * (r / 7.0) for j in range(3)]
        new_pos.append([x + spawn_pos[0], y + spawn_pos[1], z + spawn_pos[2]])
        new_vel.append([vx, vy, vz])
        new_col.append(c)
        new_meta.append([float(new_core_idx), r, 1.0])
        
    stars_pos = np.vstack([stars_pos, np.array(new_pos, dtype='f4')])
    stars_vel = np.vstack([stars_vel, np.array(new_vel, dtype='f4')])
    stars_col = np.vstack([stars_col, np.array(new_col, dtype='f4')])
    base_colors = np.vstack([base_colors, np.array(new_col, dtype='f4')])
    stars_meta = np.vstack([stars_meta, np.array(new_meta, dtype='f4')])
    
    total_stars_spawned += sat_stars
    status_label.text = f"🪐 INJECTED: Satellite System Core #{new_core_idx}"
    
    vbo_pos = ctx.buffer(stars_pos.tobytes())
    vbo_col = ctx.buffer(stars_col.tobytes())
    vao = ctx.vertex_array(prog, [(vbo_pos, '3f', 'in_pos'), (vbo_col, '3f', 'in_color')])

# ==========================================
# 5. N-BODY CORE GRAVITY & INTERACTION LOGIC
# ==========================================
def update_physics(dt_frame):
    global cores_pos, cores_vel, cores_mass, stars_pos, stars_vel, stars_col, stars_meta, disruptor_active, disruptor_timer, stars_devoured
    dt = 0.005 * time_scale
    if dt == 0.0: return
    
    if disruptor_active:
        disruptor_timer -= dt
        if disruptor_timer <= 0.0: disruptor_active = False

    num_cores = len(cores_pos)
    core_accel = np.zeros_like(cores_pos)
    
    for i in range(num_cores):
        if cores_mass[i] <= 0: continue
        for j in range(num_cores):
            if i == j or cores_mass[j] <= 0: continue
            diff = cores_pos[j] - cores_pos[i]
            dist = math.sqrt(sum(diff**2))
            
            if dist < 2.8:
                cores_pos[i] = (cores_pos[i] * cores_mass[i] + cores_pos[j] * cores_mass[j]) / (cores_mass[i] + cores_mass[j])
                cores_vel[i] = (cores_vel[i] * cores_mass[i] + cores_vel[j] * cores_mass[j]) / (cores_mass[i] + cores_mass[j])
                cores_mass[i] += cores_mass[j]
                cores_mass[j] = 0.0 
                status_label.text = f"🚨 COLLAPSE: Cores fused!"
                continue
                
            dist_sq = dist**2 + 3.0
            core_accel[i] += (diff / dist) * ((G * cores_mass[j]) / dist_sq)
            
    for i in range(num_cores):
        if cores_mass[i] > 0:
            cores_vel[i] += core_accel[i] * dt
            cores_pos[i] += cores_vel[i] * dt

    accel_stars = np.zeros_like(stars_pos)
    for i in range(num_cores):
        if cores_mass[i] <= 0: continue
        diffs = cores_pos[i] - stars_pos
        dists_sq = np.sum(diffs**2, axis=1) + 2.5
        forces = (G * cores_mass[i]) / dists_sq
        dirs = diffs / np.sqrt(dists_sq)[:, np.newaxis]
        accel_stars += dirs * forces[:, np.newaxis]
        
    if disruptor_active:
        diffs_disp = disruptor_pos - stars_pos
        dists_sq_disp = np.sum(diffs_disp**2, axis=1) + 1.5
        accel_stars += (diffs_disp / np.sqrt(dists_sq_disp)[:, np.newaxis]) * (-65000.0 / dists_sq_disp)[:, np.newaxis]

    alive_mask = stars_meta[:, 2] == 1.0
    stars_vel[alive_mask] += accel_stars[alive_mask] * dt
    stars_pos[alive_mask] += stars_vel[alive_mask] * dt
    
    for i in range(num_cores):
        if cores_mass[i] <= 0: continue
        c_dists = np.sqrt(np.sum((stars_pos - cores_pos[i])**2, axis=1))
        eaten_mask = (c_dists < 0.8) & alive_mask
        if np.any(eaten_mask):
            stars_meta[eaten_mask, 2] = 0.0
            stars_devoured += np.sum(eaten_mask)
            cores_mass[i] += np.sum(eaten_mask) * 45.0
            stars_pos[eaten_mask] = [0.0, 0.0, 0.0]
            stars_col[eaten_mask] = [0.0, 0.0, 0.0]

    prime_idx = np.argmax(cores_mass)
    current_dists = np.sqrt(np.sum((stars_pos - cores_pos[prime_idx])**2, axis=1))
    degradation = np.clip((current_dists - stars_meta[:, 1]) / 18.0, 0.0, 1.0)[:, np.newaxis]
    purple_bleed = np.array([0.7, 0.2, 0.9], dtype='f4')
    
    stars_col[alive_mask] = base_colors[alive_mask] * (1.0 - degradation[alive_mask] * 0.7) + purple_bleed * (degradation[alive_mask] * 0.7)
    stars_col[(current_dists < 3.2) & (current_dists >= 0.8) & alive_mask] = [1.0, 1.0, 1.0] 
    
    metrics_label.text = f"Active Stars: {total_stars_spawned - stars_devoured} | Devoured: {stars_devoured} | Dominant Mass: {cores_mass[prime_idx]:.0f}"
    vbo_pos.write(stars_pos.tobytes())
    vbo_col.write(stars_col.tobytes())

# ==========================================
# 6. ENGINE CONTROLLER EXECUTION
# ==========================================
def frame_tick(dt):
    global cam_yaw
    if cinematic_mode:
        cam_yaw += 0.15 
    update_physics(dt)

pyglet.clock.schedule_interval(frame_tick, 1/60.0)

@window.event
def on_draw():
    window.clear()
    ctx.clear(0.005, 0.005, 0.012, 1.0)
    
    ctx.enable(moderngl.PROGRAM_POINT_SIZE)
    ctx.enable(moderngl.BLEND)
    ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE)
    
    prog['aspect'].write(np.array(window.width / max(1, window.height), dtype='f4').tobytes())
    prog['zoom'].write(np.array(cam_zoom, dtype='f4').tobytes())
    prog['rotation'].write(np.array([math.radians(cam_yaw), math.radians(cam_pitch)], dtype='f4').tobytes())
    
    vao.render(moderngl.POINTS)
    
    ctx.disable(moderngl.BLEND)
    ctx.screen.use()
    hud_batch.draw()
    fps_display.draw()

pyglet.app.run()