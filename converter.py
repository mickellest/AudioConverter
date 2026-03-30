import argparse
import os
import subprocess
import concurrent.futures
from pathlib import Path

def setup_argparse():
    parser = argparse.ArgumentParser(description="Scalable Audio Converter using FFmpeg.")
    parser.add_argument(
        "-i", "--input_dir", 
        type=str, 
        required=True, 
        help="Input directory containing files to convert"
    )
    parser.add_argument(
        "-o", "--output_dir", 
        type=str, 
        required=True, 
        help="Output directory to save converted files"
    )
    parser.add_argument(
        "-f", "--format", 
        type=str, 
        default="mp3",
        help="Target audio format (e.g., mp3, wav, flac). Default: mp3"
    )
    parser.add_argument(
        "-w", "--workers", 
        type=int, 
        default=os.cpu_count(),
        help=f"Number of parallel workers. Default is {os.cpu_count()} (number of CPUs)"
    )
    return parser.parse_args()

def is_ffmpeg_installed():
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def convert_file(input_file: Path, output_dir: Path, target_format: str) -> bool:
    output_filename = input_file.with_suffix(f'.{target_format}').name
    output_path = output_dir / output_filename
    
    # ffmpeg command to convert audio with high quality (-q:a 0 for vbr in mp3, or just default settings)
    command = [
        "ffmpeg", 
        "-y", # Overwrite output files without asking
        "-i", str(input_file),
        "-vn", # Disable video recording
        "-ar", "44100", # Audio sample rate
        "-ac", "2", # Stereo
        "-b:a", "192k", # Audio bitrate
        str(output_path)
    ]
    
    try:
        # Run ffmpeg, suppressing the output to prevent console clutter
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        print(f"✅ Success: {input_file.name} -> {output_filename}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error converting {input_file.name}: ffmpeg process returned an error.")
        return False
    except Exception as e:
        print(f"❌ Unexpected error converting {input_file.name}: {e}")
        return False

def main():
    args = setup_argparse()
    
    if not is_ffmpeg_installed():
        print("❌ Error: 'ffmpeg' is not installed or not found in the system PATH.")
        print("Please install ffmpeg to use this tool: https://ffmpeg.org/download.html")
        return
        
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    if not input_dir.exists() or not input_dir.is_dir():
        print(f"❌ Error: Input directory '{input_dir}' does not exist or is not a directory.")
        return
        
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Supported input extensions - we can expand this or make it generic
    # For now, we will pick common audio formats including .ogg
    supported_extensions = {".ogg", ".wav", ".flac", ".m4a", ".aac", ".mp3", ".wma"}
    
    files_to_convert = [
        p for p in input_dir.iterdir() 
        if p.is_file() and p.suffix.lower() in supported_extensions
    ]
    
    if not files_to_convert:
        print(f"ℹ️ No supported audio files found in '{input_dir}'.")
        print(f"Supported formats: {', '.join(supported_extensions)}")
        return
        
    print(f"🎵 Found {len(files_to_convert)} files to convert.")
    print(f"🚀 Using {args.workers} parallel workers...")
    
    success_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        # Submit all tasks to the executor
        future_to_file = {
            executor.submit(convert_file, file_path, output_dir, args.format): file_path 
            for file_path in files_to_convert
        }
        
        # Process results as they complete
        for future in concurrent.futures.as_completed(future_to_file):
            file_path = future_to_file[future]
            try:
                result = future.result()
                if result:
                    success_count += 1
            except Exception as exc:
                print(f"❌ {file_path.name} generated an exception: {exc}")

    print("-" * 40)
    print(f"🎉 Conversion Complete! Successfully converted {success_count}/{len(files_to_convert)} files.")

if __name__ == "__main__":
    main()
