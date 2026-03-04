"""
Diff Viewer
Displays side-by-side comparison of v1 vs v2 for accounts.
Generates HTML report for visual inspection.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime


def generate_diff_html(account_id: str, outputs_dir: str = "./outputs/accounts") -> str:
    """Generate an HTML diff view for an account's v1 vs v2."""
    
    account_path = Path(outputs_dir) / account_id
    v1_path = account_path / "v1"
    v2_path = account_path / "v2"
    
    if not v1_path.exists():
        return f"<html><body><h1>Error: v1 not found for {account_id}</h1></body></html>"
    
    # Load v1
    with open(v1_path / "account_memo.json", 'r', encoding='utf-8') as f:
        v1_memo = json.load(f)
    
    with open(v1_path / "system_prompt.md", 'r', encoding='utf-8') as f:
        v1_prompt = f.read()
    
    # Load v2 if exists
    v2_memo = None
    v2_prompt = None
    changelog = None
    
    if v2_path.exists():
        with open(v2_path / "account_memo.json", 'r', encoding='utf-8') as f:
            v2_memo = json.load(f)
        
        with open(v2_path / "system_prompt.md", 'r', encoding='utf-8') as f:
            v2_prompt = f.read()
        
        changelog_path = v2_path / "changelog.json"
        if changelog_path.exists():
            with open(changelog_path, 'r', encoding='utf-8') as f:
                changelog = json.load(f)
    
    # Generate HTML
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Diff View: {account_id}</title>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: #f5f5f5;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .header h1 {{
            font-size: 24px;
            margin-bottom: 10px;
        }}
        .header .company {{
            font-size: 18px;
            opacity: 0.9;
        }}
        .container {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }}
        .panel {{
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .panel-header {{
            padding: 15px 20px;
            font-weight: 600;
            font-size: 16px;
        }}
        .panel-header.v1 {{
            background: #e3f2fd;
            color: #1565c0;
        }}
        .panel-header.v2 {{
            background: #e8f5e9;
            color: #2e7d32;
        }}
        .panel-content {{
            padding: 20px;
            max-height: 500px;
            overflow-y: auto;
        }}
        .field {{
            margin-bottom: 15px;
        }}
        .field-name {{
            font-weight: 600;
            color: #333;
            font-size: 14px;
            margin-bottom: 5px;
        }}
        .field-value {{
            background: #f8f9fa;
            padding: 10px;
            border-radius: 5px;
            font-size: 13px;
            color: #555;
            white-space: pre-wrap;
            word-break: break-word;
        }}
        .changed {{
            background: #fff3e0;
            border-left: 3px solid #ff9800;
        }}
        .added {{
            background: #e8f5e9;
            border-left: 3px solid #4caf50;
        }}
        .changelog {{
            margin-top: 20px;
        }}
        .changelog .panel-header {{
            background: #fff3e0;
            color: #e65100;
        }}
        .change-item {{
            padding: 10px;
            border-bottom: 1px solid #eee;
        }}
        .change-item:last-child {{
            border-bottom: none;
        }}
        .change-type {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 11px;
            font-weight: 600;
            margin-right: 10px;
        }}
        .change-type.modified {{
            background: #fff3e0;
            color: #e65100;
        }}
        .change-type.added {{
            background: #e8f5e9;
            color: #2e7d32;
        }}
        .change-type.removed {{
            background: #ffebee;
            color: #c62828;
        }}
        .prompt-section {{
            margin-top: 20px;
        }}
        .prompt-content {{
            font-family: 'Monaco', 'Menlo', monospace;
            font-size: 12px;
            line-height: 1.5;
        }}
        .no-v2 {{
            text-align: center;
            padding: 40px;
            color: #666;
        }}
        .summary {{
            display: flex;
            gap: 20px;
            margin-top: 20px;
        }}
        .summary-card {{
            flex: 1;
            background: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .summary-number {{
            font-size: 36px;
            font-weight: 700;
            color: #667eea;
        }}
        .summary-label {{
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{account_id}</h1>
        <div class="company">{v1_memo.get('company_name', 'Unknown Company')}</div>
    </div>
"""
    
    if v2_memo and changelog:
        # Show summary stats
        html += f"""
    <div class="summary">
        <div class="summary-card">
            <div class="summary-number">{changelog['summary']['total_changes']}</div>
            <div class="summary-label">Total Changes</div>
        </div>
        <div class="summary-card">
            <div class="summary-number">{changelog['summary']['added']}</div>
            <div class="summary-label">Added</div>
        </div>
        <div class="summary-card">
            <div class="summary-number">{changelog['summary']['modified']}</div>
            <div class="summary-label">Modified</div>
        </div>
        <div class="summary-card">
            <div class="summary-number">{changelog['summary']['removed']}</div>
            <div class="summary-label">Removed</div>
        </div>
    </div>
"""
    
    # Memo comparison
    html += """
    <div class="container">
        <div class="panel">
            <div class="panel-header v1">📄 V1 - Demo Call Extract</div>
            <div class="panel-content">
"""
    
    # Add v1 fields
    fields_to_show = ['company_name', 'business_hours', 'services_supported', 
                      'emergency_definition', 'emergency_routing_rules', 
                      'call_transfer_rules', 'integration_constraints']
    
    changed_fields = set()
    if changelog:
        changed_fields = set(c['path'].split('.')[0] for c in changelog.get('changes', []))
    
    for field in fields_to_show:
        value = v1_memo.get(field)
        is_changed = field in changed_fields
        css_class = 'changed' if is_changed else ''
        html += f"""
                <div class="field">
                    <div class="field-name">{field.replace('_', ' ').title()}</div>
                    <div class="field-value {css_class}">{json.dumps(value, indent=2) if isinstance(value, (dict, list)) else value}</div>
                </div>
"""
    
    html += """
            </div>
        </div>
"""
    
    if v2_memo:
        html += """
        <div class="panel">
            <div class="panel-header v2">📄 V2 - After Onboarding</div>
            <div class="panel-content">
"""
        for field in fields_to_show:
            value = v2_memo.get(field)
            is_changed = field in changed_fields
            css_class = 'changed' if is_changed else ''
            html += f"""
                <div class="field">
                    <div class="field-name">{field.replace('_', ' ').title()}</div>
                    <div class="field-value {css_class}">{json.dumps(value, indent=2) if isinstance(value, (dict, list)) else value}</div>
                </div>
"""
        html += """
            </div>
        </div>
"""
    else:
        html += """
        <div class="panel">
            <div class="panel-header v2">📄 V2 - After Onboarding</div>
            <div class="panel-content no-v2">
                <p>No v2 available yet.</p>
                <p>Process onboarding call to generate v2.</p>
            </div>
        </div>
"""
    
    html += """
    </div>
"""
    
    # Changelog section
    if changelog:
        html += """
    <div class="changelog">
        <div class="panel">
            <div class="panel-header">📝 Changelog</div>
            <div class="panel-content">
"""
        for change in changelog.get('changes', []):
            change_type = change.get('type', 'modified')
            path = change.get('path', '')
            html += f"""
                <div class="change-item">
                    <span class="change-type {change_type}">{change_type.upper()}</span>
                    <strong>{path}</strong>
"""
            if 'items_added' in change and change['items_added']:
                html += f"<br>Added: {', '.join(map(str, change['items_added']))}"
            if 'items_removed' in change and change['items_removed']:
                html += f"<br>Removed: {', '.join(map(str, change['items_removed']))}"
            if 'old_value' in change and 'new_value' in change and 'items_added' not in change:
                html += f"<br>From: <code>{change['old_value']}</code> → To: <code>{change['new_value']}</code>"
            
            html += """
                </div>
"""
        html += """
            </div>
        </div>
    </div>
"""
    
    html += f"""
    <footer style="text-align: center; padding: 20px; color: #666; font-size: 12px;">
        Generated: {datetime.utcnow().isoformat()}Z | Clara AI Automation Pipeline
    </footer>
</body>
</html>
"""
    
    return html


def generate_all_diffs(outputs_dir: str = "./outputs/accounts", 
                       output_file: str = "./outputs/diff_report.html") -> None:
    """Generate diff reports for all accounts."""
    
    outputs_path = Path(outputs_dir)
    
    if not outputs_path.exists():
        print("No outputs directory found")
        return
    
    accounts = [d.name for d in outputs_path.iterdir() if d.is_dir()]
    
    if not accounts:
        print("No accounts found")
        return
    
    # Generate individual reports
    for account_id in accounts:
        html = generate_diff_html(account_id, outputs_dir)
        report_path = outputs_path / account_id / "diff_report.html"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"Generated: {report_path}")
    
    # Generate index page
    index_html = """<!DOCTYPE html>
<html>
<head>
    <title>Clara AI - Diff Reports Index</title>
    <style>
        body { font-family: sans-serif; padding: 40px; background: #f5f5f5; }
        h1 { color: #333; }
        .accounts { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; margin-top: 20px; }
        .account-card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .account-card h2 { font-size: 16px; margin-bottom: 10px; }
        .account-card a { color: #667eea; text-decoration: none; }
        .account-card a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>📊 Clara AI - Diff Reports</h1>
    <div class="accounts">
"""
    
    for account_id in accounts:
        index_html += f"""
        <div class="account-card">
            <h2>{account_id}</h2>
            <a href="accounts/{account_id}/diff_report.html">View Diff Report →</a>
        </div>
"""
    
    index_html += """
    </div>
</body>
</html>
"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(index_html)
    
    print(f"\nIndex generated: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        account_id = sys.argv[1]
        html = generate_diff_html(account_id)
        output_file = f"./outputs/accounts/{account_id}/diff_report.html"
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"Generated: {output_file}")
    else:
        generate_all_diffs()
