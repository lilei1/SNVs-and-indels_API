"""
Configuration Manager for the Somatic Variant Detection Pipeline
Handles pipeline configuration loading, validation, and updates
"""

import asyncio
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
import structlog

from .models import PipelineRequest, PipelineConfig

logger = structlog.get_logger()

class ConfigManager:
    """Manages pipeline configuration and validation"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or "config/pipeline_config.yaml"
        self.config: Optional[PipelineConfig] = None
        self.initialized = False
        
    async def initialize(self):
        """Initialize the configuration manager"""
        try:
            # Load configuration
            await self._load_config()
            
            # Validate configuration
            await self._validate_config()
            
            self.initialized = True
            logger.info("Configuration manager initialized")
            
        except Exception as e:
            logger.error("Failed to initialize configuration manager", error=str(e))
            raise
    
    async def _load_config(self):
        """Load configuration from YAML file"""
        try:
            config_file = Path(self.config_path)
            
            if not config_file.exists():
                # Create default configuration
                await self._create_default_config()
            
            # Load configuration
            with open(config_file, 'r') as f:
                config_data = yaml.safe_load(f)
            
            # Convert to Pydantic model
            self.config = PipelineConfig(**config_data)
            
            logger.info("Configuration loaded successfully", config_path=str(config_file))
            
        except Exception as e:
            logger.error("Failed to load configuration", error=str(e))
            raise
    
    async def _create_default_config(self):
        """Create default configuration file"""
        try:
            config_dir = Path(self.config_path).parent
            config_dir.mkdir(parents=True, exist_ok=True)
            
            default_config = {
                "pipeline": {
                    "name": "somatic_variant_detection",
                    "version": "1.0.0",
                    "description": "End-to-end pipeline for somatic SNV and indel detection"
                },
                "reference": {
                    "genome": "GRCh38",
                    "fasta": "gs://genomics-public-data/reference/GRCh38_no_alt_analysis_set.fasta",
                    "index": "gs://genomics-public-data/reference/GRCh38_no_alt_analysis_set.fasta.fai",
                    "dict": "gs://genomics-public-data/reference/GRCh38_no_alt_analysis_set.dict"
                },
                "known_variants": {
                    "dbsnp": ["gs://genomics-public-data/reference/dbsnp_138.hg38.vcf.gz"],
                    "gnomad": ["gs://genomics-public-data/reference/gnomad.genomes.v3.1.2.sites.hg38.vcf.gz"],
                    "panel_of_normals": ["gs://genomics-public-data/reference/1000g_pon.hg38.vcf.gz"]
                },
                "fastqc": {
                    "threads": 4,
                    "memory": "8G"
                },
                "trim_galore": {
                    "quality": 20,
                    "length": 20,
                    "adapter": "AGATCGGAAGAGC",
                    "paired": True,
                    "threads": 4
                },
                "bwa": {
                    "mem_threads": 8,
                    "mem_memory": "32G",
                    "index_threads": 4
                },
                "samtools": {
                    "sort_threads": 8,
                    "sort_memory": "16G",
                    "index_threads": 4
                },
                "gatk": {
                    "java_memory": "32G",
                    "java_threads": 8,
                    "markduplicates": {
                        "remove_duplicates": False,
                        "mark_duplicates": True
                    },
                    "baserecalibrator": {
                        "known_sites": [
                            "${known_variants.dbsnp}",
                            "${known_variants.gnomad}",
                            "${known_variants.panel_of_normals}"
                        ]
                    },
                    "mutect2": {
                        "max_alternate_alleles": 6,
                        "max_mnp_distance": 1,
                        "min_quality_score": 30
                    },
                    "filter_mutect_calls": {
                        "min_median_base_quality": 20,
                        "min_median_fragment_length": 0,
                        "min_median_mapping_quality": 30
                    }
                },
                "strelka2": {
                    "config_preset": "default",
                    "max_depth": 1000,
                    "max_indel_size": 50
                },
                "vep": {
                    "cache_dir": "/opt/vep/cache",
                    "cache_version": "104",
                    "species": "homo_sapiens",
                    "assembly": "GRCh38",
                    "threads": 8
                },
                "resources": {
                    "default_memory": "32G",
                    "default_cpu": 8,
                    "default_disk": "100G"
                },
                "output": {
                    "format": "VCF",
                    "compression": "gzip",
                    "include_filters": True,
                    "include_annotations": True
                },
                "quality_thresholds": {
                    "min_coverage": 10,
                    "min_allele_frequency": 0.01,
                    "min_quality_score": 30,
                    "max_false_discovery_rate": 0.05
                },
                "logging": {
                    "level": "INFO",
                    "format": "json",
                    "include_timestamps": True
                },
                "monitoring": {
                    "enable_metrics": True,
                    "enable_tracing": True,
                    "metrics_port": 9090
                }
            }
            
            # Write default configuration
            with open(self.config_path, 'w') as f:
                yaml.dump(default_config, f, default_flow_style=False, indent=2)
            
            logger.info("Default configuration created", config_path=str(self.config_path))
            
        except Exception as e:
            logger.error("Failed to create default configuration", error=str(e))
            raise
    
    async def _validate_config(self):
        """Validate the loaded configuration"""
        try:
            if not self.config:
                raise ValueError("Configuration not loaded")
            
            # Validate required fields
            required_fields = [
                "pipeline", "reference", "known_variants",
                "fastqc", "trim_galore", "bwa", "samtools",
                "gatk", "strelka2", "vep", "resources"
            ]
            
            for field in required_fields:
                if not hasattr(self.config, field):
                    raise ValueError(f"Missing required configuration field: {field}")
            
            # Validate reference files
            if not self.config.reference.get("fasta"):
                raise ValueError("Reference FASTA file is required")
            
            # Validate known variants
            if not self.config.known_variants:
                raise ValueError("Known variants configuration is required")
            
            logger.info("Configuration validation passed")
            
        except Exception as e:
            logger.error("Configuration validation failed", error=str(e))
            raise
    
    async def get_config(self) -> PipelineConfig:
        """Get the current configuration"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        return self.config
    
    async def update_config(self, new_config: PipelineConfig):
        """Update the configuration"""
        try:
            # Validate new configuration
            await self._validate_new_config(new_config)
            
            # Update configuration
            self.config = new_config
            
            # Save to file
            await self._save_config()
            
            logger.info("Configuration updated successfully")
            
        except Exception as e:
            logger.error("Failed to update configuration", error=str(e))
            raise
    
    async def _validate_new_config(self, new_config: PipelineConfig):
        """Validate new configuration before applying"""
        try:
            # Basic validation
            if not new_config:
                raise ValueError("New configuration cannot be empty")
            
            # Validate required fields
            required_fields = [
                "pipeline", "reference", "known_variants",
                "fastqc", "trim_galore", "bwa", "samtools",
                "gatk", "strelka2", "vep", "resources"
            ]
            
            for field in required_fields:
                if not hasattr(new_config, field):
                    raise ValueError(f"Missing required configuration field: {field}")
            
            # Validate reference files
            if not new_config.reference.get("fasta"):
                raise ValueError("Reference FASTA file is required")
            
            # Validate resource allocation
            if new_config.resources.get("default_cpu", 0) <= 0:
                raise ValueError("Default CPU must be greater than 0")
            if new_config.resources.get("default_memory", "0G") == "0G":
                raise ValueError("Default memory must be greater than 0")
            
            logger.info("New configuration validation passed")
            
        except Exception as e:
            logger.error("New configuration validation failed", error=str(e))
            raise
    
    async def _save_config(self):
        """Save configuration to file"""
        try:
            # Convert Pydantic model to dict
            config_dict = self.config.dict()
            
            # Save to YAML file
            with open(self.config_path, 'w') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            
            logger.info("Configuration saved to file", config_path=str(self.config_path))
            
        except Exception as e:
            logger.error("Failed to save configuration", error=str(e))
            raise
    
    async def validate_request(self, request: PipelineRequest):
        """Validate a pipeline request against the configuration"""
        try:
            if not self.initialized:
                raise RuntimeError("Configuration manager not initialized")
            
            # Validate sample name
            if not request.sample_name or len(request.sample_name.strip()) == 0:
                raise ValueError("Sample name cannot be empty")
            
            # Validate FASTQ files
            if not request.tumor_fastq_r1 or not request.tumor_fastq_r2:
                raise ValueError("Tumor FASTQ files are required")
            if not request.normal_fastq_r1 or not request.normal_fastq_r2:
                raise ValueError("Normal FASTQ files are required")
            
            # Validate reference files
            if not request.reference_fasta:
                raise ValueError("Reference FASTA file is required")
            
            # Validate resource allocation
            if request.cpu and request.cpu <= 0:
                raise ValueError("CPU allocation must be greater than 0")
            if request.memory_gb and request.memory_gb <= 0:
                raise ValueError("Memory allocation must be greater than 0")
            if request.disk_gb and request.disk_gb <= 0:
                raise ValueError("Disk allocation must be greater than 0")
            
            # Validate quality parameters
            if request.fastq_quality_threshold and (request.fastq_quality_threshold < 0 or request.fastq_quality_threshold > 40):
                raise ValueError("FASTQ quality threshold must be between 0 and 40")
            if request.fastq_min_length and request.fastq_min_length <= 0:
                raise ValueError("Minimum read length must be greater than 0")
            
            # Validate GATK parameters
            if request.gatk_java_memory:
                memory_str = request.gatk_java_memory.upper()
                if not memory_str.endswith('G') and not memory_str.endswith('M'):
                    raise ValueError("GATK Java memory must end with 'G' or 'M'")
                try:
                    value = int(memory_str[:-1])
                    if value <= 0:
                        raise ValueError("GATK Java memory value must be greater than 0")
                except ValueError:
                    raise ValueError("Invalid GATK Java memory format")
            
            logger.info("Pipeline request validation passed", sample_name=request.sample_name)
            
        except Exception as e:
            logger.error("Pipeline request validation failed", error=str(e))
            raise
    
    async def get_reference_files(self) -> Dict[str, str]:
        """Get reference file paths from configuration"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        return self.config.reference
    
    async def get_known_variants(self) -> Dict[str, List[str]]:
        """Get known variant database paths from configuration"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        return self.config.known_variants
    
    async def get_tool_config(self, tool_name: str) -> Dict[str, Any]:
        """Get configuration for a specific tool"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        if not hasattr(self.config, tool_name):
            raise ValueError(f"Tool configuration not found: {tool_name}")
        
        return getattr(self.config, tool_name)
    
    async def get_resource_config(self) -> Dict[str, Any]:
        """Get resource allocation configuration"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        return self.config.resources
    
    async def get_quality_thresholds(self) -> Dict[str, Any]:
        """Get quality control thresholds"""
        if not self.initialized:
            raise RuntimeError("Configuration manager not initialized")
        
        return self.config.quality_thresholds
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            self.initialized = False
            logger.info("Configuration manager cleaned up")
        except Exception as e:
            logger.error("Error during cleanup", error=str(e))
