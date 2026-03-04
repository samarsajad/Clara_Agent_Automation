# Clara AI Automation Pipeline

## Zero-Cost Demo → Retell Agent → Onboarding Update Pipeline

A fully automated pipeline that transforms demo call transcripts into Retell AI agent configurations, then updates them based on onboarding calls. **100% zero-cost compliant** using only free-tier tools and open-source software.

---

## 📋 Table of Contents

- [Architecture Overview](#architecture-overview)
- [Quick Start](#quick-start)
- [Pipeline A: Demo → Agent](#pipeline-a-demo--agent)
- [Pipeline B: Onboarding → Update](#pipeline-b-onboarding--update)
- [Running the Dataset](#running-the-dataset)
- [Output Structure](#output-structure)
- [n8n Workflow Setup](#n8n-workflow-setup)
- [Retell Integration](#retell-integration)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLARA AI AUTOMATION PIPELINE                   │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────┐    ┌──────────────┐    ┌──────────────┐              │
│  │ Demo Call   │───►│  Extractor   │───►│   Prompt     │              │
│  │ Transcript  │    │  (Rule-based)│    │   Generator  │              │
│  └─────────────┘    └──────────────┘    └──────────────┘              │
│                            │                    │                      │
│                            ▼                    ▼                      │
│                     ┌──────────────┐    ┌──────────────┐              │
│                     │ Account Memo │    │ Agent Config │              │
│                     │    (v1)      │    │    (v1)      │              │
│                     └──────────────┘    └──────────────┘              │
│                            │                    │                      │
│                            └────────┬───────────┘                      │
│                                     ▼                                  │
│  PIPELINE A                  ┌──────────────┐                         │
│  ────────────────────────────│   Storage    │                         │
│                              │  (JSON/Git)  │                         │
│                              └──────────────┘                         │
│                                     │                                  │
│  ─────────────────────────────────────────────────────────────────────│
│                                     │                                  │
│  ┌─────────────┐                   │                                  │
│  │ Onboarding  │───┐               │                                  │
│  │ Transcript  │   │               │                                  │
│  └─────────────┘   │               ▼                                  │
│                    │        ┌──────────────┐                          │
│                    │        │   Account    │                          │
│                    ├───────►│   Matcher    │                          │
│                    │        └──────────────┘                          │
│                    │               │                                   │
│                    │               ▼                                   │
│                    │        ┌──────────────┐    ┌──────────────┐      │
│                    └───────►│   Diff &     │───►│   Changelog  │      │
│                             │   Versioning │    │   Generator  │      │
│                             └──────────────┘    └──────────────┘      │
│                                    │                    │              │
│                                    ▼                    ▼              │
│                             ┌──────────────┐    ┌──────────────┐      │
│  PIPELINE B                 │ Account Memo │    │ Agent Config │      │
│  ──────────────────────────►│    (v2)      │    │    (v2)      │      │
│                             └──────────────┘    └──────────────┘      │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Ingest** → Demo/Onboarding transcript files
2. **Extract** → Rule-based pattern matching extracts structured data
3. **Generate** → Account memo (JSON) + Agent configuration created
4. **Store** → Versioned outputs in `outputs/accounts/<id>/v1|v2`
5. **Track** → Tasks logged to `outputs/tasks.json`
6. **Update** → Onboarding creates v2 with changelog

---

## Quick Start

### Prerequisites

- Python 3.8+ (standard library only, no paid dependencies)
- Docker (optional, for n8n workflows)
- Git (for version control)

### Installation

```bash
# Clone the repository
git clone https://github.com/your-repo/clara-ai-assignment.git
cd clara-ai-assignment

# Windows
.\setup.ps1

# Linux/Mac
chmod +x setup.sh && ./setup.sh
```

### Run Full Pipeline

```bash
# Activate virtual environment
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/Mac: source .venv/bin/activate

# Run both pipelines on all dataset files
python scripts/batch_processor.py
```

---

## Pipeline A: Demo → Agent

### Purpose
Transforms demo call transcripts into preliminary (v1) Retell agent configurations.

### Command
```bash
# Single file
python scripts/pipeline_a.py data/demo_calls/01_summit_hvac_demo.txt

# Batch process directory
python scripts/pipeline_a.py data/demo_calls --batch --output outputs/demo_summary.json
```

### Input
- Demo call transcript (`.txt` or `.md` file)
- Contains: Company info, services, hours, emergency protocols, routing rules

### Outputs (per account)
```
outputs/accounts/<account_id>/v1/
├── account_memo.json       # Structured account data
├── agent_config.json       # Full Retell agent configuration
├── system_prompt.md        # Generated agent prompt
└── retell_import_spec.json # Manual import instructions
```

### Extraction Fields
| Field | Description |
|-------|-------------|
| `company_name` | Extracted business name |
| `business_hours` | Days, start/end times, timezone |
| `office_address` | Physical location if mentioned |
| `services_supported` | List of services offered |
| `emergency_definition` | What constitutes an emergency |
| `emergency_routing_rules` | Who to call, in what order |
| `call_transfer_rules` | Timeout, retries, failure messages |
| `integration_constraints` | Systems/rules to follow |

---

## Pipeline B: Onboarding → Update

### Purpose
Updates existing v1 agents with information from onboarding calls, creating v2 with changelogs.

### Command
```bash
# Single file (auto-matches to account)
python scripts/pipeline_b.py data/onboarding_calls/01_summit_hvac_onboarding.txt

# With explicit account ID
python scripts/pipeline_b.py data/onboarding_calls/01_summit_hvac_onboarding.txt --account-id acc_summithvac_abc123

# Batch process
python scripts/pipeline_b.py data/onboarding_calls --batch --output outputs/onboarding_summary.json
```

### Input
- Onboarding call transcript
- References an existing v1 account (matched by company name or explicit ID)

### Outputs (per account)
```
outputs/accounts/<account_id>/v2/
├── account_memo.json       # Updated account data
├── agent_config.json       # Updated agent configuration
├── system_prompt.md        # Updated prompt
├── changelog.json          # Structured changes
└── CHANGELOG.md            # Human-readable changelog
```

### Changelog Format
```json
{
  "account_id": "acc_summithvac_abc123",
  "changelog_generated": "2026-03-04T22:00:00.000Z",
  "versions": {
    "v1": {"timestamp": "...", "source": "demo_call"},
    "v2": {"timestamp": "...", "source": "onboarding"}
  },
  "changes": [
    {
      "type": "modified",
      "path": "business_hours.end",
      "old_value": "6:00 PM",
      "new_value": "7:00 PM"
    }
  ],
  "summary": {"total_changes": 5, "added": 2, "modified": 3, "removed": 0}
}
```

---

## Running the Dataset

### Sample Dataset Structure
```
data/
├── demo_calls/
│   ├── 01_summit_hvac_demo.txt
│   ├── 02_comfort_zone_demo.txt
│   ├── 03_proair_mechanical_demo.txt
│   ├── 04_arctic_breeze_demo.txt
│   └── 05_reliable_home_demo.txt
└── onboarding_calls/
    ├── 01_summit_hvac_onboarding.txt
    ├── 02_comfort_zone_onboarding.txt
    ├── 03_proair_mechanical_onboarding.txt
    ├── 04_arctic_breeze_onboarding.txt
    └── 05_reliable_home_onboarding.txt
```

### Full Run Command
```bash
python scripts/batch_processor.py \
  --demo-dir data/demo_calls \
  --onboarding-dir data/onboarding_calls
```

### Expected Output
```
======================================================================
CLARA AI AUTOMATION PIPELINE - FULL RUN
======================================================================

PHASE 1: Processing Demo Calls (Pipeline A)
----------------------------------------------------------------------
[1/5] 01_summit_hvac_demo.txt
  - Extracting account information...
  - Account ID: acc_summithvac_a8f3e2
  - Company: Summit HVAC Services
  - Generating agent configuration...
  - Complete!

[2/5] 02_comfort_zone_demo.txt
...

PHASE 2: Processing Onboarding Calls (Pipeline B)
----------------------------------------------------------------------
[1/5] 01_summit_hvac_onboarding.txt
  - Matched account: acc_summithvac_a8f3e2
  - Found 7 fields to update
  - Creating v2 memo...
  - 12 changes in changelog
  - Complete!
...

======================================================================
PIPELINE COMPLETE - FINAL SUMMARY
======================================================================
Demo Calls (Pipeline A):
  - Processed: 5
  - Errors: 0

Onboarding Calls (Pipeline B):
  - Processed: 5
  - Errors: 0
  - Total Changes: 47
======================================================================
```

---

## Output Structure

```
outputs/
├── accounts/
│   ├── acc_summithvac_a8f3e2/
│   │   ├── v1/
│   │   │   ├── account_memo.json
│   │   │   ├── agent_config.json
│   │   │   ├── system_prompt.md
│   │   │   └── retell_import_spec.json
│   │   └── v2/
│   │       ├── account_memo.json
│   │       ├── agent_config.json
│   │       ├── system_prompt.md
│   │       ├── changelog.json
│   │       └── CHANGELOG.md
│   ├── acc_comfortzone_b2c4d5/
│   │   └── ...
│   └── ...
├── tasks.json              # Task tracker
├── pipeline_a_summary.json # Phase 1 results
├── pipeline_b_summary.json # Phase 2 results
├── full_run_report.json    # Complete run report
└── dashboard.json          # Summary dashboard
```

---

## n8n Workflow Setup

### Option 1: Docker (Recommended)
```bash
# Start n8n
docker-compose up -d

# Access at http://localhost:5678
```

### Option 2: npm (Alternative)
```bash
npm install -g n8n
n8n start
```

### Import Workflows
1. Open n8n at `http://localhost:5678`
2. Go to **Workflows** → **Import from File**
3. Import `workflows/pipeline_a_demo_to_agent.json`
4. Import `workflows/pipeline_b_onboarding_update.json`
5. Activate workflows

### Trigger via Webhooks
```bash
# Pipeline A - Demo Call
curl -X POST http://localhost:5678/webhook/demo-call \
  -H "Content-Type: application/json" \
  -d '{"transcript": "...", "filename": "demo.txt"}'

# Pipeline B - Onboarding
curl -X POST http://localhost:5678/webhook/onboarding \
  -H "Content-Type: application/json" \
  -d '{"transcript": "...", "account_id": "acc_xxxxx"}'
```

---

## Retell Integration

### Free Tier Limitations
Retell AI's free tier may not include API access for programmatic agent creation. This pipeline handles both scenarios:

### If API Access Available
```python
# The agent_config.json can be sent directly to Retell API
import requests

with open('outputs/accounts/acc_xxx/v1/agent_config.json') as f:
    config = json.load(f)

response = requests.post(
    'https://api.retellai.com/v1/agents',
    headers={'Authorization': f'Bearer {API_KEY}'},
    json=config
)
```

### Manual Import (No API Access)
Each account folder contains `retell_import_spec.json` with:
1. Step-by-step import instructions
2. Agent name to use
3. Complete system prompt (copy-paste ready)
4. Voice configuration settings

```json
{
  "import_instructions": "1. Log into Retell... 2. Click Create Agent...",
  "agent_name": "Summit HVAC Virtual Receptionist",
  "system_prompt": "# Summit HVAC Virtual Receptionist...",
  "voice_settings": {"recommended_voice": "Rachel (ElevenLabs)"}
}
```

---

## Zero-Cost Compliance

| Component | Solution | Cost |
|-----------|----------|------|
| **Orchestration** | n8n (self-hosted Docker) | Free |
| **Storage** | Local JSON + Git | Free |
| **Extraction** | Rule-based Python | Free |
| **LLM (optional)** | Ollama local | Free |
| **Transcription** | Input transcripts directly | Free |
| **Task Tracking** | Local JSON tasks.json | Free |
| **Retell** | Manual import or free tier | Free |

### Optional: Local LLM Enhancement
If you want LLM-enhanced extraction (optional, not required):
```bash
# Install Ollama (free, local)
# https://ollama.ai/download

ollama pull llama3.2:3b

# Enable in config
# config/settings.json: "use_llm": true
```

---

## Known Limitations

1. **Extraction Accuracy**: Rule-based extraction may miss nuanced information. The pipeline flags uncertainties in `questions_or_unknowns`.

2. **Account Matching**: Onboarding-to-demo matching relies on company name similarity. Explicit account IDs provide better reliability.

3. **No Real-Time Processing**: Designed for batch processing of transcripts, not live call handling.

4. **Retell API**: Manual import steps required if free tier doesn't include API access.

5. **Single Version Chain**: Supports v1→v2 updates. Extending to v3+ would require minor modifications.

---

## Future Improvements

With production access, the following enhancements would be valuable:

1. **LLM-Enhanced Extraction**: Use GPT-4 or Claude for more accurate data extraction
2. **Direct Retell API Integration**: Automatic agent creation and updates
3. **Real-Time Transcription**: Whisper integration for audio files
4. **Database Storage**: PostgreSQL/Supabase for scalable storage
5. **Asana/Linear Integration**: Direct task tracker API integration
6. **Web Dashboard**: React/Vue frontend for visualization
7. **Diff Viewer UI**: Side-by-side v1/v2 comparison interface
8. **Webhook Notifications**: Slack/email alerts on pipeline completion
9. **Multi-Version Support**: Full version history with rollback capability
10. **Automated Testing**: CI/CD pipeline with test transcripts

---

## Project Structure

```
clara-ai-assignment/
├── config/
│   ├── settings.json         # Pipeline configuration
│   └── account_mapping.json  # Onboarding→Demo mappings
├── data/
│   ├── demo_calls/           # Input: Demo transcripts
│   └── onboarding_calls/     # Input: Onboarding transcripts
├── outputs/
│   └── accounts/             # Output: Per-account versioned artifacts
├── scripts/
│   ├── extractor.py          # Rule-based data extraction
│   ├── prompt_generator.py   # Agent prompt generation
│   ├── versioning.py         # Diff and changelog generation
│   ├── pipeline_a.py         # Demo → Agent pipeline
│   ├── pipeline_b.py         # Onboarding → Update pipeline
│   └── batch_processor.py    # Full dataset processor
├── workflows/
│   ├── pipeline_a_demo_to_agent.json      # n8n export
│   └── pipeline_b_onboarding_update.json  # n8n export
├── templates/                # Prompt templates (future)
├── changelog/                # Global changelogs
├── docker-compose.yml        # n8n container setup
├── requirements.txt          # Python dependencies
├── setup.ps1                 # Windows setup script
├── setup.sh                  # Linux/Mac setup script
└── README.md                 # This file
```

---

## License

MIT License - See LICENSE file for details.

---

## Author

Clara AI Assignment Submission

---

*Built with ❤️ and zero dollars spent.*
