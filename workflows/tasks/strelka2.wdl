task Strelka2 {
  input {
    File tumor_bam
    File normal_bam
    String sample_name
    File reference_fasta
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    String config_preset = "default"
    Int max_depth = 1000
    Int max_indel_size = 50
  }
  
  command {
    # Create output directory
    mkdir -p strelka2_output
    
    # Create Strelka2 configuration
    configureStrelkaSomaticWorkflow.py \
      --tumorBam ${tumor_bam} \
      --normalBam ${normal_bam} \
      --referenceFasta ${reference_fasta} \
      --runDir strelka2_output \
      --config ${config_preset} \
      --maxDepth ${max_depth} \
      --maxIndelSize ${max_indel_size}
    
    # Run Strelka2 workflow
    cd strelka2_output
    ./runWorkflow.py \
      --mode local \
      --jobs ${cpu} \
      --memGb ${memory_gb}
    
    # Return to original directory
    cd ..
    
    # Create summary file
    echo "Sample: ${sample_name}" > strelka2_summary.txt
    echo "Tumor BAM: ${basename(tumor_bam)}" >> strelka2_summary.txt
    echo "Normal BAM: ${basename(normal_bam)}" >> strelka2_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> strelka2_summary.txt
    echo "Config preset: ${config_preset}" >> strelka2_summary.txt
    echo "Max depth: ${max_depth}" >> strelka2_summary.txt
    echo "Max indel size: ${max_indel_size}" >> strelka2_summary.txt
    echo "Output directory: strelka2_output/" >> strelka2_summary.txt
    echo "Results:" >> strelka2_summary.txt
    echo "  - SNV VCF: strelka2_output/results/variants/somatic.snvs.vcf.gz" >> strelka2_summary.txt
    echo "  - Indel VCF: strelka2_output/results/variants/somatic.indels.vcf.gz" >> strelka2_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File strelka2_vcf = "strelka2_output/results/variants/somatic.snvs.vcf.gz"
    File strelka2_indel_vcf = "strelka2_output/results/variants/somatic.indels.vcf.gz"
    File summary = "strelka2_summary.txt"
  }
}
