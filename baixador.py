import yt_dlp
from yt_dlp.utils import DownloadCancelled
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import shutil
from urllib.parse import urlparse

DOMINIOS_SUPORTADOS = ("youtube.com", "youtu.be", "instagram.com")


def ffmpeg_disponivel():
    return shutil.which("ffmpeg") is not None


def runtime_js_disponivel():
    for nome in ("deno", "node", "quickjs", "bun"):
        if shutil.which(nome):
            return nome
    return None


def eh_link_suportado(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in DOMINIOS_SUPORTADOS)


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador - YouTube & Instagram")
        self.root.geometry("580x520")
        self.root.resizable(False, False)
        self.pasta = os.path.join(os.path.expanduser("~"), "Downloads")
        self.formato = tk.StringVar(value="mp4")
        self.cancelar_evento = threading.Event()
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

        frame_acoes = tk.Frame(self.root)
        frame_acoes.pack(pady=8)

        self.btn = tk.Button(frame_acoes, text="⬇  Baixar", font=("Segoe UI", 11, "bold"),
                             bg="#1DB954", fg="white", activebackground="#17a349",
                             activeforeground="white", relief="flat", cursor="hand2",
                             command=self._iniciar)
        self.btn.pack(side="left", ipadx=24, ipady=6, padx=(0, 8))

        self.btn_cancelar = tk.Button(frame_acoes, text="Cancelar", font=("Segoe UI", 11),
                                      bg="#d9534f", fg="white", activebackground="#c9302c",
                                      activeforeground="white", relief="flat", cursor="hand2",
                                      state="disabled", command=self._cancelar)
        self.btn_cancelar.pack(side="left", ipadx=12, ipady=6, padx=(0, 8))

        self.btn_limpar = tk.Button(frame_acoes, text="Limpar", font=("Segoe UI", 11),
                                    relief="flat", cursor="hand2", command=self._limpar)
        self.btn_limpar.pack(side="left", ipadx=12, ipady=6)

        self.status = tk.StringVar(value="Aguardando links...")
        tk.Label(self.root, textvariable=self.status,
                 font=("Segoe UI", 9), fg="gray").pack()

        self.barra = ttk.Progressbar(self.root, mode="determinate", maximum=100, length=540)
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
        self.cancelar_evento.clear()
        self.btn.config(state="disabled")
        self.btn_cancelar.config(state="normal")
        self.barra['value'] = 0
        threading.Thread(target=self._baixar, args=(links,), daemon=True).start()

    def _cancelar(self):
        self.cancelar_evento.set()
        self.status.set("Cancelando...")
        self.btn_cancelar.config(state="disabled")

    def _limpar(self):
        self.txt.delete("1.0", "end")
        self.status.set("Aguardando links...")

    def _formatar_velocidade(self, bytes_por_segundo):
        if not bytes_por_segundo:
            return "--"
        mb = bytes_por_segundo / 1024 / 1024
        if mb >= 1:
            return f"{mb:.1f} MB/s"
        return f"{bytes_por_segundo / 1024:.0f} KB/s"

    def _formatar_eta(self, segundos):
        if not segundos:
            return "--"
        m, s = divmod(int(segundos), 60)
        return f"{m:02d}:{s:02d}"

    def _progress_hook(self, d, idx, total):
        if self.cancelar_evento.is_set():
            raise DownloadCancelled("Cancelado pelo usuário")
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
            baixado = d.get('downloaded_bytes', 0)
            percent = (baixado / total_bytes * 100) if total_bytes else 0
            velocidade = self._formatar_velocidade(d.get('speed'))
            eta = self._formatar_eta(d.get('eta'))
            texto = f"Baixando {idx}/{total}: {percent:.0f}% • {velocidade} • ETA {eta}"
            self.root.after(0, self._atualizar_progresso, percent, texto)
        elif d['status'] == 'finished':
            self.root.after(0, self._atualizar_progresso, 100, f"Processando {idx}/{total}...")

    def _atualizar_progresso(self, percent, texto):
        self.barra['value'] = percent
        self.status.set(texto)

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

        runtime_js = runtime_js_disponivel()
        if runtime_js:
            opcoes['js_runtimes'] = {runtime_js: {'path': None}}

        cancelado = False
        for i, url in enumerate(links, 1):
            if self.cancelar_evento.is_set():
                cancelado = True
                break
            if not eh_link_suportado(url):
                erros.append(f"{url}\n  → Link não suportado (use YouTube ou Instagram)")
                continue
            self.root.after(0, self._atualizar_progresso, 0, f"Baixando {i}/{len(links)}...")
            opcoes_url = {**opcoes, 'progress_hooks': [
                lambda d, i=i: self._progress_hook(d, i, len(links))
            ]}
            try:
                with yt_dlp.YoutubeDL(opcoes_url) as ydl:
                    ydl.download([url])
            except DownloadCancelled:
                cancelado = True
                break
            except Exception as e:
                erros.append(f"{url}\n  → {e}")

        self.root.after(0, self._finalizar, links, erros, fmt, cancelado)

    def _finalizar(self, links, erros, fmt, cancelado=False):
        self.barra['value'] = 0
        self.btn.config(state="normal")
        self.btn_cancelar.config(state="disabled")

        if cancelado:
            self.status.set("Download cancelado.")
        elif erros:
            self.status.set("Concluído com erros.")
            messagebox.showerror("Erros", "Não foi possível baixar:\n\n" + "\n\n".join(erros))
        else:
            tipo = "MP3" if fmt == "mp3" else "MP4"
            self.status.set(f"✅ {len(links)} arquivo(s) {tipo} salvos em: {self.pasta}")
            messagebox.showinfo("Pronto!", f"{len(links)} arquivo(s) baixado(s) com sucesso!\n\nSalvos em:\n{self.pasta}")

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
