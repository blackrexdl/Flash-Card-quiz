// Dark/Light Mode Toggle
const toggleBtn = document.getElementById("theme-toggle");
toggleBtn.addEventListener("click", () => {
  document.body.classList.toggle("dark");
  toggleBtn.textContent = document.body.classList.contains("dark") ? "☀️" : "🌙";
});

let questions = [];
let currentIndex = 0;
const questionEl = document.getElementById("question");
const optionsEl = document.getElementById("options");
const card = document.getElementById("quiz-card");
const nextBtn = document.getElementById("next-btn");

function loadQuestion() {
  const q = questions[currentIndex];
  questionEl.textContent = q.q;
  optionsEl.innerHTML = "";
  q.options.forEach(opt => {
    const li = document.createElement("li");
    li.textContent = opt;
    li.onclick = () => checkAnswer(opt, q.answer, li);
    optionsEl.appendChild(li);
  });
}

let score = 0;

// Check answer
function checkAnswer(selected, correct, li) {
  if (selected === correct) {
    li.style.background = "#4CAF50";
    li.style.color = "#fff";
    score++; // increase score
  } else {
    li.style.background = "#f44336";
    li.style.color = "#fff";
  }
  card.classList.toggle("flip"); // flip effect
}

nextBtn.addEventListener("click", () => {
  currentIndex++;
  if (currentIndex < questions.length) {
    card.classList.remove("flip");
    loadQuestion();
  } else {
    // Save score and go to result page
    localStorage.setItem("quizScore", score);
    localStorage.setItem("totalQuestions", questions.length);
    window.location.href = "result.html";
  }
});

document.addEventListener("DOMContentLoaded", () => {
  fetch('/api/questions')
    .then(response => response.json())
    .then(data => {
      questions = data;
      if (questions.length > 0) {
        loadQuestion();
      } else {
        questionEl.textContent = "No questions available.";
      }
    })
    .catch(error => {
      console.error('Error fetching questions:', error);
      questionEl.textContent = "Failed to load questions.";
    });
});

// ---------- RESULT PAGE ----------
const finalScoreEl = document.getElementById("final-score");
const totalQuestionsEl = document.getElementById("total-questions");

if (finalScoreEl && totalQuestionsEl) {
  const savedScore = localStorage.getItem("quizScore");
  const totalQ = localStorage.getItem("totalQuestions");
  finalScoreEl.textContent = savedScore;
  totalQuestionsEl.textContent = `Out of ${totalQ} questions`;

  // Animate score count up
  let counter = 0;
  const interval = setInterval(() => {
    if (counter < savedScore) {
      counter++;
      finalScoreEl.textContent = counter;
    } else {
      clearInterval(interval);
    }
  }, 200);
}
// ---------- SAVE TO LEADERBOARD ----------
function saveToLeaderboard(name, score) {
  let leaderboard = JSON.parse(localStorage.getItem("leaderboard")) || [];
  leaderboard.push({ name, score });
  leaderboard.sort((a, b) => b.score - a.score); // sort highest first
  localStorage.setItem("leaderboard", JSON.stringify(leaderboard));
}

// When quiz ends → ask for name + save score
if (window.location.pathname.includes("result.html")) {
  const savedScore = localStorage.getItem("quizScore");
  const totalQ = localStorage.getItem("totalQuestions");

  // Ask user name before showing result
  let playerName = prompt("Enter your name for leaderboard:");
  if (!playerName) playerName = "Anonymous";
  saveToLeaderboard(playerName, parseInt(savedScore));
}

// ---------- SHOW LEADERBOARD ----------
const leaderboardBody = document.getElementById("leaderboard-body");

if (leaderboardBody) {
  let leaderboard = JSON.parse(localStorage.getItem("leaderboard")) || [];
  leaderboard.forEach((player, index) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${index + 1}</td>
      <td>${player.name}</td>
      <td>${player.score}</td>
    `;
    leaderboardBody.appendChild(row);
  });
}