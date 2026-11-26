
import os

from flask import Flask, render_template, request, jsonify
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# OpenAI configuration
API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = "gpt-6-luna"

# Price per 1 million tokens (USD)
INPUT_PRICE = 0.10
OUTPUT_PRICE = 0.50

if not API_KEY:
    raise ValueError("OPENAI_API_KEY is missing from .env")

if not MODEL:
    raise ValueError("OPENAI_MODEL is missing from .env")

client = OpenAI(api_key=API_KEY)


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Chat API
@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json(silent=True) or {}
        prompt = data.get("prompt", "").strip()

        if not prompt:
            return jsonify({
                "error": "Please enter a prompt."
            }), 400

        # Send request to OpenAI
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # Get AI response
        answer = response.choices[0].message.content

        # Get actual token usage
        usage = response.usage

        input_tokens = usage.prompt_tokens
        output_tokens = usage.completion_tokens
        total_tokens = usage.total_tokens

        # Calculate costs
        input_cost = (
            input_tokens / 1_000_000
        ) * INPUT_PRICE

        output_cost = (
            output_tokens / 1_000_000
        ) * OUTPUT_PRICE

        total_cost = input_cost + output_cost

        # Return results to frontend
        return jsonify({
            "answer": answer,
            "model": MODEL,

            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,

            "input_cost": input_cost,
            "output_cost": output_cost,
            "total_cost": total_cost
        })

    except Exception as error:
        app.logger.exception("OpenAI request failed")

        return jsonify({
            "error": str(error)
        }), 500


if __name__ == "__main__":
    app.run(debug=True)
