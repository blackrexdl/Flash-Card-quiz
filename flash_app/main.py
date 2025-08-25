import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import random, json, os, threading, time
import platform

try:
    from playsound import playsound
except ImportError:
    os.system("pip install playsound==1.2.2")  # Install cross-platform playsound
    from playsound import playsound

# ===================== CONFIG =====================
PRIMARY_COLOR = "#1E1E2E"  # Dark background for main window
SECONDARY_COLOR = "#2A2A3D"  # Light card background
ACCENT_COLOR = "#FF7F50"  # Coral for add/save buttons
BUTTON_COLOR = "#4CAF50"  # Green for next/prev buttons
LEADERBOARD_COLOR = "#2196F3"  # Blue for leaderboard button
TEXT_COLOR = "#1391EC"  # White text for contrast
WINDOW_SIZE = "900x600"
QUESTION_TIME = 20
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

        self.questions = []
        self.current_index = 0
        self.score = 0
        self.timer = QUESTION_TIME
        self.timer_id = None
        self.current_options = []

        self.bg_color_value = 0
        self.bg_direction = 1

        self.setup_ui()
        self.animate_bg()
    
    # ===================== UI =====================
    def setup_ui(self):
        self.title_label = tk.Label(self.root, text="Python Flashcard Game", font=("Helvetica", 28, "bold"),
                                    fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.title_label.pack(pady=25)

        self.card_frame = tk.Frame(self.root, bg=SECONDARY_COLOR, bd=5, relief="ridge")
        self.card_frame.pack(pady=30, padx=30, fill="both", expand=True)

        self.question_label = tk.Label(self.card_frame, text="Load questions to start!", font=("Helvetica", 22),
                                       fg=TEXT_COLOR, bg=SECONDARY_COLOR, wraplength=800, justify="center")
        self.question_label.pack(expand=True, pady=60)

        self.options_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.options_frame.pack(pady=20)
        self.option_buttons = []
        for i in range(4):
            btn = tk.Button(self.options_frame, text=f"Option {i+1}", font=("Helvetica", 14), bg=BUTTON_COLOR,
                            fg=TEXT_COLOR, width=22, relief="raised", bd=3, command=lambda idx=i: self.check_answer(idx))
            btn.grid(row=i // 2, column=i % 2, padx=15, pady=15)
            self.option_buttons.append(btn)

        # Control buttons
        self.control_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.control_frame.pack(pady=20)

        self.load_btn = tk.Button(self.control_frame, text="Load Questions", font=("Helvetica", 14),
                                  bg=ACCENT_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.load_questions)
        self.load_btn.grid(row=0, column=0, padx=15, pady=10)

        self.prev_btn = tk.Button(self.control_frame, text="Previous", font=("Helvetica", 14),
                                  bg=BUTTON_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.prev_question)
        self.prev_btn.grid(row=0, column=1, padx=15, pady=10)

        self.next_btn = tk.Button(self.control_frame, text="Next", font=("Helvetica", 14),
                                  bg=BUTTON_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.next_question)
        self.next_btn.grid(row=0, column=2, padx=15, pady=10)

        self.save_btn = tk.Button(self.control_frame, text="Save Progress", font=("Helvetica", 14),
                                  bg=ACCENT_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.save_progress)
        self.save_btn.grid(row=0, column=3, padx=15, pady=10)

        self.leaderboard_btn = tk.Button(self.control_frame, text="Leaderboard", font=("Helvetica", 14),
                                         bg=LEADERBOARD_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.show_leaderboard)
        self.leaderboard_btn.grid(row=0, column=4, padx=15, pady=10)

        # New button for manual question input
        self.add_question_btn = tk.Button(self.control_frame, text="Add Question", font=("Helvetica", 14),
                                          bg=ACCENT_COLOR, fg=TEXT_COLOR, width=14, relief="raised", bd=3, command=self.add_question_manual)
        self.add_question_btn.grid(row=0, column=5, padx=15, pady=10)

        # Info
        self.info_frame = tk.Frame(self.root, bg=PRIMARY_COLOR)
        self.info_frame.pack(pady=15, fill="x")

        self.score_label = tk.Label(self.info_frame, text="Score: 0", font=("Helvetica", 16, "bold"),
                                    fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.score_label.pack(side="left", padx=30)

        self.timer_label = tk.Label(self.info_frame, text=f"Time: {self.timer}", font=("Helvetica", 16, "bold"),
                                    fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.timer_label.pack(side="right", padx=30)

        self.status_label = tk.Label(self.root, text="", font=("Helvetica", 14), fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        self.status_label.pack(pady=(0,15))

        self.load_progress()

    # ===================== QUESTIONS =====================
    def load_questions(self):
        files = filedialog.askopenfilenames(title="Select question files", filetypes=(("Text Files", "*.txt"),))
        if not files: return
        self.questions.clear()
        for file in files:
            with open(file, "r", encoding="utf-8") as f:
                for line in f.readlines():
                    if line.strip():
                        parts = line.strip().split("|")
                        if len(parts) >= 2:
                            self.questions.append({"question": parts[0], "answer": parts[1], "options": parts[1:] if len(parts)>2 else None})
        if not self.questions:
            messagebox.showwarning("No Questions", "No valid questions found!")
            return
        random.shuffle(self.questions)
        self.current_index = 0
        self.score = 0
        self.update_question()
        self.update_score()

    def update_question(self):
        if not self.questions: return
        q = self.questions[self.current_index]
        self.question_label.config(text=q["question"], fg=TEXT_COLOR, bg=SECONDARY_COLOR)
        # Options
        if q["options"]:
            options = q["options"]
            while len(options)<4: options.append(f"Option {random.randint(1,99)}")
            random.shuffle(options)
        else:
            options = [q["answer"]] + [f"Option {random.randint(1,99)}" for _ in range(3)]
            random.shuffle(options)
        self.current_options = options
        for idx, btn in enumerate(self.option_buttons): btn.config(text=options[idx], bg=BUTTON_COLOR, fg=TEXT_COLOR)
        self.timer = QUESTION_TIME
        self.update_timer()
        self.status_label.config(text="")

    def check_answer(self, idx):
        selected = self.current_options[idx]
        correct = self.questions[self.current_index]["answer"]
        if selected == correct:
            self.score += 1
            self.option_buttons[idx].config(bg="#FFD700")
            threading.Thread(target=lambda: playsound(SOUND_CORRECT, False)).start()
        else:
            self.option_buttons[idx].config(bg="#FF4500")
            threading.Thread(target=lambda: playsound(SOUND_WRONG, False)).start()
        self.update_score()
        self.root.after(500, self.next_question)

    def next_question(self):
        if self.questions:
            self.current_index = (self.current_index+1)%len(self.questions)
            self.update_question()

    def prev_question(self):
        if self.questions:
            self.current_index = (self.current_index-1)%len(self.questions)
            self.update_question()

    def update_score(self):
        self.score_label.config(text=f"Score: {self.score}")

    def update_timer(self):
        self.timer_label.config(text=f"Time: {self.timer}")
        if self.timer > 0:
            self.timer -= 1
            self.timer_id = self.root.after(1000, self.update_timer)
        else:
            self.next_question()

    # ===================== SAVE / LEADERBOARD =====================
    def save_progress(self):
        data = {"current_index": self.current_index,"score": self.score,"questions": self.questions}
        with open(SAVE_FILE,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=4)
        self.update_leaderboard()
        self.status_label.config(text="Progress & score saved!")

    def load_progress(self):
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE,"r",encoding="utf-8") as f:
                data = json.load(f)
            self.questions = data["questions"]
            self.current_index = data["current_index"]
            self.score = data["score"]
            self.update_question()
            self.update_score()

    def update_leaderboard(self):
        leaderboard = []
        if os.path.exists(LEADERBOARD_FILE):
            with open(LEADERBOARD_FILE,"r",encoding="utf-8") as f: leaderboard=json.load(f)
        leaderboard.append(self.score)
        leaderboard = sorted(leaderboard, reverse=True)[:5]
        with open(LEADERBOARD_FILE,"w",encoding="utf-8") as f: json.dump(leaderboard,f,ensure_ascii=False,indent=4)

    def show_leaderboard(self):
        if not os.path.exists(LEADERBOARD_FILE):
            messagebox.showinfo("Leaderboard","No scores yet!")
            return
        with open(LEADERBOARD_FILE,"r",encoding="utf-8") as f: leaderboard=json.load(f)
        leaderboard_window = tk.Toplevel(self.root)
        leaderboard_window.title("Top Scores")
        leaderboard_window.configure(bg=PRIMARY_COLOR)
        leaderboard_window.geometry("300x300")
        leaderboard_window.resizable(False, False)

        title = tk.Label(leaderboard_window, text="Top Scores", font=("Helvetica", 20, "bold"),
                         fg=TEXT_COLOR, bg=PRIMARY_COLOR)
        title.pack(pady=20)

        scores_frame = tk.Frame(leaderboard_window, bg=PRIMARY_COLOR)
        scores_frame.pack(pady=10)

        for i, score in enumerate(leaderboard):
            score_label = tk.Label(scores_frame, text=f"{i+1}. {score}", font=("Helvetica", 16),
                                   fg=TEXT_COLOR, bg=PRIMARY_COLOR, anchor="w")
            score_label.pack(fill="x", padx=40, pady=5)

        close_btn = tk.Button(leaderboard_window, text="Close", font=("Helvetica", 14),
                              bg=LEADERBOARD_COLOR, fg=TEXT_COLOR, width=10, relief="raised", bd=3,
                              command=leaderboard_window.destroy)
        close_btn.pack(pady=20)

    # ===================== ADD QUESTION MANUAL =====================
    def add_question_manual(self):
        question = simpledialog.askstring("Add Question", "Enter the question:")
        if not question:
            messagebox.showwarning("Input Error", "Question cannot be empty.")
            return
        correct_answer = simpledialog.askstring("Add Question", "Enter the correct answer:")
        if not correct_answer:
            messagebox.showwarning("Input Error", "Correct answer cannot be empty.")
            return
        wrong_options = []
        for i in range(3):
            opt = simpledialog.askstring("Add Question", f"Enter wrong option {i+1}:")
            if not opt:
                messagebox.showwarning("Input Error", "Wrong option cannot be empty.")
                return
            wrong_options.append(opt)
        options = [correct_answer] + wrong_options
        random.shuffle(options)
        self.questions.append({"question": question, "answer": correct_answer, "options": options})
        self.current_index = len(self.questions) - 1
        self.update_question()
        messagebox.showinfo("Question Added", "New question added successfully!")

    # ===================== BACKGROUND ANIMATION =====================
    def animate_bg(self):
        def animation_loop():
            r, g, b = 46, 59, 85
            dr, dg, db = 1, 1, 1
            while True:
                # subtle gradient by adjusting brightness slightly around the base color
                hex_color = f"#{r:02x}{g:02x}{b:02x}"
                self.card_frame.configure(bg=SECONDARY_COLOR)  # keep card background always dark
                self.question_label.configure(bg=SECONDARY_COLOR, fg=TEXT_COLOR)
                time.sleep(0.1)
                # adjust colors subtly but do not change card background
                r = 46 + int(5 * (1 if (time.time()*2)%2 > 1 else -1))
                g = 59 + int(5 * (1 if (time.time()*2)%2 > 1 else -1))
                b = 85 + int(5 * (1 if (time.time()*2)%2 > 1 else -1))
        
        threading.Thread(target=animation_loop, daemon=True).start()

# ===================== RUN =====================
if __name__ == "__main__":
    root = tk.Tk()
    app = FlashcardProSmooth(root)
    root.mainloop()