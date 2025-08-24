from flask import Flask, render_template, request, redirect, url_for, jsonify
from pymongo import MongoClient

app = Flask(__name__)

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")  # change if using Atlas
db = client["flash_quiz"]
quiz_collection = db["quizzes"]
result_collection = db["results"]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/quiz")
def quiz():
    return render_template("quiz.html")


# New API route for quiz questions
@app.route("/api/questions")
def api_questions():
    questions = [
        {
            "id": 1,
            "question": "What is the capital of France?",
            "options": ["Paris", "London", "Berlin", "Madrid"],
            "answer": "Paris"
        },
        {
            "id": 2,
            "question": "Which planet is known as the Red Planet?",
            "options": ["Earth", "Mars", "Jupiter", "Saturn"],
            "answer": "Mars"
        },
        {
            "id": 3,
            "question": "Who wrote 'To Kill a Mockingbird'?",
            "options": ["Harper Lee", "Mark Twain", "Ernest Hemingway", "F. Scott Fitzgerald"],
            "answer": "Harper Lee"
        }
    ]
    return jsonify(questions)

@app.route("/result", methods=["POST"])
def result():
    username = request.form.get("username")
    score = int(request.form.get("score", 0))

    # Save result in DB
    result_collection.insert_one({"username": username, "score": score})

    return render_template("result.html", username=username, score=score)

@app.route("/leaderboard")
def leaderboard():
    leaders = result_collection.find().sort("score", -1).limit(10)
    return render_template("leaderboard.html", leaders=leaders)

if __name__ == "__main__":
    app.run(debug=True)