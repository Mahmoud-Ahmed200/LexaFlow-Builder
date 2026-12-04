from builder.preparation.overview_extraction import extract_overview_text


def test_extracts_only_high_level_overview():
    sample = '''# Example Workflow
### 1. Workflow Overview
This workflow synchronizes two services.
**Target Use Cases:**
- Teams managing contacts
**Logical Blocks:**
- **1.1 Initial Import:** Import existing records.
- **1.2 Change Detection:** Detect and propagate updates.
### 2. Block-by-Block Analysis
#### 1.1 Initial Import
- **Nodes Involved:** Trigger, HTTP Request
- **Node Details:** Configure the request.
'''
    result = extract_overview_text(sample)
    assert result.title == "Example Workflow"
    assert result.overview == "This workflow synchronizes two services."
    assert result.target_use_cases == ["Teams managing contacts"]
    assert len(result.logical_blocks) == 2
    request = result.to_request()
    assert "HTTP Request" not in request
    assert "Configure the request" not in request


def test_missing_overview_returns_empty_request():
    result = extract_overview_text("# Example\n### 2. Details\nImplementation details")
    assert result.to_request() == ""
