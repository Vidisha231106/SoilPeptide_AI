#!/usr/bin/env python3
"""
Compress all .faa files to .faa.gz for efficient storage and processing.
Run this after downloading the 4 alternate datasets.
"""

import gzip
import shutil
from pathlib import Path
import sys

def compress_file(input_path: Path) -> bool:
    """Compress a single file with gzip."""
    if not input_path.exists():
        print(f"✗ {input_path.name} not found, skipping")
        return False
    
    output_path = input_path.with_suffix(input_path.suffix + ".gz")
    
    if output_path.exists():
        print(f"⊘ {output_path.name} already exists, skipping")
        return True
    
    print(f"Compressing {input_path.name}...")
    try:
        with open(input_path, "rb") as f_in, gzip.open(output_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
        
        input_size = input_path.stat().st_size / (1024 * 1024)
        output_size = output_path.stat().st_size / (1024 * 1024)
        ratio = (1 - output_size / input_size) * 100
        
        print(f"  ✓ {output_path.name}")
        print(f"    Original: {input_size:.1f} MB")
        print(f"    Compressed: {output_size:.1f} MB ({ratio:.1f}% reduction)\n")
        return True
    except Exception as e:
        print(f"  ✗ Error compressing {input_path.name}: {e}\n")
        return False

def main():
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    files_to_compress = [
        raw_dir / "ERR11275970_MERGED_FASTQ_CDS.faa",
        raw_dir / "ERR11275973_MERGED_FASTQ_CDS.faa",
        raw_dir / "ERR11275976_MERGED_FASTQ_CDS.faa",
        raw_dir / "ERR11275977_MERGED_FASTQ_CDS.faa",
    ]
    
    print("="*80)
    print("COMPRESSING FASTA FILES")
    print("="*80 + "\n")
    
    succeeded = 0
    for file_path in files_to_compress:
        if compress_file(file_path):
            succeeded += 1
    
    print("="*80)
    print("COMPRESSION COMPLETE")
    print("="*80)
    print(f"Successfully compressed: {succeeded}/{len(files_to_compress)}")
    
    # Verify all compressed files exist
    compressed_files = list(raw_dir.glob("*.faa.gz"))
    if len(compressed_files) >= 4:
        print(f"\n✓ Ready to proceed: Found {len(compressed_files)} .faa.gz files")
        return 0
    else:
        print(f"\n✗ Missing files: Expected 4+ .faa.gz files, found {len(compressed_files)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
