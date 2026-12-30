"""Assemble the approved Three.js TIDE bookends around an episode render."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
TEMPLATE = ROOT / 'templates' / 'tide-bookends'
FPS = 60
INTRO_SECONDS = 6
OUTRO_SECONDS = 8
TAIL_START_FRAME = 240


def ffmpeg_binary():
    configured = os.environ.get('FFMPEG_PATH')
    local = REPO / 'tools/qwen-tts/.venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'
    binary = configured or (str(local) if local.is_file() else shutil.which('ffmpeg'))
    if not binary:
        try:
            import imageio_ffmpeg
            binary = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            pass
    if not binary:
        raise RuntimeError('找不到 FFmpeg，请设置 FFMPEG_PATH。')
    return binary


def render_tail(cover, output, node):
    """Only render the changing cover transition. The approved opening is cached."""
    env = {**os.environ, 'FFMPEG_PATH': ffmpeg_binary()}
    subprocess.run([node, str(TEMPLATE / 'render.mjs'), 'intro', 'portrait',
                    '--cover', str(cover.resolve()), '--start', str(TAIL_START_FRAME),
                    '--end', str(INTRO_SECONDS * FPS), '--output', str(output)],
                   env=env, check=True)


def mux_segments(intro, tail, body, outro, output, body_seconds, size=(1080, 1920)):
    """Keep 60 fps bookend motion and align the episode audio to its original duration."""
    width, height = size
    total = INTRO_SECONDS + body_seconds + OUTRO_SECONDS
    normalize = f'scale={width}:{height}:flags=lanczos,setsar=1,format=yuv420p'
    audio = 'aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad'
    filters = [
        f'[0:v]trim=end=4,setpts=PTS-STARTPTS,fps={FPS},{normalize}[head]',
        f'[1:v]setpts=PTS-STARTPTS,fps={FPS},{normalize}[tail]',
        f'[2:v]setpts=PTS-STARTPTS,fps={FPS},{normalize},trim=duration={body_seconds}[body]',
        f'[3:v]setpts=PTS-STARTPTS,fps={FPS},{normalize}[outro]',
        '[head][tail][body][outro]concat=n=4:v=1:a=0[video]',
        f'[0:a]asetpts=PTS-STARTPTS,{audio},atrim=duration={INTRO_SECONDS}[ia]',
        f'[2:a]asetpts=PTS-STARTPTS,{audio},atrim=duration={body_seconds}[ba]',
        f'[3:a]asetpts=PTS-STARTPTS,{audio},atrim=duration={OUTRO_SECONDS}[oa]',
        '[ia][ba][oa]concat=n=3:v=0:a=1[audio]',
    ]
    subprocess.run([ffmpeg_binary(), '-n', '-loglevel', 'error',
                    '-i', str(intro), '-i', str(tail), '-i', str(body), '-i', str(outro),
                    '-filter_complex_threads', '4', '-filter_complex', ';'.join(filters),
                    '-map', '[video]', '-map', '[audio]', '-c:v', 'libx264',
                    '-threads', '8', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-t', str(total),
                    '-movflags', '+faststart', str(output)], check=True)


def assemble(body, cover, output, body_seconds, node, size=(1080, 1920)):
    """Create a new final file. Keep source renders and the body untouched."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    intro = TEMPLATE / 'renders/intro-portrait.mp4'
    outro = TEMPLATE / 'renders/outro-portrait.mp4'
    for path in (intro, outro, Path(body), Path(cover)):
        if not path.is_file():
            raise FileNotFoundError(f'缺少片头片尾素材：{path}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tide-bookends-', dir=output.parent) as temp:
        temp = Path(temp)
        tail, final = temp / 'cover-tail.mp4', temp / 'final.mp4'
        render_tail(Path(cover), tail, node)
        mux_segments(intro, tail, body, outro, final, body_seconds, size)
        if output.exists():
            raise FileExistsError(output)
        final.rename(output)
