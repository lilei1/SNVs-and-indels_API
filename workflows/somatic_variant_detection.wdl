version 1.0

workflow SomaticVariantDetection {
  input {
    # Sample information
    String sample_name
    String tumor_sample_id
    String normal_sample_id
    
    # Input files
    Array[File] tumor_fastq_r1
    Array[File] tumor_fastq_r2
    Array[File] normal_fastq_r1
    Array[File] normal_fastq_r2
    
    # Reference files
    File reference_fasta
    File reference_fasta_index
    File reference_dict
    
    # Known variant databases
    Array[File] known_variants_dbsnp
    Array[File] known_variants_gnomad
    Array[File] panel_of_normals
    
    # Configuration
    String docker_image = "broadinstitute/genomics:latest"
    Int cpu = 8
    Int memory_gb = 32
    Int disk_gb = 100
  }
  
  # Step 1: Quality Control with FASTQC
  call FastQC {
    input:
      fastq_r1 = tumor_fastq_r1,
      fastq_r2 = tumor_fastq_r2,
      sample_name = tumor_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call FastQC {
    input:
      fastq_r1 = normal_fastq_r1,
      fastq_r2 = normal_fastq_r2,
      sample_name = normal_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 2: Adapter Trimming with Trim Galore
  call TrimGalore {
    input:
      fastq_r1 = tumor_fastq_r1,
      fastq_r2 = tumor_fastq_r2,
      sample_name = tumor_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call TrimGalore {
    input:
      fastq_r1 = normal_fastq_r1,
      fastq_r2 = normal_fastq_r2,
      sample_name = normal_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 3: BWA Alignment
  call BWAAlignment {
    input:
      fastq_r1 = TrimGalore.tumor_trimmed_r1,
      fastq_r2 = TrimGalore.tumor_trimmed_r2,
      sample_name = tumor_sample_id,
      reference_fasta = reference_fasta,
      reference_fasta_index = reference_fasta_index,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call BWAAlignment {
    input:
      fastq_r1 = TrimGalore.normal_trimmed_r1,
      fastq_r2 = TrimGalore.normal_trimmed_r2,
      sample_name = normal_sample_id,
      reference_fasta = reference_fasta,
      reference_fasta_index = reference_fasta_index,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 4: SAMtools processing
  call SamtoolsProcessing {
    input:
      bam = BWAAlignment.tumor_bam,
      sample_name = tumor_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call SamtoolsProcessing {
    input:
      bam = BWAAlignment.normal_bam,
      sample_name = normal_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 5: GATK MarkDuplicates
  call GATKMarkDuplicates {
    input:
      bam = SamtoolsProcessing.tumor_sorted_bam,
      sample_name = tumor_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call GATKMarkDuplicates {
    input:
      bam = SamtoolsProcessing.normal_sorted_bam,
      sample_name = normal_sample_id,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 6: Base Quality Recalibration
  call GATKBaseRecalibrator {
    input:
      bam = GATKMarkDuplicates.tumor_dedup_bam,
      sample_name = tumor_sample_id,
      reference_fasta = reference_fasta,
      reference_dict = reference_dict,
      known_variants = flatten([known_variants_dbsnp, known_variants_gnomad, panel_of_normals]),
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call GATKBaseRecalibrator {
    input:
      bam = GATKMarkDuplicates.normal_dedup_bam,
      sample_name = normal_sample_id,
      reference_fasta = reference_fasta,
      reference_dict = reference_dict,
      known_variants = flatten([known_variants_dbsnp, known_variants_gnomad, panel_of_normals]),
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call GATKApplyBQSR {
    input:
      bam = GATKMarkDuplicates.tumor_dedup_bam,
      recal_table = GATKBaseRecalibrator.tumor_recal_table,
      sample_name = tumor_sample_id,
      reference_fasta = reference_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  call GATKApplyBQSR {
    input:
      bam = GATKMarkDuplicates.normal_dedup_bam,
      recal_table = GATKBaseRecalibrator.normal_recal_table,
      sample_name = normal_sample_id,
      reference_fasta = reference_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 7: GATK Mutect2
  call GATKMutect2 {
    input:
      tumor_bam = GATKApplyBQSR.tumor_recal_bam,
      normal_bam = GATKApplyBQSR.normal_recal_bam,
      sample_name = sample_name,
      reference_fasta = reference_fasta,
      reference_dict = reference_dict,
      panel_of_normals = panel_of_normals,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 8: GATK FilterMutectCalls
  call GATKFilterMutectCalls {
    input:
      vcf = GATKMutect2.mutect2_vcf,
      sample_name = sample_name,
      reference_fasta = reference_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 9: Strelka2 validation
  call Strelka2 {
    input:
      tumor_bam = GATKApplyBQSR.tumor_recal_bam,
      normal_bam = GATKApplyBQSR.normal_recal_bam,
      sample_name = sample_name,
      reference_fasta = reference_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Step 10: VEP Annotation
  call VEPAnnotation {
    input:
      vcf = GATKFilterMutectCalls.filtered_vcf,
      sample_name = sample_name,
      reference_fasta = reference_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }
  
  # Output files
  output {
    File tumor_fastqc_report = FastQC.tumor_fastqc_report
    File normal_fastqc_report = FastQC.normal_fastqc_report
    File tumor_trimmed_r1 = TrimGalore.tumor_trimmed_r1
    File tumor_trimmed_r2 = TrimGalore.tumor_trimmed_r2
    File normal_trimmed_r1 = TrimGalore.normal_trimmed_r1
    File normal_trimmed_r2 = TrimGalore.normal_trimmed_r2
    File tumor_bam = BWAAlignment.tumor_bam
    File normal_bam = BWAAlignment.normal_bam
    File tumor_sorted_bam = SamtoolsProcessing.tumor_sorted_bam
    File normal_sorted_bam = SamtoolsProcessing.normal_sorted_bam
    File tumor_dedup_bam = GATKMarkDuplicates.tumor_dedup_bam
    File normal_dedup_bam = GATKMarkDuplicates.normal_dedup_bam
    File tumor_recal_bam = GATKApplyBQSR.tumor_recal_bam
    File normal_recal_bam = GATKApplyBQSR.normal_recal_bam
    File mutect2_vcf = GATKMutect2.mutect2_vcf
    File filtered_vcf = GATKFilterMutectCalls.filtered_vcf
    File strelka2_vcf = Strelka2.strelka2_vcf
    File annotated_vcf = VEPAnnotation.annotated_vcf
  }
}

# Task definitions will be in separate files for clarity
