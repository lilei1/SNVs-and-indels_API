task VEPAnnotation {
  input {
    File vcf
    String sample_name
    File reference_fasta
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
    String cache_dir = "/opt/vep/cache"
    String cache_version = "104"
    String species = "homo_sapiens"
    String assembly = "GRCh38"
  }
  
  command {
    # Create output directory
    mkdir -p vep_output
    
    # Run VEP annotation
    vep \
      --input_file ${vcf} \
      --output_file vep_output/${sample_name}.annotated.vcf \
      --format vcf \
      --species ${species} \
      --assembly ${assembly} \
      --cache \
      --cache_version ${cache_version} \
      --dir_cache ${cache_dir} \
      --offline \
      --force_overwrite \
      --vcf \
      --compress_output gzip \
      --fork ${cpu} \
      --buffer_size 5000 \
      --check_existing \
      --check_alleles \
      --gene_phenotype \
      --regulatory \
      --cell_type \
      --protein \
      --symbol \
      --ccds \
      --uniprot \
      --tsl \
      --appris \
      --mane \
      --canonical \
      --biotype \
      --domains \
      --af \
      --af_1kg \
      --af_esp \
      --af_gnomad \
      --max_af \
      --pubmed \
      --variant_class \
      --sift b \
      --polyphen b \
      --cadd \
      --fathmm \
      --phenotypes \
      --hgvs \
      --numbers \
      --total_length \
      --allele_number \
      --check_frequency \
      --fasta ${reference_fasta}
    
    # Index the annotated VCF file
    tabix -p vcf vep_output/${sample_name}.annotated.vcf.gz
    
    # Create summary file
    echo "Sample: ${sample_name}" > vep_summary.txt
    echo "Input VCF: ${basename(vcf)}" >> vep_summary.txt
    echo "Reference: ${basename(reference_fasta)}" >> vep_summary.txt
    echo "Output VCF: ${sample_name}.annotated.vcf.gz" >> vep_summary.txt
    echo "Species: ${species}" >> vep_summary.txt
    echo "Assembly: ${assembly}" >> vep_summary.txt
    echo "Cache version: ${cache_version}" >> vep_summary.txt
    echo "Cache directory: ${cache_dir}" >> vep_summary.txt
    echo "Output directory: vep_output/" >> vep_summary.txt
    echo "Annotation features:" >> vep_summary.txt
    echo "  - Gene and transcript information" >> vep_summary.txt
    echo "  - Protein effects and predictions" >> vep_summary.txt
    echo "  - Population frequencies" >> vep_summary.txt
    echo "  - Clinical significance" >> vep_summary.txt
    echo "  - Regulatory effects" >> vep_summary.txt
  }
  
  runtime {
    docker: docker_image
    cpu: cpu
    memory: "${memory_gb}G"
    disks: "local-disk ${disk_gb} HDD"
  }
  
  output {
    File annotated_vcf = "vep_output/${sample_name}.annotated.vcf.gz"
    File annotated_vcf_index = "vep_output/${sample_name}.annotated.vcf.gz.tbi"
    File summary = "vep_summary.txt"
  }
}
