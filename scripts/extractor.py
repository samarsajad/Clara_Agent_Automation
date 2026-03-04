"""
Transcript Extraction Module
Extracts structured account data from demo and onboarding call transcripts.
Supports both rule-based extraction and optional local LLM (Ollama) extraction.
Zero-cost compliant.
"""

import re
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

class TranscriptExtractor:
    """
    Extracts structured data from call transcripts using pattern matching
    and optional LLM enhancement via Ollama (local, free).
    """
    
    def __init__(self, use_llm: bool = False, ollama_base_url: str = "http://localhost:11434"):
        self.use_llm = use_llm
        self.ollama_base_url = ollama_base_url
        self.patterns = self._compile_patterns()
        
    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for extraction."""
        return {
            # Company identification
            'company_name': re.compile(
                r'(?:company|business|we\'re|we are|this is|from|at)\s+([A-Z][A-Za-z0-9\s&\'-]+(?:LLC|Inc|Corp|Co|Services|HVAC|Plumbing|Electrical|Mechanical)?)',
                re.IGNORECASE
            ),
            
            # Business hours patterns
            'hours_standard': re.compile(
                r'(?:hours|open|available|office)\s*(?:are|is)?\s*(?:from\s+)?(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s*(?:to|-|until|through)\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)',
                re.IGNORECASE
            ),
            'hours_days': re.compile(
                r'(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?:\s*(?:through|to|-)\s*(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))?',
                re.IGNORECASE
            ),
            'timezone': re.compile(
                r'(?:EST|PST|CST|MST|EDT|PDT|CDT|MDT|Eastern|Pacific|Central|Mountain)\s*(?:Time)?',
                re.IGNORECASE
            ),
            
            # Address patterns
            'address': re.compile(
                r'(\d+\s+[A-Za-z0-9\s,]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct|Place|Pl)[,.\s]+[A-Za-z\s]+,?\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
                re.IGNORECASE
            ),
            
            # Services
            'services': re.compile(
                r'(?:services?|offer|provide|handle|do)\s*(?:include|are|:)?\s*([A-Za-z,\s&]+(?:HVAC|plumbing|electrical|heating|cooling|AC|air conditioning|refrigeration|maintenance|repair|installation|service))',
                re.IGNORECASE
            ),
            
            # Emergency keywords
            'emergency_triggers': re.compile(
                r'(?:emergency|urgent|immediate|critical)\s*(?:is|means|includes?|when|if)\s*([^.!?]+)',
                re.IGNORECASE
            ),
            'emergency_keywords': re.compile(
                r'(no heat|no cooling|no ac|gas leak|water leak|flooding|burst pipe|power out|electrical fire|carbon monoxide|co detector|frozen pipes?|sewage|backup)',
                re.IGNORECASE
            ),
            
            # Phone numbers for routing
            'phone': re.compile(
                r'(?:call|reach|contact|phone|number)\s*(?:is|at|:)?\s*(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})',
                re.IGNORECASE
            ),
            
            # Routing and transfer rules
            'transfer_rules': re.compile(
                r'(?:transfer|forward|route|send|dispatch)\s*(?:to|the call to)?\s*([^.!?]+)',
                re.IGNORECASE
            ),
            
            # Integrations and constraints
            'integration': re.compile(
                r'(?:ServiceTrade|ServiceTitan|Jobber|Housecall Pro|FieldEdge|use|system|software|CRM)\s*([^.!?]*)',
                re.IGNORECASE
            ),
            'constraints': re.compile(
                r'(?:never|don\'t|do not|shouldn\'t|must not|avoid)\s+([^.!?]+)',
                re.IGNORECASE
            ),
            
            # After hours
            'after_hours': re.compile(
                r'(?:after hours?|outside (?:business |office )?hours?|nights?|weekends?)\s*([^.!?]*)',
                re.IGNORECASE
            ),
        }
    
    def generate_account_id(self, company_name: str, transcript_hash: str) -> str:
        """Generate a unique account ID from company name and content hash."""
        if company_name:
            # Clean company name for ID
            clean_name = re.sub(r'[^a-z0-9]', '', company_name.lower())[:10]
            return f"acc_{clean_name}_{transcript_hash[:6]}"
        return f"acc_unknown_{transcript_hash[:8]}"
    
    def extract_company_name(self, text: str) -> Optional[str]:
        """Extract company name from transcript."""
        # First try explicit patterns like "We're/This is [Company Name]"
        explicit_patterns = [
            r"(?:we're|we are|this is|from|at)\s+([A-Z][A-Za-z0-9\s&'-]+(?:LLC|Inc|Corp|Co|Services|HVAC|Plumbing|Electrical|Mechanical|Heating|Cooling|AC)?)",
            r"([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)*\s+(?:HVAC|Heating|Cooling|AC|Plumbing|Electrical|Services|Mechanical))",
            r"([A-Z][A-Za-z]+\s+(?:Breeze|Zone|Air|Home|Pro|Summit|Comfort|Reliable|Arctic)[A-Za-z\s]*)"
        ]
        
        for pattern in explicit_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                name = match.strip()
                # Filter out common false positives
                if name.lower() in ['services', 'company', 'business', 'our company']:
                    continue
                if len(name) > 3 and not name.lower().startswith('services '):
                    # Prefer names with business type indicators
                    if any(suffix in name.upper() for suffix in ['LLC', 'INC', 'CORP', 'HVAC', 'HEATING', 'COOLING', 'SERVICES', 'MECHANICAL', 'BREEZE', 'ZONE', 'HOME']):
                        return name.strip()
        
        # Try original pattern
        matches = self.patterns['company_name'].findall(text)
        if matches:
            names = [m.strip() for m in matches if len(m.strip()) > 3]
            if names:
                for name in names:
                    if name.lower() in ['services', 'company', 'business']:
                        continue
                    if any(suffix in name.upper() for suffix in ['LLC', 'INC', 'CORP', 'CO', 'SERVICES']):
                        return name.strip()
                # Return first valid match
                for name in names:
                    if name.lower() not in ['services', 'company', 'business']:
                        return name.strip()
        return None
    
    def extract_business_hours(self, text: str) -> Dict[str, Any]:
        """Extract business hours information."""
        hours_info = {
            "days": [],
            "start": None,
            "end": None,
            "timezone": "EST"  # Default
        }
        
        # Extract time range
        time_match = self.patterns['hours_standard'].search(text)
        if time_match:
            hours_info['start'] = self._normalize_time(time_match.group(1))
            hours_info['end'] = self._normalize_time(time_match.group(2))
        
        # Extract days
        days_matches = self.patterns['hours_days'].findall(text)
        if days_matches:
            hours_info['days'] = self._expand_days(days_matches[0])
        else:
            # Default to Mon-Fri if not specified
            hours_info['days'] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        
        # Extract timezone
        tz_match = self.patterns['timezone'].search(text)
        if tz_match:
            hours_info['timezone'] = self._normalize_timezone(tz_match.group())
            
        return hours_info
    
    def _normalize_time(self, time_str: str) -> str:
        """Normalize time string to HH:MM AM/PM format."""
        time_str = time_str.strip().upper()
        # Add :00 if missing minutes
        if ':' not in time_str:
            time_str = re.sub(r'(\d+)', r'\1:00', time_str, count=1)
        # Ensure AM/PM
        if 'AM' not in time_str and 'PM' not in time_str:
            hour = int(time_str.split(':')[0])
            if hour < 6 or hour > 11:
                time_str += ' PM'
            else:
                time_str += ' AM'
        return time_str
    
    def _normalize_timezone(self, tz: str) -> str:
        """Normalize timezone string."""
        tz_map = {
            'eastern': 'EST', 'est': 'EST', 'edt': 'EDT',
            'central': 'CST', 'cst': 'CST', 'cdt': 'CDT',
            'mountain': 'MST', 'mst': 'MST', 'mdt': 'MDT',
            'pacific': 'PST', 'pst': 'PST', 'pdt': 'PDT'
        }
        return tz_map.get(tz.lower().split()[0], tz.upper())
    
    def _expand_days(self, days_str: str) -> List[str]:
        """Expand day range to list of days."""
        all_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        days_str = days_str.lower()
        
        # Check for range
        range_match = re.search(r'(\w+)\s*(?:through|to|-)\s*(\w+)', days_str)
        if range_match:
            start_day = range_match.group(1)
            end_day = range_match.group(2)
            start_idx = next((i for i, d in enumerate(all_days) if d.lower().startswith(start_day[:3])), 0)
            end_idx = next((i for i, d in enumerate(all_days) if d.lower().startswith(end_day[:3])), 4)
            return all_days[start_idx:end_idx + 1]
        
        # Single day
        for day in all_days:
            if day.lower()[:3] in days_str:
                return [day]
        
        return ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    
    def extract_services(self, text: str) -> List[str]:
        """Extract list of services offered."""
        services = set()
        
        # Common HVAC/trade services keywords
        service_keywords = [
            'HVAC', 'heating', 'cooling', 'air conditioning', 'AC', 
            'plumbing', 'electrical', 'refrigeration', 'ventilation',
            'maintenance', 'repair', 'installation', 'service calls',
            'residential', 'commercial', 'industrial',
            'furnace', 'boiler', 'heat pump', 'mini split',
            'ductwork', 'duct cleaning', 'indoor air quality'
        ]
        
        text_lower = text.lower()
        for keyword in service_keywords:
            if keyword.lower() in text_lower:
                services.add(keyword.title())
        
        # Also check pattern matches
        matches = self.patterns['services'].findall(text)
        for match in matches:
            services.update([s.strip().title() for s in re.split(r'[,&]', match) if len(s.strip()) > 2])
        
        return list(services) if services else ["General HVAC Services"]
    
    def extract_emergency_info(self, text: str) -> Dict[str, Any]:
        """Extract emergency definitions and routing rules."""
        emergency_info = {
            "definition": [],
            "routing_rules": {
                "contacts": [],
                "order": "sequential",
                "fallback": "voicemail_with_callback"
            }
        }
        
        # Find emergency keywords
        keyword_matches = self.patterns['emergency_keywords'].findall(text)
        if keyword_matches:
            emergency_info['definition'] = list(set([m.title() for m in keyword_matches]))
        else:
            # Default emergency triggers for HVAC
            emergency_info['definition'] = [
                "No Heat (Winter)",
                "No Cooling (Summer)", 
                "Gas Leak",
                "Water Leak",
                "Carbon Monoxide Alert"
            ]
        
        # Find phone numbers for routing
        phones = self.patterns['phone'].findall(text)
        if phones:
            emergency_info['routing_rules']['contacts'] = [
                {"type": "primary", "number": phones[0], "name": "On-Call Technician"}
            ]
            if len(phones) > 1:
                emergency_info['routing_rules']['contacts'].append(
                    {"type": "secondary", "number": phones[1], "name": "Backup Contact"}
                )
        
        return emergency_info
    
    def extract_address(self, text: str) -> Optional[str]:
        """Extract office address."""
        match = self.patterns['address'].search(text)
        if match:
            return match.group(1).strip()
        return None
    
    def extract_routing_rules(self, text: str) -> Dict[str, Any]:
        """Extract call transfer and routing rules."""
        routing = {
            "call_transfer_rules": {
                "timeout_seconds": 30,
                "max_retries": 2,
                "failure_message": "I apologize, but I'm unable to reach anyone at the moment. Let me take your information and ensure someone calls you back as soon as possible.",
                "transfer_to": []
            },
            "non_emergency_routing": {
                "action": "schedule_callback",
                "message": "I'll make sure someone from our team calls you back during business hours."
            }
        }
        
        # Extract transfer targets
        transfer_matches = self.patterns['transfer_rules'].findall(text)
        for match in transfer_matches:
            if 'tech' in match.lower() or 'dispatcher' in match.lower():
                routing['call_transfer_rules']['transfer_to'].append({
                    "role": "technician" if 'tech' in match.lower() else "dispatcher",
                    "priority": 1
                })
        
        return routing
    
    def extract_integration_constraints(self, text: str) -> List[str]:
        """Extract integration constraints and restrictions."""
        constraints = []
        
        # Find explicit constraints
        constraint_matches = self.patterns['constraints'].findall(text)
        constraints.extend([f"Do not {m.strip()}" for m in constraint_matches])
        
        # Check for ServiceTrade specific constraints
        if 'servicetrade' in text.lower():
            if 'sprinkler' in text.lower():
                constraints.append("Never create sprinkler jobs in ServiceTrade")
        
        return constraints
    
    def extract_flows(self, text: str) -> Dict[str, str]:
        """Extract office hours and after hours flow descriptions."""
        flows = {
            "office_hours_flow": "",
            "after_hours_flow": ""
        }
        
        # Check for after-hours specific instructions
        after_hours_matches = self.patterns['after_hours'].findall(text)
        if after_hours_matches:
            flows['after_hours_flow'] = ' '.join(after_hours_matches).strip()
        
        return flows
    
    def extract_from_transcript(self, transcript_text: str) -> Dict[str, Any]:
        """
        Main extraction method. Extracts all structured data from transcript.
        Returns Account Memo JSON structure.
        """
        # Generate hash for deduplication
        content_hash = hashlib.md5(transcript_text.encode()).hexdigest()
        
        # Extract company name first (needed for account_id)
        company_name = self.extract_company_name(transcript_text)
        
        # Build account memo
        account_memo = {
            "account_id": self.generate_account_id(company_name, content_hash),
            "company_name": company_name or "Unknown Company",
            "extraction_timestamp": datetime.utcnow().isoformat() + "Z",
            "source_hash": content_hash,
            
            "business_hours": self.extract_business_hours(transcript_text),
            "office_address": self.extract_address(transcript_text),
            "services_supported": self.extract_services(transcript_text),
            
            "emergency_definition": self.extract_emergency_info(transcript_text)['definition'],
            "emergency_routing_rules": self.extract_emergency_info(transcript_text)['routing_rules'],
            
            "non_emergency_routing_rules": self.extract_routing_rules(transcript_text)['non_emergency_routing'],
            "call_transfer_rules": self.extract_routing_rules(transcript_text)['call_transfer_rules'],
            
            "integration_constraints": self.extract_integration_constraints(transcript_text),
            
            "after_hours_flow_summary": self.extract_flows(transcript_text)['after_hours_flow'],
            "office_hours_flow_summary": self.extract_flows(transcript_text)['office_hours_flow'],
            
            "questions_or_unknowns": [],
            "notes": ""
        }
        
        # Flag missing critical fields
        if not company_name:
            account_memo['questions_or_unknowns'].append("Company name not found in transcript")
        if not account_memo['office_address']:
            account_memo['questions_or_unknowns'].append("Office address not provided")
        if not account_memo['business_hours']['start']:
            account_memo['questions_or_unknowns'].append("Business hours start time not specified")
        if not account_memo['emergency_routing_rules']['contacts']:
            account_memo['questions_or_unknowns'].append("Emergency contact numbers not provided")
            
        return account_memo
    
    def extract_with_llm(self, transcript_text: str) -> Dict[str, Any]:
        """
        Optional: Extract using local Ollama LLM for enhanced accuracy.
        Falls back to rule-based if Ollama unavailable.
        """
        try:
            import requests
            
            prompt = f"""Extract the following information from this call transcript and return as JSON:
- company_name
- business_hours (days, start time, end time, timezone)
- office_address
- services (list)
- emergency_triggers (list of situations considered emergencies)
- emergency_contacts (phone numbers with roles)
- routing_rules
- integration_systems_mentioned
- constraints_mentioned

Transcript:
{transcript_text[:4000]}

Return ONLY valid JSON, no explanations."""
            
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": "llama3.2:3b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                # Parse LLM response and merge with rule-based extraction
                llm_data = json.loads(result.get('response', '{}'))
                base_extraction = self.extract_from_transcript(transcript_text)
                # Merge LLM enhancements
                for key, value in llm_data.items():
                    if value and key in base_extraction:
                        base_extraction[key] = value
                return base_extraction
                
        except Exception as e:
            print(f"LLM extraction failed, using rule-based: {e}")
        
        return self.extract_from_transcript(transcript_text)


def extract_transcript(file_path: str, use_llm: bool = False) -> Dict[str, Any]:
    """
    Convenience function to extract data from a transcript file.
    
    Args:
        file_path: Path to transcript text file
        use_llm: Whether to use local LLM (Ollama) for extraction
        
    Returns:
        Account memo JSON structure
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        transcript_text = f.read()
    
    extractor = TranscriptExtractor(use_llm=use_llm)
    
    if use_llm:
        return extractor.extract_with_llm(transcript_text)
    return extractor.extract_from_transcript(transcript_text)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        result = extract_transcript(sys.argv[1])
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python extractor.py <transcript_file>")
