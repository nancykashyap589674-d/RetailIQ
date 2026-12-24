from config import db

# Select the products collection
products_collection = db["products"]

# Sample product data
sample_product = {
    "sku": "TEST-RIQ-001",
    "name": "Wireless Mouse",
    "category": "Electronics",
    "price": 799,
    "stock": 25
}

# Insert or update the sample product
products_collection.update_one(
    {"sku": sample_product["sku"]},
    {"$set": sample_product},
    upsert=True
)

print("\nProduct saved successfully!")

# Retrieve the product
saved_product = products_collection.find_one(
    {"sku": "TEST-RIQ-001"},
    {"_id": 0}
)

print("\nRetrieved Product:")
print(saved_product)