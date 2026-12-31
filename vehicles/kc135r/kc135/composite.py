"""Layers the two render passes and encodes one file per shot, then joins them."""
import os
import subprocess
import sys
import numpy as np
from PIL import Image

FPS = 30


def frame(folder, shot, i):
    fg = np.asarray(Image.open(os.path.join(folder, f'{shot}_aircraft', i)).convert('RGBA'), np.float32) / 255
    h, w = fg.shape[:2]
    bg = Image.open(os.path.join(folder, f'{shot}_sky', i)).convert('RGB').resize((w, h), Image.BICUBIC)
    bg, al = np.asarray(bg, np.float32) / 255, fg[..., 3:]
    return np.clip((fg[..., :3] * al + bg * (1 - al)) * 255 + 0.5, 0, 255).astype(np.uint8)


def main(folder, out, shots=('A', 'B', 'C')):
    files = []
    for s in shots:
        names = sorted(f for f in os.listdir(os.path.join(folder, f'{s}_aircraft')) if f.endswith('.png') and 'part' not in f)
        first = frame(folder, s, names[0])
        h, w = first.shape[:2]
        final, tmp = os.path.join(folder, f'{s}.mp4'), os.path.join(folder, f'{s}.tmp.mp4')
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS),
                              '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,hqdn3d=1.5:1.5:2:2,eq=contrast=1.05:saturation=1.16', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow',
                              '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', tmp], stdin=subprocess.PIPE)
        for n in names:
            p.stdin.write(frame(folder, s, n).tobytes())
        p.stdin.close()
        if p.wait():
            sys.exit('ffmpeg failed')
        os.replace(tmp, final)
        files.append(final)
    lst = os.path.join(folder, 'list.txt')
    with open(lst, 'w') as f:
        f.writelines(f"file '{os.path.abspath(x)}'\n" for x in files)
    subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy',
                           '-movflags', '+faststart', out])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
