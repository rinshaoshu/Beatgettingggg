# -*- coding: utf-8 -*-
"""beat下载工具：B站音频下载（纯 m4a，无需 ffmpeg）"""
import os
import queue
import re
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import yt_dlp

URL_RE = re.compile(r"https?://(www\.|m\.)?bilibili\.com/", re.I)


def download(url, outdir, q):
    """后台线程执行下载，通过队列回传进度"""

    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes", 0)
            pct = done / total * 100 if total else 0
            q.put(("progress", pct))
        elif d["status"] == "finished":
            q.put(("log", "下载完成，正在保存..."))

    opts = {
        "format": "bestaudio",
        "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [hook],
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
        path = info.get("requested_downloads", [{}])[0].get("filepath", outdir)
        q.put(("done", path))
    except Exception as e:
        q.put(("error", str(e)))


class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.busy = False
        root.title("beat下载工具")
        root.geometry("520x230")
        root.resizable(False, False)

        pad = {"padx": 12, "pady": 6}

        # 链接输入
        frm_url = ttk.Frame(root)
        frm_url.pack(fill="x", **pad)
        ttk.Label(frm_url, text="视频链接:").pack(side="left")
        self.e_url = ttk.Entry(frm_url)
        self.e_url.pack(side="left", fill="x", expand=True, padx=(6, 0))

        # 保存路径
        frm_dir = ttk.Frame(root)
        frm_dir.pack(fill="x", **pad)
        ttk.Label(frm_dir, text="保存路径:").pack(side="left")
        default_dir = os.path.join(os.path.expanduser("~"), "Music")
        self.e_dir = ttk.Entry(frm_dir)
        self.e_dir.insert(0, default_dir)
        self.e_dir.pack(side="left", fill="x", expand=True, padx=(6, 6))
        ttk.Button(frm_dir, text="浏览...", command=self.pick_dir).pack(side="right")

        # 下载按钮 + 进度条
        frm_act = ttk.Frame(root)
        frm_act.pack(fill="x", **pad)
        self.btn = ttk.Button(frm_act, text="下载音频", command=self.start)
        self.btn.pack(side="left")
        self.bar = ttk.Progressbar(frm_act, maximum=100)
        self.bar.pack(side="left", fill="x", expand=True, padx=(12, 0))

        # 日志区
        self.txt = tk.Text(root, height=4, state="disabled", wrap="word")
        self.txt.pack(fill="both", expand=True, **pad)

        root.after(100, self.poll)

    def log(self, msg):
        self.txt.configure(state="normal")
        self.txt.insert("end", msg + "\n")
        self.txt.see("end")
        self.txt.configure(state="disabled")

    def pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.e_dir.get() or os.path.expanduser("~"))
        if d:
            self.e_dir.delete(0, "end")
            self.e_dir.insert(0, d)

    def start(self):
        if self.busy:
            return
        url = self.e_url.get().strip()
        outdir = self.e_dir.get().strip()
        if not URL_RE.match(url):
            self.log("错误: 请输入 bilibili.com 的视频链接")
            return
        if not outdir:
            self.log("错误: 请选择保存路径")
            return
        os.makedirs(outdir, exist_ok=True)
        self.busy = True
        self.btn.configure(state="disabled")
        self.bar["value"] = 0
        self.log("开始下载: " + url)
        threading.Thread(target=download, args=(url, outdir, self.q), daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "progress":
                    self.bar["value"] = data
                elif kind == "log":
                    self.log(data)
                elif kind == "done":
                    self.bar["value"] = 100
                    self.log("已保存: " + data)
                    self.finish()
                elif kind == "error":
                    self.log("失败: " + data)
                    self.finish()
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def finish(self):
        self.busy = False
        self.btn.configure(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
