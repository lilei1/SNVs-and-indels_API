#!/usr/bin/env python3
"""
Somatic Variant Detection Pipeline API
A FastAPI-based REST API for running somatic variant detection workflows on DNAnexus
"""

import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

import structlog
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add the parent directory to the path to import pipeline modules
sys.path.append(str(Path(__file__).parent.parent))

from pipeline.dx_workflow_manager import DNAnexusWorkflowManager
from pipeline.config_manager import ConfigManager
from pipeline.job_manager import JobManager
from pipeline.models import (
    PipelineRequest,
    PipelineResponse,
    JobStatus,
    JobInfo,
    PipelineConfig
)

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Initialize FastAPI app
app = FastAPI(
    title="Somatic Variant Detection Pipeline API",
    description="API for running somatic SNV and indel detection workflows on DNAnexus",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize managers
config_manager = ConfigManager()
dx_manager = DNAnexusWorkflowManager()
job_manager = JobManager()

@app.on_event("startup")
async def startup_event():
    """Initialize the API on startup"""
    try:
        logger.info("Starting Somatic Variant Detection Pipeline API")
        
        # Initialize configuration
        await config_manager.initialize()
        logger.info("Configuration manager initialized")
        
        # Initialize DNAnexus connection
        await dx_manager.initialize()
        logger.info("DNAnexus workflow manager initialized")
        
        # Initialize job manager
        await job_manager.initialize()
        logger.info("Job manager initialized")
        
        logger.info("API startup completed successfully")
        
    except Exception as e:
        logger.error("Failed to initialize API", error=str(e))
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on API shutdown"""
    logger.info("Shutting down Somatic Variant Detection Pipeline API")
    
    # Cleanup resources
    await job_manager.cleanup()
    await dx_manager.cleanup()

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Somatic Variant Detection Pipeline API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check DNAnexus connection
        dx_status = await dx_manager.check_connection()
        
        # Check job manager status
        job_status = await job_manager.check_status()
        
        return {
            "status": "healthy",
            "dnanexus": dx_status,
            "job_manager": job_status,
            "timestamp": asyncio.get_event_loop().time()
        }
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.get("/config")
async def get_config() -> PipelineConfig:
    """Get current pipeline configuration"""
    try:
        config = await config_manager.get_config()
        return config
    except Exception as e:
        logger.error("Failed to get configuration", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get configuration: {str(e)}")

@app.post("/config")
async def update_config(config: PipelineConfig):
    """Update pipeline configuration"""
    try:
        await config_manager.update_config(config)
        logger.info("Configuration updated successfully")
        return {"message": "Configuration updated successfully"}
    except Exception as e:
        logger.error("Failed to update configuration", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to update configuration: {str(e)}")

@app.post("/pipeline/submit", response_model=PipelineResponse)
async def submit_pipeline(
    request: PipelineRequest,
    background_tasks: BackgroundTasks
):
    """Submit a new somatic variant detection pipeline job"""
    try:
        logger.info("Submitting new pipeline job", sample_name=request.sample_name)
        
        # Validate request
        await config_manager.validate_request(request)
        
        # Submit job to DNAnexus
        job_id = await dx_manager.submit_workflow(request)
        
        # Register job with job manager
        job_info = await job_manager.register_job(job_id, request)
        
        # Add background task to monitor job
        background_tasks.add_task(job_manager.monitor_job, job_id)
        
        logger.info("Pipeline job submitted successfully", job_id=job_id)
        
        return PipelineResponse(
            job_id=job_id,
            status=JobStatus.SUBMITTED,
            message="Pipeline job submitted successfully"
        )
        
    except Exception as e:
        logger.error("Failed to submit pipeline job", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to submit pipeline job: {str(e)}")

@app.get("/jobs")
async def list_jobs(
    status: Optional[JobStatus] = None,
    limit: int = 100,
    offset: int = 0
) -> List[JobInfo]:
    """List all pipeline jobs with optional filtering"""
    try:
        jobs = await job_manager.list_jobs(status=status, limit=limit, offset=offset)
        return jobs
    except Exception as e:
        logger.error("Failed to list jobs", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to list jobs: {str(e)}")

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str) -> JobInfo:
    """Get status and information for a specific job"""
    try:
        job_info = await job_manager.get_job(job_id)
        if not job_info:
            raise HTTPException(status_code=404, detail="Job not found")
        return job_info
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get job status", job_id=job_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get job status: {str(e)}")

@app.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running pipeline job"""
    try:
        success = await job_manager.cancel_job(job_id)
        if success:
            return {"message": f"Job {job_id} cancelled successfully"}
        else:
            raise HTTPException(status_code=400, detail="Job could not be cancelled")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to cancel job", job_id=job_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to cancel job: {str(e)}")

@app.get("/jobs/{job_id}/logs")
async def get_job_logs(job_id: str, task_name: Optional[str] = None):
    """Get logs for a specific job or task"""
    try:
        logs = await job_manager.get_job_logs(job_id, task_name)
        return {"job_id": job_id, "logs": logs}
    except Exception as e:
        logger.error("Failed to get job logs", job_id=job_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get job logs: {str(e)}")

@app.get("/jobs/{job_id}/results")
async def get_job_results(job_id: str):
    """Get results and output files for a completed job"""
    try:
        results = await job_manager.get_job_results(job_id)
        return results
    except Exception as e:
        logger.error("Failed to get job results", job_id=job_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get job results: {str(e)}")

@app.post("/upload")
async def upload_files(
    files: List[UploadFile] = File(...),
    sample_name: str = None
):
    """Upload input files for pipeline processing"""
    try:
        if not sample_name:
            raise HTTPException(status_code=400, detail="sample_name is required")
        
        uploaded_files = await dx_manager.upload_files(files, sample_name)
        
        return {
            "message": "Files uploaded successfully",
            "sample_name": sample_name,
            "uploaded_files": uploaded_files
        }
        
    except Exception as e:
        logger.error("Failed to upload files", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to upload files: {str(e)}")

@app.get("/metrics")
async def get_metrics():
    """Get pipeline performance metrics"""
    try:
        metrics = await job_manager.get_metrics()
        return metrics
    except Exception as e:
        logger.error("Failed to get metrics", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")

if __name__ == "__main__":
    # Run the API server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )
