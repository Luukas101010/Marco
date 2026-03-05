import minescript
import time
import threading
import math

# Settings
TARGET_YAW = 0
TARGET_PITCH = -59

TOGGLE_KEY = 80  # P
WARP_KEY = 79    # O

CHECK_INTERVAL = 0.05  # row check interval for movement
ROW_END_THRESHOLD = 0.015
ROW_SWITCH_COOLDOWN = 1.0  # seconds

running = False


def get_position():
    pos = minescript.player().position
    return pos[0], pos[1], pos[2]


def distance_xz(a, b):
    dx = a[0] - b[0]
    dz = a[2] - b[2]
    return math.sqrt(dx * dx + dz * dz)


def stop_all():
    minescript.player_press_left(False)
    minescript.player_press_right(False)
    minescript.player_press_forward(False)
    minescript.player_press_attack(False)


def ultra_smooth_rotate(target_yaw, target_pitch):
    """Continuously rotate head towards target ultra-smoothly (no snapping)."""
    global running
    SMOOTH_FACTOR = 0.03       # smaller = smoother
    HIGH_FREQ_INTERVAL = 0.01  # 10ms update

    while running:
        current_yaw, current_pitch = minescript.player().yaw, minescript.player().pitch

        # Shortest yaw difference with wrapping
        yaw_diff = (target_yaw - current_yaw + 180) % 360 - 180
        pitch_diff = target_pitch - current_pitch

        # Break only if extremely close (like 0.05°)
        if abs(yaw_diff) < 0.05 and abs(pitch_diff) < 0.05:
            break

        # Move a tiny fraction toward target each tick
        new_yaw = (current_yaw + yaw_diff * SMOOTH_FACTOR) % 360
        new_pitch = current_pitch + pitch_diff * SMOOTH_FACTOR
        new_pitch = max(min(new_pitch, 90), -90)

        minescript.player_set_orientation(new_yaw, new_pitch)

        time.sleep(HIGH_FREQ_INTERVAL)


def serpentine_walk():
    """Always W forward, A/D serpentine, switch at row end with 1-second delay and single detection per row."""
    global running

    go_left = True
    last_pos = get_position()
    last_switch_time = time.time() - ROW_SWITCH_COOLDOWN
    row_ended = False

    # Hold W and attack
    minescript.player_press_forward(True)
    minescript.player_press_attack(True)

    # Press initial strafe key
    if go_left:
        minescript.player_press_left(True)
    else:
        minescript.player_press_right(True)

    while running:
        time.sleep(CHECK_INTERVAL)

        pos = get_position()
        dist = distance_xz(pos, last_pos)

        # Row end detection
        if dist < ROW_END_THRESHOLD and not row_ended and (time.time() - last_switch_time) >= ROW_SWITCH_COOLDOWN:
            minescript.echo("Row end detected - switching direction")

            # Release current strafe key
            if go_left:
                minescript.player_press_left(False)
            else:
                minescript.player_press_right(False)

            # Switch direction
            go_left = not go_left
            last_switch_time = time.time()
            row_ended = True

            # Press new strafe key
            if go_left:
                minescript.player_press_left(True)
            else:
                minescript.player_press_right(True)

        elif dist >= ROW_END_THRESHOLD:
            row_ended = False

        last_pos = pos

    stop_all()


def on_toggle():
    global running

    if running:
        running = False
        stop_all()
        minescript.echo("smooth_look: stopped")
    else:
        running = True
        minescript.echo("smooth_look: rotating head...")

        # Rotate head smoothly and wait until complete
        ultra_smooth_rotate(TARGET_YAW, TARGET_PITCH)

        minescript.echo("Head rotation complete, starting serpentine walk.")
        serpentine_walk()
        running = False


def warp_garden():
    minescript.echo("Warping to Garden")
    minescript.chat("/warp garden")


def main():
    minescript.echo("smooth_look loaded")
    minescript.echo("P = start/stop | O = warp garden")

    with minescript.EventQueue() as event_queue:
        event_queue.register_key_listener()

        while True:
            event = event_queue.get()
            if event.type == minescript.EventType.KEY and event.action == 1:
                if event.key == TOGGLE_KEY:
                    threading.Thread(target=on_toggle, daemon=True).start()
                if event.key == WARP_KEY:
                    warp_garden()


if __name__ == "__main__":
    main()
