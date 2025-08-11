task GATKBaseRecalibrator {
  input {
    File bam
    String sample_name
    File reference_fasta
    File reference_dict
    Array[File] known_variants
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }
  
  command {
    # Create output directory
    mkdir -p baserecalibrator_output
    
    # Set GATK memory
    export _JAVA_OPTIONS="-Xmx${memory_gb}g"
    
    # Build known sites string
    known_sites_args=""
    for variant_file in ${sep=" " known_variants}; do
      known_sites_args="$known_sites_args --known-sites $variant_file"
    done
    
    # Run GATK BaseRecalibrator
    gatk BaseRecalibrator \
      --java-options "-Xmx${memory_gb}g" \
      --input ${bam} \
      --reference ${reference_fasta} \
      --output baserecalibrator_output/${sample_name}.recal.table \
      --tmp-dir /tmp \
      $known_sites_args
    
    # Create summary file
    echo "Sample: ${sample_name}" > baserecalibrator_summary.txt
    echo "Input BAM: ${basename(bam)}" >> baserecalibrator_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> baserecalibrator_summary.txt
    echo "Output recal table: ${sample_name}.recal.table" >> baserecalibrator_summary.txt
    echo "Known variants used:" >> baserecalibrator_summary.txt
    for variant_file in ${sep=" " known_variants}; do
      echo "  - ${basename(variant_file)}" >> baserecalibrator_summary.txt
    done
    echo "Output directory: baserecalibrator_output/" >> baserecalibrator_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File recal_table = "baserecalibrator_output/${sample_name}.recal.table"
    File summary = "baserecalibrator_summary.txt"
  }
}
