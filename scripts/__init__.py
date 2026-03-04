"""
Clara AI Automation Pipeline - Scripts Package
"""

from .extractor import TranscriptExtractor, extract_transcript
from .prompt_generator import RetellAgentGenerator, generate_agent_from_memo  
from .versioning import VersionManager, OnboardingExtractor
from .pipeline_a import PipelineA
from .pipeline_b import PipelineB
from .batch_processor import BatchProcessor

__version__ = "1.0.0"
__all__ = [
    'TranscriptExtractor',
    'extract_transcript',
    'RetellAgentGenerator', 
    'generate_agent_from_memo',
    'VersionManager',
    'OnboardingExtractor',
    'PipelineA',
    'PipelineB',
    'BatchProcessor'
]
