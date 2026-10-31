"""Create the Windows executable and installer icon from RunDows's existing SVG."""
from io import BytesIO
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PIL import Image

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'assets'/'rundows.svg'
OUTPUT=ROOT/'build'/'rundows.ico'

def main():
    app=QGuiApplication.instance() or QGuiApplication([])
    renderer=QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        raise RuntimeError('RunDows SVG simgesi okunamadi')
    icon_images=[]
    for size in (16,24,32,48,64,128,256):
        frame=QImage(size,size,QImage.Format.Format_ARGB32)
        frame.fill(Qt.GlobalColor.transparent)
        painter=QPainter(frame)
        renderer.render(painter)
        painter.end()
        buffer=BytesIO()
        image_path=OUTPUT.parent/f'_icon_{size}.png'
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        if not frame.save(str(image_path),'PNG'):
            raise RuntimeError('Simge PNG olusturulamadi')
        with Image.open(image_path) as im:
            icon_images.append(im.convert('RGBA').copy())
        image_path.unlink()
    icon_images[-1].save(OUTPUT,format='ICO',sizes=[(size,size) for size in (16,24,32,48,64,128,256)],append_images=icon_images[:-1])
    if not OUTPUT.is_file() or OUTPUT.stat().st_size<1024:
        raise RuntimeError('Windows ICO dosyasi olusturulamadi')
    print('WINDOWS ICON:', OUTPUT)

if __name__=='__main__':
    main()
