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


BAR_W, BAR_H = 900, 100


def minimize_vscode():
    """Minimise every open VS Code window (Windows only)."""
    if sys.platform != "win32":
        return
    u = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def check(hwnd, _):
        title = ctypes.create_unicode_buffer(512)
        u.GetWindowTextW(ctypes.c_void_p(hwnd), title, 512)
        if u.IsWindowVisible(ctypes.c_void_p(hwnd)) and title.value.endswith("Visual Studio Code"):
            u.ShowWindow(ctypes.c_void_p(hwnd), 6)
        return True

    u.EnumWindows(check, 0)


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
        self.geometry(f"{BAR_W}x{BAR_H}+{(self.sw - BAR_W) // 2}+0")
        self.attributes("-alpha", 0.75)        # see-through, with labels still readable
        for text, cmd in [("◎  Precise", self.precise),
                          ("⌨  Keyboard", self.keyboard),
                          ("▣  Tab", self.task_view),
                          ("↕  Scroll", self.scroll),
                          ("✕  Exit", self.destroy)]:
            button(self, text, cmd, width=1).pack(side="left", fill="both", expand=True, padx=6, pady=8)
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
            on_bar = y < BAR_H and abs(x - self.sw // 2) < BAR_W // 2
            if not locked and not on_bar:       # never chase the cursor onto the bar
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

    # ── 2. keyboard (your NeoKeyboard from neo_ui.py) ────────
    def keyboard(self, at_top=False):
        from neo_ui import NeoKeyboard
        w, h = min(1500, self.sw), min(560, self.sh * 55 // 100)
        win = self.window(w, h, (self.sw - w) // 2, BAR_H if at_top else self.sh - h - 50)
        caps = False
        keys = {"⌫": "backspace", "Space": "space", "|◄": "home", "◄": "left",
                "►": "right", "►|": "end"}

        def type_key(key):                      # goes to Word, Notepad or any focused app
            if key == "Undo":
                pyautogui.hotkey("ctrl", "z")
            elif key == "Redo":
                pyautogui.hotkey("ctrl", "y")
            elif key == "Delete":               # "Clear all" (your keyboard asks twice)
                pyautogui.hotkey("ctrl", "a")
                pyautogui.press("delete")
            elif key in keys:
                pyautogui.press(keys[key])
            else:
                pyautogui.write(key.upper() if caps else key.lower())

        def toggle_caps():
            nonlocal caps
            caps = not caps
            caps_btn.config(text="CAPS" if caps else "caps")

        white = "#FFFFFF"
        win.config(bg=white)
        holder = tk.Frame(win, bg=white)        # your keyboard takes its background from this
        kb = NeoKeyboard(holder, on_key=type_key)
        top, edit = tk.Frame(win, bg=white), tk.Frame(win, bg=white)

        def add(row, text, cmd):
            b = button(row, text, cmd, width=1)
            light, dark = "#E8ECF6", "#1F2A4D"
            b.config(bg=light, fg=dark, activebackground="#BFD4FF", activeforeground=dark)
            b.bind("<Enter>", lambda e: b.config(bg="#BFD4FF"))
            b.bind("<Leave>", lambda e: b.config(bg=light))
            b.pack(side="left", fill="both", expand=True, padx=3, pady=3)
            return b

        for text, name in [("QWERTY", "normal"), ("ABC", "alpha"), ("Cluster", "cluster")]:
            add(top, text, lambda n=name: kb.set_layout(n))
        caps_btn = add(top, "caps", toggle_caps)
        for ch in [",", "!", "@", "-"]:
            add(top, ch, lambda c=ch: pyautogui.write(c))
        add(top, "Move ↕", lambda: self.keyboard(not at_top))
        add(top, "Close", self.close)
        for text, combo in [("Enter", ["enter"]), ("Tab", ["tab"]), ("Esc", ["esc"]),
                            ("Select all", ["ctrl", "a"]), ("Copy", ["ctrl", "c"]),
                            ("Cut", ["ctrl", "x"]), ("Paste", ["ctrl", "v"]),
                            ("Save", ["ctrl", "s"])]:
            add(edit, text, lambda c=combo: pyautogui.hotkey(*c))
        top.pack(fill="x", ipady=6)
        edit.pack(fill="x", ipady=6)
        holder.pack(fill="both", expand=True)
        kb.pack(fill="both", expand=True)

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
    def scroll(self):
        """Scrolls wherever the cursor last rested, so look at another window to switch."""
        w, h = 130, 600
        win = self.window(w, h, self.sw - w - 10, (self.sh - h) // 2, alpha=0.8)
        target = [self.sw // 2, self.sh // 2]
        anchor, since = [0, 0], time.time()

        def watch():
            nonlocal since
            if self.popup is not win:
                return
            x, y = pyautogui.position()
            on_panel = 0 <= x - win.winfo_x() < w and 0 <= y - win.winfo_y() < h
            on_bar = y < BAR_H and abs(x - self.sw // 2) < BAR_W // 2
            if abs(x - anchor[0]) > 35 or abs(y - anchor[1]) > 35:
                anchor[:], since = (x, y), time.time()
            elif not on_panel and not on_bar and time.time() - since >= 0.8:
                target[:] = (x, y)
            self.after(100, watch)

        def roll(amount):
            pyautogui.moveTo(*target)
            pyautogui.scroll(amount)

        for text, cmd in [("▲▲\nFast up", lambda: roll(900)), ("▲\nUp", lambda: roll(300)),
                          ("▼\nDown", lambda: roll(-300)), ("▼▼\nFast down", lambda: roll(-900)),
                          ("Close", self.close)]:
            button(win, text, cmd, height=1).pack(fill="both", expand=True, padx=6, pady=5)
        watch()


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
        minimize_vscode()               # this process starts only after calibration
        Sidebar().mainloop()
    else:
        run_tracker()