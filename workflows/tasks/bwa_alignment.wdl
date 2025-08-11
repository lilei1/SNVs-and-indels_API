task BWAAlignment {
  input {
    Array[File] fastq_r1
    Array[File] fastq_r2
    String sample_name
    File reference_fasta
    File reference_fasta_index
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }
  
  command {
    # Create output directory
    mkdir -p alignment_output
    
    # Run BWA MEM alignment
    bwa mem \
      -t ${cpu} \
      -R "@RG\\tID:${sample_name}\\tSM:${sample_name}\\tPL:ILLUMINA\\tLB:${sample_name}" \
      ${reference_fasta} \
      ${sep=" " fastq_r1} \
      ${sep=" " fastq_r2} \
      | samtools view -bS - \
      | samtools sort -@ ${cpu} -m 2G -o alignment_output/${sample_name}.sorted.bam -
    
    # Index the sorted BAM file
    samtools index alignment_output/${sample_name}.sorted.bam
    
    # Create alignment statistics
    samtools flagstat alignment_output/${sample_name}.sorted.bam > alignment_output/${sample_name}.flagstat
    
    # Create summary file
    echo "Sample: ${sample_name}" > alignment_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> alignment_summary.txt
    echo "R1 files: ${sep=", " fastq_r1}" >> alignment_summary.txt
    echo "R2 files: ${sep=", " fastq_r2}" >> alignment_summary.txt
    echo "Output BAM: ${sample_name}.sorted.bam" >> alignment_summary.txt
    echo "Output directory: alignment_output/" >> alignment_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File bam = "alignment_output/${sample_name}.sorted.bam"
    File bam_index = "alignment_output/${sample_name}.sorted.bam.bai"
    File flagstat = "alignment_output/${sample_name}.flagstat"
    File summary = "alignment_summary.txt"
  }
}
