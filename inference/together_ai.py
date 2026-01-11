from together import Together  # Import the Together class
import os
from dotenv import load_dotenv

load_dotenv()

# Get your API key
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")

def get_together_response(prompt: str) -> str:
    try:
        # Initialize the client with your API key
        client = Together(api_key=TOGETHER_API_KEY)
        
        # Use the chat completions API
        response = client.chat.completions.create(
            model="mistralai/Mixtral-8x7B-Instruct-v0.1",  # Serverless model
            messages=[
                {"role": "user", "content": prompt},
            ],
            max_tokens=512,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1,
            stop=["</s>", "[INST]", "[/INST]"]
        )
        
        # Extract the response text
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        raise Exception(f"Together AI error: {str(e)}")