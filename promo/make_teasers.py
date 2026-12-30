"""Cut real Pop1 gameplay with separate, labeled product proof. No source audio.

PCVR proof uses the actual layer rasterizer with sample text (not a headset
recording). Standalone proof is a capture of the public signup form, never a
simulated Quest toast. Requires FFmpeg, Pillow and the Windows layer DLL.
"""
import argparse
import ctypes
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CANVASES = {'9x16': (1080, 1920), '16x9': (1920, 1080)}
FPS = 30
BG, WHITE, MUTED, GOLD = '#0f0d16', '#eceaf4', '#c9c5d8', '#ffc440'
SOURCE_A = 'Record_2026-10-07-14-44-18.mkv_edited.mp4'
SOURCE_B = 'Record_2026-10-06-18-52-22.mkv_edited.mp4'


def layout(w, h):
    if w < h:
        return (54, 421, 864, 456), (54, 961, 864, 430)
    return (70, 282, 972, 514), (1100, 306, 744, 570)


def fit(img, box):
    x, y, w, h = box
    factor = min(w / img.width, h / img.height)
    img = img.resize((round(img.width * factor), round(img.height * factor)), Image.Resampling.LANCZOS)
    return img, (x, y)


def dll_banner(dll_path, text):
    dll = ctypes.CDLL(str(dll_path.resolve()))
    render = dll.livechatxr_render_test
    render.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32)]
    render.restype = None
    buf = (ctypes.c_uint32 * (1024 * 320))()
    render(text.encode('utf-8'), buf)
    img = Image.frombytes('RGBA', (1024, 320), bytes(buf))
    return img.crop(img.getbbox())


def art(size, variant, beat, proof, logo):
    w, h = size
    portrait = w < h
    game, slot = layout(w, h)
    x, y, sw, sh = slot
    img = Image.new('RGB', size, BG)
    d = ImageDraw.Draw(img)

    def text(msg, left, top, px, color=WHITE, bold=False, width=None):
        fontdir = Path('C:/Windows/Fonts')
        face = 'segoeuib.ttf' if bold else 'segoeui.ttf'
        font = ImageFont.truetype(str(fontdir / face), px)
        limit = width or (864 if portrait else w - left - 74)
        for line in msg.splitlines():
            a, b, c, e = d.textbbox((left, top), line, font=font, anchor='lt')
            if a < 0 or c > left + limit or b < 0 or e > h:
                raise ValueError((line, (a, b, c, e), limit))
            d.text((left, top), line, font=font, fill=color, anchor='lt')
            top += round(px * 1.19)

    left = game[0]
    pc = variant == 'pcvr'
    route = 'WINDOWS  /  PCVR' if pc else 'QUEST  /  STANDALONE'
    if beat == 2:
        top = 510 if portrait else 242
        badge, pos = fit(logo, (left, top, 720, 145))
        img.paste(badge, pos, badge)
        text('Download for Windows' if pc else 'Connect your channel', left, top + 205, 69, bold=True)
        text('Free Windows app' if pc else 'Free relay · Requires Discord on Quest', left, top + 324, 39, MUTED)
        text('livechat.deliciouswines.org' + ('/download' if pc else ''), left, top + 412, 37, GOLD)
        return img

    text(route, left, 108 if portrait else 65, 33, GOLD, True)
    headline = (('Catch chat\nbetween shots.' if portrait else 'Catch chat between shots.') if pc else
                ('No PC? Send\nstream chat to Discord.' if portrait else 'No PC? Send stream chat to Discord.'))
    text(headline, left, 175 if portrait else 126, 73, bold=True)
    text('POP1 GAMEPLAY', left, 372 if portrait else 236, 26, MUTED, True)
    if pc:
        text('REAL OVERLAY · SAMPLE CHAT', x, y, 30, GOLD, True, sw)
        sample, pos = fit(proof, (x, y + 64, sw, sh - 193))
        img.paste(sample, pos, sample)
        text('A glance, not a chat window.' if beat == 0 else 'Batch the chatter. Keep playing.', x,
             pos[1] + sample.height + 39, 39, MUTED, width=sw)
    elif beat == 0:
        text('TikTok LIVE → Discord', x, y + 35, 57, bold=True, width=sw)
        text('Send chat to a channel you control.', x, y + 132, 37, MUTED, width=sw)
        text('Requires Discord on Quest.', x, y + 199, 37, MUTED, width=sw)
    else:
        text('ACTUAL RELAY SETUP', x, y, 30, GOLD, True, sw)
        sample, pos = fit(proof.convert('RGB'), (x, y + 55, sw, sh - 132))
        img.paste(sample, pos)
        text('Test your Quest notifications first.', x, pos[1] + sample.height + 26, 35, MUTED, width=sw)
    return img


def cut(args, variant, aspect, work, logo):
    w, h = size = CANVASES[aspect]
    gx, gy, gw, gh = layout(w, h)[0]
    if variant == 'pcvr':
        inputs = [(SOURCE_B, 1.2), (SOURCE_A, 158)]
        proof = [dll_banner(args.dll, line) for line in (
            'Viewer: nice shot!', 'Viewer: clip that!\nChat: gg\n+3 more')]
    else:
        inputs = [(SOURCE_B, 375), (SOURCE_B, 225)]
        proof = [None, Image.open(args.setup)]
    durations = (3.8, 5.2, 3.2)
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-filter_complex_threads', '2']
    for (src, start), dur in zip(inputs, durations):
        cmd += ['-ss', str(start), '-t', str(dur), '-i', str(args.recordings / src)]
    for i in range(3):
        png = work / f'card-{i}.png'
        art(size, variant, i, proof[i] if i < 2 else None, logo).save(png)
        cmd += ['-loop', '1', '-framerate', str(FPS), '-t', str(durations[i]), '-i', str(png)]
    parts = [f'[{i}:v]crop=1440:760:0:160,scale={gw}:{gh}:flags=lanczos,fps={FPS},setsar=1,setpts=PTS-STARTPTS[g{i}];'
             f'[{i+2}:v]format=yuv420p,setsar=1[gbase{i}];[gbase{i}][g{i}]overlay={gx}:{gy}:shortest=1[a{i}];'
             for i in range(2)]
    filt = ''.join(parts) + '[4:v]format=yuv420p,setsar=1[a2];[a0][a1][a2]concat=n=3:v=1:a=0[out]'
    out = args.out / f'{variant}-{aspect}.mp4'
    cmd += ['-filter_complex', filt, '-map', '[out]', '-an', '-c:v', 'libx264', '-threads', '4', '-preset', 'fast',
            '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True)
    print(out, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--recordings', type=Path, required=True)
    p.add_argument('--dll', type=Path, default=ROOT.parent / 'layer/livechat_xr_layer.dll')
    p.add_argument('--setup', type=Path, required=True, help='Actual sanitized public relay step 2 capture')
    p.add_argument('--out', type=Path, default=ROOT / 'out')
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logo = Image.open(ROOT.parent / 'assets/brand/png/livechat-xr-lockup-dark.png').convert('RGBA')
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        for variant in ('pcvr', 'standalone'):
            for aspect in CANVASES:
                cut(args, variant, aspect, Path(tmp), logo)


if __name__ == '__main__':
    main()
