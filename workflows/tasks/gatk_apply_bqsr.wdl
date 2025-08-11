task GATKApplyBQSR {
  input {
    File bam
    File recal_table
    String sample_name
    File reference_fasta
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }
  
  command {
    # Create output directory
    mkdir -p applybqsr_output
    
    # Set GATK memory
    export _JAVA_OPTIONS="-Xmx${memory_gb}g"
    
    # Run GATK ApplyBQSR
    gatk ApplyBQSR \
      --java-options "-Xmx${memory_gb}g" \
      --input ${bam} \
      --bqsr-recal-file ${recal_table} \
      --reference ${reference_fasta} \
      --output applybqsr_output/${sample_name}.recal.bam \
      --create-index true \
      --tmp-dir /tmp
    
    # Create summary file
    echo "Sample: ${sample_name}" > applybqsr_summary.txt
    echo "Input BAM: ${basename(bam)}" >> applybqsr_summary.txt
    echo "Recalibration table: ${basename(recal_table)}" >> applybqsr_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> applybqsr_summary.txt
    echo "Output BAM: ${sample_name}.recal.bam" >> applybqsr_summary.txt
    echo "Output directory: applybqsr_output/" >> applybqsr_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File recal_bam = "applybqsr_output/${sample_name}.recal.bam"
    File recal_bam_index = "applybqsr_output/${sample_name}.recal.bam.bai"
    File summary = "applybqsr_summary.txt"
  }
}
