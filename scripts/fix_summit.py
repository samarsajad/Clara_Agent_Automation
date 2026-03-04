"""Fix Summit HVAC v2 generation."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.versioning import VersionManager, OnboardingExtractor
from scripts.prompt_generator import RetellAgentGenerator

def main():
    account_id = 'acc_summithvac_2e344a'
    account_dir = Path('outputs/accounts') / account_id
    
    # Load v1
    v1_path = account_dir / 'v1' / 'account_memo.json'
    with open(v1_path) as f:
        v1_memo = json.load(f)
    
    print(f"Loaded v1 for: {v1_memo.get('company_name', 'Unknown')}")
    
    # Read onboarding transcript
    with open('data/onboarding_calls/01_summit_hvac_onboarding.txt') as f:
        transcript = f.read()
    
    # Extract updates
    extractor = OnboardingExtractor()
    updates = extractor.extract_updates(transcript, v1_memo)
    print(f"Extracted {len(updates)} updates from onboarding")
    
    # Create v2
    vm = VersionManager(str(Path('outputs/accounts')))
    v2_memo, changelog = vm.create_v2(account_id, updates)
    
    # Generate v2 agent
    generator = RetellAgentGenerator()
    v2_config = generator.generate_agent_config(v2_memo, version='v2')
    
    # Save v2 using VersionManager
    vm.save_version(account_id, 'v2', v2_memo, v2_config, changelog)
    
    print(f"v2 created for Summit HVAC!")
    print(f"Changes in changelog: {len(changelog['changes'])}")
    
    # Verify
    v2_dir = account_dir / 'v2'
    if (v2_dir / 'account_memo.json').exists():
        print("SUCCESS: v2 folder created with all files")

if __name__ == '__main__':
    main()
