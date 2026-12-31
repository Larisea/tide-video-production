"""Inspect an encoded video's central motion and audio levels without uploading it."""
from pathlib import Path
import argparse, json, subprocess, sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import bookends

def static_runs(differences, fps, threshold=1.1, minimum=2.5):
    runs=[];start=None
    for i,value in enumerate([*differences,float('inf')]):
        if value<threshold and start is None:start=i
        if value>=threshold and start is not None:
            if (i-start)/fps>=minimum:runs.append([round(start/fps,2),round(i/fps,2)])
            start=None
    return runs

def inspect(video, fps=2):
    ff=bookends.ffmpeg_binary();w,h=160,284
    common=[ff,'-hide_banner','-loglevel','error','-i',str(video)]
    proc=subprocess.Popen(common+['-an','-vf',f'fps={fps},scale={w}:{h},format=gray',
        '-f','rawvideo','pipe:1'],stdout=subprocess.PIPE)
    previous=None;diff=[];count=0
    while True:
        data=proc.stdout.read(w*h)
        if not data:break
        if len(data)!=w*h:raise ValueError('Incomplete video frame')
        # Exclude most branding, captions and progress UI from the motion estimate.
        frame=np.frombuffer(data,dtype=np.uint8).reshape(h,w)[48:151,20:140].astype(np.int16)
        if previous is not None:diff.append(float(np.mean(np.abs(frame-previous))))
        previous=frame;count+=1
    if proc.wait()!=0 or not count:raise ValueError('Video decode failed')
    raw=subprocess.run(common+['-vn','-ac','2','-ar','16000','-f','f32le','pipe:1'],
                       capture_output=True,check=True).stdout
    a=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if not len(a):raise ValueError('Audio stream is empty')
    rms=float(np.sqrt(np.mean(a*a)));peak=float(np.max(np.abs(a)))
    db=lambda v:round(20*np.log10(max(v,1e-9)),2)
    return dict(sample_fps=fps,sampled_frames=count,central_mean_change=round(float(np.mean(diff)),2) if diff else 0,
       static_candidates_seconds=static_runs(diff,fps),audio_seconds=round(len(a)/16000,3),
       audio_rms_dbfs=db(rms),audio_peak_dbfs=db(peak),
       note='Static candidates need visual review. A mixed track cannot prove music is present.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video',type=Path);p.add_argument('--output',type=Path)
    args=p.parse_args();report=json.dumps(inspect(args.video),ensure_ascii=False,indent=2)
    if args.output:args.output.write_text(report+'\n',encoding='utf8')
    print(report)
