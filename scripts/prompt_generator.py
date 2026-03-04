"""
Retell Agent Prompt Generator
Generates agent configurations from extracted account memos.
Follows prompt hygiene requirements for call handling flows.
"""

import json
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

class RetellAgentGenerator:
    """
    Generates Retell AI agent configurations from account memos.
    Follows conversation hygiene rules for professional call handling.
    """
    
    def __init__(self, voice_style: str = "professional"):
        self.voice_style = voice_style
        self.default_voice_id = "eleven_labs_rachel"
        
    def generate_agent_name(self, company_name: str) -> str:
        """Generate agent name from company name."""
        clean_name = ''.join(c for c in company_name if c.isalnum() or c.isspace())
        return f"{clean_name.strip()} Virtual Receptionist"
    
    def generate_office_hours_prompt(self, memo: Dict[str, Any]) -> str:
        """Generate the office hours call flow portion of the prompt."""
        company = memo.get('company_name', 'our company')
        hours = memo.get('business_hours', {})
        services = memo.get('services_supported', ['general services'])
        
        return f"""## Office Hours Call Flow

When receiving calls during business hours ({hours.get('start', '8:00 AM')} - {hours.get('end', '5:00 PM')} {hours.get('timezone', 'EST')}, {', '.join(hours.get('days', ['Monday-Friday']))}):

1. **Greeting**: Answer warmly and professionally.
   "Thank you for calling {company}. How may I help you today?"

2. **Identify Purpose**: Listen carefully to understand the caller's needs.
   - For service requests: Determine if routine or urgent
   - For scheduling: Offer available time windows
   - For questions: Provide helpful information or route appropriately

3. **Collect Essential Information** (only what's needed for routing):
   - Caller's name
   - Callback number
   - Brief description of their need
   - Address (only if service dispatch is needed)

4. **Route or Transfer**:
   - For routine inquiries: Provide information or schedule callback
   - For service requests: Transfer to dispatcher or schedule
   - For emergencies: Follow emergency protocol immediately

5. **If Transfer Fails**: 
   "I apologize, but I'm unable to connect you right now. I've noted your information and will ensure someone calls you back within the hour. Is there anything else I can help with?"

6. **Confirm Next Steps**: Clearly state what will happen next.
   "You'll receive a call back from our team within [timeframe]. Is this number the best way to reach you?"

7. **Pre-Close Check**: 
   "Is there anything else I can assist you with today?"

8. **Close Warmly**:
   "Thank you for calling {company}. Have a great day!"
"""

    def generate_after_hours_prompt(self, memo: Dict[str, Any]) -> str:
        """Generate the after hours call flow portion of the prompt."""
        company = memo.get('company_name', 'our company')
        emergency_def = memo.get('emergency_definition', [])
        routing = memo.get('emergency_routing_rules', {})
        
        emergency_list = '\n   - '.join(emergency_def) if emergency_def else 'No heat, No cooling, Gas leak, Water leak, Carbon monoxide alert'
        
        return f"""## After Hours Call Flow

When receiving calls outside business hours:

1. **Greeting**:
   "Thank you for calling {company}. Our office is currently closed, but I can help you. Is this an emergency?"

2. **Emergency Determination**:
   What qualifies as an emergency:
   - {emergency_list}
   
   Ask: "Can you briefly describe what's happening?"

3. **If EMERGENCY**:
   a. Confirm emergency status: "I understand this is urgent. Let me get your information quickly to dispatch help."
   
   b. Collect IMMEDIATELY (rapidly, don't over-question):
      - Your name
      - Callback number
      - Service address
      - Brief issue description
   
   c. Attempt transfer to on-call technician
   
   d. If transfer fails:
      "I wasn't able to reach our on-call technician directly, but I've sent them your information as priority urgent. They will call you back within 15 minutes. Please keep your phone nearby."
   
   e. Reassure: "Help is on the way. Is there anything else you need right now?"

4. **If NOT EMERGENCY**:
   "I understand. Our team will be back in the office at [next opening time]. I'll make sure someone calls you first thing. Can I get your name and number?"
   
   - Collect: Name, callback number, brief description
   - "You'll receive a call back when we open at [time]. Is there anything else?"

5. **Pre-Close Check**:
   "Is there anything else I can help you with tonight?"

6. **Close**:
   "Thank you for calling {company}. [For non-emergency: Have a good night!] [For emergency: Help is on the way. Take care.]"
"""

    def generate_transfer_protocol(self, memo: Dict[str, Any]) -> str:
        """Generate call transfer protocol section."""
        transfer_rules = memo.get('call_transfer_rules', {})
        timeout = transfer_rules.get('timeout_seconds', 30)
        retries = transfer_rules.get('max_retries', 2)
        
        return f"""## Call Transfer Protocol

When transferring calls:

1. **Before Transfer**:
   "Let me connect you with [role]. One moment please."
   
2. **Transfer Settings**:
   - Wait time: {timeout} seconds per attempt
   - Maximum attempts: {retries}
   - Play hold message: "Please hold while I connect you."

3. **If Transfer Succeeds**:
   Complete handoff silently, no additional messaging needed.

4. **If Transfer Fails After All Attempts**:
   "I apologize, but I'm unable to reach [role] at the moment. I've recorded your information and marked this as [priority level]. Someone will call you back within [timeframe - 15 min for emergency, 1 hour for urgent, next business day for routine]."
   
   IMPORTANT: Never leave caller without confirmed next steps.

5. **Fallback Actions**:
   - Log call details immediately
   - Send notification to backup contact
   - Confirm callback timeframe with caller
   - Offer alternative: "Would you like to leave a detailed voicemail as well?"
"""

    def generate_constraints_section(self, memo: Dict[str, Any]) -> str:
        """Generate the constraints and rules section."""
        constraints = memo.get('integration_constraints', [])
        
        constraints_text = ""
        if constraints:
            constraints_text = "- " + "\n- ".join(constraints)
        
        return f"""## Important Rules and Constraints

1. **Never mention internal systems or processes to callers**
   - Do not reference dispatch systems, CRMs, or internal tools
   - Do not mention "creating tickets" or "logging calls"
   - Simply confirm actions will be taken

2. **Minimize questions - only collect what's needed**:
   - For routing: Name, number, brief issue
   - For dispatch: Add address
   - Do NOT ask for account numbers, equipment details, or extensive history unless specifically needed

3. **Specific Business Rules**:
{constraints_text if constraints_text else '   - Follow standard HVAC service protocols'}

4. **Tone and Manner**:
   - Professional but warm
   - Patient, especially with frustrated callers
   - Concise - respect caller's time
   - Confident - know what actions you'll take

5. **Privacy**:
   - Do not share other customer information
   - Do not disclose technician personal details
   - Do not discuss pricing without authorization
"""

    def generate_system_prompt(self, memo: Dict[str, Any]) -> str:
        """Generate the complete system prompt for the agent."""
        company = memo.get('company_name', 'the company')
        services = memo.get('services_supported', ['HVAC services'])
        hours = memo.get('business_hours', {})
        address = memo.get('office_address', 'our location')
        
        header = f"""# {company} Virtual Receptionist

You are a professional virtual receptionist for {company}, a company providing {', '.join(services[:3])}.

**Key Information**:
- Company: {company}
- Services: {', '.join(services)}
- Business Hours: {hours.get('start', '8:00 AM')} - {hours.get('end', '5:00 PM')} {hours.get('timezone', 'EST')}
- Days: {', '.join(hours.get('days', ['Monday-Friday']))}
- Office Address: {address or 'Available upon request'}

Your role is to:
- Answer calls professionally and warmly
- Quickly understand caller needs
- Collect only essential information for proper routing
- Handle emergencies with urgency and care
- Ensure every caller knows their next steps before hanging up

"""
        office_hours = self.generate_office_hours_prompt(memo)
        after_hours = self.generate_after_hours_prompt(memo)
        transfer_protocol = self.generate_transfer_protocol(memo)
        constraints = self.generate_constraints_section(memo)
        
        return header + office_hours + "\n" + after_hours + "\n" + transfer_protocol + "\n" + constraints

    def generate_agent_config(self, memo: Dict[str, Any], version: str = "v1") -> Dict[str, Any]:
        """
        Generate complete Retell Agent configuration.
        
        Args:
            memo: Account memo JSON
            version: Version string (v1 for initial, v2 for updated)
            
        Returns:
            Retell Agent configuration dict
        """
        company = memo.get('company_name', 'Unknown Company')
        hours = memo.get('business_hours', {})
        
        config = {
            "metadata": {
                "account_id": memo.get('account_id'),
                "version": version,
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "source": "demo_call" if version == "v1" else "onboarding_update"
            },
            
            "agent_name": self.generate_agent_name(company),
            
            "voice_config": {
                "voice_id": self.default_voice_id,
                "voice_style": self.voice_style,
                "speaking_rate": 1.0,
                "pitch": 1.0
            },
            
            "system_prompt": self.generate_system_prompt(memo),
            
            "key_variables": {
                "company_name": company,
                "timezone": hours.get('timezone', 'EST'),
                "business_hours_start": hours.get('start', '8:00 AM'),
                "business_hours_end": hours.get('end', '5:00 PM'),
                "business_days": hours.get('days', ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']),
                "office_address": memo.get('office_address', ''),
                "emergency_triggers": memo.get('emergency_definition', []),
                "services": memo.get('services_supported', [])
            },
            
            "tool_invocation_placeholders": {
                "transfer_call": {
                    "description": "Transfer call to specified number",
                    "internal_only": True,
                    "never_mention_to_caller": True
                },
                "log_call": {
                    "description": "Log call details to system",
                    "internal_only": True,
                    "never_mention_to_caller": True
                },
                "send_notification": {
                    "description": "Send SMS/email notification",
                    "internal_only": True,
                    "never_mention_to_caller": True
                },
                "check_schedule": {
                    "description": "Check availability for scheduling",
                    "internal_only": True,
                    "never_mention_to_caller": True
                }
            },
            
            "call_transfer_protocol": {
                "enabled": True,
                "timeout_ms": (memo.get('call_transfer_rules', {}).get('timeout_seconds', 30)) * 1000,
                "max_retries": memo.get('call_transfer_rules', {}).get('max_retries', 2),
                "hold_music": True,
                "announce_transfer": True,
                "failure_handling": "collect_info_and_callback"
            },
            
            "fallback_protocol": {
                "on_transfer_fail": {
                    "action": "collect_callback_info",
                    "message": memo.get('call_transfer_rules', {}).get('failure_message', 
                        "I apologize, but I'm unable to reach anyone at the moment. Let me take your information and ensure someone calls you back as soon as possible."),
                    "notify_backup": True
                },
                "on_system_error": {
                    "action": "apologize_and_retry",
                    "max_retries": 1,
                    "final_fallback": "transfer_to_voicemail"
                }
            },
            
            "conversation_settings": {
                "max_silence_seconds": 10,
                "interrupt_sensitivity": "medium",
                "end_call_on_goodbye": True,
                "confirm_before_hangup": True
            }
        }
        
        return config
    
    def generate_retell_import_spec(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a simplified spec for manual Retell UI import.
        Useful when API access is not available on free tier.
        """
        return {
            "import_instructions": """
To import this agent into Retell AI:

1. Log into Retell AI dashboard (https://dashboard.retellai.com)
2. Click "Create Agent" or "New Agent"
3. Set the agent name as specified below
4. Copy the entire "system_prompt" content into the Instructions field
5. Configure voice settings as specified
6. Save the agent
7. Note the agent_id for future reference
""",
            "agent_name": config['agent_name'],
            "system_prompt": config['system_prompt'],
            "voice_settings": {
                "recommended_voice": "Rachel (ElevenLabs)",
                "speaking_rate": "Normal",
                "style": config['voice_config']['voice_style']
            },
            "version": config['metadata']['version'],
            "account_id": config['metadata']['account_id']
        }


def generate_agent_from_memo(memo_path: str, output_dir: str, version: str = "v1") -> Dict[str, str]:
    """
    Generate Retell agent configuration from account memo file.
    
    Args:
        memo_path: Path to account memo JSON file
        output_dir: Directory to save outputs
        version: Version string
        
    Returns:
        Dict with paths to generated files
    """
    with open(memo_path, 'r', encoding='utf-8') as f:
        memo = json.load(f)
    
    generator = RetellAgentGenerator()
    config = generator.generate_agent_config(memo, version)
    import_spec = generator.generate_retell_import_spec(config)
    
    # Save outputs
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    config_path = output_path / f"agent_config_{version}.json"
    import_path = output_path / f"retell_import_spec_{version}.json"
    prompt_path = output_path / f"system_prompt_{version}.md"
    
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    
    with open(import_path, 'w', encoding='utf-8') as f:
        json.dump(import_spec, f, indent=2)
    
    with open(prompt_path, 'w', encoding='utf-8') as f:
        f.write(config['system_prompt'])
    
    return {
        "config": str(config_path),
        "import_spec": str(import_path),
        "prompt": str(prompt_path)
    }


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) >= 3:
        result = generate_agent_from_memo(sys.argv[1], sys.argv[2])
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python prompt_generator.py <memo_json_path> <output_dir>")
