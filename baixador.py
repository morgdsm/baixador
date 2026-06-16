import yt_dlp
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import shutil


def ffmpeg_disponivel():
    return shutil.which("ffmpeg") is not None


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador - YouTube & Instagram")
        self.root.geometry("580x520")
        self.root.resizable(False, False)
        self.pasta = os.path.join(os.path.expanduser("~"), "Downloads")
        self.formato = tk.StringVar(value="mp4")
        self._build()

    def _build(self):
        tk.Label(self.root, text="⬇ Baixador de Vídeos e Áudios",
                 font=("Segoe UI", 15, "bold")).pack(pady=(20, 2))
        tk.Label(self.root, text="YouTube e Instagram • Cole os links abaixo (um por linha)",
                 font=("Segoe UI", 9), fg="gray").pack()

        if not ffmpeg_disponivel():
            tk.Label(self.root,
                     text="⚠ ffmpeg não encontrado: downloads em MP3 e alguns em MP4 podem falhar.",
                     font=("Segoe UI", 9, "bold"), fg="#a15c00").pack(pady=(6, 0))

        frame_fmt = tk.Frame(self.root)
        frame_fmt.pack(pady=10)
        tk.Label(frame_fmt, text="Formato:", font=("Segoe UI", 10)).pack(side="left", padx=(0, 10))
        tk.Radiobutton(frame_fmt, text="🎬  Vídeo (MP4)", variable=self.formato,
                       value="mp4", font=("Segoe UI", 10)).pack(side="left", padx=6)
        tk.Radiobutton(frame_fmt, text="🎵  Só áudio (MP3)", variable=self.formato,
                       value="mp3", font=("Segoe UI", 10)).pack(side="left", padx=6)

        frame_txt = tk.Frame(self.root)
        frame_txt.pack(fill="both", expand=True, padx=16, pady=4)
        scrollbar = tk.Scrollbar(frame_txt)
        scrollbar.pack(side="right", fill="y")
        self.txt = tk.Text(frame_txt, font=("Segoe UI", 10), wrap="word",
                           yscrollcommand=scrollbar.set, height=10)
        self.txt.pack(fill="both", expand=True)
        scrollbar.config(command=self.txt.yview)

        frame_pasta = tk.Frame(self.root)
        frame_pasta.pack(fill="x", padx=16, pady=6)
        tk.Label(frame_pasta, text="Salvar em:", font=("Segoe UI", 10)).pack(side="left")
        self.lbl_pasta = tk.Label(frame_pasta, text=self.pasta,
                                  font=("Segoe UI", 9), fg="gray", anchor="w")
        self.lbl_pasta.pack(side="left", fill="x", expand=True, padx=6)
        tk.Button(frame_pasta, text="Escolher pasta", font=("Segoe UI", 9),
                  command=self._escolher_pasta).pack(side="right")

        self.btn = tk.Button(self.root, text="⬇  Baixar", font=("Segoe UI", 11, "bold"),
                             bg="#1DB954", fg="white", activebackground="#17a349",
                             activeforeground="white", relief="flat", cursor="hand2",
                             command=self._iniciar)
        self.btn.pack(pady=8, ipadx=24, ipady=6)

        self.status = tk.StringVar(value="Aguardando links...")
        tk.Label(self.root, textvariable=self.status,
                 font=("Segoe UI", 9), fg="gray").pack()

        self.barra = ttk.Progressbar(self.root, mode="indeterminate", length=540)
        self.barra.pack(pady=(4, 16))

    def _escolher_pasta(self):
        p = filedialog.askdirectory(initialdir=self.pasta)
        if p:
            self.pasta = p
            self.lbl_pasta.config(text=p)

    def _iniciar(self):
        links = [l.strip() for l in self.txt.get("1.0", "end").splitlines() if l.strip()]
        if not links:
            messagebox.showwarning("Aviso", "Cole pelo menos um link.")
            return
        self.btn.config(state="disabled")
        self.barra.start(10)
        threading.Thread(target=self._baixar, args=(links,), daemon=True).start()

    def _baixar(self, links):
        erros = []
        fmt = self.formato.get()

        if fmt == "mp3":
            opcoes = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(self.pasta, '%(title)s.%(ext)s'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
            }
        else:
            opcoes = {
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                'outtmpl': os.path.join(self.pasta, '%(title)s.%(ext)s'),
                'merge_output_format': 'mp4',
                'quiet': True,
            }

        for i, url in enumerate(links, 1):
            self.root.after(0, self.status.set, f"Baixando {i}/{len(links)}...")
            try:
                with yt_dlp.YoutubeDL(opcoes) as ydl:
                    ydl.download([url])
            except Exception as e:
                erros.append(f"{url}\n  → {e}")

        self.root.after(0, self._finalizar, links, erros, fmt)

    def _finalizar(self, links, erros, fmt):
        self.barra.stop()
        self.btn.config(state="normal")

        if erros:
            self.status.set("Concluído com erros.")
            messagebox.showerror("Erros", "Não foi possível baixar:\n\n" + "\n\n".join(erros))
        else:
            tipo = "MP3" if fmt == "mp3" else "MP4"
            self.status.set(f"✅ {len(links)} arquivo(s) {tipo} salvos em: {self.pasta}")
            messagebox.showinfo("Pronto!", f"{len(links)} arquivo(s) baixado(s) com sucesso!\n\nSalvos em:\n{self.pasta}")

root = tk.Tk()
App(root)
root.mainloop()
