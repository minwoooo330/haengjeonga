# 렌더링한 그림을 웹용으로 바꾼다: python export_web.py ../../img
# 그림자 색과 가장자리를 다듬고, webp로 줄이고, 웹에서 부르는 이름으로 바꾼다
import sys, os, glob, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
OUT = sys.argv[1]; Q = 80; os.makedirs(OUT + '/kid', exist_ok=True)
def kid(path, near=False):  # near: 종이 위에 혼자 앉힐 그림. 방석 둘레의 그림자만 남긴다
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255; c, al = a[..., :3], a[..., 3:]; H, W = al.shape[:2]
    k = np.clip(1 - c.max(-1, keepdims=True) / .16, 0, 1) * np.clip((1 - al) / .12, 0, 1)            # 그림자만 있는 자리
    x = np.abs(np.linspace(-1, 1, W))[None, :, None]; y = np.linspace(0, 1, H)[:, None, None]; edge = np.clip((1 - x) / .2, 0, 1) * np.clip((1 - y) / .05, 0, 1); edge = edge * edge * (3 - 2 * edge)
    u = np.linspace(0, 4.4, W)[None, :, None] - 2.2; v = np.linspace(0, 4.5, H)[:, None, None] - 3.98; d = np.hypot(u / 1.62, v / .4)                                            # 방석에서 멀어질수록 옅게. 벽과 바닥 사이에 줄이 생기지 않는다
    fall = np.clip(((1.22 if near else 1.62) - d) / (.4 if near else .75), 0, 1); sh = np.clip((al - .045) / .955, 0, 1) * edge * fall * fall * (3 - 2 * fall)
    c = c * (1 - k) + np.array([.47, .21, .03]) * k; al = al * (1 - k) + sh * k; al = np.where(al < .01, 0, al)
    return Image.fromarray((np.concatenate([np.where(al > 0, c, 0), al], -1) * 255 + .5).astype(np.uint8))
def name(n):
    m = re.fullmatch(r'write(\d)', n)
    if m: return f'write{int(m[1]) + 1}'
    m = re.fullmatch(r'(\w+)([+-])(\d)', n); return f"{m[1]}-{'r' if m[2] == '+' else 'l'}{m[3]}" if m else n
def frame(f):
    n = os.path.basename(f)[:-4]
    if n == 'room':
        im = Image.open(f).convert('RGB'); im.save(f'{OUT}/room.webp', quality=82, method=6); w = im.width / 24; im.crop((round(8.6 * w), 0, round(15.4 * w), im.height)).save(f'{OUT}/room-phone.webp', quality=82, method=6)
        b = np.asarray(im)[-14:].reshape(-1, 3).mean(0); return '바닥색 #%02x%02x%02x' % tuple(int(v + .5) for v in b)
    if n == 'diary': return Image.open(f).convert('RGB').save(f'{OUT}/diary.webp', quality=86, method=6)
    im = kid(f)
    if n[:3] in ('bow', 'nod'): im = im.resize((616, 630), Image.LANCZOS)  # 움직이는 동안만 스쳐 가는 그림은 작게
    im.save(f'{OUT}/kid/{name(n)}.webp', quality=Q, method=6, alpha_quality=90)
def main():
    with ProcessPoolExecutor(6) as pool: print(*filter(None, pool.map(frame, sorted(glob.glob('out/f/*.png')))))
    if os.path.exists('out/e/greet.png'): kid('out/e/greet.png', True).save(f'{OUT}/kid/greet.webp', quality=Q, method=6, alpha_quality=90)
    if os.path.exists('out/f/smile.png'): kid('out/f/smile.png', True).save(f'{OUT}/kid/sit.webp', quality=Q, method=6, alpha_quality=90)
    if os.path.exists('out/e/drop.png'): Image.open('out/e/drop.png').save(f'{OUT}/kid/drop.webp', quality=90, method=6)
    for f in glob.glob('out/p/*.png'): Image.open(f).save(f'{OUT}/{os.path.basename(f)[:-4]}.webp', quality=86, method=6)
    if os.path.exists('out/f/smile.png'):  # 즐겨찾기 아이콘: 하늘색 동그라미 안의 얼굴
        b = Image.new('RGBA', (630, 630), (150, 208, 242, 255)); b.alpha_composite(Image.open('out/f/smile.png').convert('RGBA'), (0, 21), (147, 0, 777, 609))
        m = Image.new('L', (1260, 1260), 0); ImageDraw.Draw(m).ellipse((6, 6, 1254, 1254), fill=255); b.putalpha(m.resize((630, 630), Image.LANCZOS))
        b.resize((192, 192), Image.LANCZOS).quantize(255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f'{OUT}/../favicon.png', optimize=True)
    s = lambda p: sum(os.path.getsize(x) for x in glob.glob(p)) // 1024
    print('방', s(OUT + '/room.webp'), '휴대폰 방', s(OUT + '/room-phone.webp'), '일기', s(OUT + '/diary.webp'), '행정이 모두', s(OUT + '/kid/*.webp'), '고개', s(OUT + '/kid/*-[lr]?.webp'), '주머니', s(OUT + '/pouch-*.webp'), 'KB')
if __name__ == '__main__': main()
