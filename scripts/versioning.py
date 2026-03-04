"""
Versioning and Diff Module
Handles updates from onboarding calls and generates changelogs.
Produces v2 configurations with clear change tracking.
"""

import json
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from copy import deepcopy

class VersionManager:
    """
    Manages versioning of account memos and agent configurations.
    Tracks changes between versions and generates changelogs.
    """
    
    def __init__(self, outputs_dir: str = "./outputs/accounts"):
        self.outputs_dir = Path(outputs_dir)
        
    def get_account_path(self, account_id: str) -> Path:
        """Get the path for an account's outputs."""
        return self.outputs_dir / account_id
    
    def load_version(self, account_id: str, version: str = "v1") -> Optional[Dict[str, Any]]:
        """Load a specific version of account memo."""
        memo_path = self.get_account_path(account_id) / version / "account_memo.json"
        if memo_path.exists():
            with open(memo_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def compute_diff(self, old: Dict[str, Any], new: Dict[str, Any], path: str = "") -> List[Dict[str, Any]]:
        """
        Compute differences between two dictionaries.
        Returns list of changes with paths and values.
        """
        changes = []
        
        all_keys = set(list(old.keys()) + list(new.keys()))
        
        for key in all_keys:
            current_path = f"{path}.{key}" if path else key
            
            old_val = old.get(key)
            new_val = new.get(key)
            
            # Skip metadata fields for diff
            if key in ['extraction_timestamp', 'source_hash', 'generated_at']:
                continue
            
            if old_val is None and new_val is not None:
                changes.append({
                    "type": "added",
                    "path": current_path,
                    "new_value": new_val
                })
            elif old_val is not None and new_val is None:
                changes.append({
                    "type": "removed",
                    "path": current_path,
                    "old_value": old_val
                })
            elif isinstance(old_val, dict) and isinstance(new_val, dict):
                changes.extend(self.compute_diff(old_val, new_val, current_path))
            elif isinstance(old_val, list) and isinstance(new_val, list):
                if set(map(str, old_val)) != set(map(str, new_val)):
                    added = [x for x in new_val if x not in old_val]
                    removed = [x for x in old_val if x not in new_val]
                    if added or removed:
                        changes.append({
                            "type": "modified",
                            "path": current_path,
                            "old_value": old_val,
                            "new_value": new_val,
                            "items_added": added,
                            "items_removed": removed
                        })
            elif old_val != new_val:
                changes.append({
                    "type": "modified",
                    "path": current_path,
                    "old_value": old_val,
                    "new_value": new_val
                })
        
        return changes
    
    def apply_updates(self, base_memo: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply updates to base memo, creating a new version.
        Updates can be partial - only specified fields are changed.
        """
        updated_memo = deepcopy(base_memo)
        
        def deep_update(base: Dict, updates: Dict):
            for key, value in updates.items():
                if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                    deep_update(base[key], value)
                elif key in base and isinstance(base[key], list) and isinstance(value, list):
                    # For lists, we can append, replace, or merge
                    if value and isinstance(value[0], dict) and '_action' in value[0]:
                        # Special action handling
                        for item in value:
                            action = item.get('_action', 'append')
                            item_value = {k: v for k, v in item.items() if k != '_action'}
                            if action == 'append':
                                base[key].append(item_value)
                            elif action == 'replace':
                                base[key] = [item_value]
                    else:
                        # Default: extend list with new unique items
                        existing = set(map(str, base[key]))
                        for item in value:
                            if str(item) not in existing:
                                base[key].append(item)
                else:
                    base[key] = value
        
        deep_update(updated_memo, updates)
        updated_memo['extraction_timestamp'] = datetime.utcnow().isoformat() + "Z"
        
        return updated_memo
    
    def generate_changelog_md(self, changes: List[Dict[str, Any]], account_id: str, 
                               v1_date: str, v2_date: str) -> str:
        """Generate markdown changelog from diff."""
        
        md = f"""# Changelog: {account_id}

## Version History
- **v1**: {v1_date} (Initial from demo call)
- **v2**: {v2_date} (Updated from onboarding)

---

## Changes in v2

"""
        if not changes:
            md += "_No significant changes detected._\n"
            return md
        
        # Group changes by type
        added = [c for c in changes if c['type'] == 'added']
        modified = [c for c in changes if c['type'] == 'modified']
        removed = [c for c in changes if c['type'] == 'removed']
        
        if added:
            md += "### Added\n"
            for change in added:
                md += f"- **{change['path']}**: `{json.dumps(change['new_value'])}`\n"
            md += "\n"
        
        if modified:
            md += "### Modified\n"
            for change in modified:
                if 'items_added' in change:
                    md += f"- **{change['path']}**:\n"
                    if change['items_added']:
                        md += f"  - Added: {', '.join(map(str, change['items_added']))}\n"
                    if change['items_removed']:
                        md += f"  - Removed: {', '.join(map(str, change['items_removed']))}\n"
                else:
                    md += f"- **{change['path']}**: `{change['old_value']}` → `{change['new_value']}`\n"
            md += "\n"
        
        if removed:
            md += "### Removed\n"
            for change in removed:
                md += f"- **{change['path']}**: was `{json.dumps(change['old_value'])}`\n"
            md += "\n"
        
        return md
    
    def generate_changelog_json(self, changes: List[Dict[str, Any]], account_id: str,
                                 v1_date: str, v2_date: str) -> Dict[str, Any]:
        """Generate JSON changelog from diff."""
        return {
            "account_id": account_id,
            "changelog_generated": datetime.utcnow().isoformat() + "Z",
            "versions": {
                "v1": {"timestamp": v1_date, "source": "demo_call"},
                "v2": {"timestamp": v2_date, "source": "onboarding"}
            },
            "changes": changes,
            "summary": {
                "total_changes": len(changes),
                "added": len([c for c in changes if c['type'] == 'added']),
                "modified": len([c for c in changes if c['type'] == 'modified']),
                "removed": len([c for c in changes if c['type'] == 'removed'])
            }
        }
    
    def create_v2(self, account_id: str, onboarding_updates: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Create v2 of an account from onboarding updates.
        
        Args:
            account_id: The account to update
            onboarding_updates: Extracted data from onboarding call
            
        Returns:
            Tuple of (updated_memo, changelog)
        """
        # Load v1
        v1_memo = self.load_version(account_id, "v1")
        if not v1_memo:
            raise ValueError(f"No v1 found for account {account_id}")
        
        # Apply updates
        v2_memo = self.apply_updates(v1_memo, onboarding_updates)
        
        # Compute diff
        changes = self.compute_diff(v1_memo, v2_memo)
        
        # Generate changelogs
        v1_date = v1_memo.get('extraction_timestamp', 'Unknown')
        v2_date = v2_memo.get('extraction_timestamp', datetime.utcnow().isoformat() + "Z")
        
        changelog_json = self.generate_changelog_json(changes, account_id, v1_date, v2_date)
        
        return v2_memo, changelog_json
    
    def save_version(self, account_id: str, version: str, memo: Dict[str, Any], 
                     agent_config: Dict[str, Any], changelog: Optional[Dict[str, Any]] = None):
        """Save a version with all artifacts."""
        version_path = self.get_account_path(account_id) / version
        version_path.mkdir(parents=True, exist_ok=True)
        
        # Save account memo
        with open(version_path / "account_memo.json", 'w', encoding='utf-8') as f:
            json.dump(memo, f, indent=2)
        
        # Save agent config
        with open(version_path / "agent_config.json", 'w', encoding='utf-8') as f:
            json.dump(agent_config, f, indent=2)
        
        # Save system prompt as separate file for easy viewing
        if 'system_prompt' in agent_config:
            with open(version_path / "system_prompt.md", 'w', encoding='utf-8') as f:
                f.write(agent_config['system_prompt'])
        
        # Save changelog if provided (typically for v2+)
        if changelog:
            with open(version_path / "changelog.json", 'w', encoding='utf-8') as f:
                json.dump(changelog, f, indent=2)
            
            # Also generate markdown changelog
            changes = changelog.get('changes', [])
            v1_date = changelog['versions']['v1']['timestamp']
            v2_date = changelog['versions']['v2']['timestamp']
            changelog_md = self.generate_changelog_md(changes, account_id, v1_date, v2_date)
            
            with open(version_path / "CHANGELOG.md", 'w', encoding='utf-8') as f:
                f.write(changelog_md)


class OnboardingExtractor:
    """
    Extracts updates from onboarding call transcripts.
    Returns only the fields that should be updated from v1.
    """
    
    def __init__(self):
        self.update_patterns = {
            'hours_update': r'(?:change|update|new|actually)\s*(?:our\s+)?hours?\s*(?:are|to|is)',
            'service_add': r'(?:also|additionally|we also|and we)\s+(?:do|offer|provide|handle)',
            'emergency_update': r'(?:emergency|urgent)\s*(?:should|would|means|is when)',
            'routing_update': r'(?:transfer|forward|route|send)\s+(?:to|calls to)',
            'constraint_add': r'(?:never|don\'t|do not|make sure not to|avoid)',
        }
    
    def extract_updates(self, transcript: str, base_memo: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract only the updates/changes from onboarding transcript.
        Compares with base_memo to identify what's new or different.
        """
        from extractor import TranscriptExtractor
        
        # Full extraction from onboarding
        extractor = TranscriptExtractor()
        full_extraction = extractor.extract_from_transcript(transcript)
        
        updates = {}
        
        # Compare and extract only changes
        if full_extraction.get('business_hours', {}).get('start') and \
           full_extraction['business_hours']['start'] != base_memo.get('business_hours', {}).get('start'):
            updates['business_hours'] = full_extraction['business_hours']
        
        # Check for new services
        base_services = set(base_memo.get('services_supported', []))
        new_services = set(full_extraction.get('services_supported', []))
        if new_services - base_services:
            updates['services_supported'] = list(base_services | new_services)
        
        # Check for emergency definition updates
        if full_extraction.get('emergency_definition') != base_memo.get('emergency_definition'):
            updates['emergency_definition'] = full_extraction['emergency_definition']
        
        # Check for routing updates
        if full_extraction.get('emergency_routing_rules') != base_memo.get('emergency_routing_rules'):
            updates['emergency_routing_rules'] = full_extraction['emergency_routing_rules']
        
        # Check for new constraints
        base_constraints = set(base_memo.get('integration_constraints', []))
        new_constraints = set(full_extraction.get('integration_constraints', []))
        if new_constraints - base_constraints:
            updates['integration_constraints'] = list(base_constraints | new_constraints)
        
        # Check for address update
        if full_extraction.get('office_address') and \
           full_extraction['office_address'] != base_memo.get('office_address'):
            updates['office_address'] = full_extraction['office_address']
        
        # Add any new notes or unknowns
        if full_extraction.get('questions_or_unknowns'):
            existing = set(base_memo.get('questions_or_unknowns', []))
            new_questions = [q for q in full_extraction['questions_or_unknowns'] if q not in existing]
            if new_questions:
                updates['questions_or_unknowns'] = list(existing) + new_questions
        
        return updates


def process_onboarding_update(account_id: str, onboarding_transcript_path: str, 
                               outputs_dir: str = "./outputs/accounts") -> Dict[str, str]:
    """
    Process an onboarding call to create v2 of an account.
    
    Returns paths to generated files.
    """
    from prompt_generator import RetellAgentGenerator
    
    # Load onboarding transcript
    with open(onboarding_transcript_path, 'r', encoding='utf-8') as f:
        transcript = f.read()
    
    # Initialize managers
    version_mgr = VersionManager(outputs_dir)
    onboarding_ext = OnboardingExtractor()
    agent_gen = RetellAgentGenerator()
    
    # Load v1 memo
    v1_memo = version_mgr.load_version(account_id, "v1")
    if not v1_memo:
        raise ValueError(f"No v1 found for account {account_id}")
    
    # Extract updates from onboarding
    updates = onboarding_ext.extract_updates(transcript, v1_memo)
    
    # Create v2 memo and changelog
    v2_memo, changelog = version_mgr.create_v2(account_id, updates)
    
    # Generate v2 agent config
    v2_agent_config = agent_gen.generate_agent_config(v2_memo, "v2")
    
    # Save everything
    version_mgr.save_version(account_id, "v2", v2_memo, v2_agent_config, changelog)
    
    version_path = version_mgr.get_account_path(account_id) / "v2"
    
    return {
        "account_id": account_id,
        "version": "v2",
        "memo_path": str(version_path / "account_memo.json"),
        "agent_config_path": str(version_path / "agent_config.json"),
        "changelog_path": str(version_path / "changelog.json"),
        "changes_count": changelog['summary']['total_changes']
    }


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) >= 3:
        result = process_onboarding_update(sys.argv[1], sys.argv[2])
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python versioning.py <account_id> <onboarding_transcript_path>")
