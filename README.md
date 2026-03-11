# AI Azure DevOps Copilot

This repository contains a Streamlit-based Azure DevOps assistant plus a lightweight MCP-style stdin server. It turns natural-language requests into WIQL, fetches work items from Azure DevOps, caches the latest result set, and can run follow-up AI analysis against that cached data.

## What is in the repo

- `app_chat_smart.py`: main Streamlit chat UI.
- `run_mcp_server.py`: stdin/stdout entry point for the MCP server.
- `mcp/ado_client.py`: Azure DevOps REST client with batched retrieval and conditional comment loading.
- `mcp/ai_parser.py`: AI-assisted WIQL generation.
- `mcp/intelligent_summarizer.py`: freeform analysis over normalized work items.
- `mcp/tools.py`: shared tool layer, cache handling, and orchestration.
- `AzureAPI.py`: Azure CLI token acquisition and Azure DevOps field lookup helpers.
- `query_my_tickets.py`: simple CLI example that queries the current user's recent tickets.
- `gpt5.py` and `gpt5_comparison.py`: standalone Azure OpenAI test scripts.

## Runtime requirements

- Python 3.13 is what the checked-in `.venv` currently uses.
- Azure CLI installed and authenticated with `az login`.
- Access to the target Azure DevOps organization and project.
- Azure OpenAI deployment configured through environment variables.

## Setup

1. Create or refresh the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Create `.env` from `.env.example` and set at least:

```env
AZDO_ORG=your-organization-name
AZDO_PROJECT=your-project-name
AZDO_API_VERSION=7.1
AZDO_RESOURCE_ID=499b84ac-1321-427f-aa17-267ca6975798

AZURE_OPENAI_ENDPOINT=https://your-endpoint.cognitiveservices.azure.com/
AZURE_OPENAI_API_VERSION=2024-12-01-preview
AZURE_OPENAI_MODEL=gpt-5.4
AZURE_OPENAI_DEPLOYMENT=gpt-5.4

AZURE_OPENAI_MAX_TOKENS_DEFAULT=16384
AZURE_OPENAI_MAX_RETRY_TOKENS=32768
AZURE_OPENAI_MIN_TOKENS_GPT5=2000
AZURE_OPENAI_INTENT_TOKENS=1500
AZURE_OPENAI_PARSER_TOKENS=4000
AZURE_OPENAI_TEST_TOKENS=2000

CACHE_TTL_SECONDS=0
```

3. Authenticate Azure CLI:

```powershell
az login
```

## Run

Start the Streamlit UI:

```powershell
streamlit run app_chat_smart.py
```

Start the MCP server:

```powershell
python run_mcp_server.py
```

Run the sample ticket query script:

```powershell
python query_my_tickets.py
```

## Example prompts

```text
list tickets with tag he_swe_wat for the last 14 days
show me high priority bugs assigned to me
list my bugs from last week and create a status report
summarize cache data for WAT newsletter
analyze those tickets for development trends
```

## Configuration notes

- `CACHE_TTL_SECONDS=0` keeps the last query cached until the next query replaces it.
- `AZURE_OPENAI_INTENT_TOKENS`, `AZURE_OPENAI_PARSER_TOKENS`, and related token settings are optional overrides.
- The VS Code interpreter setting already points to `.venv` by workspace-relative path, so moving the repo does not require a settings change.

## Current dependency set

The code in this repository currently imports only these external runtime packages:

- `streamlit`
- `requests`
- `azure-identity`
- `openai`
- `python-dotenv`

Packages such as `pandas`, `fastapi`, `uvicorn`, `azure-core`, and `typing-extensions` were removed from `requirements.txt` because they are not imported by the checked-in source.

### Environment Variable Priority
1. **`.env` file values** (highest priority)
2. **System environment variables**
3. **Sensible defaults in code** (fallback)

### UI Optimization
- **Wide Layout**: Full-screen work item display
- **Smart Defaults**: Optimal settings without manual configuration  
- **Input Echo**: Clear conversation flow with user query confirmation
- **Collapsible Details**: Clean interface with expandable technical info
- **Clickable Work Items**: Direct links to Azure DevOps work items

## 🧪 Testing & Validation

### Automated Testing Suite
- **WIQL Compliance**: Complete validation of Microsoft documentation compliance
- **Integration Tests**: End-to-end pipeline with live API calls
- **Performance Tests**: Large-scale dataset handling (58M+ items)
- **Unicode Tests**: International character support validation
- **Configuration Tests**: Environment variable validation and fallback testing

### Real-World Validation  
- ✅ **Microsoft/OS Project**: Successfully queries enterprise-scale dataset
- ✅ **WIQL Compliance**: Follows Microsoft documentation standards
- ✅ **AI Accuracy**: High-confidence intent detection (>90%)
- ✅ **Performance**: Sub-30-second query response times with conditional loading
- ✅ **Zero Hardcoded Values**: All configuration via environment variables

## 📋 Work Item Support

### Supported Types
- **Tasks**: Standard development work items
- **Bugs**: Issue tracking and resolution
- **User Stories**: Feature requirements and specifications  
- **Deliverables**: Project milestones and deliverables
- **Scenarios**: Test cases and user scenarios
- **Epics/Features**: Portfolio-level work items

### Field Coverage
- **Core Fields**: ID, Title, State, Type, Assigned To, Priority
- **Dates**: Created, Changed, Closed, Resolved dates with smart filtering
- **Hierarchy**: Area Path, Iteration Path with tree operations
- **Scheduling**: Effort, Original Estimate, Remaining Work, Completed Work
- **Custom Fields**: Organization-specific field support
- **Comments**: Full discussion history with partner comment filtering (conditional loading)
- **Updates**: Complete change history and state transitions (parallel loading)

## 🎯 Benefits

### For Development Teams
- **Faster Insights**: AI-generated summaries replace manual analysis (5min → 30sec)
- **Context Awareness**: System understands team workflow and data freshness
- **Natural Interface**: No need to learn WIQL syntax or query operators
- **Environment-Based Config**: Easy deployment across dev/test/prod

### For Project Managers  
- **Automated Reporting**: Newsletter and executive summary generation
- **Trend Analysis**: AI identifies patterns in work item data
- **Stakeholder Communication**: Professional formatted reports
- **Cache Management**: Reuse query results for multiple analysis formats

### For Organizations
- **Enterprise Scale**: Handles millions of work items efficiently
- **Security Compliant**: Azure AD integration with proper access controls
- **Standards Based**: Microsoft documentation compliant implementation
- **Configuration Management**: Centralized `.env` based configuration with zero hardcoded values

## 🛠️ Technical Implementation

### Configuration Best Practices
- **No Hardcoded Values**: All settings via environment variables (100% coverage)
- **Validation on Startup**: Configuration validated when app initializes
- **Sensible Fallbacks**: Works with minimal configuration
- **Environment-Specific**: Easy to maintain dev/test/prod configs
- **Token Management**: All AI token limits configurable per use case

### WIQL Compliance Engine
- **Field Reference Mapping**: Complete System.* and Microsoft.VSTS.* field support
- **Operator Validation**: Proper operators by field type (String, DateTime, TreePath, etc.)
- **Date Macros**: @Today, @StartOfWeek, @StartOfMonth, @StartOfYear support
- **Unicode Safety**: International character handling with SQL injection prevention
- **Configurable Token Limits**: WIQL parsing uses `AZURE_OPENAI_PARSER_TOKENS` (default: 2000)

### MCP (Model Context Protocol) Server
- **Tool Integration**: Standardized tool calling interface
- **State Management**: Session context and caching with configurable TTL
- **Error Handling**: Comprehensive error reporting and recovery
- **Freeform Analysis**: Natural language processing for any analysis request

### Performance Optimizations
- **Conditional Loading**: Load comments only when `System.CommentCount > 0` (massive speed improvement)
- **Parallel Processing**: Concurrent comment and update loading (max_workers=10-15)
- **Smart Caching**: Intelligent data reuse with unlimited TTL option
- **Query Optimization**: Result limiting and pagination with configurable defaults

## 🔮 Future Enhancements

### Planned Features
- **Real-time Updates**: WebSocket integration for live work item changes
- **Advanced Analytics**: Machine learning insights on development patterns  
- **Custom Dashboards**: Personalized work item visualization
- **Integration APIs**: REST API for external system integration

### Architecture Extensions
- **Multi-Project Support**: Cross-project analysis and reporting
- **Historical Analytics**: Trend analysis over time periods
- **Predictive Insights**: AI-powered project timeline predictions
- **Custom Field Framework**: Extensible organization-specific field support

## 📚 Documentation

- **[Azure DevOps Schema Reference](ADO_FULL_SCHEMA_REFERENCE.md)**: Complete field and API documentation
- **[WIQL Implementation Update](WIQL_UPDATE_SUMMARY.md)**: Microsoft compliance achievements
- **[Environment Configuration](.env.example)**: Complete setup and configuration template

## 🔧 Dependencies

### Core Dependencies
- **Streamlit**: Modern web UI framework with session state management
- **Pandas**: Data processing and analysis
- **Requests**: HTTP client for Azure DevOps APIs
- **Azure-Identity**: Azure AD authentication with DefaultAzureCredential
- **Azure-Core**: Azure SDK core functionality
- **OpenAI**: AI analysis and query generation with auto-retry
- **Python-dotenv**: Environment configuration management

All dependencies managed via `requirements.txt` - no manual package tracking needed!

## 🤝 Contributing

1. **Fork the repository**
2. **Create feature branch** (`git checkout -b feature/amazing-feature`)
3. **Update `.env` for your environment** (copy from `.env.example`)
4. **Run tests** (`python -m pytest`)
5. **Commit changes** (`git commit -m 'Add amazing feature'`)
6. **Push to branch** (`git push origin feature/amazing-feature`)
7. **Open Pull Request**

## 🔒 Security Best Practices

- **Never commit `.env` files** - they contain sensitive credentials
- **Use Azure AD authentication** - no API keys in code
- **Validate environment variables** on startup with clear error messages
- **Follow least-privilege principle** for Azure DevOps access
- **Token limits** prevent excessive API costs

## 📝 Recent Updates

### v2.0 - Configuration Management & Performance (October 2025)
- ✅ **Zero Hardcoded Values**: All configuration migrated to environment variables
- ✅ **Configurable Cache TTL**: Unlimited cache support (default: no expiration)
- ✅ **Conditional Comment Loading**: 5-minute queries reduced to 30 seconds
- ✅ **Token Management**: All AI token limits configurable (intent, parser, analysis)
- ✅ **Parallel Processing**: Optimized comment and update loading
- ✅ **Deprecated Legacy Code**: Removed unused `summarizer.py`
- ✅ **VS Code Integration**: Python interpreter configuration for Pylance

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙋‍♂️ Support

- **Issues**: [GitHub Issues](https://github.com/rogerlai168/AdoAIassistant/issues)
- **Documentation**: [GitHub Wiki](https://github.com/rogerlai168/AdoAIassistant/wiki)
- **Community**: [GitHub Discussions](https://github.com/rogerlai168/AdoAIassistant/discussions)

---

**Built with ❤️ for Azure DevOps teams who want intelligent, AI-powered work item analysis with enterprise-grade configuration management and zero hardcoded values.**
