"""Afyaqaan 2.0: turjumaan offline ah."""
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

import docs
import qaamuus
from engine import LANGS, Translator, base_dir, load_glossary

LIMIT = 5000
NAVY, BLUE, BG, CARD, MUTED = "#10233F", "#1C6DD0", "#F1F5FB", "#FFFFFF", "#64748B"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Afyaqaan")
        self.geometry("1100x700")
        self.minsize(860, 540)
        self.configure(fg_color=BG)
        if sys.platform == "win32" and (base_dir() / "icon.ico").exists():
            self.iconbitmap(str(base_dir() / "icon.ico"))
        self.translator, self.busy, self.index = None, False, None
        self.cancel = threading.Event()
        self.jobs = queue.Queue()
        self.f = lambda size, weight="normal": ctk.CTkFont("Segoe UI", size, weight)

        head = ctk.CTkFrame(self, fg_color=NAVY, corner_radius=0)
        head.pack(fill="x")
        ctk.CTkLabel(head, text="Afyaqaan", font=self.f(26, "bold"), text_color=CARD).pack(side="left", padx=24, pady=14)
        ctk.CTkLabel(head, text="Turjumaan offline ah", font=self.f(13), text_color="#9FB4D4").pack(side="left")
        self._button(head, "Qaamuus", self.dictionary, "#24406B").pack(side="right", padx=24)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=24, pady=(16, 8))
        self.src = self._menu(bar, "Ingiriis")
        self._button(bar, "⇄", self.swap, CARD, BLUE, width=52).pack(side="left", padx=10)
        self.tgt = self._menu(bar, "Soomaali")
        self._button(bar, "Fur PDF / Word", self.open_file).pack(side="right")

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(side="bottom", fill="x", padx=24, pady=(6, 16))
        self.go = self._button(foot, "Turjun", self.translate, width=150)
        self.go.pack(side="left")
        for label, cmd in (("Koobiyee", self.copy), ("Tirtir", self.clear),
                           ("Deji Word", lambda: self.save(".docx")), ("Deji PDF", lambda: self.save(".pdf"))):
            self._button(foot, label, cmd, CARD, NAVY).pack(side="left", padx=(10, 0))
        self.status = ctk.CTkLabel(foot, text="Model-ka waa la furayaa…", font=self.f(13), text_color=MUTED)
        self.status.pack(side="right")

        self.bar = ctk.CTkProgressBar(self, height=6, progress_color=BLUE)
        self.bar.set(0)
        self.bar.pack(side="bottom", fill="x", padx=24)
        self.count = ctk.CTkLabel(self, text=f"0 / {LIMIT} erey · ugu badnaan {LIMIT} erey halkii mar",
                                  font=self.f(12), text_color=MUTED)
        self.count.pack(side="bottom", anchor="w", padx=28)

        panes = ctk.CTkFrame(self, fg_color="transparent")
        panes.pack(fill="both", expand=True, padx=16)
        panes.columnconfigure((0, 1), weight=1, uniform="p")
        panes.rowconfigure(0, weight=1)
        self.input, self.output = self._text(panes, 0), self._text(panes, 1)
        self.input.bind("<KeyRelease>", lambda e: self.refresh())
        self.input.bind("<<Paste>>", lambda e: self.after(20, self.refresh))
        self.bind("<Control-Return>", lambda e: self.translate())
        threading.Thread(target=self._load, daemon=True).start()
        self.after(100, self._poll)

    def _button(self, parent, text, command, color=BLUE, fg=CARD, width=110):
        return ctk.CTkButton(parent, text=text, command=command, width=width, height=38, corner_radius=10,
                             fg_color=color, text_color=fg, font=self.f(14, "bold"),
                             hover_color="#DCE8FA" if color == CARD else "#15549F")

    def _menu(self, parent, value):
        menu = ctk.CTkOptionMenu(parent, values=list(LANGS), width=170, height=38, corner_radius=10,
                                 fg_color=CARD, text_color=NAVY, button_color="#DCE8FA",
                                 button_hover_color="#C5D9F6", font=self.f(14), command=lambda v: self.refresh())
        menu.set(value)
        menu.pack(side="left")
        return menu

    def _text(self, parent, col):
        box = ctk.CTkTextbox(parent, wrap="word", font=self.f(16), corner_radius=14, fg_color=CARD,
                             text_color=NAVY, border_width=1, border_color="#D5DFEE", undo=True)
        box.grid(row=0, column=col, sticky="nsew", padx=8, pady=4)
        box.tag_config("rtl", justify="right")
        return box

    def _set(self, box, text):
        box.delete("1.0", "end")
        box.insert("1.0", text)
        self.refresh()

    def _get(self, box):
        return box.get("1.0", "end").strip()

    def refresh(self):
        for box, lang in ((self.input, self.src.get()), (self.output, self.tgt.get())):
            box.tag_remove("rtl", "1.0", "end")
            if lang == "Carabi":
                box.tag_add("rtl", "1.0", "end")
        n = len(self._get(self.input).split())
        self.count.configure(text=f"{n} / {LIMIT} erey · ugu badnaan {LIMIT} erey halkii mar",
                             text_color="#C62828" if n > LIMIT else MUTED)

    def say(self, text):
        self.status.configure(text=text)

    def run(self, work, then):
        """Shaqo gadaal ka socota; natiijada UI-ga ayay ku soo laabataa."""
        def job():
            try:
                self.jobs.put((then, work()))
            except Exception as error:
                self.jobs.put((self.fail, error))
        threading.Thread(target=job, daemon=True).start()

    def fail(self, error):
        self.busy = False
        self.go.configure(text="Turjun")
        self.say(f"Khalad: {error}")

    def progress(self, done, total):
        def show(_):
            self.bar.set(done / max(total, 1))
            self.say(f"{done * 100 // max(total, 1)}%")
        self.jobs.put((show, None))

    def _poll(self):
        while not self.jobs.empty():
            then, value = self.jobs.get()
            then(value)
        self.after(100, self._poll)

    def _load(self):
        try:
            t = Translator(glossary=load_glossary(base_dir() / "glossary.csv"))
            self.jobs.put((self._ready, t))
        except Exception as error:
            self.jobs.put((self.fail, error))

    def _ready(self, translator):
        self.translator = translator
        self.say("Diyaar (offline)")

    def translate(self):
        if self.busy:
            self.cancel.set()
            return
        text = self._get(self.input)
        if not self.translator or not text:
            return self.say("Marka hore qoraal geli" if self.translator else "Weli model-ka waa la furayaa")
        if len(text.split()) > LIMIT:
            return self.say(f"Qoraalku wuu ka badan yahay {LIMIT} erey")
        self.busy = True
        self.cancel.clear()
        self.go.configure(text="Jooji")
        self.bar.set(0)
        src, tgt = self.src.get(), self.tgt.get()
        self.run(lambda: self.translator.translate(text, src, tgt, self.progress, self.cancel.is_set), self._done)

    def _done(self, result):
        self.busy = False
        self.go.configure(text="Turjun")
        self._set(self.output, result)
        self.say("Waa la joojiyay (qayb)" if self.cancel.is_set() else "Waa la turjumay")

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("PDF, Word, qoraal", "*.pdf *.docx *.txt")])
        if path:
            self.say("Faylka waa la akhrinayaa…")
            self.run(lambda: docs.read_file(path), lambda t: (self._set(self.input, t), self.say(Path(path).name)))

    def save(self, ext):
        text = self._get(self.output)
        if not text:
            return self.say("Weli wax la turjumay ma jiro")
        path = filedialog.asksaveasfilename(defaultextension=ext, initialfile="turjumaad" + ext,
                                            filetypes=[(ext[1:].upper(), "*" + ext)])
        if path:
            try:
                (docs.save_pdf if ext == ".pdf" else docs.save_docx)(path, text, self.tgt.get() == "Carabi")
                self.say("Waa la kaydiyay")
            except Exception as error:
                self.fail(error)

    def swap(self):
        if self.busy:
            return
        src, tgt, text = self.src.get(), self.tgt.get(), self._get(self.output)
        self.src.set(tgt)
        self.tgt.set(src)
        if text:
            self._set(self.input, text)
            self._set(self.output, "")

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self._get(self.output))
        self.say("Waa la koobiyeeyay")

    def clear(self):
        self.cancel.set()
        self._set(self.input, "")
        self._set(self.output, "")
        self.bar.set(0)

    def dictionary(self):
        win = ctk.CTkToplevel(self, fg_color=BG)
        win.title("Qaamuus")
        win.geometry("620x520")
        win.transient(self)
        word = ctk.CTkEntry(win, placeholder_text="Qor erey Soomaali, riix Enter", height=38, font=self.f(15))
        word.pack(fill="x", padx=16, pady=16)
        result = ctk.CTkTextbox(win, wrap="word", font=self.f(14), fg_color=CARD, text_color=NAVY)
        if self.index is None:
            self.index = qaamuus.load()

        def show(text):
            if result.winfo_exists():
                result.delete("1.0", "end")
                result.insert("1.0", text)

        def ready(index):
            self.index = index
            self.say(f"Qaamuus: {len(index)} erey")
            show(f"{len(index)} erey ayaa diyaar ah.")

        def add():
            path = filedialog.askopenfilename(parent=win, filetypes=[("PDF", "*.pdf")])
            if path:
                show("Qaamuuska waa la akhrinayaa, sug…")
                self.run(lambda: qaamuus.build(path, self.progress), ready)

        word.bind("<Return>", lambda e: show(qaamuus.search(self.index, word.get())))
        self._button(win, "Ku dar qaamuus PDF ah", add).pack(side="bottom", pady=12)
        result.pack(fill="both", expand=True, padx=16)
        show(f"{len(self.index)} erey ayaa diyaar ah." if self.index else "Marka hore ku dar qaamuuskaaga PDF ah.")


def check():
    """Dhisidda kaddib: hubi in exe-gu furmo, turjumo, faylna sameeyo."""
    import tempfile
    try:
        out = Path(tempfile.mkdtemp())
        text = Translator().translate("The book is new.", "Ingiriis", "Carabi")
        for name, save in (("a.docx", docs.save_docx), ("a.pdf", docs.save_pdf)):
            save(out / name, text, True)
            docs.read_file(out / name)
        app = App()
        app.update()
        app.destroy()
    except Exception as error:
        Path("hubin-khalad.txt").write_text(repr(error), encoding="utf-8")
        return 1
    return 0


if __name__ == "__main__":
    if "--hubi" in sys.argv:
        sys.exit(check())
    App().mainloop()
