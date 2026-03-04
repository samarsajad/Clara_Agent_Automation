"""
Batch Processor
Runs both Pipeline A and Pipeline B end-to-end on the full dataset.
Generates summary metrics and reports.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from pipeline_a import PipelineA
from pipeline_b import PipelineB


class BatchProcessor:
    """
    Orchestrates end-to-end processing of demo and onboarding calls.
    """
    
    def __init__(self, config_path: str = "./config/settings.json"):
        self.config = self._load_config(config_path)
        self.pipeline_a = PipelineA(config_path)
        self.pipeline_b = PipelineB(config_path)
        self.outputs_dir = Path(self.config.get('paths', {}).get('outputs', './outputs/accounts'))
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        config_file = Path(config_path)
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def run_full_pipeline(self, 
                          demo_calls_dir: str = "./data/demo_calls",
                          onboarding_calls_dir: str = "./data/onboarding_calls",
                          account_mapping_file: Optional[str] = None) -> Dict[str, Any]:
        """
        Run the complete pipeline: demo calls -> v1, then onboarding -> v2.
        
        Args:
            demo_calls_dir: Directory containing demo call transcripts
            onboarding_calls_dir: Directory containing onboarding transcripts
            account_mapping_file: Optional JSON file mapping onboarding files to account IDs
            
        Returns:
            Complete processing report
        """
        start_time = datetime.utcnow()
        
        report = {
            "run_id": f"full_run_{start_time.strftime('%Y%m%d_%H%M%S')}",
            "started_at": start_time.isoformat() + "Z",
            "phases": {},
            "summary": {}
        }
        
        print("\n" + "="*70)
        print("CLARA AI AUTOMATION PIPELINE - FULL RUN")
        print("="*70)
        
        # Phase 1: Process Demo Calls (Pipeline A)
        print("\n" + "-"*70)
        print("PHASE 1: Processing Demo Calls (Pipeline A)")
        print("-"*70)
        
        demo_path = Path(demo_calls_dir)
        if demo_path.exists() and any(demo_path.glob("*.txt")) or any(demo_path.glob("*.md")):
            demo_result = self.pipeline_a.process_batch(
                demo_calls_dir,
                str(self.outputs_dir.parent / "pipeline_a_summary.json")
            )
            report['phases']['pipeline_a'] = demo_result
        else:
            print(f"  No transcripts found in {demo_calls_dir}")
            report['phases']['pipeline_a'] = {"status": "skipped", "reason": "no_files"}
        
        # Phase 2: Process Onboarding Calls (Pipeline B)
        print("\n" + "-"*70)
        print("PHASE 2: Processing Onboarding Calls (Pipeline B)")
        print("-"*70)
        
        # Load account mapping if provided
        account_mapping = None
        if account_mapping_file:
            mapping_path = Path(account_mapping_file)
            if mapping_path.exists():
                with open(mapping_path, 'r', encoding='utf-8') as f:
                    account_mapping = json.load(f)
                print(f"  Loaded account mapping: {len(account_mapping)} entries")
        
        onboarding_path = Path(onboarding_calls_dir)
        if onboarding_path.exists() and (any(onboarding_path.glob("*.txt")) or any(onboarding_path.glob("*.md"))):
            onboarding_result = self.pipeline_b.process_batch(
                onboarding_calls_dir,
                account_mapping,
                str(self.outputs_dir.parent / "pipeline_b_summary.json")
            )
            report['phases']['pipeline_b'] = onboarding_result
        else:
            print(f"  No transcripts found in {onboarding_calls_dir}")
            report['phases']['pipeline_b'] = {"status": "skipped", "reason": "no_files"}
        
        # Generate final summary
        report['completed_at'] = datetime.utcnow().isoformat() + "Z"
        
        pipeline_a_summary = report['phases'].get('pipeline_a', {}).get('summary', {})
        pipeline_b_summary = report['phases'].get('pipeline_b', {}).get('summary', {})
        
        report['summary'] = {
            "demo_calls_processed": pipeline_a_summary.get('success', 0),
            "demo_calls_errors": pipeline_a_summary.get('errors', 0),
            "onboarding_calls_processed": pipeline_b_summary.get('success', 0),
            "onboarding_calls_errors": pipeline_b_summary.get('errors', 0),
            "total_agents_created": pipeline_a_summary.get('success', 0),
            "total_agents_updated": pipeline_b_summary.get('success', 0),
            "total_changes_applied": pipeline_b_summary.get('total_changes', 0)
        }
        
        # Save complete report
        report_path = self.outputs_dir.parent / "full_run_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        
        # Print final summary
        print("\n" + "="*70)
        print("PIPELINE COMPLETE - FINAL SUMMARY")
        print("="*70)
        print(f"\nDemo Calls (Pipeline A):")
        print(f"  - Processed: {report['summary']['demo_calls_processed']}")
        print(f"  - Errors: {report['summary']['demo_calls_errors']}")
        print(f"\nOnboarding Calls (Pipeline B):")
        print(f"  - Processed: {report['summary']['onboarding_calls_processed']}")
        print(f"  - Errors: {report['summary']['onboarding_calls_errors']}")
        print(f"  - Total Changes: {report['summary']['total_changes_applied']}")
        print(f"\nReport saved to: {report_path}")
        print("="*70 + "\n")
        
        return report
    
    def generate_summary_dashboard(self) -> Dict[str, Any]:
        """
        Generate a summary dashboard of all processed accounts.
        """
        dashboard = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "accounts": [],
            "statistics": {
                "total_accounts": 0,
                "with_v1_only": 0,
                "with_v2": 0,
                "total_services_tracked": set(),
                "average_changes_per_update": 0
            }
        }
        
        if not self.outputs_dir.exists():
            return dashboard
        
        total_changes = 0
        v2_count = 0
        
        for account_dir in self.outputs_dir.iterdir():
            if not account_dir.is_dir():
                continue
            
            account_info = {
                "account_id": account_dir.name,
                "versions": []
            }
            
            # Check v1
            v1_memo = account_dir / "v1" / "account_memo.json"
            if v1_memo.exists():
                with open(v1_memo, 'r', encoding='utf-8') as f:
                    v1_data = json.load(f)
                account_info['company_name'] = v1_data.get('company_name', 'Unknown')
                account_info['versions'].append("v1")
                
                # Track services
                for service in v1_data.get('services_supported', []):
                    dashboard['statistics']['total_services_tracked'].add(service)
            
            # Check v2
            v2_memo = account_dir / "v2" / "account_memo.json"
            v2_changelog = account_dir / "v2" / "changelog.json"
            
            if v2_memo.exists():
                account_info['versions'].append("v2")
                v2_count += 1
                
                if v2_changelog.exists():
                    with open(v2_changelog, 'r', encoding='utf-8') as f:
                        changelog = json.load(f)
                    account_info['changes_in_v2'] = changelog.get('summary', {}).get('total_changes', 0)
                    total_changes += account_info['changes_in_v2']
            
            dashboard['accounts'].append(account_info)
        
        # Finalize statistics
        dashboard['statistics']['total_accounts'] = len(dashboard['accounts'])
        dashboard['statistics']['with_v1_only'] = len([a for a in dashboard['accounts'] if a['versions'] == ['v1']])
        dashboard['statistics']['with_v2'] = v2_count
        dashboard['statistics']['total_services_tracked'] = list(dashboard['statistics']['total_services_tracked'])
        
        if v2_count > 0:
            dashboard['statistics']['average_changes_per_update'] = round(total_changes / v2_count, 2)
        
        # Save dashboard
        dashboard_path = self.outputs_dir.parent / "dashboard.json"
        with open(dashboard_path, 'w', encoding='utf-8') as f:
            json.dump(dashboard, f, indent=2)
        
        return dashboard


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Batch Processor - Full Pipeline Run")
    parser.add_argument("--config", default="./config/settings.json", help="Config file path")
    parser.add_argument("--demo-dir", default="./data/demo_calls", help="Demo calls directory")
    parser.add_argument("--onboarding-dir", default="./data/onboarding_calls", help="Onboarding calls directory")
    parser.add_argument("--mapping", help="Account mapping JSON file")
    parser.add_argument("--dashboard", action="store_true", help="Generate dashboard only")
    
    args = parser.parse_args()
    
    processor = BatchProcessor(args.config)
    
    if args.dashboard:
        dashboard = processor.generate_summary_dashboard()
        print(json.dumps(dashboard, indent=2))
    else:
        report = processor.run_full_pipeline(
            args.demo_dir,
            args.onboarding_dir,
            args.mapping
        )
        print("\nFull report saved to outputs/full_run_report.json")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
