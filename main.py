from ursina import *
from direct.actor.Actor import Actor
import random
import json
import os
import sys
import math

# =========================================================
# INDIAN CITY RUSH - PROFESSIONAL SUBWAY SURFERS 3D RUNNER
# =========================================================

def detect_mobile_platform():
    env_force = os.environ.get("ICR_FORCE_MOBILE", "").strip().lower()
    if env_force in ("1", "true", "yes", "on"):
        return True
    if env_force in ("0", "false", "no", "off"):
        return False
    if "--mobile" in sys.argv:
        return True
    if os.environ.get("ANDROID_ARGUMENT") or "android" in sys.platform.lower():
        return True
    return False

IS_MOBILE = detect_mobile_platform()

app = Ursina()
window.title = "Indian City Rush"
window.color = color.rgb(135, 206, 235)  # Sky Blue Background
if IS_MOBILE:
    # Default 9:16 portrait preview on desktop when simulated; adapts to actual device screen on Android
    if os.environ.get("ICR_PORTRAIT_SIZE", "1") == "1" and not os.environ.get("ANDROID_ARGUMENT"):
        window.size = (450, 800)
else:
    window.size = (1280, 720)

# ------------------------- SAVE SYSTEM --------------------
APP_SAVE_DIR_NAME = "IndianCityRush"
SAVE_FILE_NAME = "save_data.json"

def _get_android_save_dir():
    for env_key in ("ANDROID_PRIVATE", "PYTHON_ANDROID_HOME", "ANDROID_APP_PATH"):
        base = os.environ.get(env_key, "").strip()
        if base:
            return os.path.join(base, "files", APP_SAVE_DIR_NAME)

    try:
        from android.storage import app_storage_path  # type: ignore
        storage_root = app_storage_path()
        if storage_root:
            return os.path.join(storage_root, "files", APP_SAVE_DIR_NAME)
    except Exception:
        pass

    ext_storage = os.environ.get("EXTERNAL_STORAGE", "").strip()
    if ext_storage:
        return os.path.join(ext_storage, "Android", "data", "com.indiancityrush.game", "files", APP_SAVE_DIR_NAME)

    return None

def _get_candidate_save_dirs():
    dirs = []
    is_android = bool(os.environ.get("ANDROID_ARGUMENT") or "android" in sys.platform.lower())

    if is_android:
        android_dir = _get_android_save_dir()
        if android_dir:
            dirs.append(android_dir)
    elif os.name == "nt" or sys.platform.startswith("win"):
        local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
        if local_app_data:
            dirs.append(os.path.join(local_app_data, APP_SAVE_DIR_NAME))
        user_home = os.path.expanduser("~")
        if user_home and user_home != "~":
            dirs.append(os.path.join(user_home, "AppData", "Local", APP_SAVE_DIR_NAME))
            dirs.append(os.path.join(user_home, f".{APP_SAVE_DIR_NAME.lower()}"))
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME", "").strip()
        if xdg_data:
            dirs.append(os.path.join(xdg_data, APP_SAVE_DIR_NAME))
        user_home = os.path.expanduser("~")
        if user_home and user_home != "~":
            dirs.append(os.path.join(user_home, ".local", "share", APP_SAVE_DIR_NAME))

    # Deduplicate while preserving priority order
    unique_dirs = []
    for d in dirs:
        norm = os.path.normpath(d)
        if norm not in unique_dirs:
            unique_dirs.append(norm)
    return unique_dirs

def get_save_file_path():
    for directory in _get_candidate_save_dirs():
        try:
            os.makedirs(directory, exist_ok=True)
            candidate = os.path.join(directory, SAVE_FILE_NAME)
            # Verify write access if file does not exist yet
            if not os.path.exists(candidate):
                with open(candidate, "a", encoding="utf-8"):
                    pass
            return candidate
        except Exception:
            continue
    return os.path.abspath(SAVE_FILE_NAME)

SAVE_FILE = get_save_file_path()

def _default_save_data():
    return {"best_score": 0, "best_distance": 0, "lifetime_coins": 0}

def load_game_data():
    path = SAVE_FILE
    if not path or not os.path.exists(path):
        return _default_save_data()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return _default_save_data()
        return {
            "best_score": max(0, int(raw.get("best_score", 0) or 0)),
            "best_distance": max(0, int(raw.get("best_distance", 0) or 0)),
            "lifetime_coins": max(0, int(raw.get("lifetime_coins", 0) or 0)),
        }
    except Exception:
        return _default_save_data()

def save_game_data():
    global SAVE_FILE
    data = {
        "best_score": max(0, int(best_score)),
        "best_distance": max(0, int(best_distance)),
        "lifetime_coins": max(0, int(lifetime_coins)),
    }
    target_path = SAVE_FILE or get_save_file_path()
    try:
        parent_dir = os.path.dirname(target_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        with open(target_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        SAVE_FILE = target_path
    except Exception:
        fallback_path = get_save_file_path()
        try:
            with open(fallback_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            SAVE_FILE = fallback_path
        except Exception:
            pass

saved_data = load_game_data()
best_score = saved_data.get("best_score", 0)
best_distance = saved_data.get("best_distance", 0)
lifetime_coins = saved_data.get("lifetime_coins", 0)

# ------------------------- HIGH SPEED GAME CONFIG ---------
INITIAL_WORLD_SPEED = 20.0
MAX_WORLD_SPEED = 42.0
world_speed = INITIAL_WORLD_SPEED
PLAYER_MOVE_TIME = 0.08  # Snappy, ultra-responsive lane switching
LANES = [-4, 0, 4]
ROAD_HALF_WIDTH = 6.0
COIN_MAX_ROAD_X = 5.4
current_lane = 1

# Power-Up Durations (seconds)
MAGNET_DURATION = 10.0
MULTIPLIER_DURATION = 10.0
SHIELD_DURATION = 8.0

# Power-Up Spawn Spacing (world units)
POWERUP_MIN_GAP = 140.0
POWERUP_MAX_GAP = 220.0

# Magnet & Scoring Tuning
MAGNET_ATTRACT_RADIUS = 16.0
COIN_BASE_POINTS = 10
COIN_MULTIPLIER_FACTOR = 2

# Coin & Trail Tuning Settings
NUM_COIN_POOL = 120 if IS_MOBILE else 140
COIN_TRAIL_MIN_LEN = 4
COIN_TRAIL_MAX_LEN = 7
COIN_SPACING_Z = 2.35
COIN_BASE_Y = 0.72
COIN_JUMP_ARC_HEIGHT = 1.05
COIN_TRAIL_SPAWN_CHANCE = 1.0
COIN_SCALE = (0.72, 0.18, 0.72)
COIN_COLOR = color.rgb(255, 215, 0)
COIN_COLLECT_RX = 1.45
COIN_COLLECT_RY = 2.1
COIN_COLLECT_RZ = 1.95

# Obstacle Label Toggle
SHOW_OBSTACLE_LABELS = True

# High Speed Jump & Gravity Settings
JUMP_FORCE = 11.5
GRAVITY = 32.0
jump_velocity = 0.0
is_jumping = False
GROUND_Y = 0.0

# Slide Settings
is_sliding = False
slide_timer = 0.0
SLIDE_DURATION = 0.5

# Touch / Swipe Config
SWIPE_THRESHOLD = 0.065
touch_active = False
touch_start_pos = None
swipe_triggered_this_touch = False
touch_started_on_ui = False
show_touch_buttons = IS_MOBILE

# Game States: "MENU", "PLAYING", "PAUSED", "RESUME_COUNTDOWN", "GAME_OVER"
game_state = "MENU"
RESUME_COUNTDOWN_TOTAL = 4.0  # "3", "2", "1", "GO!" (~1s each)
resume_countdown_timer = 0.0
resume_countdown_last_display = None

distance = 0.0
coin_score = 0
coin_points_earned = 0
run_score = 0

# Power-up Timers & Protection State
magnet_timer = 0.0
multiplier_timer = 0.0
shield_active = False
shield_timer = 0.0

moving_objects = []
road_segments = []
ground_segments = []
obstacles = []
obstacle_rows = []
coins = []
powerups = []

# Anti-Repetition & Dynamic Spawning Trackers
recent_patterns = []
recent_coin_patterns = []
recent_powerup_types = []
last_safe_lane = 1
next_powerup_spawn_distance = random.uniform(POWERUP_MIN_GAP, POWERUP_MAX_GAP)
pending_powerup_spawn = False

# ------------------------- CAMERA -------------------------
PC_CAMERA_POS = (0, 4.8, -8.5)
PC_CAMERA_ROT = (18, 0, 0)
PC_CAMERA_FOV = 70

MOBILE_PORTRAIT_CAMERA_POS = (0, 5.2, -9.8)
MOBILE_PORTRAIT_CAMERA_ROT = (18, 0, 0)
MOBILE_PORTRAIT_CAMERA_FOV = 78

camera.position = PC_CAMERA_POS
camera.rotation = PC_CAMERA_ROT
camera.fov = PC_CAMERA_FOV

def update_camera_for_screen():
    ar = getattr(window, "aspect_ratio", 1.6)
    if IS_MOBILE or ar < 0.85:
        camera.position = MOBILE_PORTRAIT_CAMERA_POS
        camera.rotation = MOBILE_PORTRAIT_CAMERA_ROT
        camera.fov = MOBILE_PORTRAIT_CAMERA_FOV
    else:
        camera.position = PC_CAMERA_POS
        camera.rotation = PC_CAMERA_ROT
        camera.fov = PC_CAMERA_FOV

# ------------------------- LIGHTING & SKY -----------------
DirectionalLight().look_at(Vec3(1, -1, -1))
AmbientLight(color=color.rgb(165, 165, 165))
Sky()

world = Entity()

# ------------------------- ENVIRONMENT (GLB MODELS & TEXTURES) ---
for z in [20, 120]:
    ground = Entity(parent=world, model="plane", position=(0, -0.2, z), scale=(100, 1, 100), color=color.green)
    ground_segments.append(ground)

for z in [20, 120]:
    road = Entity(
        parent=world,
        model="cube",
        position=(0, 0, z),
        scale=(ROAD_HALF_WIDTH * 2, 0.2, 100),
        texture="assets/textures/road_texture.jpg",
        texture_scale=(1, 10),
        color=color.white
    )
    road_segments.append(road)
    for lx in (-0.47, 0.47):
        Entity(parent=road, model="cube", position=(lx, 0.6, 0), scale=(0.015, 0.2, 1), color=color.yellow)

# Lane divider markings aligned between LANES = [-4, 0, 4] at x = -2 and x = +2
for z in range(-20, 76, 8):
    for x in (-2.0, 2.0):
        marking = Entity(parent=world, model="cube", position=(x, 0.12, z), scale=(0.14, 0.04, 4), color=color.white)
        marking.fixed_x = x
        moving_objects.append(marking)

# Buildings GLB Models
for z in range(-5, 85, 20):
    lb = Entity(parent=world, model="assets/models/buildings/building.glb", position=(-12, 0, z), scale=2, rotation_y=0)
    lb.fixed_x = -12
    rb = Entity(parent=world, model="assets/models/buildings/building.glb", position=(12, 0, z), scale=2, rotation_y=180)
    rb.fixed_x = 12
    moving_objects.extend([lb, rb])

# Trees GLB Models
for z in range(-5, 85, 12):
    lt = Entity(parent=world, model="assets/models/trees/maple-light_fixed.glb", position=(-8.5, 0, z), scale=0.45)
    lt.fixed_x = -8.5
    rt = Entity(parent=world, model="assets/models/trees/maple-light_fixed.glb", position=(8.5, 0, z + 6), scale=0.45)
    rt.fixed_x = 8.5
    moving_objects.extend([lt, rt])

# Streetlights grouped as single entities
for z in range(-5, 85, 24):
    l_light = Entity(parent=world, position=(-6.8, 0, z))
    Entity(parent=l_light, model="cube", position=(0, 2.5, 0), scale=(0.12, 5, 0.12), color=color.dark_gray)
    Entity(parent=l_light, model="cube", position=(0.5, 5.0, 0), scale=(1.1, 0.12, 0.12), color=color.dark_gray)
    Entity(parent=l_light, model="cube", position=(1.0, 4.85, 0), scale=(0.5, 0.18, 0.35), color=color.yellow)
    l_light.fixed_x = -6.8

    r_light = Entity(parent=world, position=(6.8, 0, z + 12))
    Entity(parent=r_light, model="cube", position=(0, 2.5, 0), scale=(0.12, 5, 0.12), color=color.dark_gray)
    Entity(parent=r_light, model="cube", position=(-0.5, 5.0, 0), scale=(1.1, 0.12, 0.12), color=color.dark_gray)
    Entity(parent=r_light, model="cube", position=(-1.0, 4.85, 0), scale=(0.5, 0.18, 0.35), color=color.yellow)
    r_light.fixed_x = 6.8

    moving_objects.extend([l_light, r_light])

def create_traffic_signal(x, z):
    sig = Entity(parent=world, position=(x, 0, z))
    Entity(parent=sig, model="cube", position=(0, 2.2, 0), scale=(0.15, 4.4, 0.15), color=color.dark_gray)
    Entity(parent=sig, model="cube", position=(0, 4.5, 0), scale=(0.65, 1.8, 0.4), color=color.black)
    Entity(parent=sig, model="sphere", position=(0, 5.05, -0.22), scale=0.35, color=color.red)
    Entity(parent=sig, model="sphere", position=(0, 4.5, -0.22), scale=0.35, color=color.yellow)
    Entity(parent=sig, model="sphere", position=(0, 3.95, -0.22), scale=0.35, color=color.green)
    sig.fixed_x = x
    moving_objects.append(sig)

create_traffic_signal(-6.5, 25)
create_traffic_signal(6.5, 50)

def create_road_sign(x, z, s_text):
    sign = Entity(parent=world, position=(x, 0, z))
    Entity(parent=sign, model="cube", position=(0, 1.5, 0), scale=(0.12, 3, 0.12), color=color.dark_gray)
    board = Entity(parent=sign, model="cube", position=(0, 3.1, 0), scale=(1.8, 1.1, 0.12), color=color.white)
    Text(text=s_text, parent=board, position=(0, 0, -0.07), rotation=(0, 180, 0), scale=2, origin=(0, 0), color=color.black)
    sign.fixed_x = x
    moving_objects.append(sign)

create_road_sign(-6.8, 10, "SLOW")
create_road_sign(6.8, 35, "GO")

# --------------------------- PLAYER (ACTOR MODEL) ---------
player = Entity(position=(0, GROUND_Y, 0), rotation_y=180)
player_actor = Actor("assets/models/player/running_character_inplace.glb")
player_actor.reparent_to(player)
player_actor.setPos(0, 0, 0)
player_actor.setH(0)
player_actor.setScale(0.75)

# Protective Shield dome surrounding the player while active
shield_entity = Entity(
    parent=player,
    model="sphere",
    position=(0, 0.95, 0),
    scale=(1.75, 2.05, 1.75),
    color=color.rgba(40/255, 160/255, 255/255, 78/255),
    enabled=False
)
Entity(
    parent=shield_entity,
    model="sphere",
    position=(0, 0, 0),
    scale=(1.04, 1.04, 1.04),
    color=color.rgba(165/255, 230/255, 255/255, 44/255)
)

animations = list(player_actor.getAnimNames())
def choose_animation(names, keywords):
    valid = [n for n in names if not any(w in n.lower() for w in ("t-pose", "bind", "rest"))]
    matched = [n for n in valid if any(w in n.lower() for w in keywords)]
    return matched[0] if matched else (valid[0] if valid else None)

selected_run = choose_animation(animations, ("run", "running", "jog"))
animation_started = False

def play_running_animation():
    global animation_started
    if not selected_run:
        animation_started = True
        return
    player_actor.stop()
    player_actor.loop(selected_run, restart=True)
    animation_started = True

def stop_running_animation():
    global animation_started
    player_actor.stop()
    animation_started = False

def set_idle_pose():
    player_actor.stop()
    animation_started = False

set_idle_pose()

# ----------------------- VEHICLES & OBSTACLES -------------
car_colors = [color.red, color.azure, color.orange, color.white, color.yellow, color.gray]
OBSTACLE_TYPES = ["car", "bike", "low_barrier"]

# Compact, lane-fitted visual & collision hitbox metadata (label, color, label_y, hit_rx, hit_rz)
OBSTACLE_META = {
    "car": ("CAR", color.rgb(255, 190, 120), 1.48, 0.85, 1.10),
    "bike": ("BIKE", color.rgb(255, 150, 150), 1.25, 0.58, 0.65),
    "low_barrier": ("SLIDE", color.rgb(255, 235, 90), 1.62, 0.85, 0.75),
    "normal_barrier": ("BARRIER", color.rgb(255, 120, 120), 1.62, 0.85, 0.75),
}

def ensure_obstacle_label(obs):
    if not hasattr(obs, "label") or obs.label is None:
        obs.label = Text(
            text="",
            parent=obs,
            position=(0, 1.55, 0),
            rotation=(0, 180, 0),
            scale=1.95,
            origin=(0, 0),
            color=color.white,
            enabled=SHOW_OBSTACLE_LABELS
        )
    obs.label.enabled = SHOW_OBSTACLE_LABELS

def build_obstacle_visuals(obs, otype):
    keep_label = getattr(obs, "label", None)
    for child in list(obs.children):
        if child is not keep_label:
            destroy(child)

    obs.y = 0
    obs.obstacle_type = otype
    obs.hit_cooldown = 0.0
    obs.hit_processed = False
    obs.prev_z = obs.z

    if otype == "car":
        c_col = random.choice(car_colors)
        Entity(parent=obs, model="cube", position=(0, 0.48, 0), scale=(1.32, 0.48, 2.2), color=c_col)
        Entity(parent=obs, model="cube", position=(0, 0.86, 0.06), scale=(1.02, 0.38, 1.12), color=color.rgb(210, 235, 250))
        for wx in (-0.66, 0.66):
            for wz in (-0.72, 0.72):
                Entity(parent=obs, model="sphere", position=(wx, 0.23, wz), scale=(0.22, 0.44, 0.44), color=color.black)
    elif otype == "bike":
        Entity(parent=obs, model="cube", position=(0, 0.48, 0), scale=(0.30, 0.30, 1.15), color=color.rgb(210, 35, 45))
        Entity(parent=obs, model="cube", position=(0, 0.72, 0.22), scale=(0.58, 0.08, 0.11), color=color.light_gray)
        for wz in (-0.44, 0.44):
            Entity(parent=obs, model="sphere", position=(0, 0.25, wz), scale=(0.18, 0.48, 0.48), color=color.black)
    elif otype == "low_barrier":
        Entity(parent=obs, model="cube", position=(-0.70, 0.72, 0), scale=(0.14, 1.44, 0.16), color=color.dark_gray)
        Entity(parent=obs, model="cube", position=(0.70, 0.72, 0), scale=(0.14, 1.44, 0.16), color=color.dark_gray)
        Entity(parent=obs, model="cube", position=(0, 1.28, 0), scale=(1.54, 0.24, 0.28), color=color.rgb(255, 215, 0))
        Entity(parent=obs, model="cube", position=(0, 1.28, 0.02), scale=(0.50, 0.26, 0.30), color=color.black)
    elif otype == "normal_barrier":
        Entity(parent=obs, model="cube", position=(-0.70, 0.65, 0), scale=(0.14, 1.30, 0.16), color=color.dark_gray)
        Entity(parent=obs, model="cube", position=(0.70, 0.65, 0), scale=(0.14, 1.30, 0.16), color=color.dark_gray)
        Entity(parent=obs, model="cube", position=(0, 0.75, 0), scale=(1.54, 0.90, 0.26), color=color.rgb(220, 60, 50))

    ensure_obstacle_label(obs)
    label_txt, label_col, label_y, hit_rx, hit_rz = OBSTACLE_META.get(
        otype, ("OBS", color.white, 1.48, 0.85, 0.85)
    )
    obs.label.text = label_txt
    obs.label.color = label_col
    obs.label.y = label_y
    obs.hit_rx = hit_rx
    obs.hit_rz = hit_rz

def spawn_obstacle(lane, z_position, otype=None):
    lane = max(0, min(2, lane))
    obs = Entity(parent=world, position=(LANES[lane], 0, z_position))
    obs.car_lane = lane
    obs.prev_z = z_position
    obs.hit_processed = False
    if not otype:
        otype = random.choice(OBSTACLE_TYPES)
    build_obstacle_visuals(obs, otype)
    obstacles.append(obs)
    return obs

def get_obstacle_z_clearance(obs):
    return getattr(obs, "hit_rz", 1.1) + 6.5

def is_position_clear_of_obstacles(lane_idx, z_pos, extra_margin=5.5):
    lane_x = LANES[max(0, min(2, lane_idx))]
    for obs in obstacles:
        if not obs.enabled:
            continue
        req_gap = get_obstacle_z_clearance(obs) + extra_margin
        if abs(obs.x - lane_x) < 2.1 and abs(obs.z - z_pos) < req_gap:
            return False
    return True

def is_coin_overlapping_obstacle(lane_idx, z_pos, y_pos):
    lane_x = LANES[max(0, min(2, lane_idx))]
    for obs in obstacles:
        if not obs.enabled:
            continue
        rx = getattr(obs, "hit_rx", 0.95) + 0.45
        rz = getattr(obs, "hit_rz", 0.95) + 0.75
        if abs(obs.x - lane_x) < rx and abs(obs.z - z_pos) < rz:
            if obs.obstacle_type == "low_barrier" and y_pos < 1.05:
                continue
            return True
    return False

def is_position_clear_of_coins(lane_idx, z_pos, min_z_gap=5.5):
    lane_x = LANES[max(0, min(2, lane_idx))]
    for coin in coins:
        if not coin.enabled:
            continue
        if abs(coin.x - lane_x) < 2.1 and abs(coin.z - z_pos) < min_z_gap:
            return False
    return True

def is_position_clear_of_powerups(lane_idx, z_pos, current_pw=None, min_z_gap=110.0):
    lane_x = LANES[max(0, min(2, lane_idx))]
    for other in powerups:
        if other is current_pw or not other.enabled:
            continue
        if abs(other.z - z_pos) < 85.0:
            return False
        if abs(other.x - lane_x) < 2.5 and abs(other.z - z_pos) < min_z_gap:
            return False
    return True

# ----------------------- SMART COIN POOL & TRAILS ---------
def init_coin_pool():
    for _ in range(NUM_COIN_POOL):
        coin = Entity(
            parent=world,
            model="sphere",
            position=(0, -100, 0),
            scale=COIN_SCALE,
            color=COIN_COLOR
        )
        Entity(
            parent=coin,
            model="sphere",
            position=(0, 0.12, 0),
            scale=(0.6, 0.8, 0.6),
            color=color.rgb(255, 248, 165)
        )
        Entity(
            parent=coin,
            model="sphere",
            position=(0, 0, 0),
            scale=(1.12, 0.4, 1.12),
            color=color.rgba(255, 225, 60, 48)
        )
        coin.collected = False
        coin.enabled = False
        coin.sparkle_phase = random.uniform(0, math.pi * 2)
        coins.append(coin)

init_coin_pool()

def get_pooled_coin():
    for coin in coins:
        if not coin.enabled:
            coin.collected = False
            return coin
    furthest = min(coins, key=lambda c: c.z)
    furthest.collected = False
    furthest.enabled = False
    return furthest

def spawn_coin_trail(safe_lane, start_z, obstacle_type=None, forced_pattern=None, occupied_lanes=None, obstacle_z=None):
    global recent_coin_patterns

    if forced_pattern:
        pattern_type = forced_pattern
    else:
        if obstacle_type in ("car", "bike"):
            available_patterns = ["jump_arc", "straight", "reward_straight"]
        elif obstacle_type == "low_barrier":
            available_patterns = ["straight", "zigzag", "reward_straight"]
        else:
            available_patterns = ["straight", "diagonal_left", "diagonal_right", "zigzag", "reward_straight"]

        filtered_patterns = [p for p in available_patterns if p not in recent_coin_patterns]
        if not filtered_patterns:
            filtered_patterns = available_patterns

        pattern_type = random.choice(filtered_patterns)
        recent_coin_patterns.append(pattern_type)
        if len(recent_coin_patterns) > 3:
            recent_coin_patterns.pop(0)

    trail_length = random.randint(COIN_TRAIL_MIN_LEN, COIN_TRAIL_MAX_LEN)
    curr_lane = max(0, min(2, safe_lane))
    step_dir = 1 if curr_lane == 0 else (-1 if curr_lane == 2 else random.choice([-1, 1]))
    blocked = set(occupied_lanes or [])

    for i in range(trail_length):
        z_pos = start_z + (i * COIN_SPACING_Z)
        y_pos = COIN_BASE_Y

        if pattern_type == "diagonal_left":
            if i in (2, 4) and curr_lane > 0:
                curr_lane -= 1
        elif pattern_type == "diagonal_right":
            if i in (2, 4) and curr_lane < 2:
                curr_lane += 1
        elif pattern_type == "zigzag":
            if i > 0 and i % 2 == 0:
                next_lane = curr_lane + step_dir
                if next_lane < 0 or next_lane > 2:
                    step_dir *= -1
                    next_lane = curr_lane + step_dir
                if 0 <= next_lane <= 2:
                    curr_lane = next_lane
        elif pattern_type == "jump_arc":
            progress = i / max(1, trail_length - 1)
            y_pos = COIN_BASE_Y + math.sin(progress * math.pi) * COIN_JUMP_ARC_HEIGHT
        elif pattern_type == "reward_straight":
            y_pos = COIN_BASE_Y + 0.12

        curr_lane = max(0, min(2, curr_lane))

        if obstacle_z is not None and curr_lane in blocked and abs(z_pos - obstacle_z) < 9.0:
            curr_lane = safe_lane

        if is_coin_overlapping_obstacle(curr_lane, z_pos, y_pos):
            if curr_lane != safe_lane and not is_coin_overlapping_obstacle(safe_lane, z_pos, y_pos):
                curr_lane = safe_lane
            else:
                continue

        coin = get_pooled_coin()
        if not coin:
            break

        coin_x = max(-COIN_MAX_ROAD_X, min(COIN_MAX_ROAD_X, LANES[curr_lane]))
        coin.enabled = True
        coin.x = coin_x
        coin.y = y_pos
        coin.z = z_pos
        coin.collected = False

# ----------------------- DISTINCT POWER-UP MODELS & LABELS ----------
POWERUP_CONFIG = {
    "magnet": {
        "label": "MAGNET",
        "duration": MAGNET_DURATION,
        "text_color": color.rgb(255, 110, 120),
        "rot_speed": 85,
        "label_y": 1.32,
    },
    "multiplier": {
        "label": "2X MULTIPLIER",
        "duration": MULTIPLIER_DURATION,
        "text_color": color.rgb(255, 225, 70),
        "rot_speed": 85,
        "label_y": 1.16,
    },
    "shield": {
        "label": "SHIELD",
        "duration": SHIELD_DURATION,
        "text_color": color.rgb(120, 200, 255),
        "rot_speed": 75,
        "label_y": 1.24,
    },
}

def build_powerup_visuals(pw, p_type):
    if p_type not in POWERUP_CONFIG:
        p_type = "magnet"

    keep_label = getattr(pw, "label", None)
    for child in list(pw.children):
        if child is not keep_label:
            destroy(child)

    if hasattr(pw, "glow") and pw.glow is not None:
        try:
            destroy(pw.glow)
        except Exception:
            pass
        pw.glow = None

    cfg = POWERUP_CONFIG[p_type]
    pw.powerup_type = p_type
    pw.collected = False
    pw.rotation_speed = cfg["rot_speed"]
    pw.base_y = 1.10
    pw.bob_phase = random.uniform(0, math.pi * 2)

    if p_type == "magnet":
        Entity(parent=pw, model="cube", position=(-0.38, 0.14, 0), scale=(0.26, 0.84, 0.30), color=color.rgb(235, 35, 45))
        Entity(parent=pw, model="cube", position=(0.38, 0.14, 0), scale=(0.26, 0.84, 0.30), color=color.rgb(30, 115, 245))
        Entity(parent=pw, model="cube", position=(0, -0.32, 0), scale=(1.02, 0.24, 0.32), color=color.rgb(195, 202, 214))
        Entity(parent=pw, model="cube", position=(-0.38, 0.58, 0), scale=(0.28, 0.12, 0.32), color=color.rgb(225, 230, 238))
        Entity(parent=pw, model="cube", position=(0.38, 0.58, 0), scale=(0.28, 0.12, 0.32), color=color.rgb(225, 230, 238))

    elif p_type == "multiplier":
        Entity(parent=pw, model="cube", position=(0, 0, 0), scale=(1.12, 0.84, 0.18), color=color.rgb(245, 190, 20))
        Entity(parent=pw, model="cube", position=(0, 0.38, 0), scale=(1.18, 0.08, 0.22), color=color.rgb(255, 235, 95))
        Entity(parent=pw, model="cube", position=(0, -0.38, 0), scale=(1.18, 0.08, 0.22), color=color.rgb(255, 235, 95))
        Entity(parent=pw, model="cube", position=(-0.55, 0, 0), scale=(0.08, 0.84, 0.22), color=color.rgb(255, 235, 95))
        Entity(parent=pw, model="cube", position=(0.55, 0, 0), scale=(0.08, 0.84, 0.22), color=color.rgb(255, 235, 95))
        Entity(parent=pw, model="cube", position=(0, 0, -0.095), scale=(0.94, 0.62, 0.03), color=color.rgb(170, 115, 5))
        Text(
            text="2X",
            parent=pw,
            position=(0, 0, -0.125),
            rotation=(0, 180, 0),
            scale=5.0,
            origin=(0, 0),
            color=color.white
        )

    elif p_type == "shield":
        Entity(parent=pw, model="cube", position=(0, 0.12, 0), scale=(0.92, 0.78, 0.16), color=color.rgb(25, 115, 235))
        Entity(parent=pw, model="cube", position=(0, -0.36, 0), scale=(0.54, 0.28, 0.16), rotation_z=24, color=color.rgb(25, 115, 235))
        Entity(parent=pw, model="cube", position=(0, -0.36, 0), scale=(0.54, 0.28, 0.16), rotation_z=-24, color=color.rgb(25, 115, 235))
        Entity(parent=pw, model="cube", position=(0, 0.48, -0.085), scale=(0.96, 0.08, 0.04), color=color.rgb(0, 230, 255))
        Entity(parent=pw, model="cube", position=(-0.44, 0.12, -0.085), scale=(0.08, 0.78, 0.04), color=color.rgb(0, 230, 255))
        Entity(parent=pw, model="cube", position=(0.44, 0.12, -0.085), scale=(0.08, 0.78, 0.04), color=color.rgb(0, 230, 255))
        Entity(parent=pw, model="cube", position=(-0.18, -0.32, -0.085), scale=(0.52, 0.08, 0.04), rotation_z=24, color=color.rgb(0, 230, 255))
        Entity(parent=pw, model="cube", position=(0.18, -0.32, -0.085), scale=(0.52, 0.08, 0.04), rotation_z=-24, color=color.rgb(0, 230, 255))
        Entity(parent=pw, model="cube", position=(0, 0.04, -0.105), scale=(0.12, 0.64, 0.04), color=color.rgb(185, 248, 255))
        Entity(parent=pw, model="cube", position=(0, 0.16, -0.105), scale=(0.56, 0.12, 0.04), color=color.rgb(185, 248, 255))

    if keep_label is None:
        pw.label = Text(
            text=cfg["label"],
            parent=pw,
            position=(0, cfg["label_y"], 0),
            rotation=(0, 180, 0),
            scale=2.2,
            origin=(0, 0),
            color=cfg["text_color"]
        )
    else:
        pw.label.text = cfg["label"]
        pw.label.y = cfg["label_y"]
        pw.label.color = cfg["text_color"]
        pw.label.enabled = True

def choose_next_powerup_type():
    global recent_powerup_types
    all_types = list(POWERUP_CONFIG.keys())
    candidates = [t for t in all_types if t != (recent_powerup_types[-1] if recent_powerup_types else None)]
    chosen = random.choice(candidates if candidates else all_types)
    recent_powerup_types.append(chosen)
    if len(recent_powerup_types) > 3:
        recent_powerup_types.pop(0)
    return chosen

def find_safe_powerup_placement(pw, desired_z):
    z_candidates = [desired_z, desired_z + 7.0, desired_z - 7.0, desired_z + 14.0]
    for test_z in z_candidates:
        if test_z < 35.0:
            continue
        lanes_to_try = [0, 1, 2]
        random.shuffle(lanes_to_try)
        for lane_idx in lanes_to_try:
            if not is_position_clear_of_obstacles(lane_idx, test_z, extra_margin=6.5):
                continue
            if not is_position_clear_of_coins(lane_idx, test_z, min_z_gap=6.0):
                continue
            if not is_position_clear_of_powerups(lane_idx, test_z, current_pw=pw, min_z_gap=120.0):
                continue

            adj_reachable = False
            for adj in (lane_idx - 1, lane_idx + 1):
                if 0 <= adj <= 2 and is_position_clear_of_obstacles(adj, test_z, extra_margin=4.0):
                    adj_reachable = True
                    break
            if not adj_reachable:
                continue

            return LANES[lane_idx], test_z

    return None

def create_pooled_powerup():
    pw = Entity(parent=world, position=(0, -100, 0), enabled=False)
    pw.collected = False
    build_powerup_visuals(pw, "magnet")
    pw.enabled = False
    pw.y = -100
    powerups.append(pw)
    return pw

for _ in range(3):
    create_pooled_powerup()

def recycle_powerup(pw):
    pw.collected = True
    pw.enabled = False
    pw.y = -100
    pw.z = -100

def try_spawn_single_powerup(desired_z=None):
    global pending_powerup_spawn
    if any(p.enabled for p in powerups):
        pending_powerup_spawn = True
        return False

    pw = powerups[0]
    valid_zs = [r["z"] for r in obstacle_rows if r["z"] != float('inf')]
    max_obs_z = max(valid_zs) if valid_zs else 120.0
    target_z = desired_z if desired_z is not None else max(max_obs_z + random.uniform(28.0, 44.0), 145.0)

    p_type = choose_next_powerup_type()
    build_powerup_visuals(pw, p_type)
    placement = find_safe_powerup_placement(pw, target_z)
    if placement is None:
        recycle_powerup(pw)
        pending_powerup_spawn = True
        return False

    safe_x, safe_z = placement
    pw.x = safe_x
    pw.y = pw.base_y
    pw.z = safe_z
    pw.collected = False
    pw.enabled = True
    pending_powerup_spawn = False
    return True

# ----------------------- ADVANCED DYNAMIC VARIATION SPAWNING SYSTEM -----------------
NUM_ACTIVE_ROWS = 5 if IS_MOBILE else 6

def choose_reachable_safe_lane(preferred_lanes):
    global last_safe_lane
    reachable = [l for l in preferred_lanes if abs(l - last_safe_lane) <= 1]
    chosen = random.choice(reachable if reachable else preferred_lanes)
    last_safe_lane = chosen
    return chosen

def spawn_row_pattern(row_index, target_z):
    global recent_patterns
    row_data = obstacle_rows[row_index]
    row_data["z"] = target_z

    if distance < 250:
        available_patterns = ["single_left", "single_middle", "single_right", "jump_combo"]
    elif distance < 650:
        available_patterns = ["single_middle", "two_lane_block", "jump_combo", "slide_combo", "car_bike_mix"]
    else:
        available_patterns = ["two_lane_block", "jump_combo", "slide_combo", "car_bike_mix", "bike_barrier_mix", "alternating_lanes", "zigzag_pattern"]

    filtered_patterns = [p for p in available_patterns if p not in recent_patterns]
    if not filtered_patterns:
        filtered_patterns = available_patterns

    pattern_type = random.choice(filtered_patterns)
    recent_patterns.append(pattern_type)
    if len(recent_patterns) > 3:
        recent_patterns.pop(0)

    if pattern_type == "single_left":
        occupied_lanes = [0]
        safe_lane = choose_reachable_safe_lane([1, 2])
    elif pattern_type == "single_middle":
        occupied_lanes = [1]
        safe_lane = choose_reachable_safe_lane([0, 2])
    elif pattern_type == "single_right":
        occupied_lanes = [2]
        safe_lane = choose_reachable_safe_lane([0, 1])
    elif pattern_type in ("two_lane_block", "jump_combo", "slide_combo", "car_bike_mix"):
        safe_lane = choose_reachable_safe_lane([0, 1, 2])
        occupied_lanes = [l for l in [0, 1, 2] if l != safe_lane]
    elif pattern_type == "bike_barrier_mix":
        safe_lane = choose_reachable_safe_lane([0, 2])
        occupied_lanes = [l for l in [0, 1, 2] if l != safe_lane]
    elif pattern_type == "alternating_lanes":
        safe_lane = choose_reachable_safe_lane([row_index % 3])
        occupied_lanes = [l for l in [0, 1, 2] if l != safe_lane]
    else:
        safe_lane = choose_reachable_safe_lane([(row_index * 2) % 3])
        occupied_lanes = [l for l in [0, 1, 2] if l != safe_lane]

    occupied_lanes = [l for l in occupied_lanes if l != safe_lane]
    if not occupied_lanes:
        occupied_lanes = [(safe_lane + 1) % 3]

    row_data["safe_lane"] = safe_lane

    obs_indices = [row_index * 2, row_index * 2 + 1]
    last_otype = "straight"
    for i, obs_idx in enumerate(obs_indices):
        obs = obstacles[obs_idx]
        if i < len(occupied_lanes):
            lane = occupied_lanes[i]
            obs.enabled = True
            obs.car_lane = lane
            obs.x = LANES[lane]
            obs.z = target_z
            obs.prev_z = target_z
            obs.hit_processed = False
            obs.hit_cooldown = 0.0

            if pattern_type == "jump_combo":
                otype = random.choice(["car", "bike"])
            elif pattern_type == "slide_combo":
                otype = "low_barrier"
            elif pattern_type == "bike_barrier_mix":
                otype = "bike"
            elif pattern_type == "car_bike_mix":
                otype = random.choice(["car", "bike"])
            else:
                otype = random.choice(OBSTACLE_TYPES)

            last_otype = otype
            build_obstacle_visuals(obs, otype)
        else:
            obs.enabled = False
            obs.z = -1000
            obs.prev_z = -1000
            obs.hit_processed = True

    if random.random() < COIN_TRAIL_SPAWN_CHANCE:
        spawn_coin_trail(
            safe_lane,
            target_z - 16,
            obstacle_type=last_otype,
            occupied_lanes=occupied_lanes,
            obstacle_z=target_z
        )

    spawn_coin_trail(
        safe_lane,
        target_z + 10,
        obstacle_type="straight",
        forced_pattern="reward_straight",
        occupied_lanes=occupied_lanes,
        obstacle_z=target_z
    )

for i in range(NUM_ACTIVE_ROWS):
    spawn_obstacle(0, 45 + i * 38)
    spawn_obstacle(2, 45 + i * 38)
    obstacle_rows.append({"z": 45 + i * 38, "safe_lane": 1})

for i in range(NUM_ACTIVE_ROWS):
    spawn_row_pattern(i, obstacle_rows[i]["z"])

spawn_coin_trail(1, 14, forced_pattern="straight")
spawn_coin_trail(0, 62, forced_pattern="diagonal_right")
spawn_coin_trail(2, 108, forced_pattern="diagonal_left")

# ------------------------- SHARED PLAYER MOVEMENT ACTIONS ---
def move_lane(delta):
    global current_lane
    if game_state != "PLAYING":
        return
    new_lane = max(0, min(2, current_lane + delta))
    if new_lane != current_lane:
        current_lane = new_lane
        player.animate_x(LANES[current_lane], duration=PLAYER_MOVE_TIME, curve=curve.out_quad)

def start_jump():
    global is_jumping, jump_velocity, is_sliding
    if game_state != "PLAYING":
        return
    if not is_jumping:
        is_jumping = True
        jump_velocity = JUMP_FORCE
        if is_sliding:
            is_sliding = False
            player.scale_y = 1.0

def start_slide():
    global is_sliding, slide_timer, is_jumping, jump_velocity
    if game_state != "PLAYING":
        return
    if not is_sliding:
        is_sliding = True
        slide_timer = SLIDE_DURATION
        player.scale_y = 0.5
        if is_jumping:
            is_jumping = False
            jump_velocity = 0.0

# ------------------------- PROFESSIONAL UI & MENUS SETUP -----------------

def style_button(btn, text_scale=1.25, text_color=color.white):
    btn.text_color = text_color
    te = getattr(btn, "text_entity", None)
    if te is not None:
        te.enabled = True
        te.origin = (0, 0)
        te.position = (0, 0, -0.02)
        te.scale = text_scale
        te.color = text_color
        # Prevent Ursina's default text_entity color modulation from hiding text on hover/press
        if hasattr(te, "alpha"):
            te.alpha = 1.0

# 1. FRONT MENU PANEL
menu_panel = Entity(parent=camera.ui, enabled=True)
menu_bg = Entity(
    parent=menu_panel,
    model='quad',
    position=(0, 0, 0.1),
    scale=(1.46, 0.92),
    color=color.rgba(20/255, 30/255, 50/255, 245/255)
)

menu_title = Text(text="INDIAN CITY RUSH", parent=menu_panel, origin=(0, 0), position=(0, 0.34), scale=3.0, color=color.white)
menu_subtitle = Text(text="ENDLESS METRO RUNNER", parent=menu_panel, origin=(0, 0), position=(0, 0.25), scale=1.15, color=color.rgb(160, 215, 255))

menu_stats_bg = Entity(parent=menu_panel, model='quad', scale=(0.60, 0.15), position=(0, 0.12), color=color.rgba(0, 0, 0, 185/255))
menu_best_text = Text(text=f"BEST SCORE: {best_score}", parent=menu_panel, origin=(0, 0), position=(0, 0.15), scale=1.08, color=color.gold)
menu_coins_text = Text(text=f"LIFETIME COINS: {lifetime_coins}", parent=menu_panel, origin=(0, 0), position=(0, 0.09), scale=1.08, color=color.white)

menu_controls_hint = Text(
    text="A/D or LEFT/RIGHT = Change Lane   |   SPACE = Jump\nS / DOWN = Slide   |   ESC = Pause",
    parent=menu_panel,
    origin=(0, 0),
    position=(0, -0.03),
    scale=0.98,
    color=color.rgb(215, 225, 240)
)

# HOW TO PLAY / LEGEND PANEL
help_panel = Entity(parent=camera.ui, enabled=False)
help_bg = Entity(
    parent=help_panel,
    model='quad',
    position=(0, 0, 0.12),
    scale=(1.56, 0.94),
    color=color.rgba(15/255, 24/255, 42/255, 252/255)
)
help_title = Text(text="HOW TO PLAY & GAME LEGEND", parent=help_panel, origin=(0, 0), position=(0, 0.38), scale=2.1, color=color.gold)

legend_items = [
    ("GOLD COIN", color.gold, "Collect to increase coin count & score", 0.25),
    ("MAGNET", color.rgb(255, 100, 115), f"Attracts nearby coins for {int(MAGNET_DURATION)}s", 0.17),
    ("2X MULTIPLIER", color.rgb(255, 215, 60), f"Doubles coin points on pickup for {int(MULTIPLIER_DURATION)}s", 0.09),
    ("SHIELD", color.rgb(95, 195, 255), f"Blocks one obstacle hit for {int(SHIELD_DURATION)}s", 0.01),
    ("CAR / BIKE", color.rgb(255, 175, 115), "Jump over or switch lanes", -0.07),
    ("LOW BARRIER", color.yellow, "Slide underneath (S or Down Arrow)", -0.15),
]

legend_rows = []
for title_txt, badge_col, desc_txt, y_pos in legend_items:
    badge = Entity(parent=help_panel, model='quad', position=(-0.54, y_pos), scale=(0.028, 0.028), color=badge_col)
    t_lbl = Text(text=title_txt, parent=help_panel, origin=(-0.5, 0), position=(-0.50, y_pos), scale=0.90, color=badge_col)
    t_dsc = Text(text=desc_txt, parent=help_panel, origin=(-0.5, 0), position=(-0.14, y_pos), scale=0.88, color=color.white)
    legend_rows.append((badge, t_lbl, t_dsc, y_pos))

def open_help_panel():
    menu_panel.enabled = False
    help_panel.enabled = True

def close_help_panel():
    help_panel.enabled = False
    menu_panel.enabled = True

close_help_btn = Button(text="BACK TO MENU", parent=help_panel, origin=(0, 0), position=(0, -0.37), scale=(0.36, 0.075), color=color.azure, highlight_color=color.cyan)
close_help_btn.on_click = close_help_panel
style_button(close_help_btn, text_scale=1.15)

def start_game_action():
    global game_state, touch_active, swipe_triggered_this_touch
    global resume_countdown_timer, resume_countdown_last_display
    touch_active = False
    swipe_triggered_this_touch = False
    resume_countdown_timer = 0.0
    resume_countdown_last_display = None
    countdown_panel.enabled = False
    menu_panel.enabled = False
    help_panel.enabled = False
    game_over_panel.enabled = False
    pause_panel.enabled = False
    hud_panel.enabled = True
    restart_game()
    game_state = "PLAYING"
    play_running_animation()
    refresh_touch_buttons_visibility()

play_btn = Button(text="PLAY GAME", parent=menu_panel, origin=(0, 0), position=(0, -0.16), scale=(0.36, 0.075), color=color.green, highlight_color=color.lime)
play_btn.on_click = start_game_action
style_button(play_btn, text_scale=1.25)

help_btn = Button(text="HOW TO PLAY", parent=menu_panel, origin=(0, 0), position=(0, -0.26), scale=(0.36, 0.075), color=color.azure, highlight_color=color.cyan)
help_btn.on_click = open_help_panel
style_button(help_btn, text_scale=1.25)

settings_btn = Button(text="LABELS: ON", parent=menu_panel, origin=(0, 0), position=(0, -0.36), scale=(0.36, 0.072), color=color.rgb(70, 80, 105), highlight_color=color.light_gray)
def toggle_labels():
    global SHOW_OBSTACLE_LABELS
    SHOW_OBSTACLE_LABELS = not SHOW_OBSTACLE_LABELS
    settings_btn.text = f"LABELS: {'ON' if SHOW_OBSTACLE_LABELS else 'OFF'}"
    style_button(settings_btn, text_scale=1.15)
    for obs in obstacles:
        ensure_obstacle_label(obs)
settings_btn.on_click = toggle_labels
style_button(settings_btn, text_scale=1.15)

touch_toggle_btn = Button(
    text=f"TOUCH BTNS: {'ON' if show_touch_buttons else 'OFF'}",
    parent=menu_panel,
    origin=(0, 0),
    position=(0, -0.44),
    scale=(0.38, 0.068),
    color=color.rgb(55, 75, 110),
    highlight_color=color.azure,
    enabled=IS_MOBILE
)
def toggle_touch_buttons():
    global show_touch_buttons
    show_touch_buttons = not show_touch_buttons
    touch_toggle_btn.text = f"TOUCH BTNS: {'ON' if show_touch_buttons else 'OFF'}"
    style_button(touch_toggle_btn, text_scale=1.05)
    refresh_touch_buttons_visibility()
touch_toggle_btn.on_click = toggle_touch_buttons
style_button(touch_toggle_btn, text_scale=1.05)


# 2. GAMEPLAY HUD
hud_panel = Entity(parent=camera.ui, enabled=False)

def open_pause_menu():
    global game_state, touch_active, swipe_triggered_this_touch
    if game_state == "PLAYING":
        touch_active = False
        swipe_triggered_this_touch = False
        game_state = "PAUSED"
        stop_running_animation()
        set_idle_pose()
        hud_panel.enabled = False
        pause_panel.enabled = True

pause_btn = Button(text="", parent=hud_panel, origin=(0, 0), position=(-0.80, 0.41), scale=(0.065, 0.065), color=color.rgba(40/255, 40/255, 50/255, 215/255), highlight_color=color.gray)
pause_btn.on_click = open_pause_menu
Entity(parent=pause_btn, model='quad', position=(-0.14, 0, -0.01), scale=(0.14, 0.45), color=color.white)
Entity(parent=pause_btn, model='quad', position=(0.14, 0, -0.01), scale=(0.14, 0.45), color=color.white)

# Top-Center Score & Distance Display (clearly separated vertically)
hud_score_bg = Entity(parent=hud_panel, model='quad', origin=(0, 0), position=(0, 0.41), scale=(0.36, 0.11), color=color.rgba(20/255, 20/255, 30/255, 190/255))
hud_score = Text(text="SCORE: 0", parent=hud_panel, origin=(0, 0), position=(0, 0.435), scale=1.32, color=color.white)
hud_distance = Text(text="0 m", parent=hud_panel, origin=(0, 0), position=(0, 0.382), scale=0.98, color=color.rgb(180, 225, 255))

# Top-Right Coin Counter
hud_coin_bg = Entity(parent=hud_panel, model='quad', origin=(0, 0), position=(0.74, 0.41), scale=(0.24, 0.075), color=color.rgba(40/255, 30/255, 10/255, 205/255))
hud_coin_outer = Entity(parent=hud_panel, model='circle', origin=(0, 0), position=(0.655, 0.41), scale=0.036, color=color.gold)
hud_coin_inner = Entity(parent=hud_panel, model='circle', origin=(0, 0), position=(0.655, 0.41), scale=0.020, color=color.brown)
hud_coins = Text(text="0", parent=hud_panel, origin=(-0.5, 0), position=(0.695, 0.41), scale=1.25, color=color.white)

# Dedicated Active Power-Up Indicators Area (Left Side Below Pause Button)
powerup_hud_panel = Entity(parent=hud_panel, position=(-0.64, 0.23), enabled=False)
powerup_hud_bg = Entity(parent=powerup_hud_panel, model='quad', origin=(0, 0), position=(0, 0), scale=(0.44, 0.18), color=color.rgba(15/255, 20/255, 35/255, 185/255))
hud_magnet_text = Text(text="", parent=powerup_hud_panel, origin=(-0.5, 0), position=(-0.195, 0.05), scale=0.92, color=color.rgb(255, 105, 120))
hud_mult_text = Text(text="", parent=powerup_hud_panel, origin=(-0.5, 0), position=(-0.195, 0.0), scale=0.92, color=color.rgb(255, 215, 60))
hud_shield_text = Text(text="", parent=powerup_hud_panel, origin=(-0.5, 0), position=(-0.195, -0.05), scale=0.92, color=color.rgb(110, 200, 255))

# Status banner tucked neatly below the top score box
hud_status = Text(text="", parent=hud_panel, origin=(0, 0), position=(0, 0.31), scale=0.90, color=color.yellow)

# ------------------------- OPTIONAL ON-SCREEN TOUCH BUTTONS ---
touch_controls_panel = Entity(parent=hud_panel, enabled=False)

def _on_touch_btn(callback):
    def handler():
        global touch_started_on_ui
        if game_state != "PLAYING":
            return
        touch_started_on_ui = True
        callback()
    return handler

btn_touch_left = Button(
    text="LEFT",
    parent=touch_controls_panel,
    origin=(0, 0),
    position=(-0.35, -0.37),
    scale=(0.15, 0.10),
    color=color.rgba(25/255, 35/255, 55/255, 180/255),
    highlight_color=color.rgba(55/255, 85/255, 130/255, 210/255),
    pressed_color=color.rgba(80/255, 130/255, 200/255, 230/255)
)
btn_touch_left.on_click = _on_touch_btn(lambda: move_lane(-1))
style_button(btn_touch_left, text_scale=0.95)

btn_touch_right = Button(
    text="RIGHT",
    parent=touch_controls_panel,
    origin=(0, 0),
    position=(-0.17, -0.37),
    scale=(0.15, 0.10),
    color=color.rgba(25/255, 35/255, 55/255, 180/255),
    highlight_color=color.rgba(55/255, 85/255, 130/255, 210/255),
    pressed_color=color.rgba(80/255, 130/255, 200/255, 230/255)
)
btn_touch_right.on_click = _on_touch_btn(lambda: move_lane(1))
style_button(btn_touch_right, text_scale=0.95)

btn_touch_jump = Button(
    text="JUMP",
    parent=touch_controls_panel,
    origin=(0, 0),
    position=(0.28, -0.28),
    scale=(0.16, 0.095),
    color=color.rgba(20/255, 95/255, 55/255, 180/255),
    highlight_color=color.rgba(40/255, 145/255, 85/255, 210/255),
    pressed_color=color.rgba(60/255, 195/255, 115/255, 230/255)
)
btn_touch_jump.on_click = _on_touch_btn(start_jump)
style_button(btn_touch_jump, text_scale=0.95)

btn_touch_slide = Button(
    text="SLIDE",
    parent=touch_controls_panel,
    origin=(0, 0),
    position=(0.28, -0.40),
    scale=(0.16, 0.095),
    color=color.rgba(145/255, 85/255, 20/255, 180/255),
    highlight_color=color.rgba(195/255, 120/255, 35/255, 210/255),
    pressed_color=color.rgba(235/255, 155/255, 50/255, 230/255)
)
btn_touch_slide.on_click = _on_touch_btn(start_slide)
style_button(btn_touch_slide, text_scale=0.95)

def refresh_touch_buttons_visibility():
    touch_controls_panel.enabled = bool(IS_MOBILE and show_touch_buttons and game_state == "PLAYING")


# 2B. RESUME COUNTDOWN OVERLAY
countdown_panel = Entity(parent=camera.ui, enabled=False)
countdown_bg = Entity(
    parent=countdown_panel,
    model='quad',
    origin=(0, 0),
    position=(0, 0, 0.05),
    scale=(0.42, 0.24),
    color=color.rgba(10/255, 18/255, 32/255, 200/255)
)
countdown_text = Text(
    text="3",
    parent=countdown_panel,
    origin=(0, 0),
    position=(0, 0, -0.02),
    scale=4.2,
    color=color.gold
)

def _get_countdown_label_and_color(remaining):
    if remaining > 3.0:
        return "3", color.gold
    elif remaining > 2.0:
        return "2", color.rgb(255, 185, 50)
    elif remaining > 1.0:
        return "1", color.rgb(110, 225, 255)
    else:
        return "GO!", color.lime


# 3. PAUSE MENU
pause_panel = Entity(parent=camera.ui, enabled=False)
pause_bg = Entity(parent=pause_panel, model='quad', origin=(0, 0), scale=(1.25, 0.82), color=color.rgba(15/255, 20/255, 35/255, 238/255))
pause_title = Text(text="GAME PAUSED", parent=pause_panel, origin=(0, 0), position=(0, 0.25), scale=2.6, color=color.white)

def resume_game():
    global game_state, resume_countdown_timer, resume_countdown_last_display
    global touch_active, swipe_triggered_this_touch, touch_started_on_ui
    if game_state != "PAUSED" or game_state == "RESUME_COUNTDOWN":
        return
    touch_active = False
    swipe_triggered_this_touch = False
    touch_started_on_ui = False
    pause_panel.enabled = False
    hud_panel.enabled = True
    touch_controls_panel.enabled = False
    set_idle_pose()
    stop_running_animation()
    resume_countdown_timer = RESUME_COUNTDOWN_TOTAL
    lbl, col = _get_countdown_label_and_color(resume_countdown_timer)
    resume_countdown_last_display = lbl
    countdown_text.text = lbl
    countdown_text.color = col
    countdown_panel.enabled = True
    game_state = "RESUME_COUNTDOWN"

def return_to_menu():
    global game_state, resume_countdown_timer, resume_countdown_last_display
    resume_countdown_timer = 0.0
    resume_countdown_last_display = None
    countdown_panel.enabled = False
    pause_panel.enabled = False
    help_panel.enabled = False
    hud_panel.enabled = False
    game_over_panel.enabled = False
    touch_controls_panel.enabled = False
    menu_best_text.text = f"BEST SCORE: {best_score}"
    menu_coins_text.text = f"LIFETIME COINS: {lifetime_coins}"
    menu_panel.enabled = True
    game_state = "MENU"
    set_idle_pose()

btn_resume = Button(text="RESUME", parent=pause_panel, origin=(0, 0), position=(0, 0.07), scale=(0.34, 0.078), color=color.green, highlight_color=color.lime)
btn_resume.on_click = resume_game
style_button(btn_resume, text_scale=1.22)

btn_restart = Button(text="RESTART", parent=pause_panel, origin=(0, 0), position=(0, -0.05), scale=(0.34, 0.078), color=color.orange, highlight_color=color.yellow)
btn_restart.on_click = start_game_action
style_button(btn_restart, text_scale=1.22)

btn_menu = Button(text="MAIN MENU", parent=pause_panel, origin=(0, 0), position=(0, -0.17), scale=(0.34, 0.078), color=color.red, highlight_color=color.pink)
btn_menu.on_click = return_to_menu
style_button(btn_menu, text_scale=1.22)


# 4. GAME OVER SCREEN
game_over_panel = Entity(parent=camera.ui, enabled=False)
go_bg = Entity(parent=game_over_panel, model='quad', origin=(0, 0), scale=(1.35, 0.88), color=color.rgba(30/255, 15/255, 15/255, 240/255))
go_title = Text(text="GAME OVER", parent=game_over_panel, origin=(0, 0), position=(0, 0.31), scale=2.9, color=color.white)
new_best_badge = Text(text="NEW BEST RECORD!", parent=game_over_panel, origin=(0, 0), position=(0, 0.225), scale=1.12, color=color.gold)

go_stats_bg = Entity(parent=game_over_panel, model='quad', origin=(0, 0), position=(0, 0.045), scale=(0.66, 0.27), color=color.rgba(0, 0, 0, 190/255))
go_stats = Text(text="", parent=game_over_panel, origin=(0, 0), position=(0, 0.045), scale=1.08, color=color.white)

btn_play_again = Button(text="PLAY AGAIN", parent=game_over_panel, origin=(0, 0), position=(0, -0.17), scale=(0.36, 0.078), color=color.green, highlight_color=color.lime)
btn_play_again.on_click = start_game_action
style_button(btn_play_again, text_scale=1.22)

btn_go_menu = Button(text="MAIN MENU", parent=game_over_panel, origin=(0, 0), position=(0, -0.28), scale=(0.36, 0.078), color=color.azure, highlight_color=color.cyan)
btn_go_menu.on_click = return_to_menu
style_button(btn_go_menu, text_scale=1.22)


# ------------------------- RESPONSIVE MOBILE / DESKTOP UI SCALING ---
last_aspect_ratio = None

def apply_screen_layout():
    global last_aspect_ratio
    ar = getattr(window, "aspect_ratio", 1.6)
    last_aspect_ratio = ar
    is_portrait = bool(IS_MOBILE or ar < 0.85)

    update_camera_for_screen()

    if is_portrait:
        # Menu layout for narrow/portrait screens
        menu_bg.scale = (1.15, 1.05)
        menu_title.position = (0, 0.35)
        menu_title.scale = 1.85
        menu_subtitle.position = (0, 0.28)
        menu_subtitle.scale = 0.92
        menu_stats_bg.scale = (0.84, 0.14)
        menu_stats_bg.position = (0, 0.16)
        menu_best_text.position = (0, 0.185)
        menu_best_text.scale = 0.92
        menu_coins_text.position = (0, 0.135)
        menu_coins_text.scale = 0.92
        menu_controls_hint.text = "Swipe Left/Right = Lane   |   Swipe Up = Jump\nSwipe Down = Slide   |   Tap Pause = Menu"
        menu_controls_hint.position = (0, 0.02)
        menu_controls_hint.scale = 0.82

        play_btn.position = (0, -0.10)
        play_btn.scale = (0.64, 0.085)
        style_button(play_btn, text_scale=1.12)

        help_btn.position = (0, -0.205)
        help_btn.scale = (0.64, 0.085)
        style_button(help_btn, text_scale=1.12)

        settings_btn.position = (0, -0.31)
        settings_btn.scale = (0.64, 0.082)
        style_button(settings_btn, text_scale=1.05)

        touch_toggle_btn.position = (0, -0.41)
        touch_toggle_btn.scale = (0.64, 0.082)
        style_button(touch_toggle_btn, text_scale=1.02)

        # Help panel layout for portrait screens
        help_bg.scale = (1.15, 1.05)
        help_title.position = (0, 0.39)
        help_title.scale = 1.45
        for idx, (badge, t_lbl, t_dsc, base_y) in enumerate(legend_rows):
            y_p = 0.27 - idx * 0.082
            badge.position = (-0.45, y_p)
            badge.scale = (0.024, 0.024)
            t_lbl.position = (-0.41, y_p)
            t_lbl.scale = 0.72
            t_dsc.position = (-0.08, y_p)
            t_dsc.scale = 0.68
        close_help_btn.position = (0, -0.39)
        close_help_btn.scale = (0.58, 0.082)
        style_button(close_help_btn, text_scale=1.05)

        # HUD layout for portrait screens (non-overlapping top bar)
        pause_btn.position = (-0.37, 0.42)
        pause_btn.scale = (0.095, 0.095)

        hud_score_bg.position = (-0.03, 0.42)
        hud_score_bg.scale = (0.42, 0.11)
        hud_score.position = (-0.03, 0.442)
        hud_score.scale = 1.02
        hud_distance.position = (-0.03, 0.394)
        hud_distance.scale = 0.82

        hud_coin_bg.position = (0.31, 0.42)
        hud_coin_bg.scale = (0.24, 0.085)
        hud_coin_outer.position = (0.225, 0.42)
        hud_coin_outer.scale = 0.034
        hud_coin_inner.position = (0.225, 0.42)
        hud_coin_inner.scale = 0.018
        hud_coins.position = (0.26, 0.42)
        hud_coins.scale = 1.02

        powerup_hud_panel.position = (-0.20, 0.25)
        hud_status.position = (0, 0.325)
        hud_status.scale = 0.78

        # On-screen touch buttons in comfortable bottom corners
        btn_touch_left.position = (-0.31, -0.37)
        btn_touch_left.scale = (0.19, 0.095)
        style_button(btn_touch_left, text_scale=0.85)

        btn_touch_right.position = (-0.10, -0.37)
        btn_touch_right.scale = (0.19, 0.095)
        style_button(btn_touch_right, text_scale=0.85)

        btn_touch_jump.position = (0.30, -0.27)
        btn_touch_jump.scale = (0.20, 0.09)
        style_button(btn_touch_jump, text_scale=0.85)

        btn_touch_slide.position = (0.30, -0.40)
        btn_touch_slide.scale = (0.20, 0.09)
        style_button(btn_touch_slide, text_scale=0.85)

        # Countdown, Pause & Game Over panels for portrait screens
        countdown_bg.scale = (0.64, 0.24)
        countdown_text.scale = 3.2

        pause_bg.scale = (1.12, 1.02)
        pause_title.scale = 1.85
        btn_resume.scale = (0.58, 0.085)
        btn_restart.scale = (0.58, 0.085)
        btn_menu.scale = (0.58, 0.085)
        style_button(btn_resume, text_scale=1.08)
        style_button(btn_restart, text_scale=1.08)
        style_button(btn_menu, text_scale=1.08)

        go_bg.scale = (1.12, 1.02)
        go_title.scale = 1.95
        go_stats_bg.scale = (0.86, 0.25)
        go_stats.scale = 0.88
        btn_play_again.scale = (0.60, 0.085)
        btn_go_menu.scale = (0.60, 0.085)
        style_button(btn_play_again, text_scale=1.08)
        style_button(btn_go_menu, text_scale=1.08)
    else:
        # Original PC / Landscape layout
        menu_bg.scale = (1.46, 0.92)
        menu_title.position = (0, 0.34)
        menu_title.scale = 3.0
        menu_subtitle.position = (0, 0.25)
        menu_subtitle.scale = 1.15
        menu_stats_bg.scale = (0.60, 0.15)
        menu_stats_bg.position = (0, 0.12)
        menu_best_text.position = (0, 0.15)
        menu_best_text.scale = 1.08
        menu_coins_text.position = (0, 0.09)
        menu_coins_text.scale = 1.08
        menu_controls_hint.text = "A/D or LEFT/RIGHT = Change Lane   |   SPACE = Jump\nS / DOWN = Slide   |   ESC = Pause"
        menu_controls_hint.position = (0, -0.03)
        menu_controls_hint.scale = 0.98

        play_btn.position = (0, -0.16)
        play_btn.scale = (0.36, 0.075)
        style_button(play_btn, text_scale=1.25)

        help_btn.position = (0, -0.26)
        help_btn.scale = (0.36, 0.075)
        style_button(help_btn, text_scale=1.25)

        settings_btn.position = (0, -0.36)
        settings_btn.scale = (0.36, 0.072)
        style_button(settings_btn, text_scale=1.15)

        help_bg.scale = (1.56, 0.94)
        help_title.position = (0, 0.38)
        help_title.scale = 2.1
        for badge, t_lbl, t_dsc, base_y in legend_rows:
            badge.position = (-0.54, base_y)
            badge.scale = (0.028, 0.028)
            t_lbl.position = (-0.50, base_y)
            t_lbl.scale = 0.90
            t_dsc.position = (-0.14, base_y)
            t_dsc.scale = 0.88
        close_help_btn.position = (0, -0.37)
        close_help_btn.scale = (0.36, 0.075)
        style_button(close_help_btn, text_scale=1.15)

        pause_btn.position = (-0.80, 0.41)
        pause_btn.scale = (0.065, 0.065)
        hud_score_bg.position = (0, 0.41)
        hud_score_bg.scale = (0.36, 0.11)
        hud_score.position = (0, 0.435)
        hud_score.scale = 1.32
        hud_distance.position = (0, 0.382)
        hud_distance.scale = 0.98

        hud_coin_bg.position = (0.74, 0.41)
        hud_coin_bg.scale = (0.24, 0.075)
        hud_coin_outer.position = (0.655, 0.41)
        hud_coin_outer.scale = 0.036
        hud_coin_inner.position = (0.655, 0.41)
        hud_coin_inner.scale = 0.020
        hud_coins.position = (0.695, 0.41)
        hud_coins.scale = 1.25

        powerup_hud_panel.position = (-0.64, 0.23)
        hud_status.position = (0, 0.31)
        hud_status.scale = 0.90

        btn_touch_left.position = (-0.35, -0.37)
        btn_touch_left.scale = (0.15, 0.10)
        style_button(btn_touch_left, text_scale=0.95)

        btn_touch_right.position = (-0.17, -0.37)
        btn_touch_right.scale = (0.15, 0.10)
        style_button(btn_touch_right, text_scale=0.95)

        btn_touch_jump.position = (0.28, -0.28)
        btn_touch_jump.scale = (0.16, 0.095)
        style_button(btn_touch_jump, text_scale=0.95)

        btn_touch_slide.position = (0.28, -0.40)
        btn_touch_slide.scale = (0.16, 0.095)
        style_button(btn_touch_slide, text_scale=0.95)

        countdown_bg.scale = (0.42, 0.24)
        countdown_text.scale = 4.2

        pause_bg.scale = (1.25, 0.82)
        pause_title.scale = 2.6
        btn_resume.scale = (0.34, 0.078)
        btn_restart.scale = (0.34, 0.078)
        btn_menu.scale = (0.34, 0.078)
        style_button(btn_resume, text_scale=1.22)
        style_button(btn_restart, text_scale=1.22)
        style_button(btn_menu, text_scale=1.22)

        go_bg.scale = (1.35, 0.88)
        go_title.scale = 2.9
        go_stats_bg.scale = (0.66, 0.27)
        go_stats.scale = 1.08
        btn_play_again.scale = (0.36, 0.078)
        btn_go_menu.scale = (0.36, 0.078)
        style_button(btn_play_again, text_scale=1.22)
        style_button(btn_go_menu, text_scale=1.22)

apply_screen_layout()


# ------------------------- GAME LOGIC FUNCTIONS -----------
coins_saved_this_run = False

def sync_powerup_states():
    global shield_active, shield_timer, magnet_timer, multiplier_timer

    if magnet_timer <= 0:
        magnet_timer = 0.0

    if multiplier_timer <= 0:
        multiplier_timer = 0.0

    if shield_timer <= 0:
        shield_timer = 0.0
        shield_active = False
    if shield_active and not shield_entity.enabled:
        shield_entity.enabled = True
    elif not shield_active and shield_entity.enabled:
        shield_entity.enabled = False

def update_powerup_hud():
    sync_powerup_states()

    active_lines = []
    if magnet_timer > 0:
        hud_magnet_text.text = f"MAGNET: {max(1, math.ceil(magnet_timer))}s"
        active_lines.append(hud_magnet_text)
    else:
        hud_magnet_text.text = ""

    if multiplier_timer > 0:
        hud_mult_text.text = f"2X MULTIPLIER: {max(1, math.ceil(multiplier_timer))}s"
        active_lines.append(hud_mult_text)
    else:
        hud_mult_text.text = ""

    if shield_active and shield_timer > 0:
        hud_shield_text.text = f"SHIELD: {max(1, math.ceil(shield_timer))}s"
        active_lines.append(hud_shield_text)
    else:
        hud_shield_text.text = ""

    count = len(active_lines)
    powerup_hud_panel.enabled = count > 0
    if count > 0:
        row_spacing = 0.052
        powerup_hud_bg.scale_y = 0.045 + (count * row_spacing)
        top_y = ((count - 1) * row_spacing) * 0.5
        for idx, txt_entity in enumerate(active_lines):
            txt_entity.y = top_y - (idx * row_spacing)

def activate_powerup(p_type):
    global magnet_timer, multiplier_timer, shield_active, shield_timer

    if p_type == "magnet":
        magnet_timer = MAGNET_DURATION
    elif p_type == "multiplier":
        multiplier_timer = MULTIPLIER_DURATION
    elif p_type == "shield":
        shield_active = True
        shield_timer = SHIELD_DURATION
        shield_entity.enabled = True

    update_powerup_hud()

def deactivate_shield():
    global shield_active, shield_timer
    shield_active = False
    shield_timer = 0.0
    shield_entity.enabled = False
    update_powerup_hud()

def award_coin_collection():
    global coin_score, coin_points_earned
    coin_score += 1
    mult = COIN_MULTIPLIER_FACTOR if multiplier_timer > 0 else 1
    coin_points_earned += COIN_BASE_POINTS * mult
    hud_coins.text = f"{coin_score}"

def end_game():
    global game_state, best_score, best_distance, lifetime_coins, coins_saved_this_run
    global touch_active, swipe_triggered_this_touch
    global resume_countdown_timer, resume_countdown_last_display
    if game_state == "GAME_OVER":
        return
    game_state = "GAME_OVER"
    resume_countdown_timer = 0.0
    resume_countdown_last_display = None
    countdown_panel.enabled = False
    touch_active = False
    swipe_triggered_this_touch = False
    hud_panel.enabled = False
    touch_controls_panel.enabled = False

    stop_running_animation()
    set_idle_pose()

    is_new_best = run_score > best_score
    if is_new_best:
        best_score = run_score
    if distance > best_distance:
        best_distance = distance

    if not coins_saved_this_run:
        lifetime_coins += coin_score
        coins_saved_this_run = True

    save_game_data()

    new_best_badge.enabled = is_new_best
    go_stats.text = f"Final Score: {run_score}\nDistance: {int(distance)} m\nCoins Collected: {coin_score}\nBest Score: {best_score}"
    game_over_panel.enabled = True

def restart_game():
    global game_state, current_lane, distance, coin_score, coin_points_earned, run_score, world_speed
    global is_jumping, jump_velocity, is_sliding, slide_timer
    global magnet_timer, multiplier_timer, shield_active, shield_timer
    global recent_patterns, recent_coin_patterns, recent_powerup_types, coins_saved_this_run, last_safe_lane
    global next_powerup_spawn_distance, pending_powerup_spawn
    global touch_active, swipe_triggered_this_touch, touch_started_on_ui
    global resume_countdown_timer, resume_countdown_last_display

    current_lane = 1
    last_safe_lane = 1
    distance = 0.0
    coin_score = 0
    coin_points_earned = 0
    run_score = 0
    world_speed = INITIAL_WORLD_SPEED
    is_jumping = False
    jump_velocity = 0.0
    is_sliding = False
    slide_timer = 0.0
    magnet_timer = 0.0
    multiplier_timer = 0.0
    shield_active = False
    shield_timer = 0.0
    recent_patterns = []
    recent_coin_patterns = []
    recent_powerup_types = []
    coins_saved_this_run = False
    next_powerup_spawn_distance = random.uniform(POWERUP_MIN_GAP, POWERUP_MAX_GAP)
    pending_powerup_spawn = False
    touch_active = False
    swipe_triggered_this_touch = False
    touch_started_on_ui = False
    resume_countdown_timer = 0.0
    resume_countdown_last_display = None
    countdown_panel.enabled = False

    player.position = (LANES[current_lane], GROUND_Y, 0)
    player.scale_y = 1.0
    shield_entity.enabled = False
    hud_coins.text = "0"
    update_powerup_hud()

    play_running_animation()

    for coin in coins:
        coin.enabled = False
        coin.collected = False
        coin.y = -100

    for pw in powerups:
        recycle_powerup(pw)

    initial_z = 45
    spacing = 38
    for i, row_data in enumerate(obstacle_rows):
        row_data["z"] = initial_z + (i * spacing)
        spawn_row_pattern(i, row_data["z"])

    spawn_coin_trail(1, 14, forced_pattern="straight")
    spawn_coin_trail(0, 62, forced_pattern="diagonal_right")
    spawn_coin_trail(2, 108, forced_pattern="diagonal_left")

    game_over_panel.enabled = False
    help_panel.enabled = False
    pause_panel.enabled = False
    hud_panel.enabled = True
    game_state = "PLAYING"
    refresh_touch_buttons_visibility()

# ------------------------- SWIPE & TOUCH GESTURE LOGIC ----
def evaluate_swipe_gesture(dx, dy):
    global swipe_triggered_this_touch
    if swipe_triggered_this_touch or touch_started_on_ui or game_state != "PLAYING":
        return

    abs_dx = abs(dx)
    abs_dy = abs(dy)
    if max(abs_dx, abs_dy) < SWIPE_THRESHOLD:
        return

    swipe_triggered_this_touch = True
    if abs_dx >= abs_dy:
        if dx < 0:
            move_lane(-1)
        else:
            move_lane(1)
    else:
        if dy > 0:
            start_jump()
        else:
            start_slide()

def process_touch_gestures():
    global touch_active, touch_start_pos, swipe_triggered_this_touch, touch_started_on_ui

    if not IS_MOBILE or game_state != "PLAYING":
        touch_active = False
        swipe_triggered_this_touch = False
        return

    if mouse.position is None:
        return

    curr_pos = Vec2(mouse.position.x, mouse.position.y)

    if mouse.left:
        if not touch_active:
            touch_active = True
            touch_start_pos = curr_pos
            swipe_triggered_this_touch = False
            touch_started_on_ui = bool(mouse.hovered_entity is not None and mouse.hovered_entity.parent in (hud_panel, touch_controls_panel, pause_btn))
        elif touch_start_pos is not None and not swipe_triggered_this_touch and not touch_started_on_ui:
            evaluate_swipe_gesture(curr_pos.x - touch_start_pos.x, curr_pos.y - touch_start_pos.y)
    else:
        if touch_active and touch_start_pos is not None and not swipe_triggered_this_touch and not touch_started_on_ui:
            evaluate_swipe_gesture(curr_pos.x - touch_start_pos.x, curr_pos.y - touch_start_pos.y)
        touch_active = False
        touch_start_pos = None
        swipe_triggered_this_touch = False
        touch_started_on_ui = False

# ------------------------- INPUT --------------------------
def input(key):
    global game_state

    if key == "escape":
        if game_state == "PLAYING":
            open_pause_menu()
        elif game_state == "PAUSED":
            resume_game()
        elif game_state == "MENU" and help_panel.enabled:
            close_help_panel()
        return

    if game_state != "PLAYING":
        return

    if key in ("space", "up arrow"):
        start_jump()

    if key in ("down arrow", "s"):
        start_slide()

    if key in ("a", "left arrow"):
        move_lane(-1)
    elif key in ("d", "right arrow"):
        move_lane(1)

# ------------------------- COLLISION DETECTION HELPER -----
def _check_obstacle_collision(obs):
    if not obs.enabled or getattr(obs, "hit_processed", False):
        return False

    prev_z = getattr(obs, "prev_z", obs.z)
    curr_z = obs.z

    # Ignore obstacles already passed behind the player
    if prev_z < player.z - 1.5 and curr_z < player.z - 1.5:
        return False

    hit_rx = getattr(obs, "hit_rx", 0.85)
    hit_rz = getattr(obs, "hit_rz", 0.85)
    player_rz = 0.55

    # Continuous / swept Z overlap across [prev_z, curr_z]
    z_min = min(prev_z, curr_z) - hit_rz
    z_max = max(prev_z, curr_z) + hit_rz
    z_overlap = (z_max >= player.z - player_rz) and (z_min <= player.z + player_rz)
    if not z_overlap:
        return False

    # Lane / horizontal overlap check
    same_lane = abs(player.x - obs.x) < hit_rx
    if not same_lane:
        return False

    otype = getattr(obs, "obstacle_type", "car")
    can_clear = False

    if otype == "car":
        # Requires a jump high enough to clear the car while not sliding
        if is_jumping and not is_sliding and player.y > 1.05:
            can_clear = True
    elif otype == "bike":
        # Requires a jump high enough to clear the bike while not sliding
        if is_jumping and not is_sliding and player.y > 0.90:
            can_clear = True
    elif otype == "low_barrier":
        # Requires sliding underneath; jumping or running upright does not clear it
        if is_sliding and not is_jumping and player.y <= 0.50:
            can_clear = True
    elif otype == "normal_barrier":
        # Must switch lanes; neither jumping nor sliding clears a normal barrier
        can_clear = False

    if can_clear:
        return False

    obs.hit_processed = True
    return True

# ------------------------- UPDATE -------------------------
def update():
    global distance, coin_score, coin_points_earned, run_score, world_speed
    global is_jumping, jump_velocity, is_sliding, slide_timer
    global magnet_timer, multiplier_timer, shield_active, shield_timer
    global next_powerup_spawn_distance, pending_powerup_spawn
    global game_state, resume_countdown_timer, resume_countdown_last_display

    ar = getattr(window, "aspect_ratio", 1.6)
    if last_aspect_ratio is None or abs(ar - last_aspect_ratio) > 0.02:
        apply_screen_layout()

    if game_state == "RESUME_COUNTDOWN":
        resume_countdown_timer -= time.dt
        if resume_countdown_timer > 0:
            lbl, col = _get_countdown_label_and_color(resume_countdown_timer)
            if lbl != resume_countdown_last_display:
                resume_countdown_last_display = lbl
                countdown_text.text = lbl
                countdown_text.color = col
        else:
            resume_countdown_timer = 0.0
            resume_countdown_last_display = None
            countdown_panel.enabled = False
            game_state = "PLAYING"
            play_running_animation()
            update_powerup_hud()
            refresh_touch_buttons_visibility()
        return

    if game_state != "PLAYING":
        return

    process_touch_gestures()

    world_speed = min(MAX_WORLD_SPEED, INITIAL_WORLD_SPEED + (distance * 0.015))

    if is_jumping:
        jump_velocity -= GRAVITY * time.dt
        player.y += jump_velocity * time.dt
        if player.y <= GROUND_Y:
            player.y = GROUND_Y
            jump_velocity = 0.0
            is_jumping = False

    if is_sliding:
        slide_timer -= time.dt
        if slide_timer <= 0:
            is_sliding = False
            player.scale_y = 1.0

    # Update Power-Up Timers & Visual Effects (only while PLAYING)
    status_bits = []
    if magnet_timer > 0:
        magnet_timer = max(0.0, magnet_timer - time.dt)
        if magnet_timer > 0:
            status_bits.append("MAGNET PULLING COINS")

    if multiplier_timer > 0:
        multiplier_timer = max(0.0, multiplier_timer - time.dt)
        if multiplier_timer > 0:
            status_bits.append("2X COIN SCORE")

    if shield_active or shield_timer > 0:
        shield_timer = max(0.0, shield_timer - time.dt)
        if shield_timer <= 0:
            deactivate_shield()
        else:
            shield_active = True
            shield_entity.enabled = True
            shield_entity.scale = (
                1.75 + math.sin(time.time() * 8) * 0.06,
                2.05 + math.sin(time.time() * 8) * 0.06,
                1.75 + math.sin(time.time() * 8) * 0.06
            )
            status_bits.append("SHIELD PROTECTED")

    hud_status.text = "  |  ".join(status_bits)
    update_powerup_hud()

    distance += world_speed * time.dt
    run_score = int(distance + coin_points_earned)

    hud_score.text = f"SCORE: {run_score}"
    hud_distance.text = f"{int(distance)} m"
    hud_coins.text = f"{coin_score}"

    if distance >= next_powerup_spawn_distance or pending_powerup_spawn:
        if try_spawn_single_powerup():
            speed_scale = 1.0 + max(0.0, (world_speed - INITIAL_WORLD_SPEED) / (MAX_WORLD_SPEED - INITIAL_WORLD_SPEED)) * 0.25
            next_powerup_spawn_distance = distance + (random.uniform(POWERUP_MIN_GAP, POWERUP_MAX_GAP) * speed_scale)

    for seg in road_segments:
        seg.z -= world_speed * time.dt
        if seg.z < -80:
            seg.z += 200

    for seg in ground_segments:
        seg.z -= world_speed * time.dt
        if seg.z < -80:
            seg.z += 200

    for obj in moving_objects:
        obj.z -= world_speed * time.dt
        if obj.z < -35:
            obj.z += 120
            if hasattr(obj, "fixed_x"):
                obj.x = obj.fixed_x

    # Snapshot previous Z before moving obstacle rows
    for obs in obstacles:
        obs.prev_z = obs.z if obs.enabled else -1000.0

    for i, row_data in enumerate(obstacle_rows):
        obs_indices = [i * 2, i * 2 + 1]
        row_data["z"] -= world_speed * time.dt
        for obs_idx in obs_indices:
            obs = obstacles[obs_idx]
            if obs.enabled:
                obs.z = row_data["z"]

        if row_data["z"] < -10:
            valid_zs = [r["z"] for r in obstacle_rows if r["z"] != float('inf')]
            max_row_z = max(valid_zs) if valid_zs else 110.0
            spacing = max(38.0, world_speed * 1.4)
            new_z = max_row_z + spacing
            spawn_row_pattern(i, new_z)

    for coin in coins:
        if not coin.enabled:
            continue

        coin.z -= world_speed * time.dt
        coin.rotation_y += 220 * time.dt
        if not IS_MOBILE and hasattr(coin, "sparkle_phase"):
            pulse = 1.0 + 0.12 * math.sin(time.time() * 9 + coin.sparkle_phase)
            coin.scale = (COIN_SCALE[0] * pulse, COIN_SCALE[1], COIN_SCALE[2] * pulse)

        if magnet_timer > 0 and not coin.collected:
            dx = coin.x - player.x
            dy = coin.y - (player.y + 0.75)
            dz = coin.z - player.z
            dist_to_player = math.sqrt(dx * dx + dy * dy + dz * dz)
            if dist_to_player <= MAGNET_ATTRACT_RADIUS and coin.z >= player.z - 1.5:
                pull_speed = min(24.0, 14.0 + world_speed * 0.25)
                coin.x = max(-COIN_MAX_ROAD_X, min(COIN_MAX_ROAD_X, lerp(coin.x, player.x, pull_speed * time.dt)))
                coin.z = lerp(coin.z, player.z, pull_speed * time.dt)
                coin.y = lerp(coin.y, player.y + 0.75, pull_speed * time.dt)

        if (
            not coin.collected
            and abs(player.x - coin.x) < COIN_COLLECT_RX
            and abs(player.z - coin.z) < COIN_COLLECT_RZ
            and abs((player.y + 0.75) - coin.y) < COIN_COLLECT_RY
        ):
            coin.collected = True
            coin.enabled = False
            coin.y = -100
            award_coin_collection()
            continue

        if coin.z < -10:
            coin.enabled = False
            coin.collected = False
            coin.y = -100

    for pw in powerups:
        if not pw.enabled or getattr(pw, "collected", False):
            continue

        pw.z -= world_speed * time.dt
        pw.rotation_y += pw.rotation_speed * time.dt
        if hasattr(pw, "base_y"):
            pw.y = pw.base_y + math.sin(time.time() * 5.5 + getattr(pw, "bob_phase", 0.0)) * 0.14

        if abs(player.x - pw.x) < 1.45 and abs(player.z - pw.z) < 1.85:
            p_type = pw.powerup_type
            recycle_powerup(pw)
            activate_powerup(p_type)
            continue

        if pw.z < -10:
            recycle_powerup(pw)

    for obs in obstacles:
        if _check_obstacle_collision(obs):
            if shield_active and shield_timer > 0:
                obs.enabled = False
                obs.z = -1000
                obs.prev_z = -1000
                deactivate_shield()
                break
            else:
                end_game()
                break

app.run()