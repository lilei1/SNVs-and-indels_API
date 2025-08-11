task GATKMutect2 {
  input {
    File tumor_bam
    File normal_bam
    String sample_name
    File reference_fasta
    File reference_dict
    Array[File] panel_of_normals
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    Int max_alternate_alleles = 6
    Int max_mnp_distance = 1
    Int min_quality_score = 30
  }
  
  command {
    # Create output directory
    mkdir -p mutect2_output
    
    # Set GATK memory
    export _JAVA_OPTIONS="-Xmx${memory_gb}g"
    
    # Build panel of normals string
    pon_args=""
    if [ ${length(panel_of_normals)} -gt 0 ]; then
      for pon_file in ${sep=" " panel_of_normals}; do
        pon_args="$pon_args --panel-of-normals $pon_file"
      done
    fi
    
    # Run GATK Mutect2
    gatk Mutect2 \
      --java-options "-Xmx${memory_gb}g" \
      --reference ${reference_fasta} \
      --input ${tumor_bam} \
      --input ${normal_bam} \
      --tumor-sample ${sample_name}_TUMOR \
      --normal-sample ${sample_name}_NORMAL \
      --output mutect2_output/${sample_name}.mutect2.vcf.gz \
      --f1r2-tar-gz mutect2_output/${sample_name}.f1r2.tar.gz \
      --max-alternate-alleles ${max_alternate_alleles} \
      --max-mnp-distance ${max_mnp_distance} \
      --minimum-quality-score ${min_quality_score} \
      --tmp-dir /tmp \
      $pon_args
    
    # Index the VCF file
    gatk IndexFeatureFile \
      --java-options "-Xmx${memory_gb}g" \
      --input mutect2_output/${sample_name}.mutect2.vcf.gz \
      --tmp-dir /tmp
    
    # Create summary file
    echo "Sample: ${sample_name}" > mutect2_summary.txt
    echo "Tumor BAM: ${basename(tumor_bam)}" >> mutect2_summary.txt
    echo "Normal BAM: ${basename(normal_bam)}" >> mutect2_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> mutect2_summary.txt
    echo "Output VCF: ${sample_name}.mutect2.vcf.gz" >> mutect2_summary.txt
    echo "F1R2 tar.gz: ${sample_name}.f1r2.tar.gz" >> mutect2_summary.txt
    echo "Max alternate alleles: ${max_alternate_alleles}" >> mutect2_summary.txt
    echo "Max MNP distance: ${max_mnp_distance}" >> mutect2_summary.txt
    echo "Min quality score: ${min_quality_score}" >> mutect2_summary.txt
    if [ ${length(panel_of_normals)} -gt 0 ]; then
      echo "Panel of normals used:" >> mutect2_summary.txt
      for pon_file in ${sep=" " panel_of_normals}; do
        echo "  - ${basename(pon_file)}" >> mutect2_summary.txt
      done
    fi
    echo "Output directory: mutect2_output/" >> mutect2_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File mutect2_vcf = "mutect2_output/${sample_name}.mutect2.vcf.gz"
    File mutect2_vcf_index = "mutect2_output/${sample_name}.mutect2.vcf.gz.tbi"
    File f1r2_tar_gz = "mutect2_output/${sample_name}.f1r2.tar.gz"
    File summary = "mutect2_summary.txt"
  }
}
