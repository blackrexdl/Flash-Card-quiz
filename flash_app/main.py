import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import random, json, os, threading, time, math

# Safe import for sound; won’t crash if missing.
try:
    from playsound import playsound
except ImportError:
    os.system("pip install playsound==1.2.2")
    try:
        from playsound import playsound
    except Exception:
        playsound = None

# ===================== CONFIG =====================
PRIMARY_COLOR = "#0E0F1A"        # deep background
SECONDARY_COLOR = "#1F2335"      # card background
ACCENT_COLOR = "#FF7F50"         # coral buttons
BUTTON_COLOR = "#22C55E"         # green buttons
LEADERBOARD_COLOR = "#2563EB"    # blue buttons
TEXT_COLOR = "#5456EC"           # white text
WINDOW_SIZE = "900x600"
QUESTION_TIME = 30               # seconds per question
SAVE_FILE = "flashcard_progress.json"
LEADERBOARD_FILE = "flashcard_leaderboard.json"
SOUND_CORRECT = "correct.mp3"
SOUND_WRONG = "wrong.mp3"
# ==================================================

class FlashcardProSmooth:
    def __init__(self, root):
        self.root = root
        self.root.title("Ultimate Python Flashcard Game")
        self.root.geometry(WINDOW_SIZE)
        self.root.configure(bg=PRIMARY_COLOR)

        # --- Background canvas (placed behind everything, fully responsive) ---
        self.bg_canvas = tk.Canvas(self.root, highlightthickness=0, bd=0)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        # lower the *widget* (not canvas items), use tk.call to avoid tag_lower error
        try:
            self.root.update_idletasks()
            self.bg_canvas.tk.call("lower", self.bg_canvas._w)
        except Exception:
            pass

        # Gradient state
        self.gradient_steps = 96
        self.gradient_pos = 0
        self._rects = []
        self._palette = []
        self._anim_job = None

        # Particles state
        self._particles = []
        self._particle_items = []
        self._num_particles = 28

        # Game state
        self.questions = []
        self.current_index = 0
        self.score = 0
        self.timer = QUESTION_TIME
        self.timer_id = None
        self.current_options = []
        self.answered = False
        self.leaderboard_open = False
        self.leaderboard_window = None

        # UI + animations
        self.setup_ui()
        self.root.bind("<Configure>", self._on_resize)
        self._build_gradient_items()
        self._create_particles()
        self._animate_gradient()

    # ===================== UI =====================
    def setup_ui(self):
        self.title_label = tk.Label(
            self.root, text="Python Flashcard Game",
            font=("Helvetica", 28, "bold"), fg=TEXT_COLOR, bg=PRIMARY_COLOR
        )
        self.title_label.pack(pady=(16, 8))

        # Card
        self.card_frame = tk.Frame(self.root, bg=SECONDARY_COLOR, bd=5, relief="ridge")
        self.card_frame.pack(fill="both", expand=True, padx=20, pady=(8, 12))

        self.question_label = tk.Label(
            self.card_frame, text="Load questions to start!",
            font=("Helvetica", 22), fg=TEXT_COLOR, bg=SECONDARY_COLOR,
            wraplength=800, justify="center"
        )
        self.question_label.pack(expand=True, padx=16, pady=24)

        # Options
        self.options_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.options_frame.pack(pady=(0, 6))
        self.option_buttons = []
        for i in range(4):
            btn = tk.Button(
                self.options_frame, text=f"Option {i+1}",
                font=("Helvetica", 14), bg=BUTTON_COLOR, fg=TEXT_COLOR,
                width=22, relief="raised", bd=3,
                activebackground="#16A34A", activeforeground=TEXT_COLOR,
                command=lambda idx=i: self.check_answer(idx),
            )
            btn.grid(row=i // 2, column=i % 2, padx=12, pady=12)
            self.option_buttons.append(btn)

        # Controls
        self.control_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.control_frame.pack(pady=(0, 8))

        self.load_btn = tk.Button(
            self.control_frame, text="Load Questions", width=14,
            font=("Helvetica", 14), bg=ACCENT_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.load_questions
        ); self.load_btn.grid(row=0, column=0, padx=10, pady=6)

        self.prev_btn = tk.Button(
            self.control_frame, text="Previous", width=14,
            font=("Helvetica", 14), bg=BUTTON_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.prev_question
        ); self.prev_btn.grid(row=0, column=1, padx=10, pady=6)

        self.next_btn = tk.Button(
            self.control_frame, text="Next", width=14,
            font=("Helvetica", 14), bg=BUTTON_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.next_question
        ); self.next_btn.grid(row=0, column=2, padx=10, pady=6)

        self.save_btn = tk.Button(
            self.control_frame, text="Save Progress", width=14,
            font=("Helvetica", 14), bg=ACCENT_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.save_progress
        ); self.save_btn.grid(row=0, column=3, padx=10, pady=6)

        self.leaderboard_btn = tk.Button(
            self.control_frame, text="Leaderboard", width=14,
            font=("Helvetica", 14), bg=LEADERBOARD_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.show_leaderboard
        ); self.leaderboard_btn.grid(row=0, column=4, padx=10, pady=6)

        self.add_question_btn = tk.Button(
            self.control_frame, text="Add Question", width=14,
            font=("Helvetica", 14), bg=ACCENT_COLOR, fg=TEXT_COLOR, bd=3,
            relief="raised", command=self.add_question_manual
        ); self.add_question_btn.grid(row=0, column=5, padx=10, pady=6)

        # Info + timer bar
        self.info_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.info_frame.pack(fill="x", pady=(0, 6))

        self.score_label = tk.Label(self.info_frame, text="Score: 0",
            font=("Helvetica", 16, "bold"), fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.score_label.pack(side="left", padx=20)

        self.timer_label = tk.Label(self.info_frame, text=f"Time: {self.timer}",
            font=("Helvetica", 16, "bold"), fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.timer_label.pack(side="right", padx=20)

        self.timer_bar_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.timer_bar_frame.pack(fill="x", padx=44, pady=(0, 0))
        self.timer_bar_canvas = tk.Canvas(
            self.timer_bar_frame, height=8, bg=PRIMARY_COLOR,
            highlightthickness=0, bd=0
        )
        self.timer_bar_canvas.pack(fill="x")
        self.timer_bar_rect = self.timer_bar_canvas.create_rectangle(
            0, 0, 0, 8, fill="#F59E0B", outline=""
        )

        self.status_label = tk.Label(
            self.root, text="", font=("Helvetica", 13),
            fg=TEXT_COLOR, bg=PRIMARY_COLOR
        )
        self.status_label.pack(pady=(0, 10))

        self.load_progress()
        self._add_button_hover_effects()

    # ===================== Manual add =====================
    def add_question_manual(self):
        q = simpledialog.askstring("Add Question", "Enter the question:")
        if not q: return
        ans = simpledialog.askstring("Add Answer", "Enter the correct answer:")
        if not ans: return
        opts = []
        for i in range(3):
            o = simpledialog.askstring("Add Option", f"Enter wrong option {i+1}:")
            if o: opts.append(o)
        options = [ans] + opts
        random.shuffle(options)
        self.questions.append({"question": q, "answer": ans, "options": options})
        messagebox.showinfo("Added", "Question added successfully!")
        if len(self.questions) == 1:
            self.current_index = 0
            self.update_question()

    # ===================== QUESTIONS =====================
    def load_questions(self):
        files = filedialog.askopenfilenames(
            title="Select question files",
            filetypes=(("Text Files", "*.txt"),)
        )
        if not files: return
        if self.timer_id:
            try: self.root.after_cancel(self.timer_id)
            except: pass
            self.timer_id = None

        self.questions.clear()
        for file in files:
            with open(file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line: continue
                    parts = line.split("|")
                    if len(parts) >= 2:
                        self.questions.append({
                            "question": parts[0],
                            "answer": parts[1],
                            "options": parts[1:] if len(parts) > 2 else None
                        })

        if not self.questions:
            messagebox.showwarning("No Questions", "No valid questions found!")
            return

        random.shuffle(self.questions)
        self.current_index = 0
        self.score = 0
        self.answered = False
        self.leaderboard_open = False
        self.update_question()
        self.update_score()

    def update_question(self):
        if not self.questions: return
        if self.timer_id:
            try: self.root.after_cancel(self.timer_id)
            except: pass
            self.timer_id = None

        self.answered = False
        q = self.questions[self.current_index]
        self.question_label.config(text=q["question"], fg=TEXT_COLOR, bg=SECONDARY_COLOR)
        self.title_label.config(
            text=f"Python Flashcard Game  ({self.current_index+1}/{len(self.questions)})"
        )

        if q.get("options"):
            options = list(q["options"])
        else:
            options = [q["answer"]] + [f"Option {random.randint(1,99)}" for _ in range(3)]
        while len(options) < 4:
            options.append(f"Option {random.randint(1,99)}")
        random.shuffle(options)
        self.current_options = options

        for idx, btn in enumerate(self.option_buttons):
            btn.config(text=options[idx], bg=BUTTON_COLOR, fg=TEXT_COLOR, state="normal")

        self.timer = QUESTION_TIME
        self.timer_label.config(text=f"Time: {self.timer}")
        self._update_timer_bar()
        self.timer_id = self.root.after(1000, self.update_timer)
        self.status_label.config(text="")

    def check_answer(self, idx):
        if not self.current_options or self.answered: return
        self.answered = True

        selected = self.current_options[idx]
        correct = self.questions[self.current_index]["answer"]

        for b in self.option_buttons: b.config(state="disabled")

        if selected == correct:
            self.score += 1
            self.option_buttons[idx].config(bg="#F59E0B")  # gold
            self.status_label.config(text="Correct!")
            threading.Thread(target=self._safe_sound, args=(SOUND_CORRECT,), daemon=True).start()
        else:
            self.option_buttons[idx].config(bg="#EF4444")  # red
            self.status_label.config(text=f"Wrong. Answer: {correct}")
            threading.Thread(target=self._safe_sound, args=(SOUND_WRONG,), daemon=True).start()

        self.update_score()

        if self.timer_id:
            try: self.root.after_cancel(self.timer_id)
            except: pass
            self.timer_id = None

        self.timer = 0
        self.timer_label.config(text=f"Time: {self.timer}")
        self._update_timer_bar()

        # small pause before next question
        self.root.after(600, self.next_question)

    def update_timer(self):
        if self.answered: return
        self.timer_label.config(text=f"Time: {self.timer}")
        self._update_timer_bar()

        if self.timer > 0:
            self.timer -= 1
            self.timer_id = self.root.after(1000, self.update_timer)
        else:
            for b in self.option_buttons: b.config(state="disabled")
            self.status_label.config(text="Time's up!")
            self.root.after(400, self.next_question)

    def next_question(self):
        if not self.questions: return
        # If this was last question => show results once
        if self.current_index >= len(self.questions) - 1:
            if not self.leaderboard_open:
                self.leaderboard_open = True
                self.update_leaderboard()
                self.show_leaderboard()
            return
        self.current_index += 1
        self.update_question()

    def prev_question(self):
        if self.questions:
            self.current_index = (self.current_index - 1) % len(self.questions)
            self.update_question()

    def update_score(self):
        self.score_label.config(text=f"Score: {self.score}")
        self._pulse_score()

    # ===================== SAVE / LEADERBOARD =====================
    def save_progress(self):
        data = {
            "current_index": self.current_index,
            "score": self.score,
            "questions": self.questions
        }
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        self.update_leaderboard()
        self.status_label.config(text="Progress & score saved!")

    def load_progress(self):
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.questions = data.get("questions", [])
            self.current_index = data.get("current_index", 0)
            self.score = data.get("score", 0)
            if self.questions:
                self.update_question()
                self.update_score()

    def update_leaderboard(self):
        leaderboard = []
        if os.path.exists(LEADERBOARD_FILE):
            try:
                with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
                    leaderboard = json.load(f)
            except Exception:
                leaderboard = []
        # Normalize: ensure each entry is a dict with score/total
        new_entry = {"score": self.score, "total": len(self.questions)}
        leaderboard.append(new_entry)
        clean_entries = []
        for entry in leaderboard:
            if isinstance(entry, dict) and "score" in entry and "total" in entry:
                clean_entries.append(entry)
            elif isinstance(entry, int):  # legacy int only
                clean_entries.append({"score": entry, "total": len(self.questions)})
        leaderboard = sorted(clean_entries, key=lambda x: x.get("score", 0), reverse=True)[:5]
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(leaderboard, f, ensure_ascii=False, indent=4)

    def show_leaderboard(self):
        if self.leaderboard_window and self.leaderboard_window.winfo_exists():
            self.leaderboard_window.lift()
            return

        leaderboard = []
        if os.path.exists(LEADERBOARD_FILE):
            try:
                with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
                    leaderboard = json.load(f)
            except Exception:
                leaderboard = []

        w = tk.Toplevel(self.root)
        self.leaderboard_window = w
        w.title("Results")
        w.configure(bg=PRIMARY_COLOR)
        w.geometry("380x440")
        w.resizable(False, False)

        tk.Label(
            w, text="Results", font=("Helvetica", 20, "bold"),
            fg=TEXT_COLOR, bg=PRIMARY_COLOR
        ).pack(pady=12)

        tk.Label(
            w, text=f"Your score: {self.score} / {len(self.questions)}",
            font=("Helvetica", 16, "bold"), fg="#F59E0B", bg=PRIMARY_COLOR
        ).pack(pady=(0, 10))

        tk.Label(
            w, text="Top Scores", font=("Helvetica", 14),
            fg=TEXT_COLOR, bg=PRIMARY_COLOR
        ).pack(pady=(0, 6))

        scores_frame = tk.Frame(w, bg=PRIMARY_COLOR)
        scores_frame.pack(pady=4, fill="x")

        if leaderboard:
            for i, entry in enumerate(leaderboard):
                tk.Label(
                    scores_frame,
                    text=f"{i+1}. {entry.get('score', 0)} / {entry.get('total', 0)} correct",
                    font=("Helvetica", 14),
                    fg=TEXT_COLOR, bg=PRIMARY_COLOR, anchor="w"
                ).pack(fill="x", padx=32, pady=3)
        else:
            tk.Label(
                scores_frame, text="No scores yet.",
                font=("Helvetica", 14), fg=TEXT_COLOR, bg=PRIMARY_COLOR
            ).pack(pady=8)

        btns = tk.Frame(w, bg=PRIMARY_COLOR)
        btns.pack(pady=14)
        tk.Button(
            btns, text="Start Again", font=("Helvetica", 14),
            bg=LEADERBOARD_COLOR, fg=TEXT_COLOR, width=12, relief="raised", bd=3,
            command=lambda: (w.destroy(), self.restart_game())
        ).grid(row=0, column=0, padx=8)
        tk.Button(
            btns, text="Close", font=("Helvetica", 14),
            bg=ACCENT_COLOR, fg=TEXT_COLOR, width=12, relief="raised", bd=3,
            command=lambda: (setattr(self, "leaderboard_window", None), w.destroy())
        ).grid(row=0, column=1, padx=8)
        tk.Button(
            btns, text="Back to Home", font=("Helvetica", 14),
            bg=BUTTON_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3,
            command=lambda: (w.destroy(), self.restart_game())
        ).grid(row=1, column=0, columnspan=2, pady=8)

        def _on_close():
            self.leaderboard_window = None
            w.destroy()
        w.protocol("WM_DELETE_WINDOW", _on_close)

    def restart_game(self):
        if self.timer_id:
            try: self.root.after_cancel(self.timer_id)
            except: pass
            self.timer_id = None
        self.current_index = 0
        self.score = 0
        self.answered = False
        self.leaderboard_open = False
        if self.questions:
            self.update_question()
            self.update_score()
        else:
            self.question_label.config(text="Load questions to start!", fg=TEXT_COLOR, bg=SECONDARY_COLOR)
            self.timer = QUESTION_TIME
            self.timer_label.config(text=f"Time: {self.timer}")
            self._update_timer_bar()

    def _update_timer_bar(self):
        if not hasattr(self, "timer_bar_canvas") or not self.timer_bar_canvas.winfo_exists():
            return
        try:
            total_width = max(1, self.timer_bar_canvas.winfo_width())
            remaining = max(0, self.timer) / max(1, QUESTION_TIME)
            bar_width = int(total_width * remaining)
            self.timer_bar_canvas.coords(self.timer_bar_rect, 0, 0, bar_width, 8)
        except Exception:
            pass

    # ===================== HELPERS (BG / Particles / UI effects) =====================
    def _safe_sound(self, path):
        try:
            if playsound and path and os.path.exists(path):
                playsound(path, False)
        except Exception:
            pass

    def _on_resize(self, event):
        # throttle rebuilds during resize for smoothness
        if hasattr(self, "_resize_job") and self._resize_job:
            try: self.root.after_cancel(self._resize_job)
            except Exception: pass
        self._resize_job = self.root.after(80, self._rebuild_bg)

    def _rebuild_bg(self):
        try:
            # keep canvas filling and behind everything
            self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
            self.bg_canvas.tk.call("lower", self.bg_canvas._w)
        except Exception:
            pass
        self._build_gradient_items()
        self._sync_particle_count()

    def _build_gradient_items(self):
        cw = max(1, self.bg_canvas.winfo_width())
        ch = max(1, self.bg_canvas.winfo_height())

        # Precompute a professional palette sweep
        anchors = [(14, 15, 26), (31, 35, 53), (39, 32, 90)]
        self._palette = []
        for i in range(self.gradient_steps):
            t = i / (self.gradient_steps - 1)
            if t < 0.5:
                u = t * 2
                r = int(anchors[0][0] + (anchors[1][0] - anchors[0][0]) * u)
                g = int(anchors[0][1] + (anchors[1][1] - anchors[0][1]) * u)
                b = int(anchors[0][2] + (anchors[1][2] - anchors[0][2]) * u)
            else:
                u = (t - 0.5) * 2
                r = int(anchors[1][0] + (anchors[2][0] - anchors[1][0]) * u)
                g = int(anchors[1][1] + (anchors[2][1] - anchors[1][1]) * u)
                b = int(anchors[1][2] + (anchors[2][2] - anchors[1][2]) * u)
            self._palette.append(f"#{r:02x}{g:02x}{b:02x}")

        # Clear and rebuild stripes
        for rid in self._rects:
            try: self.bg_canvas.delete(rid)
            except Exception: pass
        self._rects = []

        stripe_w = math.ceil(cw / self.gradient_steps)
        x = 0
        for i in range(self.gradient_steps):
            rid = self.bg_canvas.create_rectangle(
                x, 0, min(cw, x + stripe_w), ch, outline="", fill=self._palette[i]
            )
            self._rects.append(rid)
            x += stripe_w

    def _animate_gradient(self):
        # shift palette for subtle motion
        self.gradient_pos = (self.gradient_pos + 1) % self.gradient_steps
        steps = self.gradient_steps
        cw = max(1, self.bg_canvas.winfo_width())
        ch = max(1, self.bg_canvas.winfo_height())
        stripe_w = math.ceil(cw / steps)

        # update colors + ensure full coverage always
        for i, rid in enumerate(self._rects):
            idx = (i + self.gradient_pos) % steps
            try:
                self.bg_canvas.itemconfig(rid, fill=self._palette[idx])
                x0 = i * stripe_w
                self.bg_canvas.coords(rid, x0, 0, min(cw, x0 + stripe_w), ch)
            except Exception:
                pass

        # particles tick
        self._tick_particles()

        # keep canvas behind everything
        try:
            self.bg_canvas.tk.call("lower", self.bg_canvas._w)
        except Exception:
            pass

        # ~30 FPS
        self._anim_job = self.root.after(33, self._animate_gradient)

    # ------- Particles -------
    def _create_particles(self):
        # wipe old items
        for it in self._particle_items:
            try: self.bg_canvas.delete(it)
            except Exception: pass
        self._particles.clear()
        self._particle_items.clear()

        cw = max(1, self.bg_canvas.winfo_width())
        ch = max(1, self.bg_canvas.winfo_height())
        for _ in range(self._num_particles):
            r = random.randint(6, 14)
            x = random.randint(0, cw)
            y = random.randint(0, ch)
            vx = random.uniform(-0.6, 0.6)
            vy = random.uniform(-0.6, 0.6)
            color = "#3B2E8F"  # subtle indigo glow
            oid = self.bg_canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="")
            self._particles.append([x, y, vx, vy, r])
            self._particle_items.append(oid)

    def _sync_particle_count(self):
        cw = max(1, self.bg_canvas.winfo_width())
        ch = max(1, self.bg_canvas.winfo_height())
        target = max(16, min(60, (cw * ch) // 35000))
        if target != self._num_particles:
            self._num_particles = target
            self._create_particles()

    def _tick_particles(self):
        cw = max(1, self.bg_canvas.winfo_width())
        ch = max(1, self.bg_canvas.winfo_height())
        for i, p in enumerate(self._particles):
            x, y, vx, vy, r = p
            x += vx
            y += vy
            # bounce
            if x - r < 0:
                x = r; vx = abs(vx)
            elif x + r > cw:
                x = cw - r; vx = -abs(vx)
            if y - r < 0:
                y = r; vy = abs(vy)
            elif y + r > ch:
                y = ch - r; vy = -abs(vy)
            p[0], p[1], p[2], p[3] = x, y, vx, vy
            try:
                self.bg_canvas.coords(self._particle_items[i], x-r, y-r, x+r, y+r)
            except Exception:
                pass

    # ------- Micro UI effects -------
    def _pulse_score(self):
        try:
            self.score_label.config(fg="#F59E0B")
            self.root.after(180, lambda: self.score_label.config(fg=TEXT_COLOR))
        except Exception:
            pass

    def _add_button_hover_effects(self):
        def on_enter(e):
            try: e.widget.config(relief="solid")
            except Exception: pass
        def on_leave(e):
            try: e.widget.config(relief="raised")
            except Exception: pass
        buttons = [self.load_btn, self.prev_btn, self.next_btn,
                   self.save_btn, self.leaderboard_btn, self.add_question_btn] + self.option_buttons
        for b in buttons:
            b.bind("<Enter>", on_enter)
            b.bind("<Leave>", on_leave)

# ===================== RUN =====================
if __name__ == "__main__":
    root = tk.Tk()
    app = FlashcardProSmooth(root)
    root.mainloop()