import os
from dotenv import load_dotenv
import pinecone
from openai import OpenAI

load_dotenv()

# Initialize Pinecone v8
pc = pinecone.Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index(os.getenv("PINECONE_INDEX"))

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

menu_items = [
    {
        "id": "1",
        "name": "Chicken Biryani",
        "description": "Aromatic basmati rice cooked with chicken and spices",
        "spice_level": 7,
        "category": "main",
        "tags": ["indian", "rice", "spicy"]
    },
    {
        "id": "2",
        "name": "Paneer Tikka",
        "description": "Grilled cottage cheese cubes marinated in spices",
        "spice_level": 5,
        "category": "starter",
        "tags": ["veg", "grilled", "spicy"]
    },
    {
        "id": "3",
        "name": "Vindaloo",
        "description": "Extremely spicy Goan curry",
        "spice_level": 10,
        "category": "main",
        "tags": ["very spicy", "curry", "indian"]
    }
]

vectors = []

for item in menu_items:
    text = f"{item['name']} - {item['description']} - tags: {', '.join(item['tags'])}"

    emb = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    ).data[0].embedding

    vectors.append({
        "id": item["id"],
        "values": emb,
        "metadata": item
    })

index.upsert(vectors)
print("Menu items uploaded to Pinecone!")
