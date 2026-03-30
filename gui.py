import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import threading
import queue
import os
import sys
import concurrent.futures
from pathlib import Path
import subprocess

def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        app_path = os.path.dirname(sys.executable)
    else:
        app_path = os.path.dirname(os.path.abspath(__file__))
    
    local_ffmpeg = os.path.join(app_path, "ffmpeg.exe")
    if os.path.exists(local_ffmpeg):
        return local_ffmpeg
    return "ffmpeg"

def is_ffmpeg_installed():
    try:
        subprocess.run([get_ffmpeg_path(), "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def convert_file_worker(input_file: Path, output_dir: Path, target_format: str, log_queue: queue.Queue) -> bool:
    output_filename = input_file.with_suffix(f'.{target_format}').name
    output_path = output_dir / output_filename
    
    command = [
        get_ffmpeg_path(), 
        "-y",
        "-i", str(input_file),
        "-vn",
        "-ar", "44100",
        "-ac", "2",
        "-b:a", "192k",
        str(output_path)
    ]
    
    try:
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        log_queue.put(("success", f"✅ Éxito: {input_file.name} -> {output_filename}"))
        return True
    except subprocess.CalledProcessError:
        log_queue.put(("error", f"❌ Error convirtiendo {input_file.name}: Fallo en ffmpeg."))
        return False
    except Exception as e:
        log_queue.put(("error", f"❌ Error inesperado con {input_file.name}: {e}"))
        return False

class AudioConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Convertidor de Audio Profesional")
        self.geometry("700x550")
        self.minsize(600, 450)
        self.configure(padx=20, pady=20)
        
        # Styles
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TButton', font=('Segoe UI', 10), padding=6)
        style.configure('TLabel', font=('Segoe UI', 10))
        style.configure('Header.TLabel', font=('Segoe UI', 14, 'bold'))
        
        # Variables
        self.input_dir_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.format_var = tk.StringVar(value="mp3")
        self.workers_var = tk.IntVar(value=os.cpu_count() or 4)
        
        self.log_queue = queue.Queue()
        self.is_converting = False
        
        self.create_widgets()
        self.check_queue()
        
        if not is_ffmpeg_installed():
            messagebox.showerror("Error crítico", "FFmpeg no está instalado o no se encuentra en el PATH del sistema.\n\nPor favor, instala FFmpeg para usar esta herramienta: https://ffmpeg.org/download.html")
            self.convert_btn.config(state=tk.DISABLED)

    def create_widgets(self):
        # Header
        ttk.Label(self, text="Conversión Escalable de Audio", style='Header.TLabel').pack(anchor="w", pady=(0, 15))
        
        # Frame for Directories
        dir_frame = ttk.LabelFrame(self, text=" Directorios ", padding=10)
        dir_frame.pack(fill="x", pady=5)
        
        # Input Dir
        ttk.Label(dir_frame, text="Origen (archivos o carpeta):").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(dir_frame, textvariable=self.input_dir_var, width=40, state="readonly").grid(row=0, column=1, padx=10, pady=5)
        
        btn_frame = ttk.Frame(dir_frame)
        btn_frame.grid(row=0, column=2, pady=5)
        ttk.Button(btn_frame, text="Carpeta...", command=self.browse_input).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Archivos...", command=self.browse_input_files).pack(side="left", padx=2)
        
        # Output Dir
        ttk.Label(dir_frame, text="Carpeta destino:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(dir_frame, textvariable=self.output_dir_var, width=50, state="readonly").grid(row=1, column=1, padx=10, pady=5)
        ttk.Button(dir_frame, text="Buscar...", command=self.browse_output).grid(row=1, column=2, pady=5)
        
        # Frame for Options
        opt_frame = ttk.LabelFrame(self, text=" Opciones de Conversión ", padding=10)
        opt_frame.pack(fill="x", pady=10)
        
        # Format
        ttk.Label(opt_frame, text="Formato de salida:").grid(row=0, column=0, sticky="w", pady=5)
        formats = ["mp3", "wav", "flac", "m4a", "aac", "ogg"]
        ttk.Combobox(opt_frame, textvariable=self.format_var, values=formats, width=15, state="readonly").grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        # Workers
        ttk.Label(opt_frame, text="Hilos paralelos (CPU):").grid(row=0, column=2, sticky="w", padx=(20, 0), pady=5)
        ttk.Spinbox(opt_frame, from_=1, to=32, textvariable=self.workers_var, width=5).grid(row=0, column=3, sticky="w", padx=10, pady=5)
        
        # Convert Button
        self.convert_btn = ttk.Button(self, text="🚀 INICIAR CONVERSIÓN", command=self.start_conversion_thread)
        self.convert_btn.pack(pady=10, fill="x")
        
        # Progress Bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", pady=(0, 10))
        
        # Log Text
        self.log_text = ScrolledText(self, height=10, font=('Consolas', 9), bg="#f5f5f5")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.config(state=tk.DISABLED)

    def browse_input(self):
        directory = filedialog.askdirectory(title="Selecciona la carpeta con audios")
        if directory:
            self.input_dir_var.set(directory)

    def browse_input_files(self):
        files = filedialog.askopenfilenames(
            title="Selecciona los archivos a convertir",
            filetypes=[
                ("Audios soportados", "*.ogg *.wav *.flac *.m4a *.aac *.mp3 *.wma"),
                ("Todos los archivos", "*.*")
            ]
        )
        if files:
            self.input_dir_var.set("|".join(files))

    def browse_output(self):
        directory = filedialog.askdirectory(title="Selecciona la carpeta donde guardar los audios convertidos")
        if directory:
            self.output_dir_var.set(directory)

    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def start_conversion_thread(self):
        if self.is_converting:
            return
            
        input_dir = self.input_dir_var.get()
        output_dir = self.output_dir_var.get()
        
        if not input_dir or not output_dir:
            messagebox.showwarning("Faltan datos", "Por favor, selecciona las carpetas de origen y destino.")
            return
            
        self.is_converting = True
        self.convert_btn.config(state=tk.DISABLED, text="⏳ CONVIRTIENDO...")
        self.progress_var.set(0)
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        threading.Thread(target=self.run_conversion, args=(input_dir, output_dir), daemon=True).start()

    def run_conversion(self, input_dir_str, output_dir_str):
        output_dir = Path(output_dir_str)
        target_format = self.format_var.get()
        workers = self.workers_var.get()
        
        supported_extensions = {".ogg", ".wav", ".flac", ".m4a", ".aac", ".mp3", ".wma"}
        files_to_convert = []
        
        if "|" in input_dir_str or Path(input_dir_str).is_file():
            paths = input_dir_str.split("|")
            files_to_convert = [
                Path(p) for p in paths 
                if Path(p).is_file() and Path(p).suffix.lower() in supported_extensions
            ]
        else:
            input_dir = Path(input_dir_str)
            if input_dir.is_dir():
                files_to_convert = [
                    p for p in input_dir.iterdir() 
                    if p.is_file() and p.suffix.lower() in supported_extensions
                ]
        
        if not files_to_convert:
            self.log_queue.put(("info", f"ℹ️ No se encontraron audios compatibles en la carpeta de origen.\nFormatos soportados: {', '.join(supported_extensions)}"))
            self.log_queue.put(("done", 0))
            return
            
        self.log_queue.put(("info", f"🎵 Encontrados {len(files_to_convert)} audios. Formato de salida: {target_format.upper()}"))
        self.log_queue.put(("info", f"🚀 Usando {workers} hilos para conversión paralela..."))
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        success_count = 0
        total_files = len(files_to_convert)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_file = {
                executor.submit(convert_file_worker, file_path, output_dir, target_format, self.log_queue): file_path 
                for file_path in files_to_convert
            }
            
            completed = 0
            for future in concurrent.futures.as_completed(future_to_file):
                try:
                    if future.result():
                        success_count += 1
                except Exception as exc:
                    self.log_queue.put(("error", f"❌ Excepción inesperada: {exc}"))
                finally:
                    completed += 1
                    self.log_queue.put(("progress", (completed / total_files) * 100))

        self.log_queue.put(("info", "-" * 40))
        self.log_queue.put(("info", f"🎉 ¡Conversión Completada! Convertidos: {success_count}/{total_files}"))
        self.log_queue.put(("done", success_count))

    def check_queue(self):
        while True:
            try:
                msg_type, data = self.log_queue.get_nowait()
                if msg_type in ("info", "success", "error"):
                    self.log(data)
                elif msg_type == "progress":
                    self.progress_var.set(data)
                elif msg_type == "done":
                    self.is_converting = False
                    self.convert_btn.config(state=tk.NORMAL, text="🚀 INICIAR CONVERSIÓN")
                    if data > 0:
                        messagebox.showinfo("Completado", "La conversión ha terminado exitosamente.")
            except queue.Empty:
                break
        
        self.after(100, self.check_queue)

if __name__ == "__main__":
    app = AudioConverterApp()
    app.mainloop()
