# Scalable Audio Converter

A robust, highly scalable Python application for converting audio files (e.g., OGG, WAV, M4A) to MP3 using FFmpeg and concurrent processing. It leverages all your CPU cores to drastically reduce conversion times for large batches of files.

## Prerequisites

1. **Python 3.7+**: Make sure Python is installed.
2. **FFmpeg**: You must have FFmpeg installed and added to your system's PATH. 
   - [Download FFmpeg here](https://ffmpeg.org/download.html).

## Features

- Converts multiple audio files concurrently.
- Uses `concurrent.futures` to maximize CPU usage.
- Automatically handles folder creation.
- Simple Command Line Interface (CLI).
- Scalable to any number of files and formats supported by FFmpeg.

## Usage

### Graphical Interface (GUI)
Simply run the GUI version to open a user-friendly window:
```sh
python gui.py
```
From there, you can select the input/output folders visually, select your desired format, and watch the progress bar!

### Command Line Interface (CLI)
```sh
python converter.py -i <input_dir> -o <output_dir> [-f <format>] [-w <workers>]
```

### Arguments:

- `-i`, `--input_dir`: (Required) Path to the directory containing files to convert.
- `-o`, `--output_dir`: (Required) Path to the directory where converted files will be saved.
- `-f`, `--format`: (Optional) The output audio format. Default is `mp3` if omitted.
- `-w`, `--workers`: (Optional) The number of parallel workers. Default is the number of your CPU cores.

### Example

Convert all `ogg` (and other supported audios) in the `C:\audios_in` directory to `mp3` in the `C:\audios_out` directory:

```sh
python converter.py -i "C:\audios_in" -o "C:\audios_out" -f mp3
```
