"""Quick script to query the current user's tickets for the past 60 days."""

import os

from dotenv import load_dotenv

from mcp.tools import tool_query_work_items


load_dotenv()

query_text = "list my tickets for the past 60 days"
query_params = {
    "query": query_text,
    "max_items": 100,
    "include_comments": False,
    "include_updates": False,
    "use_ai_parser": True,
}

print("Querying your tickets for the past 60 days...")
print(f"Organization: {os.getenv('AZDO_ORG', 'not set')}")
print(f"Project: {os.getenv('AZDO_PROJECT', 'not set')}")
print("-" * 80)

result = tool_query_work_items(query_params)

# Display results
if result.get("items"):
    items = result["items"]
    print(f"\n✅ Found {len(items)} ticket(s):\n")
    
    org = os.getenv("AZDO_ORG", "Microsoft")
    project = os.getenv("AZDO_PROJECT", "OS")
    
    for item in items:
        item_id = item.get("id")
        title = item.get("title", "No title")
        state = item.get("state", "Unknown")
        item_type = item.get("type", "Unknown")
        created = item.get("created_date", "Unknown")
        
        url = f"https://dev.azure.com/{org}/{project}/_workitems/edit/{item_id}"
        
        print(f"- [{item_id}] {title}")
        print(f"  Type: {item_type} | State: {state} | Created: {created}")
        print(f"  Link: {url}")
        print()
else:
    print("No tickets found matching the criteria.")
    if result.get("error"):
        print(f"Error: {result['error']}")

print("-" * 80)
print(f"Query completed in {result.get('execution_time_ms', 0):.0f}ms")
