task TrimGalore {
  input {
    Array[File] fastq_r1
    Array[File] fastq_r2
    String sample_name
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    Int quality = 20
    Int length = 20
    String adapter = "AGATCGGAAGAGC"
    Boolean paired = true
  }
  
  command {
    # Create output directory
    mkdir -p trimmed_fastq
    
    # Run Trim Galore on paired-end data
    trim_galore \
      --paired \
      --quality ${quality} \
      --length ${length} \
      --adapter ${adapter} \
      --adapter2 ${adapter} \
      --cores ${cpu} \
      --output_dir trimmed_fastq \
      --basename ${sample_name} \
      ${sep=" " fastq_r1} \
      ${sep=" " fastq_r2}
    
    # Create summary file
    echo "Sample: ${sample_name}" > trim_summary.txt
    echo "Quality threshold: ${quality}" >> trim_summary.txt
    echo "Minimum length: ${length}" >> trim_summary.txt
    echo "Adapter: ${adapter}" >> trim_summary.txt
    echo "Paired-end: ${paired}" >> trim_summary.txt
    echo "Output directory: trimmed_fastq/" >> trim_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    Array[File] trimmed_r1 = glob("trimmed_fastq/*_val_1.fq.gz")
    Array[File] trimmed_r2 = glob("trimmed_fastq/*_val_2.fq.gz")
    Array[File] trim_reports = glob("trimmed_fastq/*.txt")
    File summary = "trim_summary.txt"
  }
}
