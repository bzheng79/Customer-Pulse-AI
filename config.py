from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
DB_PATH = PROJECT_ROOT / "customer_pulse.db"
STORE_RAW_MESSAGES = False          # Privacy button

# LLM Configuration
# Set to True to use real LLM API (requires API key below)
# Set to False to use mock/sandbox mode
USE_REAL_LLM = True

# MiniMax API Configuration
MINIMAX_API_KEY = "sk-cp-alRWu1NzWqJzyiYp0UTcDCxy_WNFIoSwv5cZBrGFXIviAbzbCAbjm3X82rTD07jjEVr73BIULx49TiVb7Kk9Sd68jDxfvRaqolv32icUvO59LKpjKB3EQks"
MINIMAX_MODEL = "MiniMax-M2.5"  # Or other available models