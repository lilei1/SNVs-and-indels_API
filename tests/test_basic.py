"""
Basic tests for the Somatic Variant Detection Pipeline
"""

import pytest
import sys
from pathlib import Path

# Add the parent directory to the path
sys.path.append(str(Path(__file__).parent.parent))

from pipeline.models import (
    JobStatus,
    FileType,
    PipelineRequest,
    PipelineResponse,
    JobInfo,
    PipelineConfig
)


class TestModels:
    """Test the data models"""
    
    def test_job_status_enum(self):
        """Test JobStatus enumeration"""
        assert JobStatus.SUBMITTED == "submitted"
        assert JobStatus.RUNNING == "running"
        assert JobStatus.COMPLETED == "completed"
        assert JobStatus.FAILED == "failed"
        assert JobStatus.CANCELLED == "cancelled"
    
    def test_file_type_enum(self):
        """Test FileType enumeration"""
        assert FileType.FASTQ_R1 == "fastq_r1"
        assert FileType.FASTQ_R2 == "fastq_r2"
        assert FileType.BAM == "bam"
        assert FileType.VCF == "vcf"
        assert FileType.REFERENCE == "reference"
        assert FileType.KNOWN_VARIANTS == "known_variants"
    
    def test_pipeline_request_validation(self):
        """Test PipelineRequest validation"""
        # Valid request
        request = PipelineRequest(
            sample_name="test_sample",
            tumor_sample_id="tumor_001",
            normal_sample_id="normal_001",
            tumor_fastq_r1=["file1.fastq.gz"],
            tumor_fastq_r2=["file2.fastq.gz"],
            normal_fastq_r1=["file3.fastq.gz"],
            normal_fastq_r2=["file4.fastq.gz"],
            reference_fasta="reference.fasta"
        )
        
        assert request.sample_name == "test_sample"
        assert request.tumor_sample_id == "tumor_001"
        assert request.normal_sample_id == "normal_001"
        assert len(request.tumor_fastq_r1) == 1
        assert len(request.tumor_fastq_r2) == 1
        assert len(request.normal_fastq_r1) == 1
        assert len(request.normal_fastq_r2) == 1
        assert request.reference_fasta == "reference.fasta"
    
    def test_pipeline_request_invalid_sample_name(self):
        """Test PipelineRequest with invalid sample name"""
        with pytest.raises(ValueError, match="sample_name cannot be empty"):
            PipelineRequest(
                sample_name="",
                tumor_sample_id="tumor_001",
                normal_sample_id="normal_001",
                tumor_fastq_r1=["file1.fastq.gz"],
                tumor_fastq_r2=["file2.fastq.gz"],
                normal_fastq_r1=["file3.fastq.gz"],
                normal_fastq_r2=["file4.fastq.gz"],
                reference_fasta="reference.fasta"
            )
    
    def test_pipeline_request_invalid_fastq_files(self):
        """Test PipelineRequest with invalid FASTQ files"""
        with pytest.raises(ValueError, match="FASTQ file lists cannot be empty"):
            PipelineRequest(
                sample_name="test_sample",
                tumor_sample_id="tumor_001",
                normal_sample_id="normal_001",
                tumor_fastq_r1=[],
                tumor_fastq_r2=["file2.fastq.gz"],
                normal_fastq_r1=["file3.fastq.gz"],
                normal_fastq_r2=["file4.fastq.gz"],
                reference_fasta="reference.fasta"
            )
    
    def test_pipeline_request_invalid_reference(self):
        """Test PipelineRequest with invalid reference"""
        with pytest.raises(ValueError, match="reference_fasta cannot be empty"):
            PipelineRequest(
                sample_name="test_sample",
                tumor_sample_id="tumor_001",
                normal_sample_id="normal_001",
                tumor_fastq_r1=["file1.fastq.gz"],
                tumor_fastq_r2=["file2.fastq.gz"],
                normal_fastq_r1=["file3.fastq.gz"],
                normal_fastq_r2=["file4.fastq.gz"],
                reference_fasta=""
            )
    
    def test_pipeline_response(self):
        """Test PipelineResponse model"""
        response = PipelineResponse(
            job_id="job_12345",
            status=JobStatus.SUBMITTED,
            message="Pipeline job submitted successfully"
        )
        
        assert response.job_id == "job_12345"
        assert response.status == JobStatus.SUBMITTED
        assert response.message == "Pipeline job submitted successfully"
    
    def test_job_info(self):
        """Test JobInfo model"""
        job_info = JobInfo(
            job_id="job_12345",
            sample_name="test_sample",
            status=JobStatus.RUNNING,
            submitted_at="2024-01-15T10:30:00Z",
            config={"cpu": 8, "memory_gb": 32}
        )
        
        assert job_info.job_id == "job_12345"
        assert job_info.sample_name == "test_sample"
        assert job_info.status == JobStatus.RUNNING
        assert job_info.submitted_at == "2024-01-15T10:30:00Z"
        assert job_info.config["cpu"] == 8
        assert job_info.config["memory_gb"] == 32


class TestConfiguration:
    """Test configuration loading"""
    
    def test_config_file_exists(self):
        """Test that configuration file exists"""
        config_file = Path("config/pipeline_config.yaml")
        assert config_file.exists(), "Configuration file should exist"
    
    def test_workflow_files_exist(self):
        """Test that workflow files exist"""
        workflow_dir = Path("workflows")
        assert workflow_dir.exists(), "Workflows directory should exist"
        
        main_workflow = workflow_dir / "somatic_variant_detection.wdl"
        assert main_workflow.exists(), "Main workflow file should exist"
        
        tasks_dir = workflow_dir / "tasks"
        assert tasks_dir.exists(), "Tasks directory should exist"
        
        # Check that all task files exist
        expected_tasks = [
            "fastqc.wdl",
            "trim_galore.wdl",
            "bwa_alignment.wdl",
            "samtools_processing.wdl",
            "gatk_mark_duplicates.wdl",
            "gatk_base_recalibrator.wdl",
            "gatk_apply_bqsr.wdl",
            "gatk_mutect2.wdl",
            "gatk_filter_mutect_calls.wdl",
            "strelka2.wdl",
            "vep_annotation.wdl"
        ]
        
        for task_file in expected_tasks:
            task_path = tasks_dir / task_file
            assert task_path.exists(), f"Task file {task_file} should exist"
    
    def test_docker_files_exist(self):
        """Test that Docker files exist"""
        docker_dir = Path("docker")
        assert docker_dir.exists(), "Docker directory should exist"
        
        dockerfile = docker_dir / "Dockerfile"
        assert dockerfile.exists(), "Dockerfile should exist"
        
        compose_file = docker_dir / "docker-compose.yml"
        assert compose_file.exists(), "Docker Compose file should exist"
    
    def test_api_files_exist(self):
        """Test that API files exist"""
        api_dir = Path("api")
        assert api_dir.exists(), "API directory should exist"
        
        main_api = api_dir / "main.py"
        assert main_api.exists(), "Main API file should exist"
    
    def test_requirements_exist(self):
        """Test that requirements file exists"""
        requirements_file = Path("requirements.txt")
        assert requirements_file.exists(), "Requirements file should exist"
    
    def test_deployment_script_exists(self):
        """Test that deployment script exists"""
        deploy_script = Path("scripts/deploy.sh")
        assert deploy_script.exists(), "Deployment script should exist"


class TestDocumentation:
    """Test documentation files"""
    
    def test_readme_exists(self):
        """Test that README exists"""
        readme_file = Path("README.md")
        assert readme_file.exists(), "README file should exist"
    
    def test_docs_exist(self):
        """Test that documentation exists"""
        docs_dir = Path("docs")
        assert docs_dir.exists(), "Documentation directory should exist"
        
        docs_readme = docs_dir / "README.md"
        assert docs_readme.exists(), "Documentation README should exist"


if __name__ == "__main__":
    pytest.main([__file__])
