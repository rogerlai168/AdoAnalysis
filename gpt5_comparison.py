import os
import time
from openai import AzureOpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

endpoint = os.getenv("ENDPOINT_URL", "https://aieastus-2.cognitiveservices.azure.com/")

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

# Test conversation with embedded question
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

# Models to test
models = [
    {"name": "GPT-5-mini", "deployment": "gpt-5-mini"},
    {"name": "GPT-5", "deployment": "gpt-5"},
    {"name": "GPT-5.1", "deployment": "gpt-5.1"},
    {"name": "GPT-5.2", "deployment": "gpt-5.2"},
    {"name": "GPT-5.4", "deployment": "gpt-5.4"}
]

results = []

print("=" * 100)
print("GPT-5 MODEL COMPARISON TEST")
print("=" * 100)
print(f"Endpoint: {endpoint}")
print(f"Question: 'What is so great about #1?' (referring to Eiffel Tower)")
print("=" * 100)

for model_config in models:
    model_name = model_config["name"]
    deployment = model_config["deployment"]
    
    print(f"\n🧪 Testing {model_name}...")
    print(f"   Deployment: {deployment}")
    
    try:
        start_time = time.time()
        
        completion = client.chat.completions.create(
            model=deployment,
            messages=chat_prompt,  # type: ignore
            max_completion_tokens=4000,
            stop=None,
            stream=False
        )
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Extract token details
        usage = completion.usage
        details = getattr(usage, "completion_tokens_details", None)

        details_dump = None
        if details is not None and hasattr(details, "model_dump"):
            details_dump = details.model_dump()
        else:
            details_dump = details  # could be None or some other shape

        print("completion_tokens_details:", details_dump)

        reasoning_tokens = 0
        if details is not None:
            reasoning_tokens = int(getattr(details, "reasoning_tokens", 0) or 0)

        output_tokens = usage.completion_tokens - reasoning_tokens
        
        total_tokens = completion.usage.total_tokens
        prompt_tokens = completion.usage.prompt_tokens
        
        # Store results
        result = {
            "model": model_name,
            "deployment": deployment,
            "time_seconds": elapsed_time,
            "prompt_tokens": prompt_tokens,
            "reasoning_tokens": reasoning_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "response": completion.choices[0].message.content
        }
        results.append(result)
        
        print(f"   ✅ Completed in {elapsed_time:.1f} seconds")
        print(f"   📊 Tokens: {reasoning_tokens} reasoning + {output_tokens} output = {completion.usage.completion_tokens} total")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        results.append({
            "model": model_name,
            "deployment": deployment,
            "error": str(e)
        })

# Print comparison summary
print("\n" + "=" * 100)
print("COMPARISON SUMMARY")
print("=" * 100)

# Sort by time
successful_results = [r for r in results if "error" not in r]
if successful_results:
    successful_results.sort(key=lambda x: x["time_seconds"])
    
    print(f"\n{'Model':<15} {'Time':<12} {'Reasoning':<12} {'Output':<10} {'Total Tokens':<12}")
    print("-" * 100)
    
    for result in successful_results:
        print(f"{result['model']:<15} {result['time_seconds']:>8.1f}s    {result['reasoning_tokens']:>8} tk   {result['output_tokens']:>6} tk   {result['total_tokens']:>8} tk")
    
    # Calculate speed comparison
    fastest = successful_results[0]
    print("\n" + "-" * 100)
    print("SPEED COMPARISON (relative to fastest):")
    print("-" * 100)
    
    for result in successful_results:
        relative_speed = result['time_seconds'] / fastest['time_seconds']
        print(f"  {result['model']:<15} {relative_speed:>5.2f}x slower than {fastest['model']}")
    
    # Print full responses
    print("\n" + "=" * 100)
    print("DETAILED RESPONSES")
    print("=" * 100)
    
    for result in results:
        if "error" not in result:
            print(f"\n{'=' * 100}")
            print(f"MODEL: {result['model']} ({result['deployment']})")
            print(f"TIME: {result['time_seconds']:.1f} seconds")
            print(f"TOKENS: {result['reasoning_tokens']} reasoning + {result['output_tokens']} output")
            print(f"{'=' * 100}")
            print(result['response'])
        else:
            print(f"\n{'=' * 100}")
            print(f"MODEL: {result['model']} ({result['deployment']}) - FAILED")
            print(f"ERROR: {result['error']}")
            print(f"{'=' * 100}")

# Print failed models
failed_results = [r for r in results if "error" in r]
if failed_results:
    print("\n" + "=" * 100)
    print("FAILED MODELS")
    print("=" * 100)
    for result in failed_results:
        print(f"  ❌ {result['model']} ({result['deployment']}): {result['error']}")

print("\n" + "=" * 100)
print("TEST COMPLETE")
print("=" * 100)