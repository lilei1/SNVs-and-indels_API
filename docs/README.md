# Somatic Variant Detection Pipeline Documentation

## Overview

The Somatic Variant Detection Pipeline is a comprehensive, end-to-end solution for detecting somatic single nucleotide variants (SNVs) and insertions/deletions (indels) from paired tumor-normal FASTQ files. The pipeline is designed to run on DNAnexus and provides a RESTful API wrapper for non-command line users.

## Architecture

### Components

1. **DNAnexus Workflow**: Core pipeline execution using WDL workflows
2. **API Wrapper**: FastAPI-based REST API for job submission and monitoring
3. **Configuration Management**: YAML-based pipeline configuration
4. **Job Management**: Job tracking, monitoring, and status management
5. **Docker Containerization**: Reproducible tool environments
6. **Monitoring & Metrics**: Prometheus/Grafana integration

### Data Flow

```
FASTQ Files → Quality Control → Trimming → Alignment → 
Duplicate Marking → BQSR → Variant Calling → Filtering → 
Validation → Annotation → Results
```

## Pipeline Steps

### 1. Quality Control (FASTQC)
- **Purpose**: Assess raw data quality
- **Input**: Paired FASTQ files
- **Output**: HTML reports, quality metrics
- **Tools**: FastQC

### 2. Adapter Trimming (Trim Galore)
- **Purpose**: Remove adapters and low-quality bases
- **Input**: Raw FASTQ files
- **Output**: Cleaned FASTQ files
- **Tools**: Trim Galore + Cutadapt

### 3. Alignment (BWA MEM)
- **Purpose**: Map reads to reference genome
- **Input**: Cleaned FASTQ files
- **Output**: BAM files
- **Tools**: BWA MEM

### 4. SAMtools Processing
- **Purpose**: Sort, index, and generate statistics
- **Input**: BAM files
- **Output**: Sorted BAM files, statistics
- **Tools**: SAMtools

### 5. Duplicate Marking (GATK)
- **Purpose**: Identify and mark duplicate reads
- **Input**: Sorted BAM files
- **Output**: Deduplicated BAM files
- **Tools**: GATK MarkDuplicates

### 6. Base Quality Recalibration (GATK)
- **Purpose**: Correct systematic errors in base quality scores
- **Input**: Deduplicated BAM files
- **Output**: Recalibrated BAM files
- **Tools**: GATK BaseRecalibrator + ApplyBQSR

### 7. Variant Calling (GATK Mutect2)
- **Purpose**: Detect somatic variants
- **Input**: Recalibrated BAM files
- **Output**: VCF files
- **Tools**: GATK Mutect2

### 8. Variant Filtering (GATK)
- **Purpose**: Filter low-quality variants
- **Input**: Raw VCF files
- **Output**: Filtered VCF files
- **Tools**: GATK FilterMutectCalls

### 9. Cross-Caller Validation (Strelka2)
- **Purpose**: Validate variants with independent caller
- **Input**: Recalibrated BAM files
- **Output**: VCF files
- **Tools**: Strelka2

### 10. Variant Annotation (VEP)
- **Purpose**: Annotate variants with biological information
- **Input**: Filtered VCF files
- **Output**: Annotated VCF files
- **Tools**: VEP

## Installation

### Prerequisites

- Docker and Docker Compose
- DNAnexus account and CLI tools
- Python 3.8+
- 8GB+ RAM, 4+ CPU cores

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd SNVs-and-indels_API
   ```

2. **Deploy the pipeline**:
   ```bash
   chmod +x scripts/deploy.sh
   ./scripts/deploy.sh deploy
   ```

3. **Access the API**:
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Metrics: http://localhost:9090

### Manual Installation

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Build Docker image**:
   ```bash
   cd docker
   docker build -t somatic-variant-pipeline .
   cd ..
   ```

3. **Start services**:
   ```bash
   cd docker
   docker-compose up -d
   cd ..
   ```

## Configuration

### Pipeline Configuration

The pipeline configuration is stored in `config/pipeline_config.yaml`:

```yaml
pipeline:
  name: "somatic_variant_detection"
  version: "1.0.0"

reference:
  genome: "GRCh38"
  fasta: "path/to/reference.fasta"

known_variants:
  dbsnp: ["path/to/dbsnp.vcf.gz"]
  gnomad: ["path/to/gnomad.vcf.gz"]
  panel_of_normals: ["path/to/pon.vcf.gz"]

resources:
  default_memory: "32G"
  default_cpu: 8
  default_disk: "100G"
```

### Environment Variables

- `DNANEXUS_CONFIG`: Path to DNAnexus configuration
- `LOG_LEVEL`: Logging level (INFO, DEBUG, ERROR)
- `METRICS_ENABLED`: Enable metrics collection
- `TRACING_ENABLED`: Enable distributed tracing

## API Usage

### Authentication

The API currently supports basic authentication. In production, implement proper authentication (OAuth2, JWT, etc.).

### Endpoints

#### Submit Pipeline Job

```bash
POST /pipeline/submit
Content-Type: application/json

{
  "sample_name": "sample_001",
  "tumor_sample_id": "tumor_001",
  "normal_sample_id": "normal_001",
  "tumor_fastq_r1": ["dx://project:file1.fastq.gz"],
  "tumor_fastq_r2": ["dx://project:file2.fastq.gz"],
  "normal_fastq_r1": ["dx://project:file3.fastq.gz"],
  "normal_fastq_r2": ["dx://project:file4.fastq.gz"],
  "reference_fasta": "dx://project:reference.fasta"
}
```

#### Check Job Status

```bash
GET /jobs/{job_id}
```

#### List All Jobs

```bash
GET /jobs?status=running&limit=10&offset=0
```

#### Get Job Results

```bash
GET /jobs/{job_id}/results
```

#### Upload Files

```bash
POST /upload
Content-Type: multipart/form-data

files: [file1.fastq.gz, file2.fastq.gz]
sample_name: sample_001
```

### Python Client Example

```python
import requests

# Submit pipeline job
response = requests.post(
    "http://localhost:8000/pipeline/submit",
    json={
        "sample_name": "sample_001",
        "tumor_sample_id": "tumor_001",
        "normal_sample_id": "normal_001",
        "tumor_fastq_r1": ["dx://project:file1.fastq.gz"],
        "tumor_fastq_r2": ["dx://project:file2.fastq.gz"],
        "normal_fastq_r1": ["dx://project:file3.fastq.gz"],
        "normal_fastq_r2": ["dx://project:file4.fastq.gz"],
        "reference_fasta": "dx://project:reference.fasta"
    }
)

job_id = response.json()["job_id"]

# Monitor job status
while True:
    status_response = requests.get(f"http://localhost:8000/jobs/{job_id}")
    status = status_response.json()["status"]
    
    if status in ["completed", "failed", "cancelled"]:
        break
    
    time.sleep(30)

# Get results
results = requests.get(f"http://localhost:8000/jobs/{job_id}/results")
print(results.json())
```

## DNAnexus Integration

### Workflow Structure

The pipeline is implemented as a WDL workflow with individual tasks for each step:

- `workflows/somatic_variant_detection.wdl`: Main workflow
- `workflows/tasks/*.wdl`: Individual task definitions

### Running on DNAnexus

1. **Authenticate with DNAnexus**:
   ```bash
   dx login
   ```

2. **Select project**:
   ```bash
   dx select <project-name>
   ```

3. **Upload input files**:
   ```bash
   dx upload <fastq-file> --path <project-path>
   ```

4. **Submit workflow**:
   ```bash
   dx workflow run <workflow-id> --input-json inputs.json
   ```

### Input File Requirements

- **FASTQ files**: Paired-end, gzipped
- **Reference genome**: FASTA format with index files
- **Known variants**: VCF format, gzipped and indexed

## Monitoring and Metrics

### Prometheus Metrics

The pipeline exposes metrics at `/metrics`:

- `pipeline_jobs_total`: Total number of jobs
- `pipeline_jobs_running`: Currently running jobs
- `pipeline_job_duration_seconds`: Job execution time
- `pipeline_errors_total`: Total errors

### Grafana Dashboards

Pre-configured dashboards for:
- Pipeline performance
- Job success rates
- Resource utilization
- Error tracking

### Logging

Structured logging with:
- JSON format
- Timestamp and correlation IDs
- Log levels (INFO, DEBUG, ERROR)
- Context information

## Performance Optimization

### Resource Allocation

- **CPU**: 8-32 cores depending on data size
- **Memory**: 32-128GB for large datasets
- **Disk**: 100GB+ for temporary files

### Parallelization

- **Task-level**: Independent tasks run in parallel
- **Sample-level**: Multiple samples processed simultaneously
- **Tool-level**: Multi-threaded tools (BWA, GATK, VEP)

### Caching

- **Reference files**: Cached in DNAnexus
- **Known variants**: Shared across jobs
- **Intermediate results**: Stored for debugging

## Troubleshooting

### Common Issues

1. **DNAnexus Authentication**:
   ```bash
   dx login
   dx whoami
   ```

2. **Docker Issues**:
   ```bash
   docker system prune
   docker-compose down -v
   docker-compose up -d
   ```

3. **Resource Limits**:
   - Check Docker memory limits
   - Verify system resources
   - Adjust pipeline configuration

### Debug Mode

Enable debug logging:

```bash
export LOG_LEVEL=DEBUG
docker-compose restart somatic-variant-api
```

### Health Checks

```bash
curl http://localhost:8000/health
```

## Development

### Project Structure

```
SNVs-and-indels_API/
├── api/                    # FastAPI application
├── pipeline/              # Pipeline logic
├── workflows/             # WDL workflows
├── docker/                # Docker configuration
├── config/                # Configuration files
├── scripts/               # Utility scripts
├── docs/                  # Documentation
└── tests/                 # Test suite
```

### Adding New Tools

1. **Create WDL task** in `workflows/tasks/`
2. **Update main workflow** in `workflows/somatic_variant_detection.wdl`
3. **Add Docker installation** in `docker/Dockerfile`
4. **Update configuration** in `config/pipeline_config.yaml`

### Testing

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=pipeline tests/

# Run specific test
pytest tests/test_api.py::test_submit_pipeline
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

### Code Style

- Use Black for Python formatting
- Follow PEP 8 guidelines
- Add type hints
- Include docstrings

## License

[Add your license information here]

## Support

- **Issues**: GitHub Issues
- **Documentation**: This document
- **Email**: [your-email@domain.com]

## Changelog

### Version 1.0.0
- Initial release
- Complete somatic variant detection pipeline
- DNAnexus integration
- REST API wrapper
- Docker containerization
- Monitoring and metrics
