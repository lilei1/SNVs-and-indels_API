"""
Job Manager for the Somatic Variant Detection Pipeline
Handles job tracking, monitoring, and management
"""

import asyncio
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import json
import structlog

from .models import JobStatus, JobInfo, PipelineRequest, PipelineMetrics

logger = structlog.get_logger()

class JobManager:
    """Manages pipeline job tracking and monitoring"""
    
    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = Path(data_dir or "data/jobs")
        self.jobs: Dict[str, JobInfo] = {}
        self.job_monitors: Dict[str, asyncio.Task] = {}
        self.initialized = False
        
    async def initialize(self):
        """Initialize the job manager"""
        try:
            # Create data directory
            self.data_dir.mkdir(parents=True, exist_ok=True)
            
            # Load existing jobs
            await self._load_jobs()
            
            # Start monitoring for running jobs
            await self._start_job_monitoring()
            
            self.initialized = True
            logger.info("Job manager initialized", data_dir=str(self.data_dir))
            
        except Exception as e:
            logger.error("Failed to initialize job manager", error=str(e))
            raise
    
    async def _load_jobs(self):
        """Load existing jobs from storage"""
        try:
            job_files = list(self.data_dir.glob("*.json"))
            
            for job_file in job_files:
                try:
                    with open(job_file, 'r') as f:
                        job_data = json.load(f)
                    
                    # Convert to JobInfo model
                    job_info = JobInfo(**job_data)
                    self.jobs[job_info.job_id] = job_info
                    
                    # Start monitoring if job is still running
                    if job_info.status in [JobStatus.SUBMITTED, JobStatus.RUNNING]:
                        await self._start_job_monitor(job_info.job_id)
                    
                except Exception as e:
                    logger.error("Failed to load job", job_file=str(job_file), error=str(e))
                    continue
            
            logger.info("Loaded existing jobs", count=len(self.jobs))
            
        except Exception as e:
            logger.error("Failed to load jobs", error=str(e))
            raise
    
    async def _start_job_monitoring(self):
        """Start monitoring for all running jobs"""
        try:
            for job_id, job_info in self.jobs.items():
                if job_info.status in [JobStatus.SUBMITTED, JobStatus.RUNNING]:
                    await self._start_job_monitor(job_id)
            
            logger.info("Job monitoring started")
            
        except Exception as e:
            logger.error("Failed to start job monitoring", error=str(e))
            raise
    
    async def _start_job_monitor(self, job_id: str):
        """Start monitoring a specific job"""
        try:
            if job_id in self.job_monitors:
                # Already monitoring this job
                return
            
            # Create monitoring task
            monitor_task = asyncio.create_task(self._monitor_job(job_id))
            self.job_monitors[job_id] = monitor_task
            
            logger.info("Started monitoring job", job_id=job_id)
            
        except Exception as e:
            logger.error("Failed to start job monitor", job_id=job_id, error=str(e))
    
    async def register_job(self, job_id: str, request: PipelineRequest) -> JobInfo:
        """Register a new pipeline job"""
        try:
            # Create job info
            job_info = JobInfo(
                job_id=job_id,
                sample_name=request.sample_name,
                status=JobStatus.SUBMITTED,
                submitted_at=datetime.utcnow(),
                config=request.dict()
            )
            
            # Store job
            self.jobs[job_id] = job_info
            
            # Save to storage
            await self._save_job(job_info)
            
            # Start monitoring
            await self._start_job_monitor(job_id)
            
            logger.info("Job registered successfully", job_id=job_id, sample_name=request.sample_name)
            return job_info
            
        except Exception as e:
            logger.error("Failed to register job", job_id=job_id, error=str(e))
            raise
    
    async def _save_job(self, job_info: JobInfo):
        """Save job information to storage"""
        try:
            job_file = self.data_dir / f"{job_info.job_id}.json"
            
            with open(job_file, 'w') as f:
                json.dump(job_info.dict(), f, indent=2, default=str)
            
        except Exception as e:
            logger.error("Failed to save job", job_id=job_info.job_id, error=str(e))
            raise
    
    async def get_job(self, job_id: str) -> Optional[JobInfo]:
        """Get information for a specific job"""
        return self.jobs.get(job_id)
    
    async def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[JobInfo]:
        """List jobs with optional filtering"""
        try:
            jobs = list(self.jobs.values())
            
            # Filter by status if specified
            if status:
                jobs = [job for job in jobs if job.status == status]
            
            # Sort by submission time (newest first)
            jobs.sort(key=lambda x: x.submitted_at, reverse=True)
            
            # Apply pagination
            start = offset
            end = start + limit
            return jobs[start:end]
            
        except Exception as e:
            logger.error("Failed to list jobs", error=str(e))
            raise
    
    async def update_job_status(
        self,
        job_id: str,
        status: JobStatus,
        **kwargs
    ):
        """Update job status and other information"""
        try:
            if job_id not in self.jobs:
                raise ValueError(f"Job not found: {job_id}")
            
            job_info = self.jobs[job_id]
            
            # Update status
            job_info.status = status
            
            # Update timestamps
            if status == JobStatus.RUNNING and not job_info.started_at:
                job_info.started_at = datetime.utcnow()
            elif status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                job_info.completed_at = datetime.utcnow()
            
            # Update other fields
            for key, value in kwargs.items():
                if hasattr(job_info, key):
                    setattr(job_info, key, value)
            
            # Save updated job
            await self._save_job(job_info)
            
            # Stop monitoring if job is finished
            if status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                await self._stop_job_monitor(job_id)
            
            logger.info("Job status updated", job_id=job_id, status=status)
            
        except Exception as e:
            logger.error("Failed to update job status", job_id=job_id, error=str(e))
            raise
    
    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job"""
        try:
            if job_id not in self.jobs:
                return False
            
            job_info = self.jobs[job_id]
            
            if job_info.status not in [JobStatus.SUBMITTED, JobStatus.RUNNING]:
                return False
            
            # Update status to cancelled
            await self.update_job_status(job_id, JobStatus.CANCELLED)
            
            # TODO: Implement actual job cancellation on DNAnexus
            logger.info("Job cancelled", job_id=job_id)
            return True
            
        except Exception as e:
            logger.error("Failed to cancel job", job_id=job_id, error=str(e))
            return False
    
    async def get_job_logs(self, job_id: str, task_name: Optional[str] = None) -> Dict[str, Any]:
        """Get logs for a specific job or task"""
        try:
            if job_id not in self.jobs:
                return {"error": "Job not found"}
            
            # TODO: Implement actual log retrieval from DNAnexus
            # For now, return placeholder logs
            logs = {
                "job_id": job_id,
                "logs": [
                    {
                        "timestamp": datetime.utcnow().isoformat(),
                        "level": "INFO",
                        "message": "Log retrieval not yet implemented"
                    }
                ]
            }
            
            return logs
            
        except Exception as e:
            logger.error("Failed to get job logs", job_id=job_id, error=str(e))
            return {"error": str(e)}
    
    async def get_job_results(self, job_id: str) -> Dict[str, Any]:
        """Get results and output files for a completed job"""
        try:
            if job_id not in self.jobs:
                return {"error": "Job not found"}
            
            job_info = self.jobs[job_id]
            
            if job_info.status != JobStatus.COMPLETED:
                return {"error": "Job not completed"}
            
            # TODO: Implement actual result retrieval from DNAnexus
            # For now, return placeholder results
            results = {
                "job_id": job_id,
                "sample_name": job_info.sample_name,
                "status": "completed",
                "output_files": {
                    "annotated_vcf": f"dx://project-xxx:{job_info.sample_name}.annotated.vcf.gz",
                    "filtered_vcf": f"dx://project-xxx:{job_info.sample_name}.filtered.vcf.gz",
                    "strelka2_vcf": f"dx://project-xxx:{job_info.sample_name}.strelka2.vcf.gz"
                },
                "summary": "Pipeline completed successfully"
            }
            
            return results
            
        except Exception as e:
            logger.error("Failed to get job results", job_id=job_id, error=str(e))
            return {"error": str(e)}
    
    async def get_metrics(self) -> PipelineMetrics:
        """Get pipeline performance metrics"""
        try:
            total_jobs = len(self.jobs)
            completed_jobs = len([j for j in self.jobs.values() if j.status == JobStatus.COMPLETED])
            failed_jobs = len([j for j in self.jobs.values() if j.status == JobStatus.FAILED])
            running_jobs = len([j for j in self.jobs.values() if j.status == JobStatus.RUNNING])
            
            # Calculate success rate
            success_rate = (completed_jobs / total_jobs * 100) if total_jobs > 0 else 0
            
            # Calculate average runtime
            completed_jobs_with_time = [j for j in self.jobs.values() 
                                      if j.status == JobStatus.COMPLETED and j.completed_at and j.started_at]
            
            if completed_jobs_with_time:
                total_runtime = sum([
                    (j.completed_at - j.started_at).total_seconds() / 60 
                    for j in completed_jobs_with_time
                ])
                average_runtime = total_runtime / len(completed_jobs_with_time)
            else:
                average_runtime = None
            
            # Count jobs submitted today
            today = datetime.utcnow().date()
            jobs_submitted_today = len([
                j for j in self.jobs.values() 
                if j.submitted_at.date() == today
            ])
            
            jobs_completed_today = len([
                j for j in self.jobs.values() 
                if j.status == JobStatus.COMPLETED and j.completed_at and j.completed_at.date() == today
            ])
            
            # Count unique samples
            unique_samples = len(set(j.sample_name for j in self.jobs.values()))
            
            metrics = PipelineMetrics(
                total_jobs=total_jobs,
                completed_jobs=completed_jobs,
                failed_jobs=failed_jobs,
                running_jobs=running_jobs,
                success_rate=success_rate,
                average_runtime_minutes=average_runtime,
                jobs_submitted_today=jobs_submitted_today,
                jobs_completed_today=jobs_completed_today,
                unique_samples=unique_samples
            )
            
            return metrics
            
        except Exception as e:
            logger.error("Failed to get metrics", error=str(e))
            raise
    
    async def _monitor_job(self, job_id: str):
        """Monitor a specific job for status changes"""
        try:
            while True:
                # Check job status on DNAnexus
                status = await self._check_dnanexus_job_status(job_id)
                
                if status and status != self.jobs[job_id].status:
                    # Status changed, update job
                    await self.update_job_status(job_id, status)
                    
                    if status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
                        # Job finished, stop monitoring
                        break
                
                # Wait before next check
                await asyncio.sleep(30)  # Check every 30 seconds
                
        except Exception as e:
            logger.error("Job monitoring failed", job_id=job_id, error=str(e))
            # Update job status to failed
            await self.update_job_status(job_id, JobStatus.FAILED, error_message=str(e))
        finally:
            # Clean up monitoring task
            if job_id in self.job_monitors:
                del self.job_monitors[job_id]
    
    async def _check_dnanexus_job_status(self, job_id: str) -> Optional[JobStatus]:
        """Check job status on DNAnexus"""
        try:
            # TODO: Implement actual DNAnexus job status checking
            # For now, return None to indicate no status change
            
            # This would typically involve calling the DNAnexus CLI or API
            # to get the current job status
            
            return None
            
        except Exception as e:
            logger.error("Failed to check DNAnexus job status", job_id=job_id, error=str(e))
            return None
    
    async def _stop_job_monitor(self, job_id: str):
        """Stop monitoring a specific job"""
        try:
            if job_id in self.job_monitors:
                monitor_task = self.job_monitors[job_id]
                monitor_task.cancel()
                del self.job_monitors[job_id]
                
                logger.info("Stopped monitoring job", job_id=job_id)
                
        except Exception as e:
            logger.error("Failed to stop job monitor", job_id=job_id, error=str(e))
    
    async def check_status(self) -> Dict[str, Any]:
        """Check job manager status"""
        try:
            return {
                "status": "healthy",
                "total_jobs": len(self.jobs),
                "monitored_jobs": len(self.job_monitors),
                "data_directory": str(self.data_dir)
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            # Cancel all monitoring tasks
            for job_id, monitor_task in self.job_monitors.items():
                monitor_task.cancel()
            
            self.job_monitors.clear()
            self.initialized = False
            
            logger.info("Job manager cleaned up")
            
        except Exception as e:
            logger.error("Error during cleanup", error=str(e))
