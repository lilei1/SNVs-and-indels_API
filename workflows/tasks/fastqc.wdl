task FastQC {
  input {
    Array[File] fastq_r1
    Array[File] fastq_r2
    String sample_name
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }
  
  command {
    # Create output directory
    mkdir -p fastqc_output
    
    # Run FASTQC on R1 files
    fastqc \
      --threads ${cpu} \
      --outdir fastqc_output \
      --format fastq \
      ${sep=" " fastq_r1}
    
    # Run FASTQC on R2 files
    fastqc \
      --threads ${cpu} \
      --outdir fastqc_output \
      --format fastq \
      ${sep=" " fastq_r2}
    
    # Create a combined report
    echo "Sample: ${sample_name}" > fastqc_summary.txt
    echo "R1 files: ${sep=", " fastq_r1}" >> fastqc_summary.txt
    echo "R2 files: ${sep=", " fastq_r2}" >> fastqc_summary.txt
    echo "Reports generated in fastqc_output/" >> fastqc_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    Array[File] fastqc_reports = glob("fastqc_output/*.html")
    Array[File] fastqc_data = glob("fastqc_output/*_fastqc.zip")
    File summary = "fastqc_summary.txt"
  }
}
