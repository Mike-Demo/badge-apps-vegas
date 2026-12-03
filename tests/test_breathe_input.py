import pathlib
import sys
import types
import unittest
from unittest.mock import patch


SOURCE = (pathlib.Path(__file__).resolve().parents[1] /
          "badge/apps/breathe/__init__.py").read_text()


class FakeBadge:
    def __init__(self):
        self.down = set()
        self.new = set()
        self.ticks_delta = 0

    def pressed(self, button):
        return button in self.new

    def held(self, button):
        return button in self.down


def load_app(logical):
    badge = FakeBadge()
    namespace = {
        "badge": badge,
        "screen": types.SimpleNamespace(),
        "image": types.SimpleNamespace(X4=4),
        "color": types.SimpleNamespace(rgb=lambda *args: args),
        "font": types.SimpleNamespace(futile=1, ignore=2, nope=3, sins=4),
        "run": lambda update: None,
        "BUTTON_UP": "up",
        "BUTTON_DOWN": "down",
    }
    if logical:
        namespace.update(BUTTON_LEFT="left", BUTTON_RIGHT="right",
                         BUTTON_SELECT="select", BUTTON_BACK="back")
    else:
        namespace.update(BUTTON_A="A", BUTTON_B="B", BUTTON_C="C")
    with patch("os.getcwd", return_value="/"), \
         patch("os.stat", side_effect=OSError(44, "not found")), \
         patch.dict(sys.modules, {"js": types.ModuleType("js")}):
        exec(compile(SOURCE, "breathe/__init__.py", "exec"), namespace)
    for name in ("draw_home", "draw_duration", "draw_session", "draw_complete"):
        namespace[name] = lambda: None
    namespace["screen"].width = 160
    namespace["screen"].height = 120
    namespace["screen"].rectangle = lambda *args: None
    return namespace, badge


def press(app, badge, *buttons):
    badge.down = set(buttons)
    badge.new = set(buttons)
    result = app["update"]()
    badge.down.clear()
    badge.new.clear()
    return result


class InputTests(unittest.TestCase):
    def test_logical_controls_are_unchanged(self):
        app, badge = load_app(logical=True)
        press(app, badge, "select")
        self.assertEqual(app["state"], app["DURATION"])
        press(app, badge, "left")
        self.assertEqual(app["duration_index"], 1)
        press(app, badge, "back")
        self.assertEqual(app["state"], app["HOME"])

    def test_tufty_simulator_controls_and_back_chord(self):
        app, badge = load_app(logical=False)
        press(app, badge, "C")
        self.assertEqual(app["state"], app["DURATION"])
        press(app, badge, "A")
        self.assertEqual(app["duration_index"], 1)
        press(app, badge, "B")
        self.assertEqual(app["duration_index"], 2)
        press(app, badge, "A", "B")
        self.assertEqual(app["state"], app["HOME"])
        self.assertEqual(app["duration_index"], 2)

    def test_non_missing_path_errors_are_not_suppressed(self):
        with patch("os.getcwd", return_value="/"), \
             patch("os.stat", side_effect=OSError(13, "permission denied")):
            with self.assertRaises(OSError):
                exec(compile(SOURCE, "breathe/__init__.py", "exec"), {})

    def test_missing_app_directory_is_not_suppressed_on_badge(self):
        with patch("os.getcwd", return_value="/"), \
             patch("os.stat", side_effect=OSError(2, "not found")), \
             patch.dict(sys.modules, {"js": None}):
            with self.assertRaises(OSError):
                exec(compile(SOURCE, "breathe/__init__.py", "exec"), {})


if __name__ == "__main__":
    unittest.main()
