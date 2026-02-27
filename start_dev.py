import os
from pyngrok import ngrok
from dotenv import load_dotenv, set_key

# 1. Start the tunnel on your FastAPI port (8000)
# This will use your global ngrok config/authtoken automatically
tunnel = ngrok.connect(8000)
public_url = tunnel.public_url
print(f"🚀 Ngrok Tunnel Active: {public_url}")

# 2. Update your .env file
# This assumes you have a .env file in the same directory
env_path = ".env"
if not os.path.exists(env_path):
    open(env_path, 'a').close()  # Create it if it doesn't exist

# Set (or update) the variable your frontend uses
set_key(env_path, "VITE_API_URL", public_url) # Change key name to match your frontend
print(f"✅ Updated {env_path} with new URL.")

# 3. Optional: Print the URL so you can verify it
print(f"Frontend should now point to: {public_url}/ask")

# Keep the script running so the tunnel stays open
# In a real setup, you might start your FastAPI server here too
import time
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Stopping tunnel...")
    ngrok.disconnect(public_url)