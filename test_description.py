"""
Test script to verify if work item descriptions are being fetched and displayed.
Usage: python test_description.py
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.ado_client import AdoClient
from mcp.normalize import normalize

def test_work_item_description(work_item_id: int = 59291553):
    """
    Test if a specific work item includes description.
    
    Args:
        work_item_id: The work item ID to test (default: 59291553)
    """
    print(f"🔍 Testing Work Item ID: {work_item_id}")
    print("=" * 80)
    
    try:
        # Initialize ADO client
        client = AdoClient()
        
        # Fetch the work item
        print(f"\n📥 Fetching work item {work_item_id}...")
        raw_items = client.batch([work_item_id])
        
        if not raw_items:
            print(f"❌ Work item {work_item_id} not found!")
            return False
        
        raw_item = raw_items[0]
        
        # Check raw fields
        print(f"\n📋 Raw Fields Available:")
        fields = raw_item.get("fields", {})
        print(f"   - Total fields: {len(fields)}")
        
        # Check if System.Description is in raw data
        has_description_field = "System.Description" in fields
        description_value = fields.get("System.Description", None)
        
        print(f"   - Has 'System.Description' field: {has_description_field}")
        if has_description_field:
            desc_length = len(description_value) if description_value else 0
            print(f"   - Description length: {desc_length} characters")
            if description_value:
                preview = description_value[:200].replace('\n', ' ')
                print(f"   - Description preview: {preview}...")
        else:
            print(f"   - ⚠️ WARNING: System.Description field NOT found in raw data!")
        
        # Normalize the item
        print(f"\n🔄 Normalizing work item...")
        normalized_item = normalize(raw_item)
        
        # Check if description is in normalized data
        has_normalized_description = "description" in normalized_item
        normalized_description_value = normalized_item.get("description", None)
        
        print(f"\n✅ Normalized Item Properties:")
        print(f"   - ID: {normalized_item.get('id')}")
        print(f"   - Title: {normalized_item.get('title')}")
        print(f"   - Type: {normalized_item.get('type')}")
        print(f"   - State: {normalized_item.get('state')}")
        print(f"   - Has 'description' property: {has_normalized_description}")
        
        if has_normalized_description:
            desc_length = len(normalized_description_value) if normalized_description_value else 0
            print(f"   - Description length: {desc_length} characters")
            if normalized_description_value:
                preview = normalized_description_value[:200].replace('\n', ' ')
                print(f"   - Description preview: {preview}...")
            else:
                print(f"   - ⚠️ Description is empty/null")
        else:
            print(f"   - ❌ ERROR: 'description' property NOT found in normalized data!")
        
        # Summary
        print(f"\n{'='*80}")
        print(f"📊 SUMMARY:")
        print(f"{'='*80}")
        
        if has_description_field and has_normalized_description:
            if normalized_description_value:
                print(f"✅ SUCCESS: Description is being fetched and normalized correctly!")
                print(f"   Description length: {len(normalized_description_value)} characters")
                return True
            else:
                print(f"⚠️ PARTIAL: Description field exists but is empty for this work item")
                print(f"   This might be expected if the work item has no description")
                return True
        elif has_description_field and not has_normalized_description:
            print(f"❌ ISSUE: Description is in raw data but NOT in normalized data!")
            print(f"   Check the FIELD_MAP in normalize.py")
            return False
        elif not has_description_field:
            print(f"❌ ISSUE: Description is NOT being fetched from Azure DevOps!")
            print(f"   Check if System.Description is in the WIQL SELECT or batch expand")
            return False
        else:
            print(f"❌ UNKNOWN ISSUE")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_query_with_description():
    """
    Test if WIQL queries include descriptions in results.
    """
    print(f"\n\n🔍 Testing WIQL Query with Description")
    print("=" * 80)
    
    try:
        client = AdoClient()
        
        # Simple query to get a few items
        wiql_query = """SELECT [System.Id], [System.Title], [System.Description], [System.State]
FROM WorkItems
WHERE [System.TeamProject] = @Project AND [System.Id] = 59291553"""
        
        print(f"\n📋 WIQL Query:")
        print(wiql_query)
        
        print(f"\n📥 Executing query...")
        ids = client.wiql_ids(wiql_query, top=1)
        
        if not ids:
            print(f"⚠️ No items returned from query")
            return False
        
        print(f"✅ Query returned {len(ids)} item(s): {ids}")
        
        # Fetch full items
        print(f"\n📥 Fetching full item data...")
        items = client.batch(ids)
        
        if items:
            item = items[0]
            fields = item.get("fields", {})
            has_desc = "System.Description" in fields
            desc_value = fields.get("System.Description", "")
            
            print(f"✅ Item fetched successfully")
            print(f"   - Has System.Description: {has_desc}")
            if has_desc and desc_value:
                print(f"   - Description length: {len(desc_value)} characters")
                print(f"   - Description preview: {desc_value[:200]}...")
                return True
            elif has_desc and not desc_value:
                print(f"   - ⚠️ Description field exists but is empty")
                return True
            else:
                print(f"   - ❌ Description field NOT found")
                return False
        else:
            print(f"❌ Failed to fetch items")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🧪 Work Item Description Test Suite")
    print("=" * 80)
    
    # Test 1: Specific work item
    test1_result = test_work_item_description(59291553)
    
    # Test 2: WIQL query
    test2_result = test_query_with_description()
    
    # Final summary
    print("\n\n" + "=" * 80)
    print("🏁 FINAL RESULTS")
    print("=" * 80)
    print(f"Test 1 (Specific Work Item): {'✅ PASS' if test1_result else '❌ FAIL'}")
    print(f"Test 2 (WIQL Query):         {'✅ PASS' if test2_result else '❌ FAIL'}")
    
    if test1_result and test2_result:
        print(f"\n🎉 ALL TESTS PASSED! Descriptions are working correctly.")
        sys.exit(0)
    else:
        print(f"\n⚠️ SOME TESTS FAILED! Check the output above for details.")
        sys.exit(1)