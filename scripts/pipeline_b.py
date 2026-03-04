"""
Pipeline B: Onboarding Call -> Agent Modification
Processes onboarding call transcripts and updates existing agent configurations.
"""

import json
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from extractor import TranscriptExtractor
from prompt_generator import RetellAgentGenerator
from versioning import VersionManager, OnboardingExtractor


class AccountMatcher:
    """
    Matches onboarding transcripts to existing accounts.
    Uses company name, keywords, and explicit account references.
    """
    
    def __init__(self, outputs_dir: str = "./outputs/accounts"):
        self.outputs_dir = Path(outputs_dir)
    
    def get_existing_accounts(self) -> List[Dict[str, Any]]:
        """Get list of existing accounts with their metadata."""
        accounts = []
        
        if not self.outputs_dir.exists():
            return accounts
        
        for account_dir in self.outputs_dir.iterdir():
            if account_dir.is_dir():
                v1_memo = account_dir / "v1" / "account_memo.json"
                if v1_memo.exists():
                    with open(v1_memo, 'r', encoding='utf-8') as f:
                        memo = json.load(f)
                        accounts.append({
                            "account_id": memo.get('account_id', account_dir.name),
                            "company_name": memo.get('company_name', 'Unknown'),
                            "path": str(account_dir)
                        })
        
        return accounts
    
    def find_matching_account(self, transcript_text: str, 
                               filename_hint: Optional[str] = None) -> Optional[str]:
        """
        Find the account that matches an onboarding transcript.
        
        Strategy:
        1. Check for explicit account_id mention in transcript
        2. Check filename for account hints
        3. Match company name from transcript to existing accounts
        """
        accounts = self.get_existing_accounts()
        
        if not accounts:
            return None
        
        # Strategy 1: Check for account ID in transcript
        for account in accounts:
            if account['account_id'] in transcript_text:
                return account['account_id']
        
        # Strategy 2: Check filename
        if filename_hint:
            filename_lower = filename_hint.lower()
            for account in accounts:
                account_id_clean = account['account_id'].replace('acc_', '').split('_')[0]
                company_clean = account['company_name'].lower().replace(' ', '')
                
                if account_id_clean in filename_lower or company_clean in filename_lower:
                    return account['account_id']
        
        # Strategy 3: Match company name
        transcript_lower = transcript_text.lower()
        for account in accounts:
            company_words = account['company_name'].lower().split()
            if len(company_words) > 0:
                # Check if company name words appear in transcript
                matches = sum(1 for word in company_words if word in transcript_lower and len(word) > 3)
                if matches >= len(company_words) * 0.5:  # At least 50% of words match
                    return account['account_id']
        
        return None


class PipelineB:
    """
    Pipeline B: Onboarding -> Agent Modification
    
    Processes onboarding transcripts and updates existing agents:
    1. Matches transcript to existing account
    2. Extracts updates from onboarding
    3. Creates v2 account memo with changes
    4. Generates v2 agent configuration
    5. Produces changelog
    """
    
    def __init__(self, config_path: str = "./config/settings.json"):
        self.config = self._load_config(config_path)
        self.outputs_dir = Path(self.config.get('paths', {}).get('outputs', './outputs/accounts'))
        self.version_mgr = VersionManager(str(self.outputs_dir))
        self.account_matcher = AccountMatcher(str(self.outputs_dir))
        self.agent_generator = RetellAgentGenerator()
        self.onboarding_extractor = OnboardingExtractor()
        self.full_extractor = TranscriptExtractor()
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration file."""
        config_file = Path(config_path)
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def process_onboarding_call(self, transcript_path: str, 
                                 account_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a single onboarding call transcript.
        
        Args:
            transcript_path: Path to transcript file
            account_id: Optional explicit account ID to update
            
        Returns:
            Result dictionary with paths and status
        """
        start_time = datetime.utcnow()
        result = {
            "status": "pending",
            "input_file": transcript_path,
            "started_at": start_time.isoformat() + "Z",
            "errors": []
        }
        
        try:
            # Step 1: Read transcript
            transcript_file = Path(transcript_path)
            if not transcript_file.exists():
                raise FileNotFoundError(f"Transcript not found: {transcript_path}")
            
            with open(transcript_file, 'r', encoding='utf-8') as f:
                transcript_text = f.read()
            
            print(f"[Pipeline B] Processing: {transcript_file.name}")
            
            # Step 2: Find matching account
            if not account_id:
                print("  - Finding matching account...")
                account_id = self.account_matcher.find_matching_account(
                    transcript_text, 
                    transcript_file.name
                )
            
            if not account_id:
                raise ValueError("Could not match onboarding to existing account. Please specify account_id.")
            
            result['account_id'] = account_id
            print(f"  - Matched account: {account_id}")
            
            # Step 3: Load v1 memo
            v1_memo = self.version_mgr.load_version(account_id, "v1")
            if not v1_memo:
                raise ValueError(f"No v1 found for account {account_id}")
            
            print(f"  - Loaded v1 for: {v1_memo.get('company_name', 'Unknown')}")
            
            # Step 4: Extract updates from onboarding
            print("  - Extracting onboarding updates...")
            
            # Full extraction first
            full_extraction = self.full_extractor.extract_from_transcript(transcript_text)
            
            # Then diff to get updates
            updates = self.onboarding_extractor.extract_updates(transcript_text, v1_memo)
            
            # If full extraction found more details, include them
            for key in ['business_hours', 'office_address', 'emergency_definition', 
                       'emergency_routing_rules', 'integration_constraints']:
                if not updates.get(key) and full_extraction.get(key):
                    # Check if it's actually different/new
                    if full_extraction.get(key) != v1_memo.get(key):
                        updates[key] = full_extraction[key]
            
            result['updates_found'] = len(updates)
            print(f"  - Found {len(updates)} fields to update")
            
            # Step 5: Create v2 memo
            print("  - Creating v2 memo...")
            v2_memo, changelog = self.version_mgr.create_v2(account_id, updates)
            
            result['changes_count'] = changelog['summary']['total_changes']
            print(f"  - {changelog['summary']['total_changes']} changes in changelog")
            
            # Step 6: Generate v2 agent config
            print("  - Generating v2 agent configuration...")
            v2_agent_config = self.agent_generator.generate_agent_config(v2_memo, "v2")
            
            # Step 7: Save all artifacts
            print("  - Saving v2 artifacts...")
            self.version_mgr.save_version(account_id, "v2", v2_memo, v2_agent_config, changelog)
            
            account_path = self.outputs_dir / account_id / "v2"
            result['memo_path'] = str(account_path / "account_memo.json")
            result['config_path'] = str(account_path / "agent_config.json")
            result['changelog_path'] = str(account_path / "changelog.json")
            result['changelog_md_path'] = str(account_path / "CHANGELOG.md")
            
            print(f"  - Saved artifacts to: {account_path}")
            
            # Success
            result['status'] = "success"
            result['version'] = "v2"
            result['completed_at'] = datetime.utcnow().isoformat() + "Z"
            
            print(f"  - Complete! v1 -> v2 upgrade done")
            
        except Exception as e:
            result['status'] = "error"
            result['errors'].append(str(e))
            result['completed_at'] = datetime.utcnow().isoformat() + "Z"
            print(f"  - ERROR: {e}")
        
        return result
    
    def process_batch(self, transcript_dir: str, 
                      account_mapping: Optional[Dict[str, str]] = None,
                      output_summary_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Process all onboarding transcripts in a directory.
        
        Args:
            transcript_dir: Directory containing transcript files
            account_mapping: Optional dict mapping filenames to account IDs
            output_summary_path: Optional path to save batch summary
            
        Returns:
            Batch processing summary
        """
        transcript_path = Path(transcript_dir)
        
        if not transcript_path.exists():
            raise ValueError(f"Directory not found: {transcript_dir}")
        
        # Find all transcript files
        transcript_files = list(transcript_path.glob("*.txt")) + list(transcript_path.glob("*.md"))
        
        batch_result = {
            "batch_id": f"batch_onboarding_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            "started_at": datetime.utcnow().isoformat() + "Z",
            "input_directory": str(transcript_path),
            "total_files": len(transcript_files),
            "results": [],
            "summary": {
                "success": 0,
                "errors": 0,
                "total_changes": 0
            }
        }
        
        print(f"\n{'='*60}")
        print(f"Pipeline B - Batch Onboarding Processing")
        print(f"Input directory: {transcript_path}")
        print(f"Files found: {len(transcript_files)}")
        print(f"{'='*60}\n")
        
        for i, transcript_file in enumerate(transcript_files, 1):
            print(f"\n[{i}/{len(transcript_files)}] {transcript_file.name}")
            print("-" * 40)
            
            # Try to get account ID from mapping
            account_id = None
            if account_mapping:
                account_id = account_mapping.get(transcript_file.name)
                if not account_id:
                    # Try stem (filename without extension)
                    account_id = account_mapping.get(transcript_file.stem)
            
            result = self.process_onboarding_call(str(transcript_file), account_id)
            batch_result['results'].append(result)
            
            if result['status'] == 'success':
                batch_result['summary']['success'] += 1
                batch_result['summary']['total_changes'] += result.get('changes_count', 0)
            else:
                batch_result['summary']['errors'] += 1
        
        batch_result['completed_at'] = datetime.utcnow().isoformat() + "Z"
        
        # Print summary
        print(f"\n{'='*60}")
        print("Batch Processing Complete")
        print(f"  Success: {batch_result['summary']['success']}")
        print(f"  Errors: {batch_result['summary']['errors']}")
        print(f"  Total Changes: {batch_result['summary']['total_changes']}")
        print(f"{'='*60}\n")
        
        # Save summary if requested
        if output_summary_path:
            with open(output_summary_path, 'w', encoding='utf-8') as f:
                json.dump(batch_result, f, indent=2)
            print(f"Summary saved to: {output_summary_path}")
        
        return batch_result


def main():
    """Main entry point for Pipeline B."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pipeline B: Onboarding -> Agent Modification")
    parser.add_argument("input", help="Transcript file or directory")
    parser.add_argument("--config", default="./config/settings.json", help="Config file path")
    parser.add_argument("--batch", action="store_true", help="Process directory as batch")
    parser.add_argument("--output", help="Output summary file (for batch mode)")
    parser.add_argument("--account-id", help="Explicit account ID to update")
    parser.add_argument("--mapping", help="JSON file mapping filenames to account IDs")
    
    args = parser.parse_args()
    
    pipeline = PipelineB(config_path=args.config)
    
    account_mapping = None
    if args.mapping:
        with open(args.mapping, 'r', encoding='utf-8') as f:
            account_mapping = json.load(f)
    
    if args.batch or Path(args.input).is_dir():
        result = pipeline.process_batch(args.input, account_mapping, args.output)
    else:
        result = pipeline.process_onboarding_call(args.input, args.account_id)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    
    return 0 if result.get('status') == 'success' or result.get('summary', {}).get('errors', 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
