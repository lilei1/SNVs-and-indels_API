task GATKMarkDuplicates {
  input {
    File bam
    String sample_name
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    Boolean remove_duplicates = false
    Boolean mark_duplicates = true
  }
  
  command {
    # Create output directory
    mkdir -p markduplicates_output
    
    # Set GATK memory
    export _JAVA_OPTIONS="-Xmx${memory_gb}g"
    
    # Run GATK MarkDuplicates
    gatk MarkDuplicates \
      --java-options "-Xmx${memory_gb}g" \
      --input ${bam} \
      --output markduplicates_output/${sample_name}.dedup.bam \
      --metrics markduplicates_output/${sample_name}.dedup.metrics \
      --create-index true \
      --remove-duplicates ${remove_duplicates} \
      --mark-duplicates ${mark_duplicates} \
      --tmp-dir /tmp
    
    # Create summary file
    echo "Sample: ${sample_name}" > markduplicates_summary.txt
    echo "Input BAM: ${basename(bam)}" >> markduplicates_summary.txt
    echo "Output BAM: ${sample_name}.dedup.bam" >> markduplicates_summary.txt
    echo "Metrics file: ${sample_name}.dedup.metrics" >> markduplicates_summary.txt
    echo "Remove duplicates: ${remove_duplicates}" >> markduplicates_summary.txt
    echo "Mark duplicates: ${mark_duplicates}" >> markduplicates_summary.txt
    echo "Output directory: markduplicates_output/" >> markduplicates_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File dedup_bam = "markduplicates_output/${sample_name}.dedup.bam"
    File dedup_bam_index = "markduplicates_output/${sample_name}.dedup.bam.bai"
    File metrics = "markduplicates_output/${sample_name}.dedup.metrics"
    File summary = "markduplicates_summary.txt"
  }
}
