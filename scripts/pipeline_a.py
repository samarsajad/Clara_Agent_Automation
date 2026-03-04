"""
Pipeline A: Demo Call -> Preliminary Agent
Processes demo call transcripts and generates initial (v1) agent configurations.
"""

import json
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from extractor import TranscriptExtractor, extract_transcript
from prompt_generator import RetellAgentGenerator


class TaskTracker:
    """
    Simple local task tracker for managing pipeline tasks.
    Can be replaced with Asana API or other task management tools.
    """
    
    def __init__(self, tasks_file: str = "./outputs/tasks.json"):
        self.tasks_file = Path(tasks_file)
        self.tasks = self._load_tasks()
    
    def _load_tasks(self) -> Dict[str, Any]:
        """Load existing tasks or create new structure."""
        if self.tasks_file.exists():
            with open(self.tasks_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"tasks": [], "last_updated": None}
    
    def _save_tasks(self):
        """Save tasks to file."""
        self.tasks_file.parent.mkdir(parents=True, exist_ok=True)
        self.tasks['last_updated'] = datetime.utcnow().isoformat() + "Z"
        with open(self.tasks_file, 'w', encoding='utf-8') as f:
            json.dump(self.tasks, f, indent=2)
    
    def create_task(self, account_id: str, task_type: str, description: str, 
                    status: str = "pending", metadata: Optional[Dict] = None) -> str:
        """Create a new task and return task ID."""
        task_id = f"task_{account_id}_{task_type}_{len(self.tasks['tasks']) + 1}"
        
        task = {
            "task_id": task_id,
            "account_id": account_id,
            "task_type": task_type,
            "description": description,
            "status": status,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "metadata": metadata or {}
        }
        
        self.tasks['tasks'].append(task)
        self._save_tasks()
        
        return task_id
    
    def update_task_status(self, task_id: str, status: str):
        """Update task status."""
        for task in self.tasks['tasks']:
            if task['task_id'] == task_id:
                task['status'] = status
                task['updated_at'] = datetime.utcnow().isoformat() + "Z"
                break
        self._save_tasks()
    
    def get_tasks_for_account(self, account_id: str):
        """Get all tasks for an account."""
        return [t for t in self.tasks['tasks'] if t['account_id'] == account_id]


class PipelineA:
    """
    Pipeline A: Demo Call -> Preliminary Agent
    
    Processes demo call transcripts and generates:
    1. Account memo (JSON)
    2. Retell agent configuration (v1)
    3. System prompt
    4. Tracking task
    """
    
    def __init__(self, config_path: str = "./config/settings.json"):
        self.config = self._load_config(config_path)
        self.extractor = TranscriptExtractor(
            use_llm=self.config.get('extraction', {}).get('use_llm', False)
        )
        self.agent_generator = RetellAgentGenerator()
        self.task_tracker = TaskTracker(
            self.config.get('task_tracker', {}).get('tasks_file', './outputs/tasks.json')
        )
        self.outputs_dir = Path(self.config.get('paths', {}).get('outputs', './outputs/accounts'))
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration file."""
        config_file = Path(config_path)
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def process_demo_call(self, transcript_path: str, account_id_override: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a single demo call transcript.
        
        Args:
            transcript_path: Path to transcript file
            account_id_override: Optional override for account ID
            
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
            
            print(f"[Pipeline A] Processing: {transcript_file.name}")
            
            # Step 2: Extract account data
            print("  - Extracting account information...")
            account_memo = self.extractor.extract_from_transcript(transcript_text)
            
            if account_id_override:
                account_memo['account_id'] = account_id_override
            
            account_id = account_memo['account_id']
            result['account_id'] = account_id
            print(f"  - Account ID: {account_id}")
            print(f"  - Company: {account_memo.get('company_name', 'Unknown')}")
            
            # Step 3: Generate agent configuration
            print("  - Generating agent configuration...")
            agent_config = self.agent_generator.generate_agent_config(account_memo, "v1")
            
            # Step 4: Create output directory and save artifacts
            account_path = self.outputs_dir / account_id / "v1"
            account_path.mkdir(parents=True, exist_ok=True)
            
            # Save account memo
            memo_path = account_path / "account_memo.json"
            with open(memo_path, 'w', encoding='utf-8') as f:
                json.dump(account_memo, f, indent=2)
            result['memo_path'] = str(memo_path)
            
            # Save agent config
            config_path = account_path / "agent_config.json"
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(agent_config, f, indent=2)
            result['config_path'] = str(config_path)
            
            # Save system prompt separately
            prompt_path = account_path / "system_prompt.md"
            with open(prompt_path, 'w', encoding='utf-8') as f:
                f.write(agent_config['system_prompt'])
            result['prompt_path'] = str(prompt_path)
            
            # Save Retell import spec
            import_spec = self.agent_generator.generate_retell_import_spec(agent_config)
            import_path = account_path / "retell_import_spec.json"
            with open(import_path, 'w', encoding='utf-8') as f:
                json.dump(import_spec, f, indent=2)
            result['import_spec_path'] = str(import_path)
            
            print(f"  - Saved artifacts to: {account_path}")
            
            # Step 5: Create tracking task
            print("  - Creating tracking task...")
            task_id = self.task_tracker.create_task(
                account_id=account_id,
                task_type="agent_setup",
                description=f"Review and deploy v1 agent for {account_memo.get('company_name', account_id)}",
                status="ready_for_review",
                metadata={
                    "version": "v1",
                    "source": "demo_call",
                    "source_file": transcript_file.name,
                    "company_name": account_memo.get('company_name'),
                    "services": account_memo.get('services_supported', [])
                }
            )
            result['task_id'] = task_id
            
            # Success
            result['status'] = "success"
            result['version'] = "v1"
            result['completed_at'] = datetime.utcnow().isoformat() + "Z"
            
            print(f"  - Complete! Task ID: {task_id}")
            
        except Exception as e:
            result['status'] = "error"
            result['errors'].append(str(e))
            result['completed_at'] = datetime.utcnow().isoformat() + "Z"
            print(f"  - ERROR: {e}")
        
        return result
    
    def process_batch(self, transcript_dir: str, 
                      output_summary_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Process all demo call transcripts in a directory.
        
        Args:
            transcript_dir: Directory containing transcript files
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
            "batch_id": f"batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            "started_at": datetime.utcnow().isoformat() + "Z",
            "input_directory": str(transcript_path),
            "total_files": len(transcript_files),
            "results": [],
            "summary": {
                "success": 0,
                "errors": 0
            }
        }
        
        print(f"\n{'='*60}")
        print(f"Pipeline A - Batch Processing")
        print(f"Input directory: {transcript_path}")
        print(f"Files found: {len(transcript_files)}")
        print(f"{'='*60}\n")
        
        for i, transcript_file in enumerate(transcript_files, 1):
            print(f"\n[{i}/{len(transcript_files)}] {transcript_file.name}")
            print("-" * 40)
            
            result = self.process_demo_call(str(transcript_file))
            batch_result['results'].append(result)
            
            if result['status'] == 'success':
                batch_result['summary']['success'] += 1
            else:
                batch_result['summary']['errors'] += 1
        
        batch_result['completed_at'] = datetime.utcnow().isoformat() + "Z"
        
        # Print summary
        print(f"\n{'='*60}")
        print("Batch Processing Complete")
        print(f"  Success: {batch_result['summary']['success']}")
        print(f"  Errors: {batch_result['summary']['errors']}")
        print(f"{'='*60}\n")
        
        # Save summary if requested
        if output_summary_path:
            with open(output_summary_path, 'w', encoding='utf-8') as f:
                json.dump(batch_result, f, indent=2)
            print(f"Summary saved to: {output_summary_path}")
        
        return batch_result


def main():
    """Main entry point for Pipeline A."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Pipeline A: Demo Call -> Preliminary Agent")
    parser.add_argument("input", help="Transcript file or directory")
    parser.add_argument("--config", default="./config/settings.json", help="Config file path")
    parser.add_argument("--batch", action="store_true", help="Process directory as batch")
    parser.add_argument("--output", help="Output summary file (for batch mode)")
    parser.add_argument("--account-id", help="Override account ID")
    
    args = parser.parse_args()
    
    pipeline = PipelineA(config_path=args.config)
    
    if args.batch or Path(args.input).is_dir():
        result = pipeline.process_batch(args.input, args.output)
    else:
        result = pipeline.process_demo_call(args.input, args.account_id)
    
    print("\nResult:")
    print(json.dumps(result, indent=2))
    
    return 0 if result.get('status') == 'success' or result.get('summary', {}).get('errors', 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
