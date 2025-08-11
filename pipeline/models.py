"""
Data models for the Somatic Variant Detection Pipeline API
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from pathlib import Path

class JobStatus(str, Enum):
    """Pipeline job status enumeration"""
    SUBMITTED = "submitted"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PENDING = "pending"

class FileType(str, Enum):
    """Input file type enumeration"""
    FASTQ_R1 = "fastq_r1"
    FASTQ_R2 = "fastq_r2"
    BAM = "bam"
    VCF = "vcf"
    REFERENCE = "reference"
    KNOWN_VARIANTS = "known_variants"

class PipelineRequest(BaseModel):
    """Request model for submitting a new pipeline job"""
    
    # Sample information
    sample_name: str = Field(..., description="Unique identifier for the sample")
    tumor_sample_id: str = Field(..., description="Tumor sample identifier")
    normal_sample_id: str = Field(..., description="Normal sample identifier")
    
    # Input files
    tumor_fastq_r1: List[str] = Field(..., description="Tumor sample R1 FASTQ files")
    tumor_fastq_r2: List[str] = Field(..., description="Tumor sample R2 FASTQ files")
    normal_fastq_r1: List[str] = Field(..., description="Normal sample R1 FASTQ files")
    normal_fastq_r2: List[str] = Field(..., description="Normal sample R2 FASTQ files")
    
    # Reference files
    reference_fasta: str = Field(..., description="Reference genome FASTA file")
    reference_fasta_index: Optional[str] = Field(None, description="Reference genome FASTA index file")
    reference_dict: Optional[str] = Field(None, description="Reference genome dictionary file")
    
    # Known variant databases
    known_variants_dbsnp: Optional[List[str]] = Field(None, description="dbSNP known variants files")
    known_variants_gnomad: Optional[List[str]] = Field(None, description="gnomAD known variants files")
    panel_of_normals: Optional[List[str]] = Field(None, description="Panel of normals files")
    
    # Pipeline configuration
    docker_image: Optional[str] = Field("broadinstitute/genomics:latest", description="Docker image to use")
    cpu: Optional[int] = Field(8, description="Number of CPU cores to allocate")
    memory_gb: Optional[int] = Field(32, description="Memory allocation in GB")
    disk_gb: Optional[int] = Field(100, description="Disk space allocation in GB")
    
    # Quality control parameters
    fastq_quality_threshold: Optional[int] = Field(20, description="FASTQ quality threshold")
    fastq_min_length: Optional[int] = Field(20, description="Minimum read length")
    
    # Alignment parameters
    bwa_mem_threads: Optional[int] = Field(8, description="BWA MEM thread count")
    
    # GATK parameters
    gatk_java_memory: Optional[str] = Field("32G", description="GATK Java memory allocation")
    gatk_java_threads: Optional[int] = Field(8, description="GATK Java thread count")
    
    # Variant calling parameters
    mutect2_max_alternate_alleles: Optional[int] = Field(6, description="Max alternate alleles for Mutect2")
    mutect2_min_quality_score: Optional[int] = Field(30, description="Min quality score for Mutect2")
    
    # Filtering parameters
    min_coverage: Optional[int] = Field(10, description="Minimum coverage threshold")
    min_allele_frequency: Optional[float] = Field(0.01, description="Minimum allele frequency")
    
    # Annotation parameters
    vep_cache_version: Optional[str] = Field("104", description="VEP cache version")
    vep_species: Optional[str] = Field("homo_sapiens", description="VEP species")
    vep_assembly: Optional[str] = Field("GRCh38", description="VEP assembly")
    
    # Metadata
    description: Optional[str] = Field(None, description="Job description")
    tags: Optional[Dict[str, str]] = Field(None, description="Additional tags for the job")
    
    @validator('sample_name')
    def validate_sample_name(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('sample_name cannot be empty')
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('sample_name can only contain alphanumeric characters, underscores, and hyphens')
        return v.strip()
    
    @validator('tumor_fastq_r1', 'tumor_fastq_r2', 'normal_fastq_r1', 'normal_fastq_r2')
    def validate_fastq_files(cls, v):
        if not v or len(v) == 0:
            raise ValueError('FASTQ file lists cannot be empty')
        return v
    
    @validator('reference_fasta')
    def validate_reference_fasta(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('reference_fasta cannot be empty')
        return v.strip()

class PipelineResponse(BaseModel):
    """Response model for pipeline job submission"""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatus = Field(..., description="Current job status")
    message: str = Field(..., description="Response message")
    submitted_at: Optional[datetime] = Field(None, description="Job submission timestamp")
    
    class Config:
        schema_extra = {
            "example": {
                "job_id": "job_12345",
                "status": "submitted",
                "message": "Pipeline job submitted successfully",
                "submitted_at": "2024-01-15T10:30:00Z"
            }
        }

class JobInfo(BaseModel):
    """Model for job information and status"""
    job_id: str = Field(..., description="Unique job identifier")
    sample_name: str = Field(..., description="Sample name")
    status: JobStatus = Field(..., description="Current job status")
    submitted_at: datetime = Field(..., description="Job submission timestamp")
    started_at: Optional[datetime] = Field(None, description="Job start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Job completion timestamp")
    progress: Optional[float] = Field(None, description="Job progress percentage (0-100)")
    current_task: Optional[str] = Field(None, description="Currently running task")
    error_message: Optional[str] = Field(None, description="Error message if job failed")
    
    # Pipeline configuration
    config: Dict[str, Any] = Field(..., description="Pipeline configuration used")
    
    # Output files
    output_files: Optional[Dict[str, str]] = Field(None, description="Output file paths")
    
    # Performance metrics
    cpu_usage: Optional[float] = Field(None, description="Average CPU usage")
    memory_usage: Optional[float] = Field(None, description="Average memory usage")
    runtime_minutes: Optional[float] = Field(None, description="Total runtime in minutes")
    
    class Config:
        schema_extra = {
            "example": {
                "job_id": "job_12345",
                "sample_name": "sample_001",
                "status": "running",
                "submitted_at": "2024-01-15T10:30:00Z",
                "started_at": "2024-01-15T10:31:00Z",
                "progress": 45.5,
                "current_task": "GATK Mutect2",
                "config": {"cpu": 8, "memory_gb": 32},
                "cpu_usage": 75.2,
                "memory_usage": 28.5
            }
        }

class PipelineConfig(BaseModel):
    """Model for pipeline configuration"""
    
    # Pipeline metadata
    name: str = Field(..., description="Pipeline name")
    version: str = Field(..., description="Pipeline version")
    description: str = Field(..., description="Pipeline description")
    
    # Reference genome configuration
    reference: Dict[str, str] = Field(..., description="Reference genome files")
    
    # Known variant databases
    known_variants: Dict[str, List[str]] = Field(..., description="Known variant database files")
    
    # Tool-specific parameters
    fastqc: Dict[str, Any] = Field(..., description="FASTQC parameters")
    trim_galore: Dict[str, Any] = Field(..., description="Trim Galore parameters")
    bwa: Dict[str, Any] = Field(..., description="BWA parameters")
    samtools: Dict[str, Any] = Field(..., description="SAMtools parameters")
    gatk: Dict[str, Any] = Field(..., description="GATK parameters")
    strelka2: Dict[str, Any] = Field(..., description="Strelka2 parameters")
    vep: Dict[str, Any] = Field(..., description="VEP parameters")
    
    # Resource allocation
    resources: Dict[str, Any] = Field(..., description="Default resource allocation")
    
    # Quality thresholds
    quality_thresholds: Dict[str, Any] = Field(..., description="Quality control thresholds")
    
    # Output configuration
    output: Dict[str, Any] = Field(..., description="Output format and compression settings")
    
    # Logging and monitoring
    logging: Dict[str, Any] = Field(..., description="Logging configuration")
    monitoring: Dict[str, Any] = Field(..., description="Monitoring and metrics configuration")
    
    class Config:
        schema_extra = {
            "example": {
                "name": "somatic_variant_detection",
                "version": "1.0.0",
                "description": "End-to-end pipeline for somatic SNV and indel detection",
                "reference": {
                    "genome": "GRCh38",
                    "fasta": "gs://genomics-public-data/reference/GRCh38_no_alt_analysis_set.fasta"
                },
                "fastqc": {"threads": 4, "memory": "8G"},
                "gatk": {"java_memory": "32G", "java_threads": 8}
            }
        }

class FileUploadResponse(BaseModel):
    """Response model for file uploads"""
    file_id: str = Field(..., description="Uploaded file identifier")
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    file_type: FileType = Field(..., description="Detected file type")
    upload_status: str = Field(..., description="Upload status")
    dnanexus_path: Optional[str] = Field(None, description="DNAnexus file path")
    
    class Config:
        schema_extra = {
            "example": {
                "file_id": "file_12345",
                "filename": "sample_001_R1.fastq.gz",
                "file_size": 1073741824,
                "file_type": "fastq_r1",
                "upload_status": "completed",
                "dnanexus_path": "dx://project-123:sample_001_R1.fastq.gz"
            }
        }

class PipelineMetrics(BaseModel):
    """Model for pipeline performance metrics"""
    
    # Job statistics
    total_jobs: int = Field(..., description="Total number of jobs")
    completed_jobs: int = Field(..., description="Number of completed jobs")
    failed_jobs: int = Field(..., description="Number of failed jobs")
    running_jobs: int = Field(..., description="Number of currently running jobs")
    
    # Performance metrics
    average_runtime_minutes: Optional[float] = Field(None, description="Average job runtime")
    success_rate: Optional[float] = Field(None, description="Job success rate percentage")
    
    # Resource utilization
    average_cpu_usage: Optional[float] = Field(None, description="Average CPU utilization")
    average_memory_usage: Optional[float] = Field(None, description="Average memory utilization")
    
    # Time-based metrics
    jobs_submitted_today: int = Field(..., description="Jobs submitted today")
    jobs_completed_today: int = Field(..., description="Jobs completed today")
    
    # Sample statistics
    unique_samples: int = Field(..., description="Number of unique samples processed")
    
    class Config:
        schema_extra = {
            "example": {
                "total_jobs": 150,
                "completed_jobs": 120,
                "failed_jobs": 5,
                "running_jobs": 3,
                "average_runtime_minutes": 180.5,
                "success_rate": 96.0,
                "average_cpu_usage": 78.2,
                "average_memory_usage": 65.8,
                "jobs_submitted_today": 5,
                "jobs_completed_today": 3,
                "unique_samples": 120
            }
        }
