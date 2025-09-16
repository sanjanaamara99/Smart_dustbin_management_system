from pymongo import MongoClient

# MongoDB connection details
MONGO_URI = "mongodb://localhost:27017/"  # Replace with your connection string
DATABASE_NAME = "garbage"
SOURCE_COLLECTION = "grabage_Items"
TARGET_COLLECTION = "0Athu"

def synchronize_collections():
    """
    Synchronizes data from grabage_Items to 0Athu.
    """
    try:
        client = MongoClient(MONGO_URI)
        db = client[DATABASE_NAME]
        source_collection = db[SOURCE_COLLECTION]
        target_collection = db[TARGET_COLLECTION]

        # 1. Read data from the source collection
        data_to_sync = list(source_collection.find())  # Get all documents

        # 2.  [Optional] Transform the data if needed
        #     (Example:  rename a field)
        # transformed_data = []
        # for item in data_to_sync:
        #     item['new_field_name'] = item.pop('old_field_name')
        #     transformed_data.append(item)

        # 3. Write data to the target collection
        if data_to_sync:
            target_collection.insert_many(data_to_sync)  # Insert all documents

        print("Data synchronized successfully!")

    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    synchronize_collections()
