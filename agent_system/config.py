import os
from dotenv import load_dotenv

# Find the .env file and load the variables from it
load_dotenv()

# Get the LiveKit API key and secret from the loaded environment variables
LIVEKIT_API_KEY = os.getenv('LIVEKIT_API_KEY')
LIVEKIT_API_SECRET = os.getenv('LIVEKIT_API_SECRET')

# --- Verification Step (Optional but recommended) ---
# This helps confirm that your keys are being loaded correctly.
if not LIVEKIT_API_KEY or not LIVEKIT_API_SECRET:
    print("🔴 Error: LIVEKIT_API_KEY or LIVEKIT_API_SECRET not found in .env file.")
    print("Please make sure your .env file is in the root directory and contains the keys.")
else:
    print("🟢 LiveKit API keys loaded successfully.")