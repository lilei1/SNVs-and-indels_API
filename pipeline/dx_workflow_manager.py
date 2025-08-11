"""
DNAnexus Workflow Manager for the Somatic Variant Detection Pipeline
Handles workflow submission, execution, and monitoring on DNAnexus
"""

import asyncio
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import structlog

from .models import PipelineRequest, FileType

logger = structlog.get_logger()

class DNAnexusWorkflowManager:
    """Manages DNAnexus workflow execution for somatic variant detection"""
    
    def __init__(self):
        self.project_id: Optional[str] = None
        self.workflow_id: Optional[str] = None
        self.initialized = False
        
    async def initialize(self):
        """Initialize the DNAnexus workflow manager"""
        try:
            # Check if DNAnexus CLI is available
            if not await self._check_dx_cli():
                raise RuntimeError("DNAnexus CLI (dx) is not available")
            
            # Get current project
            self.project_id = await self._get_current_project()
            if not self.project_id:
                raise RuntimeError("No DNAnexus project selected")
            
            # Check if workflow exists
            await self._setup_workflow()
            
            self.initialized = True
            logger.info("DNAnexus workflow manager initialized", project_id=self.project_id)
            
        except Exception as e:
            logger.error("Failed to initialize DNAnexus workflow manager", error=str(e))
            raise
    
    async def _check_dx_cli(self) -> bool:
        """Check if DNAnexus CLI is available"""
        try:
            result = await asyncio.create_subprocess_exec(
                "dx", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await result.communicate()
            return result.returncode == 0
        except Exception:
            return False
    
    async def _get_current_project(self) -> Optional[str]:
        """Get the current DNAnexus project ID"""
        try:
            result = await asyncio.create_subprocess_exec(
                "dx", "pwd",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                # Parse project ID from output like "project-xxxxx:/"
                output = stdout.decode().strip()
                if output.startswith("project-"):
                    return output.split(":")[0]
            
            return None
            
        except Exception as e:
            logger.error("Failed to get current project", error=str(e))
            return None
    
    async def _setup_workflow(self):
        """Setup the somatic variant detection workflow"""
        try:
            # Check if workflow already exists
            workflow_name = "somatic_variant_detection"
            
            result = await asyncio.create_subprocess_exec(
                "dx", "find", "workflows", "--name", workflow_name,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0 and stdout.strip():
                # Workflow exists, get its ID
                lines = stdout.decode().strip().split('\n')
                for line in lines:
                    if workflow_name in line:
                        self.workflow_id = line.split()[0]
                        break
            else:
                # Create new workflow
                await self._create_workflow()
                
        except Exception as e:
            logger.error("Failed to setup workflow", error=str(e))
            raise
    
    async def _create_workflow(self):
        """Create the somatic variant detection workflow"""
        try:
            # Create workflow directory
            workflow_dir = Path("workflows")
            if not workflow_dir.exists():
                workflow_dir.mkdir(parents=True)
            
            # Create workflow from WDL files
            result = await asyncio.create_subprocess_exec(
                "dx", "workflow", "new",
                "--name", "somatic_variant_detection",
                "--workflow", str(workflow_dir / "somatic_variant_detection.wdl"),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                # Extract workflow ID from output
                output = stdout.decode().strip()
                if "Created workflow" in output:
                    self.workflow_id = output.split()[-1]
                    logger.info("Created new workflow", workflow_id=self.workflow_id)
                else:
                    raise RuntimeError("Failed to create workflow")
            else:
                raise RuntimeError(f"Failed to create workflow: {stderr.decode()}")
                
        except Exception as e:
            logger.error("Failed to create workflow", error=str(e))
            raise
    
    async def submit_workflow(self, request: PipelineRequest) -> str:
        """Submit a somatic variant detection workflow to DNAnexus"""
        if not self.initialized:
            raise RuntimeError("DNAnexus workflow manager not initialized")
        
        try:
            logger.info("Submitting workflow", sample_name=request.sample_name)
            
            # Prepare workflow inputs
            inputs = await self._prepare_workflow_inputs(request)
            
            # Submit workflow
            job_id = await self._submit_workflow_job(request, inputs)
            
            logger.info("Workflow submitted successfully", job_id=job_id)
            return job_id
            
        except Exception as e:
            logger.error("Failed to submit workflow", error=str(e))
            raise
    
    async def _prepare_workflow_inputs(self, request: PipelineRequest) -> Dict[str, Any]:
        """Prepare workflow inputs from the pipeline request"""
        try:
            inputs = {
                "sample_name": request.sample_name,
                "tumor_sample_id": request.tumor_sample_id,
                "normal_sample_id": request.normal_sample_id,
                "tumor_fastq_r1": request.tumor_fastq_r1,
                "tumor_fastq_r2": request.tumor_fastq_r2,
                "normal_fastq_r1": request.normal_fastq_r1,
                "normal_fastq_r2": request.normal_fastq_r2,
                "reference_fasta": request.reference_fasta,
                "docker_image": request.docker_image or "broadinstitute/genomics:latest",
                "cpu": request.cpu or 8,
                "memory_gb": request.memory_gb or 32,
                "disk_gb": request.disk_gb or 100
            }
            
            # Add optional reference files
            if request.reference_fasta_index:
                inputs["reference_fasta_index"] = request.reference_fasta_index
            if request.reference_dict:
                inputs["reference_dict"] = request.reference_dict
            
            # Add known variant databases
            if request.known_variants_dbsnp:
                inputs["known_variants_dbsnp"] = request.known_variants_dbsnp
            if request.known_variants_gnomad:
                inputs["known_variants_gnomad"] = request.known_variants_gnomad
            if request.panel_of_normals:
                inputs["panel_of_normals"] = request.panel_of_normals
            
            return inputs
            
        except Exception as e:
            logger.error("Failed to prepare workflow inputs", error=str(e))
            raise
    
    async def _submit_workflow_job(self, request: PipelineRequest, inputs: Dict[str, Any]) -> str:
        """Submit the workflow job to DNAnexus"""
        try:
            # Create input JSON file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                import json
                json.dump(inputs, f, indent=2)
                input_file = f.name
            
            try:
                # Submit workflow
                cmd = [
                    "dx", "workflow", "run", self.workflow_id,
                    "--input-json", input_file,
                    "--name", f"{request.sample_name}_somatic_variant_detection",
                    "--tag", f"sample:{request.sample_name}",
                    "--tag", f"pipeline:somatic_variant_detection",
                    "--tag", f"version:1.0.0"
                ]
                
                result = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await result.communicate()
                
                if result.returncode == 0:
                    # Extract job ID from output
                    output = stdout.decode().strip()
                    if "Created job" in output:
                        job_id = output.split()[-1]
                        return job_id
                    else:
                        raise RuntimeError("Failed to extract job ID from output")
                else:
                    raise RuntimeError(f"Failed to submit workflow: {stderr.decode()}")
                    
            finally:
                # Clean up temporary file
                os.unlink(input_file)
                
        except Exception as e:
            logger.error("Failed to submit workflow job", error=str(e))
            raise
    
    async def upload_files(self, files: List, sample_name: str) -> List[Dict[str, Any]]:
        """Upload input files to DNAnexus"""
        if not self.initialized:
            raise RuntimeError("DNAnexus workflow manager not initialized")
        
        try:
            uploaded_files = []
            
            for file in files:
                file_info = await self._upload_single_file(file, sample_name)
                uploaded_files.append(file_info)
            
            logger.info("Files uploaded successfully", count=len(uploaded_files))
            return uploaded_files
            
        except Exception as e:
            logger.error("Failed to upload files", error=str(e))
            raise
    
    async def _upload_single_file(self, file, sample_name: str) -> Dict[str, Any]:
        """Upload a single file to DNAnexus"""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                # Write uploaded file content
                content = await file.read()
                temp_file.write(content)
                temp_file.flush()
                
                # Determine file type
                file_type = self._detect_file_type(file.filename)
                
                # Upload to DNAnexus
                dx_path = f"{sample_name}_{file.filename}"
                
                result = await asyncio.create_subprocess_exec(
                    "dx", "upload", temp_file.name,
                    "--path", dx_path,
                    "--brief",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await result.communicate()
                
                if result.returncode == 0:
                    file_id = stdout.decode().strip()
                    
                    file_info = {
                        "file_id": file_id,
                        "filename": file.filename,
                        "file_size": len(content),
                        "file_type": file_type,
                        "upload_status": "completed",
                        "dnanexus_path": f"dx://{self.project_id}:{dx_path}"
                    }
                    
                    logger.info("File uploaded successfully", 
                              filename=file.filename, 
                              file_id=file_id)
                    
                    return file_info
                else:
                    raise RuntimeError(f"Failed to upload file: {stderr.decode()}")
                    
        except Exception as e:
            logger.error("Failed to upload file", filename=file.filename, error=str(e))
            raise
        finally:
            # Clean up temporary file
            if 'temp_file' in locals():
                os.unlink(temp_file.name)
    
    def _detect_file_type(self, filename: str) -> FileType:
        """Detect the type of file based on filename"""
        filename_lower = filename.lower()
        
        if filename_lower.endswith('.fastq.gz') or filename_lower.endswith('.fq.gz'):
            if '_R1_' in filename_lower or '_1.' in filename_lower:
                return FileType.FASTQ_R1
            elif '_R2_' in filename_lower or '_2.' in filename_lower:
                return FileType.FASTQ_R2
            else:
                return FileType.FASTQ_R1  # Default to R1
        elif filename_lower.endswith('.bam'):
            return FileType.BAM
        elif filename_lower.endswith('.vcf') or filename_lower.endswith('.vcf.gz'):
            return FileType.VCF
        elif filename_lower.endswith('.fasta') or filename_lower.endswith('.fa'):
            return FileType.REFERENCE
        else:
            return FileType.KNOWN_VARIANTS
    
    async def check_connection(self) -> Dict[str, Any]:
        """Check DNAnexus connection status"""
        try:
            if not self.initialized:
                return {"status": "not_initialized", "error": "Manager not initialized"}
            
            # Check if we can access the project
            result = await asyncio.create_subprocess_exec(
                "dx", "describe", self.project_id,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                return {
                    "status": "connected",
                    "project_id": self.project_id,
                    "workflow_id": self.workflow_id
                }
            else:
                return {
                    "status": "connection_failed",
                    "error": stderr.decode().strip()
                }
                
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            self.initialized = False
            logger.info("DNAnexus workflow manager cleaned up")
        except Exception as e:
            logger.error("Error during cleanup", error=str(e))
