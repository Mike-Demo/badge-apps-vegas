"""Breathe: short guided breathing exercises for the GitHub Universe 2026 badge."""

import os
import sys

APP_DIR = "/system/apps/breathe"
if os.getcwd() == APP_DIR:
    sys.path.insert(0, APP_DIR)
else:
    try:
        os.stat(APP_DIR)
    except OSError as error:
        if error.args[0] != 2 and error.args[0] != 44:
            raise
        try:
            import js
        except ImportError:
            raise error
    else:
        os.chdir(APP_DIR)
        sys.path.insert(0, APP_DIR)

try:
    BUTTON_SELECT
    legacy_simulator = False
except NameError:
    # try.badgewa.re simulates a Tufty rather than the 2026 badge.
    import js
    legacy_simulator = True
    BUTTON_LEFT = BUTTON_A
    BUTTON_RIGHT = BUTTON_B
    BUTTON_SELECT = BUTTON_C
    BUTTON_BACK = object()


def pressed(button):
    if legacy_simulator:
        if button is BUTTON_BACK:
            return (badge.held(BUTTON_A) and badge.held(BUTTON_B)
                    and (badge.pressed(BUTTON_A) or badge.pressed(BUTTON_B)))
        if button is BUTTON_LEFT and badge.held(BUTTON_B):
            return False
        if button is BUTTON_RIGHT and badge.held(BUTTON_A):
            return False
    return badge.pressed(button)

screen.antialias = image.X4

BG = color.rgb(20, 24, 28)
PILL = color.rgb(28, 34, 40)
WHITE = color.rgb(255, 255, 255)
GREY = color.rgb(154, 165, 177)
DIM = color.rgb(66, 76, 88)
TEAL_RGB = (73, 219, 255)
MINT_RGB = (110, 231, 183)
AMBER_RGB = (251, 191, 36)
VIOLET_RGB = (167, 139, 250)
TEAL = color.rgb(*TEAL_RGB)

F_TITLE = font.futile
F_BIG = font.ignore
F_BODY = font.nope
F_SMALL = font.sins

MENU_PATH = "/system/apps/menu"
DURATIONS = (10, 30, 60, 90, 120)

# Segments are (word, seconds, orb size at start, orb size at end, colour).
TECHNIQUES = (
    (
        "Box Breathing", "Focus", "4-4-4-4",
        (("INHALE", 4, 0, 1, TEAL_RGB), ("HOLD", 4, 1, 1, AMBER_RGB),
         ("EXHALE", 4, 1, 0, VIOLET_RGB), ("HOLD", 4, 0, 0, AMBER_RGB)),
    ),
    (
        "4-7-8 Relax", "Calm", "4-7-8",
        (("INHALE", 4, 0, 1, TEAL_RGB), ("HOLD", 7, 1, 1, AMBER_RGB),
         ("EXHALE", 8, 1, 0, VIOLET_RGB)),
    ),
    (
        "Ocean 5-5", "Steady", "5-5",
        (("INHALE", 5, 0, 1, TEAL_RGB), ("EXHALE", 5, 1, 0, VIOLET_RGB)),
    ),
    (
        "Quick Reset", "sigh", "2+1-6",
        (("INHALE", 2, 0, 0.7, TEAL_RGB), ("INHALE+", 1, 0.7, 1, TEAL_RGB),
         ("EXHALE", 6, 1, 0, VIOLET_RGB)),
    ),
)

HOME, DURATION, SESSION, COMPLETE = range(4)

state = HOME
selected = 0
duration_index = 2
elapsed = 0
paused = False
breaths = 0


def cycle_ms(tech):
    return sum(seg[1] for seg in tech[3]) * 1000


def about_breaths(tech, seconds):
    return max(1, round(seconds * 1000 / cycle_ms(tech)))


def ease(p):
    return p * p * (3 - 2 * p)


def rgb(c, alpha=255):
    return color.rgb(c[0], c[1], c[2], alpha)


def text_width(text, fnt):
    screen.font = fnt
    return screen.measure_text(text)[0]


def draw_text(text, x, y, fnt, pen):
    screen.font = fnt
    screen.pen = pen
    screen.text(text, x, y)


def draw_centered(text, cx, y, fnt, pen):
    draw_text(text, cx - text_width(text, fnt) / 2, y, fnt, pen)


def draw_pill(x, y, w, h, pen):
    screen.pen = pen
    screen.shape(shape.rounded_rectangle(x, y, w, h, h / 2))


def draw_orb(cx, cy, r, c):
    for grow, alpha in ((9, 22), (6, 40), (3, 70)):
        screen.pen = rgb(c, alpha)
        screen.shape(shape.circle(cx, cy, r + grow))
    screen.pen = rgb(c)
    screen.shape(shape.circle(cx, cy, r))


def draw_footer(text):
    draw_pill(4, screen.height - 16, screen.width - 8, 14, PILL)
    draw_centered(text, screen.width / 2, screen.height - 15, F_SMALL, GREY)


def start_session():
    global state, elapsed, paused
    state = SESSION
    elapsed = 0
    paused = False


def locate(tech, t_ms):
    """Return (segment, ms into segment, segment length) within the repeating cycle."""
    t = t_ms % cycle_ms(tech)
    for seg in tech[3]:
        length = seg[1] * 1000
        if t < length:
            return seg, t, length
        t -= length
    seg = tech[3][-1]
    return seg, seg[1] * 1000, seg[1] * 1000


def format_time(ms):
    s = (ms + 999) // 1000
    return "%d:%02d" % (s // 60, s % 60)


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def draw_home():
    w = screen.width
    draw_centered("BREATHE", w / 2, 1, F_TITLE, WHITE)
    draw_centered("Calm down. Focus.", w / 2, 26, F_BODY, GREY)

    row_x, row_w, row_h, row_y0, step = 6, w - 12, 13, 42, 15

    # Glow goes under every pill so neighbouring rows stay crisp.
    y = row_y0 + selected * step
    for grow, alpha in ((2, 30), (1, 55)):
        screen.pen = rgb(TEAL_RGB, alpha)
        screen.shape(shape.rounded_rectangle(
            row_x - grow, y - grow, row_w + grow * 2, row_h + grow * 2,
            (row_h + grow * 2) / 2))

    for i, tech in enumerate(TECHNIQUES):
        y = row_y0 + i * step
        on = i == selected
        draw_pill(row_x, y, row_w, row_h, PILL)
        if on:
            screen.pen = TEAL
            screen.shape(shape.rounded_rectangle(row_x, y, row_w, row_h, row_h / 2).stroke(1))
        draw_text(tech[0], row_x + 6, y + 1, F_SMALL, WHITE if on else GREY)
        pattern = tech[2]
        draw_text(pattern, row_x + row_w - 6 - text_width(pattern, F_SMALL), y + 1,
                  F_SMALL, TEAL if on else GREY)

    draw_footer("UP/DN Choose  SELECT Start")


def draw_duration():
    w = screen.width
    tech = TECHNIQUES[selected]
    seconds = DURATIONS[duration_index]

    draw_centered(tech[0], w / 2, 2, F_BODY, WHITE)
    draw_centered(tech[1] + "  " + tech[2], w / 2, 17, F_SMALL, GREY)

    draw_centered("%ds" % seconds, w / 2, 36, F_BIG, TEAL)
    draw_text("<", 8, 36, F_BIG, TEAL if duration_index > 0 else DIM)
    draw_text(">", w - 8 - text_width(">", F_BIG), 36, F_BIG,
              TEAL if duration_index < len(DURATIONS) - 1 else DIM)

    n = about_breaths(tech, seconds)
    draw_centered("About " + plural(n, "full breath"), w / 2, 72, F_BODY, GREY)

    gap = 14
    x0 = w / 2 - gap * (len(DURATIONS) - 1) / 2
    for i in range(len(DURATIONS)):
        on = i == duration_index
        screen.pen = TEAL if on else DIM
        screen.shape(shape.circle(x0 + i * gap, 92, 3 if on else 2))

    draw_footer("L/R Time  SELECT Begin  BACK")


def draw_session():
    w, h = screen.width, screen.height
    tech = TECHNIQUES[selected]
    total = DURATIONS[duration_index] * 1000
    seg, into, length = locate(tech, elapsed)
    word, _secs, f0, f1, tint = seg

    frac = f0 + (f1 - f0) * ease(into / length)
    draw_orb(w / 2, 44, 8 + 14 * frac, tint)

    draw_text(tech[0], 4, 1, F_SMALL, GREY)
    remaining = format_time(total - elapsed)
    draw_text(remaining, w - 4 - text_width(remaining, F_SMALL), 1, F_SMALL, WHITE)

    if paused:
        draw_centered("PAUSED", w / 2, 73, F_TITLE, WHITE)
    else:
        left = (length - into + 999) // 1000
        draw_centered("%s %d" % (word, left), w / 2, 73, F_TITLE, rgb(tint))

    bar_x, bar_w, bar_y = 8, w - 16, 101
    draw_pill(bar_x, bar_y, bar_w, 3, PILL)
    fill = bar_w * elapsed / total
    if fill >= 3:
        draw_pill(bar_x, bar_y, fill, 3, TEAL)
    draw_centered("Cycle %d" % (elapsed // cycle_ms(tech) + 1), w / 2, h - 14, F_SMALL, GREY)


def draw_complete():
    w = screen.width
    tech = TECHNIQUES[selected]
    draw_orb(w / 2, 19, 10, MINT_RGB)
    draw_centered("Well done.", w / 2, 38, F_TITLE, WHITE)
    draw_centered("You took %ds to reset." % DURATIONS[duration_index], w / 2, 64, F_BODY, WHITE)
    draw_centered("%s - %s" % (plural(breaths, "breath"), tech[0]), w / 2, 82, F_SMALL, GREY)
    draw_footer("SELECT Again  BACK Menu")


def update():
    global state, selected, duration_index, elapsed, paused, breaths

    if state == HOME:
        if pressed(BUTTON_UP):
            selected = (selected - 1) % len(TECHNIQUES)
        if pressed(BUTTON_DOWN):
            selected = (selected + 1) % len(TECHNIQUES)
        if pressed(BUTTON_SELECT):
            state = DURATION
        elif pressed(BUTTON_BACK):
            return MENU_PATH
    elif state == DURATION:
        if pressed(BUTTON_LEFT):
            duration_index = max(0, duration_index - 1)
        if pressed(BUTTON_RIGHT):
            duration_index = min(len(DURATIONS) - 1, duration_index + 1)
        if pressed(BUTTON_SELECT):
            start_session()
        elif pressed(BUTTON_BACK):
            state = HOME
    elif state == SESSION:
        if pressed(BUTTON_BACK):
            state = DURATION
        else:
            if pressed(BUTTON_SELECT):
                paused = not paused
            if not paused:
                total = DURATIONS[duration_index] * 1000
                elapsed = min(total, elapsed + badge.ticks_delta)
                if elapsed >= total:
                    breaths = about_breaths(TECHNIQUES[selected], DURATIONS[duration_index])
                    state = COMPLETE
    elif state == COMPLETE:
        if pressed(BUTTON_SELECT):
            start_session()
        elif pressed(BUTTON_BACK):
            if legacy_simulator:
                state = HOME
            else:
                return MENU_PATH

    screen.pen = BG
    screen.rectangle(0, 0, screen.width, screen.height)
    if state == HOME:
        draw_home()
    elif state == DURATION:
        draw_duration()
    elif state == SESSION:
        draw_session()
    else:
        draw_complete()
    return None


run(update)
