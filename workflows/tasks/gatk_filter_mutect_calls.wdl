task GATKFilterMutectCalls {
  input {
    File vcf
    String sample_name
    File reference_fasta
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    Int min_median_base_quality = 20
    Int min_median_fragment_length = 0
    Int min_median_mapping_quality = 30
  }
  
  command {
    # Create output directory
    mkdir -p filter_mutect_calls_output
    
    # Set GATK memory
    export _JAVA_OPTIONS="-Xmx${memory_gb}g"
    
    # Run GATK FilterMutectCalls
    gatk FilterMutectCalls \
      --java-options "-Xmx${memory_gb}g" \
      --reference ${reference_fasta} \
      --variant ${vcf} \
      --output filter_mutect_calls_output/${sample_name}.filtered.vcf.gz \
      --min-median-base-quality ${min_median_base_quality} \
      --min-median-fragment-length ${min_median_fragment_length} \
      --min-median-mapping-quality ${min_median_mapping_quality} \
      --tmp-dir /tmp
    
    # Index the filtered VCF file
    gatk IndexFeatureFile \
      --java-options "-Xmx${memory_gb}g" \
      --input filter_mutect_calls_output/${sample_name}.filtered.vcf.gz \
      --tmp-dir /tmp
    
    # Create summary file
    echo "Sample: ${sample_name}" > filter_mutect_calls_summary.txt
    echo "Input VCF: ${basename(vcf)}" >> filter_mutect_calls_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> filter_mutect_calls_summary.txt
    echo "Output VCF: ${sample_name}.filtered.vcf.gz" >> filter_mutect_calls_summary.txt
    echo "Min median base quality: ${min_median_base_quality}" >> filter_mutect_calls_summary.txt
    echo "Min median fragment length: ${min_median_fragment_length}" >> filter_mutect_calls_summary.txt
    echo "Min median mapping quality: ${min_median_mapping_quality}" >> filter_mutect_calls_summary.txt
    echo "Output directory: filter_mutect_calls_output/" >> filter_mutect_calls_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File filtered_vcf = "filter_mutect_calls_output/${sample_name}.filtered.vcf.gz"
    File filtered_vcf_index = "filter_mutect_calls_output/${sample_name}.filtered.vcf.gz.tbi"
    File summary = "filter_mutect_calls_summary.txt"
  }
}
