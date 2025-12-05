"""
Centralized configuration for Azure DevOps AI Assistant
"""

import os

# Work item limits
MAX_ITEMS_DEFAULT = 250        # Maximum items for comprehensive analysis
MAX_ITEMS_UI_DEFAULT = 150     # Default shown in UI (updated from 50 to 150)
MAX_ITEMS_UI_MIN = 5          # Minimum items user can select
MAX_ITEMS_COMMENTS = 10        # Comments per work item limit (OPTIMIZED: reduced from 50 to 10)

# Token limits (for AI analysis) - configurable via environment
# Increased default from 10000 to 20000 to handle longer descriptions (5000 chars per item)
# With gpt-5-mini's 128K context window, this provides comfortable room for detailed analysis
MAX_TOKENS_ANALYSIS = int(os.getenv("AZURE_OPENAI_MAX_TOKENS_ANALYSIS", "20000"))
MAX_TOKENS_WIQL = int(os.getenv("AZURE_OPENAI_MAX_TOKENS_WIQL", "2000"))

# API limits
WIQL_DEFAULT_TOP = 150         # Align with UI default for consistency
WIQL_MAX_RETRIES = 3         # WIQL retry attempts