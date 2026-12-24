import os
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()

# Get MongoDB connection string
MONGO_URI = os.getenv("MONGO_URI")

# Check connection string
if not MONGO_URI:
    raise ValueError("MongoDB connection string not found!")

# Connect to MongoDB Atlas
client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

# Select RetailIQ database
db = client["retailiq_db"]

print("RetailIQ database configuration loaded!")