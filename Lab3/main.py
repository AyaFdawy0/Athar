
import os
from openai import OpenAI
from dotenv import load_dotenv

# 1. Load API Key from .env file
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("API Key not found. Check your .env file.")

# 2. Initialize OpenAI client
client = OpenAI(api_key=api_key)

# 3. Select model and pricing
MODEL = "gpt-6-luna"

# Price per 1 million tokens (USD)
INPUT_PRICE = 0.10
OUTPUT_PRICE = 0.50

# 4. Get user input
user_prompt = input("Enter your question: ")

try:
    # 5. Call Chat Completions API
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful AI assistant."
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]
    )

    # 6. Display AI response
    answer = response.choices[0].message.content

    print("\n========== AI RESPONSE ==========")
    print(answer)

    # 7. Extract actual token usage
    usage = response.usage

    input_tokens = usage.prompt_tokens
    output_tokens = usage.completion_tokens
    total_tokens = usage.total_tokens

    # 8. Calculate API cost
    input_cost = (input_tokens / 1_000_000) * 0.10

    output_cost = (output_tokens / 1_000_000) * 0.50

    total_cost = input_cost + output_cost
    

    # 9. Display token analysis
    print("\n========== TOKEN ANALYSIS ==========")
    print(f"Input Tokens:  {input_tokens}")
    print(f"Output Tokens: {output_tokens}")
    print(f"Total Tokens:  {total_tokens}")

    # 10. Display cost analysis
    print("\n========== COST ANALYSIS ==========")
    print(f"Input Cost:  ${input_cost:.8f}")
    print(f"Output Cost: ${output_cost:.8f}")
    print(f"Total Cost:  ${total_cost:.8f}")

    print("\n========== REQUEST SUMMARY ==========")
    print(f"Model: {MODEL}")
    print("Status: Successful")

except Exception as error:
    print("\nAn error occurred:")
    print(error)
