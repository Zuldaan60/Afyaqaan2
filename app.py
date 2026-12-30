"""Afyaqaan 4.0: turjumaan iyo cod, dhammaan offline."""
import os
import queue
import shutil
import sys
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
                               QLineEdit, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout, QWidget)

import arabic
import cod
import docs
import qaamuus
from engine import LANGS, Translator, base_dir, key, load_all

LIMIT = 5000
STYLE = """
QWidget { background:#F1F5FB; color:#10233F; font-family:'Segoe UI'; font-size:14px; }
#head, #head QLabel { background:#10233F; color:white; }
#title { font-size:26px; font-weight:bold; }
QPlainTextEdit { background:white; border:1px solid #D5DFEE; border-radius:12px; padding:10px; font-size:17px; }
QPlainTextEdit:focus { border:2px solid #1C6DD0; }
QPushButton { background:white; border:1px solid #D5DFEE; border-radius:9px; padding:9px 18px; font-weight:600; }
QPushButton:hover { background:#DCE8FA; }
QPushButton#primary { background:#1C6DD0; color:white; border:none; }
QPushButton#primary:hover { background:#15549F; }
QComboBox, QLineEdit { background:white; border:1px solid #D5DFEE; border-radius:9px; padding:8px 12px; min-width:140px; }
QComboBox::drop-down { border:none; width:26px; }
QProgressBar { max-height:5px; border:none; background:#D5DFEE; }
QProgressBar::chunk { background:#1C6DD0; }
"""


def button(text, action, primary=False):
    b = QPushButton(text)
    b.clicked.connect(lambda: action())
    b.setCursor(Qt.PointingHandCursor)
    if primary:
        b.setObjectName("primary")
    return b


def direction(box, lang):
    option = box.document().defaultTextOption()
    rtl = lang == "Carabi"
    option.setTextDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    option.setAlignment(Qt.AlignRight | Qt.AlignAbsolute if rtl else Qt.AlignLeft | Qt.AlignAbsolute)
    box.document().setDefaultTextOption(option)


def replace(box, text):
    """Beddel qoraalka adigoo ilaalinaya Ctrl+Z."""
    cursor = box.textCursor()
    cursor.select(cursor.SelectionType.Document)
    cursor.insertText(text)


class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Afyaqaan")
        self.resize(1100, 700)
        self.setStyleSheet(STYLE)
        self.translator, self.busy, self.index = None, False, None
        self.cancel = threading.Event()
        self.jobs = queue.Queue()
        self.player, self.audio = QMediaPlayer(self), QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.speaking, self.voice_done, self.voice_token, self.playlist = False, True, 0, []
        self.player.mediaStatusChanged.connect(
            lambda st: st == QMediaPlayer.EndOfMedia and QTimer.singleShot(0, self.play_next))

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 14)
        head = QWidget(objectName="head")
        head.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(head)
        h.setContentsMargins(22, 10, 22, 10)
        h.addWidget(QLabel("Afyaqaan", objectName="title"))
        h.addWidget(QLabel("Turjumaan offline ah"))
        h.addStretch()
        h.addWidget(button("Qaamuus", self.dictionary, True))
        h.addWidget(button("قاموس عربي", self.arabic_dictionary, True))
        root.addWidget(head)

        body = QVBoxLayout()
        body.setContentsMargins(22, 8, 22, 0)
        root.addLayout(body)
        top = QHBoxLayout()
        body.addLayout(top)
        self.src, self.tgt = self.menu("Ingiriis"), self.menu("Soomaali")
        for w in (self.src, button("⇄", self.swap), self.tgt):
            top.addWidget(w)
        top.addStretch()
        top.addWidget(button("Fur PDF / Word", self.open_file, True))

        panes = QHBoxLayout()
        body.addLayout(panes, 1)
        self.input, self.output = QPlainTextEdit(), QPlainTextEdit()
        self.input.setPlaceholderText("Halkan ku qor ama ku dheji qoraalka…")
        for box, lang in ((self.input, self.src), (self.output, self.tgt)):
            column = QVBoxLayout()
            column.addWidget(box, 1)
            row = QHBoxLayout()
            row.addStretch()
            row.addWidget(button("🔊 Dhageyso", lambda b=box, m=lang: self.speak(b, m)))
            row.addWidget(button("⬇ MP3", lambda b=box, m=lang: self.save_audio(b, m)))
            column.addLayout(row)
            panes.addLayout(column)
        self.input.textChanged.connect(self.counted)

        self.count = QLabel()
        body.addWidget(self.count)
        self.bar = QProgressBar(textVisible=False)
        body.addWidget(self.bar)
        foot = QHBoxLayout()
        body.addLayout(foot)
        self.go = button("Turjun", self.translate, True)
        foot.addWidget(self.go)
        for label, action in (("Koobiyee", self.copy), ("Tirtir", self.clear),
                              ("Deji Word", lambda: self.save(".docx")), ("Deji PDF", lambda: self.save(".pdf"))):
            foot.addWidget(button(label, action))
        foot.addStretch()
        self.status = QLabel("Model-ka waa la furayaa…")
        foot.addWidget(self.status)

        self.counted()
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)

    def menu(self, value):
        box = QComboBox()
        box.addItems(list(LANGS))
        box.setCurrentText(value)
        box.currentTextChanged.connect(lambda _: self.refresh())
        return box

    def refresh(self):
        if hasattr(self, "output"):
            direction(self.input, self.src.currentText())
            direction(self.output, self.tgt.currentText())

    def words(self):
        return len(self.input.toPlainText().split())

    def counted(self):
        n = self.words()
        self.count.setText(f"{n} / {LIMIT} erey · ugu badnaan {LIMIT} erey halkii mar")
        self.count.setStyleSheet("color:#C62828" if n > LIMIT else "color:#64748B")

    def say(self, text):
        self.status.setText(text)

    def run(self, work, then):
        def job():
            try:
                self.jobs.put((then, work()))
            except Exception as error:
                self.jobs.put((self.fail, error))
        threading.Thread(target=job, daemon=True).start()

    def poll(self):
        while not self.jobs.empty():
            then, value = self.jobs.get()
            then(value)

    def fail(self, error):
        self.say(f"Khalad: {error}")

    def progress(self, done, total, partial=None):
        def show(p):
            self.bar.setValue(p)
            if partial is not None and self.busy:
                self.output.setPlainText(partial)
                self.say(f"Waa la turjumayaa… {p}%")
        self.jobs.put((show, done * 100 // max(total, 1)))

    def load(self):
        self.run(lambda: Translator(glossary=load_all()), self.ready)

    def ready(self, translator):
        self.translator = translator
        self.say("Diyaar (offline)")

    def translate(self):
        if self.busy:
            return self.cancel.set()
        text = self.input.toPlainText().strip()
        if not self.translator or not text:
            return self.say("Marka hore qoraal geli" if self.translator else "Weli model-ka waa la furayaa")
        if self.words() > LIMIT:
            return self.say(f"Qoraalku wuu ka badan yahay {LIMIT} erey")
        self.busy = True
        self.cancel.clear()
        self.go.setText("Jooji")
        self.bar.setValue(0)
        self.say("Waa la turjumayaa…")
        src, tgt = self.src.currentText(), self.tgt.currentText()

        def work():
            try:
                return self.translator.translate(text, src, tgt, self.progress, self.cancel.is_set), None
            except Exception as error:
                return None, error
        self.run(work, self.done)

    def done(self, result):
        text, error = result
        self.busy = False
        self.go.setText("Turjun")
        if error:
            return self.fail(error)
        replace(self.output, text)
        self.say("Waa la joojiyay (qayb)" if self.cancel.is_set() else "Waa la turjumay")

    def speak(self, box, menu):
        if self.speaking:
            return self.stop_voice()
        text = box.textCursor().selectedText() or box.toPlainText()
        if not text.strip():
            return self.say("Qoraal ma jiro")
        lang = menu.currentText()
        self.say("Codka waa la diyaarinayaa…")

        self.speaking, self.voice_done, self.playlist = True, False, []
        token = self.voice_token = self.voice_token + 1
        text = text.replace("\u2029", "\n")

        def add(path):
            if token == self.voice_token and self.speaking:
                self.playlist.append(path)
                self.play_next()

        def finished(_):
            if token == self.voice_token:
                self.voice_done = True
                self.play_next()

        def work():
            try:
                for path in cod.stream(text, lang):
                    if token != self.voice_token:
                        break
                    self.jobs.put((add, path))
            except Exception as error:
                self.jobs.put((lambda e: (self.stop_voice(), self.fail(e)), error))
                return
            self.jobs.put((finished, None))
        threading.Thread(target=work, daemon=True).start()

    def play_next(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            return
        if self.playlist:
            self.player.setSource(QUrl.fromLocalFile(self.playlist.pop(0)))
            self.player.play()
            self.say("Waa la akhrinayaa (mar kale guji si aad u joojiso)")
        elif self.voice_done:
            self.speaking = False

    def stop_voice(self):
        self.speaking = False
        self.voice_token += 1
        self.playlist = []
        self.player.stop()

    def save_audio(self, box, menu):
        text = (box.textCursor().selectedText() or box.toPlainText()).replace("\u2029", "\n")
        if not text.strip():
            return self.say("Qoraal ma jiro")
        path = QFileDialog.getSaveFileName(self, "Kaydi codka", "cod.mp3", "MP3 (*.mp3)")[0]
        if not path:
            return
        lang = menu.currentText()
        self.say("Codka waa la diyaarinayaa…")
        self.run(lambda: shutil.move(cod.speak(text, lang), path), lambda _: self.say("Codka waa la kaydiyay"))

    def open_file(self):
        path = QFileDialog.getOpenFileName(self, "Fur", "", "PDF, Word, qoraal (*.pdf *.docx *.txt)")[0]
        if path:
            self.say("Faylka waa la akhrinayaa…")
            self.run(lambda: docs.read_file(path), lambda t: (replace(self.input, t), self.say(Path(path).name)))

    def save(self, ext):
        text = self.output.toPlainText().strip()
        if not text:
            return self.say("Weli wax la turjumay ma jiro")
        path = QFileDialog.getSaveFileName(self, "Kaydi", "turjumaad" + ext, f"*{ext}")[0]
        if path:
            try:
                (docs.save_pdf if ext == ".pdf" else docs.save_docx)(path, text, self.tgt.currentText() == "Carabi")
                self.say("Waa la kaydiyay")
            except Exception as error:
                self.fail(error)

    def swap(self):
        if self.busy:
            return
        src, tgt, text = self.src.currentText(), self.tgt.currentText(), self.output.toPlainText()
        self.src.setCurrentText(tgt)
        self.tgt.setCurrentText(src)
        if text:
            replace(self.input, text)
            replace(self.output, "")

    def copy(self):
        QApplication.clipboard().setText(self.output.toPlainText())
        self.say("Waa la koobiyeeyay")

    def clear(self):
        self.cancel.set()
        self.stop_voice()
        replace(self.input, "")
        replace(self.output, "")
        self.bar.setValue(0)

    def arabic_dictionary(self):
        win = QDialog(self)
        win.setWindowTitle("قاموس عربي")
        win.resize(760, 620)
        layout = QVBoxLayout(win)
        word = QLineEdit(placeholderText="اكتب كلمة عربية ثم اضغط Enter")
        word.setLayoutDirection(Qt.RightToLeft)
        result = QPlainTextEdit(readOnly=True)
        direction(result, "Carabi")
        layout.addWidget(word)
        layout.addWidget(result)
        word.returnPressed.connect(lambda: (result.setPlainText(arabic.lookup(word.text())), direction(result, "Carabi")))
        win.show()

    def dictionary(self):
        win = QDialog(self)
        win.setWindowTitle("Qaamuus")
        win.resize(620, 520)
        layout = QVBoxLayout(win)
        word = QLineEdit(placeholderText="Qor erey Soomaali, riix Enter")
        result = QPlainTextEdit(readOnly=True)
        layout.addWidget(word)
        layout.addWidget(result)
        if self.index is None:
            self.index = qaamuus.load()

        def ready(index):
            self.index = index
            self.say(f"Qaamuus: {len(index)} erey")
            if win.isVisible():
                result.setPlainText(f"{len(index)} erey ayaa diyaar ah.")

        def add():
            path = QFileDialog.getOpenFileName(win, "Qaamuus", "", "PDF (*.pdf)")[0]
            if path:
                result.setPlainText("Qaamuuska waa la akhrinayaa, sug…")
                self.run(lambda: qaamuus.build(path, self.progress), ready)

        add_button = button("Ku dar qaamuus PDF ah", add)
        add_button.setAutoDefault(False)
        layout.addWidget(add_button)
        arabic = load_all()

        def look():
            text = word.text().strip()
            hit = (arabic.get(("Soomaali", "Carabi", key(text))) or arabic.get(("Carabi", "Soomaali", key(text))))
            found = qaamuus.search(self.index, text)
            result.setPlainText(f"{text} = {hit}\n\n{found}" if hit else found)
        word.returnPressed.connect(look)
        result.setPlainText(f"{len(self.index)} erey ayaa diyaar ah." if self.index else "Marka hore ku dar qaamuuskaaga PDF ah.")
        win.show()


def check():
    """Dhisidda kaddib: hubi in exe-gu furmo, turjumo, faylna sameeyo."""
    import tempfile
    try:
        out = Path(tempfile.mkdtemp())
        text = Translator().translate("The book is new.", "Ingiriis", "Carabi")
        for name, save in (("a.docx", docs.save_docx), ("a.pdf", docs.save_pdf)):
            save(out / name, text, True)
            docs.read_file(out / name)
        cod.speak("Subax wanaagsan", "Soomaali")
        assert "الجذر" in arabic.lookup("ظلم")
        QApplication([])
        App()
    except Exception as error:
        Path("hubin-khalad.txt").write_text(repr(error), encoding="utf-8")
        return 1
    return 0


if __name__ == "__main__":
    if "--hubi" in sys.argv:
        sys.exit(check())
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Afyaqaan")
    qt = QApplication(sys.argv)
    qt.setWindowIcon(QIcon(str(base_dir() / "icon.ico")))
    window = App()
    window.show()
    window.load()
    sys.exit(qt.exec())
