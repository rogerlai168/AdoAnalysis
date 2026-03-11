import traceback
import os
import re
import sys
import time
from typing import Any, Dict, Optional, List
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_api import get_ai_client
from .ado_client import AdoClient
from .normalize import normalize
from .nlp_rules import heuristic_parse
from .ai_parser import parse_with_ai
from .wiql_builder import build, build_wiql_query
from .intelligent_summarizer import freeform_analyze
from mcp.config import MAX_ITEMS_DEFAULT, MAX_ITEMS_UI_DEFAULT, MAX_ITEMS_COMMENTS

# Legacy summarization / granular analysis fully deprecated.
HAS_OPTIMIZED = False
HAS_GRANULAR = False

class Context:
    def __init__(self):
        self.llm = get_ai_client()
        self.client = AdoClient()

ctx = Context()

# Session cache to store last query results for follow-up AI analysis
_last_query_cache = {
    "items": [],
    "query": "",
    "timestamp": None
}

def tool_query_work_items(p: Dict[str, Any], cached_items: Optional[list] = None):
    """
    Query work items from ADO or analyze cached items with AI.
    
    Args:
        p: Query parameters
        cached_items: Pre-loaded work items to analyze (skips ADO query)
    """
    q = p["query"]
    
    # 🎯 IMMEDIATELY ECHO USER INPUT
    print(f"🔍 Processing query: {q}")
    print("=" * (len(q) + 20))
    
    # If cached items provided, use them for AI analysis
    if cached_items is not None:
        items = cached_items
        wiql_query = f"-- cached items ({len(items)})"
        _last_query_cache["items"] = items
        _last_query_cache["query"] = p.get("query", "")
        _last_query_cache["timestamp"] = time.time()
        return {
            "wiql_query": wiql_query,
            "count": len(items),
            "items": items,
            "summary": "",
            "individual_summaries": {}
        }
    
    # Normal flow: parse query and get items from ADO
    print("🤖 Starting AI parsing...")
    
    # Try AI parser first if enabled
    if p.get("use_ai_parser", True):
        try:
            spec = parse_with_ai(ctx.llm, q)
            
            if spec.get("direct_wiql"):
                wiql_query = spec["wiql_query"]
                max_items = spec.get("max_items", 50)
            else:
                max_items = p.get("max_items") or spec.get("max_items") or 50
                spec["max_items"] = min(int(max_items), 250)
                wiql_query = build_wiql_query(spec)
                
        except Exception as e:
            print(f"❌ AI parser failed: {e}")
            raise RuntimeError("AI parser failed. Please check your query syntax.")
    else:
        spec = heuristic_parse(q)
        max_items = p.get("max_items") or spec.get("max_items") or 50
        spec["max_items"] = min(int(max_items), 250)
        wiql_query = build_wiql_query(spec)
        max_items = spec["max_items"]

    # Execute the WIQL query
    ids = ctx.client.wiql_ids(wiql_query, top=max_items)
    
    if not ids:
        return {"summary": f"No work items found for query: {q}", "items": [], "count": 0, "wiql_query": wiql_query}
    
    print(f"🔍 Found {len(ids)} work item IDs, loading details...")
    batch_start = time.time()
    raws = ctx.client.batch(ids)
    print(f"⏱️ Batch loading took: {time.time() - batch_start:.1f}s")
    
    # 🚀 OPTIMIZED: Use conditional comment loading (only loads when items have comments)
    if p.get("include_comments", True):
        print(f"💬 Smart loading comments (checking which items have them)...")
        comment_start = time.time()
        comments_by_id = ctx.client.comments_conditional(raws, verbose=True, top=MAX_ITEMS_COMMENTS)
        print(f"⏱️ Comment loading took: {time.time() - comment_start:.1f}s")
    else:
        print(f"⚡ Skipping comment loading (disabled)")
        comments_by_id = {r["id"]: [] for r in raws}
    
    # OPTIMIZATION: Optional updates loading - DEFAULT FALSE (most queries don't need update history)
    # Update history = full audit trail of every field change, usually not needed for AI analysis
    if p.get("include_updates", False):  # Changed from True to False by default
        print(f"🚀 Loading update history for {len(raws)} work items in parallel...")
        update_start = time.time()
        work_item_ids = [r["id"] for r in raws]
        updates_by_id = ctx.client.updates_parallel(work_item_ids, max_workers=30)  # Increased from 15
        print(f"⏱️ Update loading took: {time.time() - update_start:.1f}s")
    else:
        print(f"⚡ Skipping update history loading (disabled - use include_updates=True if needed)")
        updates_by_id = {r["id"]: [] for r in raws}
    
    # Process work items with pre-loaded comments and updates
    items = []
    for r in raws:
        c = comments_by_id.get(r["id"], [])
        u = updates_by_id.get(r["id"], [])
        items.append(normalize(r, c, u))
    
    tag_literals = _extract_tag_literals(wiql_query)
    normalized_keywords = _normalize_title_keyword_list(
        spec.get("title_keywords_all"),
        spec.get("title_primary_keyword"),
        tag_literals,
    )
    if normalized_keywords:
        before = len(items)
        items = _filter_items_by_title_keywords(items, normalized_keywords)
        removed = before - len(items)
        print(f"🪄 Title keyword filter ({', '.join(normalized_keywords)}) removed {removed} items; {len(items)} remain.")
        if not items:
            print("⚠️ All items were filtered out by the title keyword post-filter.")

    # Cache the results
    _last_query_cache["items"] = items
    _last_query_cache["query"] = q
    _last_query_cache["timestamp"] = time.time()
    
    # Optional inline freeform summary
    freeform_prompt = spec.get("freeform_prompt")
    summary = ""
    if freeform_prompt and items:
        # Compute accurate stats and inject as hard facts
        stats = _compute_item_stats(items)
        enforced_fact = _format_stats_preamble(stats)
        freeform_prompt = enforced_fact + freeform_prompt
        try:
            summary = freeform_analyze(ctx.llm, freeform_prompt, items)
        except Exception as e:
            summary = f"[Freeform analysis error: {e}]"

    return {
        "wiql_query": wiql_query,
        "count": len(items),
        "items": items,
        "summary": summary,
        "individual_summaries": {}
    }

def tool_get_work_item(p):
    wid = int(p["id"])
    include_comments = p.get("include_comments", True)
    include_updates = p.get("include_updates", False)  # Also default to False here
    
    print(f"Getting work item {wid} with comments: {include_comments}, updates: {include_updates}")
    raws = ctx.client.batch([wid])
    if not raws:
        return {"error": "Work item not found"}
    r = raws[0]
    
    # OPTIMIZATION: Use optimized comment loading
    if include_comments:
        c = ctx.client.comments(wid, top=MAX_ITEMS_COMMENTS, verbose=True)
    else:
        c = []
    
    # OPTIMIZATION: Optional updates loading
    if include_updates:
        u = ctx.client.updates(wid)
    else:
        u = []
        
    item = normalize(r, c, u)
    
    return {"item": item}

def tool_summarize_items(p):
    """
    Deprecated wrapper retained for backward compatibility.
    Uses freeform analysis on provided items.
    Params:
      - p['items']: list of work items
      - p['prompt'] or p['original_query']: user instruction
    """
    items = p.get("items") or []
    prompt = p.get("prompt") or p.get("original_query") or "Provide a professional overview of these work items."
    try:
        result = freeform_analyze(ctx.llm, prompt, items)
    except Exception as e:
        result = f"[Freeform analysis failed: {e}]"
    return {"summary": result}

def tool_summarize_cached_items(p):
    """Freeform AI analysis over provided items list (cache-aware upstream)."""
    user_prompt = p.get("query") or p.get("prompt") or "Provide a professional overview."
    items = p.get("items") or []
    conversation_history = p.get("conversation_history") or []
    
    # DEBUG: Add logging to see what we're actually getting
    print(f"🔍 DEBUG tool_summarize_cached_items:")
    print(f"   📝 User prompt: {user_prompt}")
    print(f"   📊 Items count: {len(items)}")
    if items:
        print(f"   📋 Sample item keys: {list(items[0].keys())[:5]}...")
        # Check if items have comment data
        sample_comments = items[0].get("comments", [])
        print(f"   💬 Sample item comments: {len(sample_comments)}")
    
    try:
        ai_response = freeform_analyze(
            ctx.llm,
            user_prompt,
            items,
            conversation_history=conversation_history,
        )
        
        # DEBUG: Log the actual AI response
        print(f"🤖 DEBUG AI Response:")
        print(f"   📏 Length: {len(ai_response) if ai_response else 0}")
        print(f"   📝 Content: {ai_response[:200]}{'...' if len(ai_response) > 200 else ''}")
        
    except Exception as e:
        ai_response = f"[Freeform analysis failed: {e}]"
        print(f"❌ DEBUG AI Error: {e}")
    
    return {
        "summary": ai_response,
        "count": len(items),
        "individual_summaries": {},
    }

def tool_explain_field(p):
    field = p["field"]
    explanations = {
        "Microsoft.VSTS.Common.Priority": "Numeric priority (1 highest).",
        "System.State": "Lifecycle state.",
        "System.IterationPath": "Sprint/backlog path."
    }
    return {"field": field, "explanation": explanations.get(field, "Unknown field.")}

TAG_CLAUSE_PATTERN = re.compile(r"\[System\.Tags\]\s+CONTAINS(?:\s+WORDS)?\s+'([^']+)'", re.IGNORECASE)

def _normalize_title_keyword_list(
    raw_keywords: Optional[List[str]],
    primary_keyword: Optional[str] = None,
    tags_to_skip: Optional[List[str]] = None,
) -> List[str]:
    tokens: List[str] = []
    for raw in raw_keywords or []:
        if isinstance(raw, str):
            tokens.extend(part.lower() for part in raw.strip().split() if part.strip())
    primary = primary_keyword.strip().lower() if isinstance(primary_keyword, str) else ""
    skip_tokens = set()
    for tag in tags_to_skip or []:
        if isinstance(tag, str):
            parts = [part.strip().lower() for part in tag.strip().split() if part.strip()]
            skip_tokens.update(parts)
    if primary:
        skip_tokens.discard(primary)
    seen: List[str] = []
    for token in tokens:
        if primary and token == primary:
            continue
        if token in skip_tokens:
            continue
        if token not in seen:
            seen.append(token)
    return seen

def _filter_items_by_title_keywords(items: List[Dict[str, Any]], keywords: List[str]) -> List[Dict[str, Any]]:
    if not keywords:
        return items
    filtered = []
    for item in items:
        title = (item.get("title") or "").lower()
        if all(keyword in title for keyword in keywords):
            filtered.append(item)
    return filtered

def _extract_tag_literals(wiql_query: Optional[str]) -> List[str]:
    if not isinstance(wiql_query, str):
        return []
    return [
        match.group(1).strip()
        for match in TAG_CLAUSE_PATTERN.finditer(wiql_query)
        if match.group(1).strip()
    ]

def _compute_item_stats(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute accurate counts by work_item_type and state.
    Returns a dict with total, type_counts, and state_counts.
    """
    total = len(items)
    type_counts = Counter()
    state_counts = Counter()
    
    # DEBUG: Print first item's structure to diagnose field names
    if items:
        print(f"📋 DEBUG _compute_item_stats - First item fields:")
        first_item = items[0]
        print(f"   Available keys: {list(first_item.keys())}")
        print(f"   'work_item_type' value: {first_item.get('work_item_type')}")
        print(f"   'type' value: {first_item.get('type')}")
        print(f"   'workItemType' value: {first_item.get('workItemType')}")
        print(f"   'state' value: {first_item.get('state')}")
        print(f"   'State' value: {first_item.get('State')}")
    
    for item in items:
        # Try multiple possible field names for work item type
        wtype = (
            item.get("work_item_type") or 
            item.get("type") or 
            item.get("workItemType") or 
            item.get("System.WorkItemType") or
            "Unknown"
        )
        # Try multiple possible field names for state
        state = (
            item.get("state") or 
            item.get("State") or 
            item.get("System.State") or
            "Unknown"
        )
        type_counts[wtype] += 1
        state_counts[state] += 1
    
    print(f"📊 DEBUG _compute_item_stats - Computed counts:")
    print(f"   Type counts: {dict(type_counts)}")
    print(f"   State counts: {dict(state_counts)}")
    
    return {
        "total": total,
        "type_counts": dict(type_counts),
        "state_counts": dict(state_counts),
    }

def _format_stats_preamble(stats: Dict[str, Any]) -> str:
    """
    Format precomputed stats as a clear instruction block for the LLM.
    """
    total = stats["total"]
    types = stats["type_counts"]
    states = stats["state_counts"]
    
    type_lines = "\n".join(f"  - {k}: {v}" for k, v in sorted(types.items()))
    state_lines = "\n".join(f"  - {k}: {v}" for k, v in sorted(states.items()))
    
    return f"""DATASET STATISTICS (do NOT recalculate—use these exact numbers in your summary):

Total Work Items: {total}

By Type:
{type_lines}

By State:
{state_lines}

"""

TOOLS = {
    "query_work_items": tool_query_work_items,
    "get_work_item": tool_get_work_item,
    "summarize_items": tool_summarize_items,
    "summarize_cached_items": tool_summarize_cached_items,
    "explain_field": tool_explain_field
}

def invoke(name, params):
    fn = TOOLS.get(name)
    if not fn:
        return {"error": "unknown_tool"}
    try:
        return fn(params or {})
    except Exception as e:
        return {"error": str(e), "trace": traceback.format_exc()[:4000]}