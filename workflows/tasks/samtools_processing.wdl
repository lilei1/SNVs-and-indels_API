task SamtoolsProcessing {
  input {
    File bam
    String sample_name
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }
  
  command {
    # Create output directory
    mkdir -p samtools_output
    
    # Copy input BAM to output directory
    cp ${bam} samtools_output/${sample_name}.sorted.bam
    
    # Create index if it doesn't exist
    if [ ! -f "${bam}.bai" ]; then
      samtools index ${bam}
    fi
    cp ${bam}.bai samtools_output/${sample_name}.sorted.bam.bai
    
    # Generate additional statistics
    samtools depth samtools_output/${sample_name}.sorted.bam > samtools_output/${sample_name}.depth
    
    # Coverage statistics
    samtools coverage samtools_output/${sample_name}.sorted.bam > samtools_output/${sample_name}.coverage
    
    # Insert size distribution
    samtools stats samtools_output/${sample_name}.sorted.bam > samtools_output/${sample_name}.stats
    
    # Create summary file
    echo "Sample: ${sample_name}" > samtools_summary.txt
    echo "Input BAM: ${basename(bam)}" >> samtools_summary.txt
    echo "Output directory: samtools_output/" >> samtools_summary.txt
    echo "Files generated:" >> samtools_summary.txt
    echo "  - ${sample_name}.sorted.bam" >> samtools_summary.txt
    echo "  - ${sample_name}.sorted.bam.bai" >> samtools_summary.txt
    echo "  - ${sample_name}.depth" >> samtools_summary.txt
    echo "  - ${sample_name}.coverage" >> samtools_summary.txt
    echo "  - ${sample_name}.stats" >> samtools_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File sorted_bam = "samtools_output/${sample_name}.sorted.bam"
    File sorted_bam_index = "samtools_output/${sample_name}.sorted.bam.bai"
    File depth = "samtools_output/${sample_name}.depth"
    File coverage = "samtools_output/${sample_name}.coverage"
    File stats = "samtools_output/${sample_name}.stats"
    File summary = "samtools_summary.txt"
  }
}
