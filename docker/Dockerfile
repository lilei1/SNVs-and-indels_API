# Somatic Variant Detection Pipeline Docker Image
# Based on Ubuntu 20.04 with all required bioinformatics tools

FROM ubuntu:20.04

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    git \
    build-essential \
    zlib1g-dev \
    libncurses5-dev \
    libbz2-dev \
    liblzma-dev \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    libgsl-dev \
    libhdf5-dev \
    libblas-dev \
    liblapack-dev \
    libffi-dev \
    libreadline-dev \
    libsqlite3-dev \
    libgdbm-dev \
    libbz2-dev \
    libexpat1-dev \
    libncursesw5-dev \
    libffi-dev \
    libssl-dev \
    libgdbm-compat-dev \
    liblzma-dev \
    libtk8.6 \
    libgdm-dev \
    libdb4o-cil-dev \
    libpcap-dev \
    libgtk2.0-dev \
    libatlas-base-dev \
    gfortran \
    python3 \
    python3-pip \
    python3-dev \
    python3-setuptools \
    python3-wheel \
    python3-venv \
    openjdk-11-jdk \
    ant \
    maven \
    gradle \
    cmake \
    pkg-config \
    autoconf \
    automake \
    libtool \
    bzip2 \
    unzip \
    zip \
    gzip \
    tar \
    xz-utils \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Set Java environment
ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
ENV PATH=$JAVA_HOME/bin:$PATH

# Install Python packages
RUN pip3 install --no-cache-dir \
    numpy \
    pandas \
    scipy \
    matplotlib \
    seaborn \
    jupyter \
    ipython \
    cython \
    pysam \
    cyvcf2 \
    pyyaml \
    requests \
    biopython \
    scikit-learn \
    scikit-bio \
    networkx \
    plotly \
    dash \
    flask \
    fastapi \
    uvicorn \
    pydantic \
    structlog \
    prometheus-client

# Install BWA
RUN cd /tmp && \
    wget https://github.com/lh3/bwa/releases/download/v0.7.17/bwa-0.7.17.tar.bz2 && \
    tar -xjf bwa-0.7.17.tar.bz2 && \
    cd bwa-0.7.17 && \
    make && \
    cp bwa /usr/local/bin/ && \
    cd / && rm -rf /tmp/bwa-0.7.17*

# Install SAMtools
RUN cd /tmp && \
    wget https://github.com/samtools/samtools/releases/download/1.16.1/samtools-1.16.1.tar.bz2 && \
    tar -xjf samtools-1.16.1.tar.bz2 && \
    cd samtools-1.16.1 && \
    ./configure --prefix=/usr/local && \
    make && \
    make install && \
    cd / && rm -rf /tmp/samtools-1.16.1*

# Install HTSlib
RUN cd /tmp && \
    wget https://github.com/samtools/htslib/releases/download/1.16.1/htslib-1.16.1.tar.bz2 && \
    tar -xjf htslib-1.16.1.tar.bz2 && \
    cd htslib-1.16.1 && \
    ./configure --prefix=/usr/local && \
    make && \
    make install && \
    cd / && rm -rf /tmp/htslib-1.16.1*

# Install BCFtools
RUN cd /tmp && \
    wget https://github.com/samtools/bcftools/releases/download/1.16.1/bcftools-1.16.1.tar.bz2 && \
    tar -xjf bcftools-1.16.1.tar.bz2 && \
    cd bcftools-1.16.1 && \
    ./configure --prefix=/usr/local && \
    make && \
    make install && \
    cd / && rm -rf /tmp/bcftools-1.16.1*

# Install GATK
RUN cd /tmp && \
    wget https://github.com/broadinstitute/gatk/releases/download/4.2.6.1/gatk-4.2.6.1.zip && \
    unzip gatk-4.2.6.1.zip && \
    mv gatk-4.2.6.1 /opt/gatk && \
    ln -s /opt/gatk/gatk /usr/local/bin/gatk && \
    cd / && rm -rf /tmp/gatk-4.2.6.1*

# Install FastQC
RUN cd /tmp && \
    wget https://www.bioinformatics.babraham.ac.uk/projects/fastqc/fastqc_v0.11.9.zip && \
    unzip fastqc_v0.11.9.zip && \
    chmod +x FastQC/fastqc && \
    mv FastQC /opt/fastqc && \
    ln -s /opt/fastqc/fastqc /usr/local/bin/fastqc && \
    cd / && rm -rf /tmp/fastqc_v0.11.9*

# Install Trim Galore
RUN cd /tmp && \
    wget https://github.com/FelixKrueger/TrimGalore/archive/0.6.7.tar.gz && \
    tar -xzf 0.6.7.tar.gz && \
    mv TrimGalore-0.6.7 /opt/trimgalore && \
    ln -s /opt/trimgalore/trim_galore /usr/local/bin/trim_galore && \
    cd / && rm -rf /tmp/TrimGalore-0.6.7*

# Install Cutadapt (dependency for Trim Galore)
RUN pip3 install --no-cache-dir cutadapt

# Install Strelka2
RUN cd /tmp && \
    wget https://github.com/Illumina/strelka/releases/download/v2.9.10/strelka-2.9.10.centos6_x86_64.tar.bz2 && \
    tar -xjf strelka-2.9.10.centos6_x86_64.tar.bz2 && \
    mv strelka-2.9.10.centos6_x86_64 /opt/strelka2 && \
    ln -s /opt/strelka2/bin/configureStrelkaSomaticWorkflow.py /usr/local/bin/configureStrelkaSomaticWorkflow.py && \
    ln -s /opt/strelka2/bin/runWorkflow.py /usr/local/bin/runWorkflow.py && \
    cd / && rm -rf /tmp/strelka-2.9.10*

# Install VEP
RUN cd /tmp && \
    wget https://github.com/Ensembl/ensembl-vep/releases/download/release-104.0/vep_linux_x86_64.tar.gz && \
    tar -xzf vep_linux_x86_64.tar.gz && \
    mv vep /opt/vep && \
    ln -s /opt/vep/vep /usr/local/bin/vep && \
    cd / && rm -rf /tmp/vep_linux_x86_64*

# Install tabix
RUN cd /tmp && \
    wget https://github.com/samtools/htslib/releases/download/1.16.1/htslib-1.16.1.tar.bz2 && \
    tar -xjf htslib-1.16.1.tar.bz2 && \
    cd htslib-1.16.1 && \
    ./configure --prefix=/usr/local && \
    make && \
    make install && \
    cd / && rm -rf /tmp/htslib-1.16.1*

# Install DNAnexus CLI
RUN cd /tmp && \
    wget https://wiki.dnanexus.com/images/files/dx-toolkit-v0.325.1-ubuntu-16.04-amd64.tar.gz && \
    tar -xzf dx-toolkit-v0.325.1-ubuntu-16.04-amd64.tar.gz && \
    mv dx-toolkit /opt/dx-toolkit && \
    ln -s /opt/dx-toolkit/bin/dx /usr/local/bin/dx && \
    cd / && rm -rf /tmp/dx-toolkit*

# Set environment variables for tools
ENV PATH="/opt/gatk:/opt/fastqc:/opt/trimgalore:/opt/strelka2/bin:/opt/vep:/opt/dx-toolkit/bin:$PATH"
ENV PERL5LIB="/opt/vep:$PERL5LIB"

# Create working directory
WORKDIR /workspace

# Create directories for data
RUN mkdir -p /workspace/input /workspace/output /workspace/reference /workspace/tmp

# Set default command
CMD ["/bin/bash"]

# Metadata
LABEL maintainer="Somatic Variant Detection Pipeline Team"
LABEL version="1.0.0"
LABEL description="Docker image for somatic variant detection pipeline with all required bioinformatics tools"
LABEL tools="bwa,samtools,gatk,fastqc,trimgalore,strelka2,vep,dnanexus"
