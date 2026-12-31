"""Puts both sound tracks into a finished film, stereo first and 5.1 second, without touching the pictures: python film/surround.py "film.mp4" ["result.mp4"]
Needs ffmpeg. Phones, browsers and most players take the first track; players for a surround system let you choose the second. YouTube takes a file like this as well."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STEREO = os.path.join(os.path.dirname(HERE), 'renders', 'Valley run rough sound.wav'); ROUND = STEREO[:-4]+' 5.1.wav'
def join(film, out=None):
    """-> path of the result, or None if ffmpeg or a sound track is missing"""
    exe = shutil.which('ffmpeg'); out = out or film; tmp = out[:-4]+' (being made).mp4'
    if not exe or not all(map(os.path.exists, (STEREO, ROUND))): return None
    r = subprocess.run([exe, '-v', 'error', '-y', '-i', film, '-i', STEREO, '-i', ROUND, '-map', '0:v', '-map', '1:a', '-map', '2:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a:0', '384k', '-b:a:1', '512k', '-metadata:s:a:0', 'title=Stereo', '-metadata:s:a:1', 'title=Surround 5.1', '-metadata:s:a:0', 'handler_name=Stereo', '-metadata:s:a:1', 'handler_name=Surround 5.1',
        '-disposition:a:0', 'default', '-disposition:a:1', '0', '-shortest', '-movflags', '+faststart', tmp])
    if r.returncode: return None
    os.replace(tmp, out); return out
if __name__ == '__main__': r = join(*sys.argv[1:3]); print(r or 'Not made: ffmpeg or a sound track is missing (build.py sound)'); sys.exit(not r)
