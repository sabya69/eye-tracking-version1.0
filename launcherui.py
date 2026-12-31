"""Eye-control sidebar.  Put this file beside tracker.py.
   python launcherui.py            calibrate, then show the sidebar
   python launcherui.py --sidebar  sidebar only (test with a normal mouse)
"""
import os, sys, subprocess, ctypes, time
import tkinter as tk
import pyautogui

pyautogui.FAILSAFE = False
BG, BTN, HOVER, FG = "#1f2328", "#343a42", "#0f6cbd", "#ffffff"
FONT = ("Segoe UI", 13, "bold")


def no_focus(win):
    """Keep the typing/scrolling target focused when our buttons are clicked (Windows)."""
    if sys.platform != "win32":
        return
    win.update_idletasks()
    u = ctypes.windll.user32
    hwnd = u.GetParent(win.winfo_id())
    u.SetWindowLongW(hwnd, -20, u.GetWindowLongW(hwnd, -20) | 0x08000000 | 0x80)


def mouse_click(x, y, button="left", times=1):
    """Send all clicks in one burst, so the eye tracker cannot move the cursor in between."""
    if sys.platform != "win32":
        pyautogui.click(x, y, clicks=times, interval=0, button=button)
        return
    u = ctypes.windll.user32
    down, up = (0x0002, 0x0004) if button == "left" else (0x0008, 0x0010)
    u.SetCursorPos(x, y)
    for _ in range(times):
        u.mouse_event(down, 0, 0, 0, 0)
        u.mouse_event(up, 0, 0, 0, 0)


def button(parent, text, cmd, **kw):
    b = tk.Button(parent, text=text, command=cmd, bg=BTN, fg=FG, font=FONT, relief="flat",
                  activebackground=HOVER, activeforeground=FG, **kw)
    b.bind("<Enter>", lambda e: b.config(bg=HOVER))
    b.bind("<Leave>", lambda e: b.config(bg=BTN))
    return b


class Sidebar(tk.Tk):
    def __init__(self):
        super().__init__()
        self.sw, self.sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.popup = None
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg=BG)
        self.geometry(f"130x{self.sh - 80}+{self.sw - 130}+0")
        for text, cmd in [("◎\nPrecise", self.precise),
                          ("⌨\nKeyboard", self.keyboard),
                          ("▣\nTab", self.task_view),
                          ("↕\nScroll", lambda: self.pick(self.scroll)),
                          ("✕\nExit", self.destroy)]:
            button(self, text, cmd).pack(fill="both", expand=True, padx=8, pady=8)
        no_focus(self)
        self.stay_on_top()

    def stay_on_top(self):
        self.attributes("-topmost", True)
        self.lift()
        self.after(500, self.stay_on_top)

    # ── helpers ──────────────────────────────────────────────
    def window(self, w, h, x, y, alpha=1.0):
        """Open one popup at a time, kept inside the screen."""
        self.close()
        win = self.popup = tk.Toplevel(self, bg=BG)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", alpha)
        x = max(0, min(x, self.sw - w))
        y = max(0, min(y, self.sh - h))
        win.geometry(f"{w}x{h}+{x}+{y}")
        no_focus(win)
        return win

    def close(self):
        if self.popup:
            self.popup.destroy()
            self.popup = None

    def pick(self, then):
        """Dim the screen; the next click chooses the target point."""
        o = self.window(self.sw, self.sh, 0, 0, alpha=0.25)

        def chosen(e):
            x, y = e.x_root, e.y_root
            self.close()
            then(x, y)

        o.bind("<Button-1>", chosen)
        button(o, "Cancel", self.close).place(relx=0.5, y=20, width=200, height=80, anchor="n")

    # ── 1. precise click ─────────────────────────────────────
    def precise(self, size=480, step=10, lock_after=0.8):
        """The pad follows the cursor, locks when it rests, and follows again if it leaves."""
        win = self.window(size, size, *pyautogui.position(), alpha=0.7)
        c = tk.Canvas(win, bg=BG, highlightthickness=0)
        c.pack(fill="both", expand=True)
        pos = list(pyautogui.position())        # the point that will be clicked
        anchor, since, locked, selected = list(pos), time.time(), False, False
        busy = False                            # True while a selecting click is under way

        def draw():
            x, y = round(pos[0]), round(pos[1])
            wx = max(0, min(x - size // 2, self.sw - size))
            wy = max(0, min(y - size // 2, self.sh - size))
            win.geometry(f"+{wx}+{wy}")
            c.delete("cross")
            cx, cy = x - wx, y - wy
            c.create_oval(cx - 70, cy - 70, cx + 70, cy + 70, outline="", tags="cross",
                          fill="#8ec5ff" if selected else "#b7f0c0" if locked else "white")
            c.create_line(cx - 18, cy, cx + 18, cy, fill="red", width=2, tags="cross")
            c.create_line(cx, cy - 18, cx, cy + 18, fill="red", width=2, tags="cross")

        def follow():
            nonlocal since, locked, selected
            if self.popup is not win:           # pad was closed
                return
            if busy:                            # pad is stepped aside: do not move it back
                self.after(15, follow)
                return
            x, y = pyautogui.position()
            outside = not (0 <= x - win.winfo_x() < size and 0 <= y - win.winfo_y() < size)
            if locked and outside:
                locked = selected = False
            if not locked and x < self.sw - 130:    # never chase the cursor onto the sidebar
                if abs(x - anchor[0]) > 35 or abs(y - anchor[1]) > 35:
                    anchor[:], since = (x, y), time.time()
                locked = time.time() - since >= lock_after
                # glide towards the cursor; land exactly on it when locking
                k = 1 if locked else 0.35
                pos[0] += (x - pos[0]) * k
                pos[1] += (y - pos[1]) * k
                draw()
            self.after(15, follow)

        def select(e):
            """A click on the white circle selects the item under the cross, once."""
            nonlocal selected, busy
            cx, cy = e.x_root - round(pos[0]), e.y_root - round(pos[1])
            if not locked or selected or cx * cx + cy * cy > 70 * 70:
                return
            selected = busy = True              # a second slow click would rename a file
            win.geometry(f"+{self.sw * 2}+0")   # step aside so the click reaches the item

            def send():
                mouse_click(round(pos[0]), round(pos[1]))
                self.after(150, back)

            def back():
                nonlocal busy
                if self.popup is win:
                    draw()
                    win.update_idletasks()
                    busy = False

            self.after(80, send)

        def nudge(dx, dy):
            nonlocal selected
            selected = False
            pos[0] += dx
            pos[1] += dy
            draw()

        def click(btn, times=1):
            self.close()
            self.after(150, lambda: mouse_click(round(pos[0]), round(pos[1]), btn, times))

        mid, far = size // 2, size - 50
        for text, cmd, px, py in [
                ("▲", lambda: nudge(0, -step), mid, 50), ("▼", lambda: nudge(0, step), mid, far),
                ("◀", lambda: nudge(-step, 0), 50, mid), ("▶", lambda: nudge(step, 0), far, mid),
                ("Double", lambda: click("left", 2), 50, 50), ("✕", self.close, far, 50),
                ("Left", lambda: click("left"), 50, far), ("Right", lambda: click("right"), far, far)]:
            button(win, text, cmd).place(x=px, y=py, width=90, height=90, anchor="center")
        c.bind("<Button-1>", select)
        draw()
        follow()

    # ── 2. keyboard ──────────────────────────────────────────
    def keyboard(self):
        w, h = min(1000, self.sw - 140), 380
        win = self.window(w, h, (self.sw - 130 - w) // 2, self.sh - h - 50)
        rows = [list("1234567890"), list("qwertyuiop"), list("asdfghjkl"),
                list("zxcvbnm") + [",", "."], ["Close", "Space", "⌫", "Enter"]]
        keys = {"Space": "space", "⌫": "backspace", "Enter": "enter"}
        for row in rows:
            f = tk.Frame(win, bg=BG)
            f.pack(fill="both", expand=True)
            for k in row:
                if k == "Close":
                    cmd = self.close
                else:
                    cmd = lambda k=k: pyautogui.press(keys.get(k, k))
                button(f, k.upper() if len(k) == 1 else k, cmd, width=1).pack(
                    side="left", fill="both", expand=True, padx=3, pady=3)

    # ── 3. task view ─────────────────────────────────────────
    def task_view(self):
        self.close()
        pyautogui.hotkey("win", "tab")
        self.after(700, self.task_panel)

    def task_panel(self):
        win = self.window(720, 110, (self.sw - 720) // 2, self.sh - 170)

        def finish(key):
            pyautogui.press(key)
            self.close()

        for text, cmd in [("◀", lambda: pyautogui.press("left")), ("▶", lambda: pyautogui.press("right")),
                          ("▲", lambda: pyautogui.press("up")), ("▼", lambda: pyautogui.press("down")),
                          ("Open", lambda: finish("enter")), ("Close", lambda: finish("esc"))]:
            button(win, text, cmd, width=1).pack(side="left", fill="both", expand=True, padx=4, pady=4)

    # ── 4. scroll ────────────────────────────────────────────
    def scroll(self, x, y):
        win = self.window(120, 420, self.sw - 260, (self.sh - 420) // 2)

        def roll(amount):
            pyautogui.moveTo(x, y)
            pyautogui.scroll(amount)

        for text, cmd in [("▲\nUp", lambda: roll(300)), ("▼\nDown", lambda: roll(-300)),
                          ("Close", self.close)]:
            button(win, text, cmd).pack(fill="both", expand=True, padx=6, pady=6)


def run_tracker():
    """Calibrate with your tracker, then start the sidebar as a second process."""
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    from tracker import AttentionTracker

    class Tracker(AttentionTracker):
        bar = None

        def _publish_pose(self, *args):      # called once per frame by run()
            super()._publish_pose(*args)
            if self.bar and self.bar.poll() is not None:
                self.cap.release()           # Exit pressed: end the session cleanly

    t = Tracker()
    t.calibrate(duration=3)
    t.bar = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--sidebar"])
    try:
        t.run()
    finally:
        if t.bar.poll() is None:
            t.bar.terminate()


if __name__ == "__main__":
    if "--sidebar" in sys.argv:
        Sidebar().mainloop()
    else:
        run_tracker()