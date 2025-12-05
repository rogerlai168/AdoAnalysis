import os
import base64
from openai import AzureOpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
      
endpoint = os.getenv("ENDPOINT_URL", "https://aieastus-2.cognitiveservices.azure.com/")
deployment = os.getenv("DEPLOYMENT_NAME", "gpt-5.1")
      
# Initialize Azure OpenAI client with Entra ID authentication
token_provider = get_bearer_token_provider(
    DefaultAzureCredential(),
    "https://cognitiveservices.azure.com/.default"
)

client = AzureOpenAI(
    azure_endpoint=endpoint,
    azure_ad_token_provider=token_provider,
    api_version="2024-12-01-preview",
)


# IMAGE_PATH = "YOUR_IMAGE_PATH"
# encoded_image = base64.b64encode(open(IMAGE_PATH, 'rb').read()).decode('ascii')

# FIX: Simplified message structure that matches OpenAI's expected format
chat_prompt = [
    {
        "role": "system",
        "content": "You are an AI assistant that helps people find information."
    },
    {
        "role": "user",
        "content": "I am going to Paris, what should I see?"
    },
    {
        "role": "assistant",
        "content": "Paris, the capital of France, is known for its stunning architecture, art museums, historical landmarks, and romantic atmosphere. Here are some of the top attractions to see in Paris:\n\n1. The Eiffel Tower: The iconic Eiffel Tower is one of the most recognizable landmarks in the world and offers breathtaking views of the city.\n2. The Louvre Museum: The Louvre is one of the world's largest and most famous museums, housing an impressive collection of art and artifacts, including the Mona Lisa.\n3. Notre-Dame Cathedral: This beautiful cathedral is one of the most famous landmarks in Paris and is known for its Gothic architecture and stunning stained glass windows.\n\nThese are just a few of the many attractions that Paris has to offer. With so much to see and do, it's no wonder that Paris is one of the most popular tourist destinations in the world."
    },
    {
        "role": "user",
        "content": "What is so great about #1?"
    }
]

# Include speech result if speech is enabled
messages = chat_prompt

completion = client.chat.completions.create(
    model=deployment,
    messages=messages,  # type: ignore
    max_completion_tokens=4000,  # FIX: Increased from 800 to 4000 (reasoning + output)
    stop=None,
    stream=False
)

# FIX: Better output formatting
print("=" * 80)
print("ASSISTANT RESPONSE:")
print("=" * 80)
print(completion.choices[0].message.content)
print("\n" + "=" * 80)
print("TOKEN USAGE:")
print(f"  Prompt tokens: {completion.usage.prompt_tokens}")
print(f"  Reasoning tokens: {completion.usage.completion_tokens_details.reasoning_tokens}")
print(f"  Output tokens: {completion.usage.completion_tokens - completion.usage.completion_tokens_details.reasoning_tokens}")
print(f"  Total completion tokens: {completion.usage.completion_tokens}")
print(f"  Total tokens: {completion.usage.total_tokens}")
print("=" * 80)