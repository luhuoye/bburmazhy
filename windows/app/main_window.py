import json, shutil, sqlite3, zipfile
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, QStandardPaths, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QImage, QPixmap
from PySide6.QtWidgets import *
import fitz

CHARS=[chr(i) for i in range(0xA000,0xA48D)]

class Canvas(QWidget):
    def __init__(self):
        super().__init__(); self.setMinimumSize(260,260)
        self.img=QImage(900,900,QImage.Format.Format_ARGB32); self.img.fill(Qt.GlobalColor.white)
        self.brush="钢笔"; self.last=None
    def clear(self): self.img.fill(Qt.GlobalColor.white); self.update()
    def point(self,p):
        side=min(self.width(),self.height()); ox=(self.width()-side)/2; oy=(self.height()-side)/2
        return QPointF((p.x()-ox)*900/max(1,side),(p.y()-oy)*900/max(1,side))
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self.last=self.point(e.position())
    def mouseMoveEvent(self,e):
        if self.last is None:return
        cur=self.point(e.position()); width={"钢笔":5,"毛笔":12,"马克笔":20}[self.brush]
        color=QColor(20,20,20,85 if self.brush=="马克笔" else 255)
        p=QPainter(self.img); p.setPen(QPen(color,width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); p.drawLine(self.last,cur); p.end()
        self.last=cur; self.update()
    def mouseReleaseEvent(self,e): self.last=None
    def paintEvent(self,e):
        p=QPainter(self); p.fillRect(self.rect(),Qt.GlobalColor.white)
        s=min(self.width(),self.height()); x=(self.width()-s)/2; y=(self.height()-s)/2
        p.drawImage(QRectF(x,y,s,s),self.img); p.setPen(QPen(QColor(210,210,210),1,Qt.PenStyle.DashLine))
        p.drawLine(int(x+s/2),int(y),int(x+s/2),int(y+s)); p.drawLine(int(x),int(y+s/2),int(x+s),int(y+s/2)); p.end()

class CropView(QLabel):
    def __init__(self,callback):
        super().__init__(); self.callback=callback; self.setAlignment(Qt.AlignmentFlag.AlignCenter); self.setMinimumSize(280,260)
        self.src=QPixmap(); self.a=self.b=None
    def load(self,f):
        if f.lower().endswith(".pdf"):
            d=fitz.open(f)
            if not d.page_count: raise ValueError("PDF 没有页面")
            px=d[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
            im=QImage(px.samples,px.width,px.height,px.stride,QImage.Format.Format_RGB888).copy()
            self.src=QPixmap.fromImage(im)
        else:
            self.src=QPixmap(f)
            if self.src.isNull():raise ValueError("图片无法读取")
        self.refresh()
    def geo(self):
        s=self.src.size(); s.scale(self.size(),Qt.AspectRatioMode.KeepAspectRatio)
        return ((self.width()-s.width())/2,(self.height()-s.height())/2,s.width(),s.height())
    def refresh(self):
        if not self.src.isNull():self.setPixmap(self.src.scaled(self.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,e):self.refresh(); super().resizeEvent(e)
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton and not self.src.isNull():self.a=self.b=e.position().toPoint()
    def mouseMoveEvent(self,e):
        if self.a is not None:self.b=e.position().toPoint(); self.update()
    def mouseReleaseEvent(self,e):
        if self.a is None or self.b is None:return
        r=QRect(self.a,self.b).normalized(); ox,oy,sw,sh=self.geo()
        l=max(r.left(),int(ox)); t=max(r.top(),int(oy)); rr=min(r.right(),int(ox+sw)); bb=min(r.bottom(),int(oy+sh))
        if rr>l and bb>t:
            sx=self.src.width()/sw; sy=self.src.height()/sh
            c=self.src.copy(int((l-ox)*sx),int((t-oy)*sy),max(1,int((rr-l)*sx)),max(1,int((bb-t)*sy)))
            out=Path.home()/".bburmazhy_crop.png"; c.save(str(out),"PNG"); self.callback(out)
        self.a=self.b=None; self.update()
    def paintEvent(self,e):
        super().paintEvent(e)
        if self.a is not None and self.b is not None:
            p=QPainter(self); p.setPen(QPen(QColor("#e53935"),2,Qt.PenStyle.DashLine)); p.drawRect(QRect(self.a,self.b).normalized()); p.end()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("bburmazhy 1.0.1"); self.resize(1280,850)
        self.root=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))/"bburmazhy"
        (self.root/"samples").mkdir(parents=True,exist_ok=True); self.dbfile=self.root/"samples.sqlite3"
        with sqlite3.connect(self.dbfile) as db:db.execute("CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY,ch TEXT,path TEXT,source TEXT,created TEXT)")
        self.current=CHARS[0]
        central=QWidget(); self.setCentralWidget(central); main=QHBoxLayout(central)
        left=QVBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText("搜索拼音、彝文字或 Unicode")
        self.lst=QListWidget(); self.lst.addItems(CHARS); self.lst.setCurrentRow(0); left.addWidget(self.search); left.addWidget(self.lst); main.addLayout(left,1)
        right=QVBoxLayout(); top=QHBoxLayout()
        dg=QGroupBox("绘画区"); dl=QVBoxLayout(dg); bar=QHBoxLayout(); self.brush=QComboBox(); self.brush.addItems(["钢笔","毛笔","马克笔"])
        bar.addWidget(self.brush); clear=QPushButton("清空"); clear.clicked.connect(self.clear); save=QPushButton("保存绘画 PNG/SVG"); save.clicked.connect(self.save_draw); bar.addWidget(clear); bar.addWidget(save); dl.addLayout(bar)
        self.canvas=Canvas(); dl.addWidget(self.canvas); top.addWidget(dg,1)
        sg=QGroupBox("PDF / 图片导入裁剪"); sl=QVBoxLayout(sg); op=QPushButton("导入 PDF / 图片"); op.clicked.connect(self.open_source); sl.addWidget(op)
        self.crop=CropView(self.save_crop); sl.addWidget(self.crop); sl.addWidget(QLabel("鼠标左键拖动框选，松开后保存样本。")); top.addWidget(sg,1); right.addLayout(top,3)
        box=QGroupBox("当前字符的全部样本"); bl=QVBoxLayout(box); row=QHBoxLayout()
        ib=QPushButton("导入 ZIP"); ib.clicked.connect(self.import_zip); eb=QPushButton("导出 ZIP"); eb.clicked.connect(self.export_zip); row.addWidget(ib); row.addWidget(eb); bl.addLayout(row)
        self.samples=QListWidget(); bl.addWidget(self.samples); right.addWidget(box,2); main.addLayout(right,4)
        self.lst.currentTextChanged.connect(self.select); self.search.textChanged.connect(self.filter); self.brush.currentTextChanged.connect(lambda x:setattr(self.canvas,"brush",x)); self.select(self.current)
    def add(self,ch,file,source):
        folder=self.root/"samples"/f"U+{ord(ch):04X}"; folder.mkdir(parents=True,exist_ok=True)
        target=folder/(datetime.now().strftime("%Y%m%d_%H%M%S_%f")+Path(file).suffix.lower()); shutil.copy2(file,target)
        rel=target.relative_to(self.root).as_posix()
        with sqlite3.connect(self.dbfile) as db:db.execute("INSERT INTO samples(ch,path,source,created) VALUES(?,?,?,?)",(ch,rel,source,datetime.now().isoformat()))
    def select(self,ch):
        if not ch:return
        self.current=ch; self.samples.clear()
        with sqlite3.connect(self.dbfile) as db:rows=db.execute("SELECT path,source,created FROM samples WHERE ch=? ORDER BY id DESC",(ch,)).fetchall()
        for r in rows:self.samples.addItem(" | ".join(r))
        self.statusBar().showMessage(f"当前字符：{ch} U+{ord(ch):04X}")
    def filter(self,q):
        q=q.strip().lower()
        for i in range(self.lst.count()):
            ch=self.lst.item(i).text(); code=f"{ord(ch):04x}"; py=False
            if q:
                try:
                    from pypinyin import lazy_pinyin
                    py=q in " ".join(lazy_pinyin(ch)).lower()
                except Exception:pass
            self.lst.item(i).setHidden(bool(q) and q not in ch and q not in code and q not in "u+"+code and not py)
    def clear(self):self.canvas.clear()
    def save_draw(self):
        folder=self.root/"drawings"/f"U+{ord(self.current):04X}"; folder.mkdir(parents=True,exist_ok=True)
        stem=f"{datetime.now():%Y%m%d_%H%M%S_%f}"; png=folder/(stem+".png"); svg=folder/(stem+".svg"); self.canvas.img.save(str(png),"PNG")
        import base64
        from io import BytesIO
        b=BytesIO(); self.canvas.img.save(b,"PNG")
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900"><image width="900" height="900" href="data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()+'"/></svg>',encoding="utf-8")
        self.add(self.current,png,"绘画"); self.select(self.current); QMessageBox.information(self,"保存完成",f"PNG：{png}\\nSVG：{svg}")
    def save_crop(self,p):
        try:self.add(self.current,p,"PDF/图片裁剪"); self.select(self.current)
        except Exception as e:QMessageBox.critical(self,"保存失败",str(e))
    def open_source(self):
        f,_=QFileDialog.getOpenFileName(self,"选择 PDF 或图片","","PDF/图片 (*.pdf *.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if f:
            try:self.crop.load(f)
            except Exception as e:QMessageBox.critical(self,"导入失败",str(e))
    def export_zip(self):
        f,_=QFileDialog.getSaveFileName(self,"导出数据集","bburmazhy_dataset.zip","ZIP (*.zip)")
        if not f:return
        if not f.lower().endswith(".zip"):f+=".zip"
        manifest={"format":"bburmazhy-dataset","version":1,"samples":[]}
        with sqlite3.connect(self.dbfile) as db:rows=db.execute("SELECT ch,path,source,created FROM samples").fetchall()
        with zipfile.ZipFile(f,"w",zipfile.ZIP_DEFLATED) as z:
            for ch,rel,src,created in rows:
                p=self.root/rel
                if p.is_file():
                    member=f"samples/U+{ord(ch):04X}/{p.name}"; z.write(p,member)
                    manifest["samples"].append({"character":ch,"path":member,"source":src,"created":created})
            z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2))
        QMessageBox.information(self,"导出完成",f)
    def import_zip(self):
        f,_=QFileDialog.getOpenFileName(self,"导入数据集","","ZIP (*.zip)")
        if not f:return
        try:
            with zipfile.ZipFile(f) as z:
                m=json.loads(z.read("manifest.json"))
                if m.get("format")!="bburmazhy-dataset":raise ValueError("ZIP 格式不匹配")
                n=0
                for item in m.get("samples",[]):
                    ch=item.get("character",""); member=item.get("path","")
                    if len(ch)!=1 or not 0xA000<=ord(ch)<=0xA48C or member not in z.namelist():continue
                    suffix=Path(member).suffix.lower()
                    if suffix not in [".png",".jpg",".jpeg",".bmp",".tif",".tiff"]:continue
                    temp=self.root/("import_temp"+suffix); temp.write_bytes(z.read(member))
                    try:self.add(ch,temp,"ZIP导入"); n+=1
                    finally:temp.unlink(missing_ok=True)
            self.select(self.current); QMessageBox.information(self,"导入完成",f"导入 {n} 张图片")
        except Exception as e:QMessageBox.critical(self,"导入失败",str(e))
