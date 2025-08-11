# Somatic SNVs and Indels Detection Pipeline

A comprehensive end-to-end pipeline for detecting somatic single nucleotide variants (SNVs) and insertions/deletions (indels) from paired tumor-normal FASTQ files.

## Overview

This pipeline implements a robust workflow for somatic variant detection using industry-standard tools and best practices. It's designed to run on DNAnexus and provides an API wrapper for non-command line users.

## Pipeline Steps

1. **Quality Control & Adapter Trimming**: FASTQC and Trim Galore for paired-end raw data
2. **Alignment**: BWA MEM alignment with SAMtools indexing
3. **Duplicate Marking**: GATK MarkDuplicates
4. **Base Quality Recalibration**: Using known SNPs from dbSNP, gnomAD, and panel of normals
5. **Variant Calling**: GATK Mutect2 for somatic variant detection
6. **Variant Filtering**: GATK FilterMutectCalls
7. **Cross-Caller Validation**: Strelka2 for validation
8. **Variant Annotation**: VEP (Variant Effect Predictor)

## Architecture

- **DNAnexus Workflow**: Main pipeline execution
- **API Wrapper**: RESTful API for non-command line users
- **Docker Containers**: Tool containerization for reproducibility
- **Configuration Management**: YAML-based pipeline configuration
- **Monitoring & Logging**: Comprehensive logging and progress tracking

## Requirements

- DNAnexus account and CLI tools
- Docker
- Python 3.8+
- Reference genome files (GRCh38/hg38 recommended)

## Quick Start

1. Clone this repository
2. Install dependencies: `pip install -r requirements.txt`
3. Configure pipeline parameters in `config/pipeline_config.yaml`
4. Run the API: `python api/main.py`
5. Submit jobs via the API endpoints

## Documentation

- [Pipeline Configuration](docs/configuration.md)
- [API Reference](docs/api_reference.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Performance Optimization](docs/performance.md)
