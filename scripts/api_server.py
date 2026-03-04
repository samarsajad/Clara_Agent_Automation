"""
HTTP API Server
Provides REST endpoints for n8n webhook integration.
Run locally for testing or development.
Zero-cost: Uses Python's built-in http.server.
"""

import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from pipeline_a import PipelineA
from pipeline_b import PipelineB


class PipelineHandler(BaseHTTPRequestHandler):
    """HTTP request handler for pipeline endpoints."""
    
    pipeline_a = None
    pipeline_b = None
    
    def _send_json_response(self, data: dict, status: int = 200):
        """Send JSON response."""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())
    
    def _read_body(self) -> dict:
        """Read and parse JSON body."""
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 0:
            body = self.rfile.read(content_length)
            return json.loads(body.decode())
        return {}
    
    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path == '/health':
            self._send_json_response({'status': 'ok', 'version': '1.0.0'})
        
        elif path == '/accounts':
            # List all accounts
            accounts_dir = Path('./outputs/accounts')
            accounts = []
            if accounts_dir.exists():
                for acc_dir in accounts_dir.iterdir():
                    if acc_dir.is_dir():
                        versions = []
                        if (acc_dir / 'v1').exists():
                            versions.append('v1')
                        if (acc_dir / 'v2').exists():
                            versions.append('v2')
                        accounts.append({
                            'account_id': acc_dir.name,
                            'versions': versions
                        })
            self._send_json_response({'accounts': accounts})
        
        elif path.startswith('/accounts/'):
            # Get specific account
            parts = path.split('/')
            if len(parts) >= 3:
                account_id = parts[2]
                version = parts[3] if len(parts) > 3 else 'v1'
                
                memo_path = Path(f'./outputs/accounts/{account_id}/{version}/account_memo.json')
                config_path = Path(f'./outputs/accounts/{account_id}/{version}/agent_config.json')
                
                if memo_path.exists():
                    with open(memo_path) as f:
                        memo = json.load(f)
                    config = None
                    if config_path.exists():
                        with open(config_path) as f:
                            config = json.load(f)
                    
                    self._send_json_response({
                        'account_id': account_id,
                        'version': version,
                        'memo': memo,
                        'config': config
                    })
                else:
                    self._send_json_response({'error': 'Account not found'}, 404)
            else:
                self._send_json_response({'error': 'Invalid path'}, 400)
        
        else:
            self._send_json_response({'error': 'Not found'}, 404)
    
    def do_POST(self):
        """Handle POST requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        
        try:
            body = self._read_body()
            
            if path == '/webhook/demo-call' or path == '/pipeline/demo':
                # Pipeline A: Process demo call
                transcript = body.get('transcript', '')
                filename = body.get('filename', 'unknown.txt')
                account_id = body.get('account_id')
                
                if not transcript:
                    self._send_json_response({'error': 'transcript required'}, 400)
                    return
                
                # Save transcript temporarily
                temp_path = Path('./data/temp_demo.txt')
                temp_path.write_text(transcript, encoding='utf-8')
                
                # Process
                result = self.__class__.pipeline_a.process_demo_call(
                    str(temp_path), 
                    account_id
                )
                
                # Cleanup
                temp_path.unlink()
                
                self._send_json_response(result)
            
            elif path == '/webhook/onboarding' or path == '/pipeline/onboarding':
                # Pipeline B: Process onboarding call
                transcript = body.get('transcript', '')
                account_id = body.get('account_id')
                
                if not transcript:
                    self._send_json_response({'error': 'transcript required'}, 400)
                    return
                
                # Save transcript temporarily
                temp_path = Path('./data/temp_onboarding.txt')
                temp_path.write_text(transcript, encoding='utf-8')
                
                # Process
                result = self.__class__.pipeline_b.process_onboarding_call(
                    str(temp_path),
                    account_id
                )
                
                # Cleanup
                temp_path.unlink()
                
                self._send_json_response(result)
            
            elif path == '/pipeline/batch':
                # Run full batch
                demo_dir = body.get('demo_dir', './data/demo_calls')
                onboarding_dir = body.get('onboarding_dir', './data/onboarding_calls')
                
                from batch_processor import BatchProcessor
                processor = BatchProcessor()
                result = processor.run_full_pipeline(demo_dir, onboarding_dir)
                
                self._send_json_response(result)
            
            else:
                self._send_json_response({'error': 'Not found'}, 404)
                
        except Exception as e:
            self._send_json_response({
                'error': str(e),
                'status': 'error'
            }, 500)
    
    def log_message(self, format, *args):
        """Custom logging."""
        print(f"[API] {args[0]}")


def run_server(port: int = 8080):
    """Start the API server."""
    
    # Initialize pipelines
    PipelineHandler.pipeline_a = PipelineA()
    PipelineHandler.pipeline_b = PipelineB()
    
    server = HTTPServer(('0.0.0.0', port), PipelineHandler)
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           Clara AI Pipeline - HTTP API Server                ║
╠══════════════════════════════════════════════════════════════╣
║  Server running at: http://localhost:{port}                    ║
╠══════════════════════════════════════════════════════════════╣
║  Endpoints:                                                  ║
║    GET  /health              - Health check                  ║
║    GET  /accounts            - List all accounts             ║
║    GET  /accounts/<id>/<v>   - Get account details           ║
║    POST /webhook/demo-call   - Process demo transcript       ║
║    POST /webhook/onboarding  - Process onboarding transcript ║
║    POST /pipeline/batch      - Run full batch processing     ║
╠══════════════════════════════════════════════════════════════╣
║  Press Ctrl+C to stop                                        ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_server(port)
