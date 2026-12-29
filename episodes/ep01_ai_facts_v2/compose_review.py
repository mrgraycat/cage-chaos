"""Mux rendered shards, audited audio and fact cards into the review artifact."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import ROOT, load_timeline

work = Path(sys.argv[1]).resolve()
frames = Path(sys.argv[2]).resolve()
target = work/'ep01_ai_facts_v2_review_1080x1920_30fps.mp4'
timeline = load_timeline(work)
total = timeline[-1]['end']
fps = 30
for f in range(1,total+1):
    assert (frames/f'frame_{f:04d}.png').is_file(), f'missing frame {f}'
cards = json.loads((work/'cards.json').read_text())


def run(cmd, capture=False):
    print('[run]', ' '.join(map(str,cmd[:12])), '...', flush=True)
    p = subprocess.run(list(map(str,cmd)), text=True, capture_output=capture)
    if p.returncode:
        print((p.stdout or '')[-3000:]); print((p.stderr or '')[-4000:], file=sys.stderr)
        raise SystemExit(f'command failed: {cmd[0]}')
    return p


def encode(crf, out):
    cmd = ['ffmpeg','-y','-hide_banner','-loglevel','error','-framerate','30',
           '-i',frames/'frame_%04d.png','-i',work/'mix.wav']
    for c in cards: cmd += ['-i', c['png']]
    parts = ['[0:v]fps=30,format=yuv420p[base]']
    for i in range(len(cards)): parts.append(f'[{i+2}:v]format=rgba[o{i}]')
    cur='base'
    for i,c in enumerate(cards):
        nxt=f'v{i}'
        parts.append(f"[{cur}][o{i}]overlay=0:0:enable='between(n,{c['start']-1},{c['end']-1})'[{nxt}]")
        cur=nxt
    parts.append('[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]')
    cmd += ['-filter_complex',';'.join(parts),'-map',f'[{cur}]','-map','[a]',
            '-c:v','libx264','-preset','medium','-crf',str(crf),'-pix_fmt','yuv420p','-r','30',
            '-frames:v',str(total),'-c:a','aac','-b:a','192k','-ar','44100','-ac','2',
            '-t',f'{total/fps:.3f}','-movflags','+faststart',out]
    run(cmd)


chosen=None
for crf in (21,22,23,24,26,28):
    candidate=work/'encode_candidate.mp4'
    encode(crf,candidate)
    size=candidate.stat().st_size
    print(f'[encode] crf={crf} size={size/1_000_000:.2f} MB', flush=True)
    if size <= 30_000_000 or (crf == 28 and size < 35_000_000):
        shutil.copyfile(candidate,str(target)); chosen=crf; break
assert chosen is not None, 'Could not encode review MP4 under 35 MB'
probe=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',target],True).stdout)
v=next(s for s in probe['streams'] if s['codec_type']=='video')
a=next(s for s in probe['streams'] if s['codec_type']=='audio')
dur=float(probe['format']['duration'])
assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'])==('h264',1080,1920,'yuv420p','30/1')
assert int(v['nb_frames'])==total and abs(dur-total/fps)<.09, (v.get('nb_frames'),dur,total)
assert a['codec_name']=='aac' and int(a['sample_rate'])==44100 and int(a['channels'])==2
measure=run(['ffmpeg','-i',target,'-af','loudnorm=print_format=json','-f','null','-'],True)
raw=measure.stderr.rsplit('{',1)[1]; loud=json.loads('{'+raw)
lufs=float(loud['input_i']); tp=float(loud['input_tp'])
assert -17.0 <= lufs <= -15.0 and tp <= -0.8, (lufs,tp)
# Sample the real output, not a substitute, for the review contact sheet.
thumb_w,thumb_h,cols=270,480,6
picks=[1+round(i*(total-1)/(len(cards)-1)) for i in range(len(cards))]
rows=(len(picks)+cols-1)//cols
sheet=Image.new('RGB',(cols*thumb_w,rows*(thumb_h+68)),(245,240,232))
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype(str(ROOT/'episodes/ep01_ai_facts/fonts/Anton-Regular.ttf'),24)
for n,pick in enumerate(picks):
    p=work/'sheet_samples'/f'frame_{pick:04d}.png'; p.parent.mkdir(exist_ok=True)
    run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',target,'-vf',f'select=eq(n\\,{pick-1})','-frames:v','1',p])
    im=Image.open(p).convert('RGB').resize((thumb_w,thumb_h),Image.LANCZOS)
    x,y=(n%cols)*thumb_w,(n//cols)*(thumb_h+68)
    label=cards[n]['citation'] or 'title (no citation)'
    sheet.paste(im,(x,y)); draw.text((x+6,y+thumb_h+4),f'f{pick} / {label}',font=font,fill=(35,24,18))
sheet.save(work/'review_sheet.png')
citation_count=sum(bool(card.get('citation')) for card in cards)
assert citation_count == 10 and cards[0].get('citation') is None, citation_count
report=dict(file=str(target),size_bytes=target.stat().st_size,crf=chosen,total_frames=total,duration_s=round(dur,3),
            width=v['width'],height=v['height'],video_codec=v['codec_name'],pix_fmt=v['pix_fmt'],fps=v['avg_frame_rate'],
            audio_codec=a['codec_name'],audio_rate=a['sample_rate'],audio_channels=a['channels'],
            integrated_lufs=lufs,true_peak_db=tp,under_35_mb=target.stat().st_size<=35_000_000,
            citations=citation_count,sheet=str(work/'review_sheet.png'))
(work/'review_report.json').write_text(json.dumps(report,indent=2))
print('[REVIEW READY]',json.dumps(report),flush=True)
