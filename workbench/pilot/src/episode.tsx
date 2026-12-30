import React from 'react';
import {AbsoluteFill, Audio, Img, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';
import {usePilotFonts} from './fonts';
import zones from '../../studio/safe-zones.json';

export type Platform = keyof typeof zones.profiles;
export type EpisodeProps = {
  asset: string;
  duration: number;
  pictureOnly?: boolean;
  platform?: Platform;
  chapters: {label: string; title: string; nodes: string[]; start: number}[];
  cues: {start: number; end: number; text: string}[];
};

const ink = '#142E46';
const accent = '#006EAC';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const KnowledgeEpisode: React.FC<EpisodeProps> = ({
  asset, duration, chapters, cues, pictureOnly, platform = 'universal',
}) => {
  usePilotFonts();
  const frame = useCurrentFrame();
  const chapterIndex = Math.max(0, chapters.findIndex((c, i) =>
    frame >= c.start && (i === chapters.length - 1 || frame < chapters[i + 1].start)));
  const chapter = chapters[chapterIndex];
  const cue = cues.find((c) => frame >= c.start && frame < c.end);
  const reveal = spring({frame: frame - chapter.start, fps: 30, config: {damping: 18, stiffness: 110}});
  const nodes = chapter.nodes.slice(0, 5);
  const profile = zones.profiles[platform] ?? zones.profiles.universal;
  const [left, top, right, bottom] = profile.rect;
  const width = right - left;
  const noteLayout = platform === 'xiaohongshu';
  const bodyTop = top + (noteLayout ? 180 : 205);
  const bodyHeight = bottom - 220 - bodyTop;
  const nodeHeight = Math.min(82, (bodyHeight - Math.max(0, nodes.length - 1) * 12) / Math.max(1, nodes.length));
  const captionSize = Math.min(noteLayout ? 44 : 40, Math.max(22, (width * 1.75) / Math.max(1, Array.from(cue?.text ?? '').length)));

  return <AbsoluteFill style={{background: '#FFFFFF', color: ink,
    fontFamily: 'NotoSans, "Microsoft YaHei", sans-serif'}}>
    <div style={{position: 'absolute', top, left, width, height: 55, display: 'flex',
      alignItems: 'center', justifyContent: 'space-between', borderBottom: noteLayout ? undefined : '2px solid #C8DCE9'}}>
      <div style={{display: 'flex', gap: 12, alignItems: 'center', fontSize: 26}}>
        <Img src={staticFile('brand/tide-logo.png')} style={{width: 84, height: 38, objectFit: 'contain'}}/>潮序
      </div>
      <span style={{fontSize: 23, color: '#476277'}}>知识讲解</span>
    </div>
    <div style={{position: 'absolute', top: top + (noteLayout ? 62 : 72), left, width, height: 120,
      fontSize: chapter.title.length > 18 ? 40 : noteLayout ? 56 : 50, fontWeight: 700, lineHeight: 1.16,
      overflowWrap: 'anywhere', opacity: Math.min(1, Math.max(0, reveal)),
      transform: 'translateY(' + (1 - reveal) * 8 + 'px)'}}>
      {chapter.title}
    </div>
    <div style={{position: 'absolute', top: bodyTop, left, width, height: bodyHeight,
      display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12}}>
      {nodes.map((node, i) => {
        const progress = interpolate(frame, [chapter.start + i * 5, chapter.start + i * 5 + 15], [0, 1], clamp);
        return <div key={i} style={{height: nodeHeight, display: 'flex', alignItems: 'center', gap: 18,
          padding: noteLayout ? '0 8px' : '0 18px', boxSizing: 'border-box',
          background: noteLayout ? '#FFFFFF' : '#F4FAFF',
          border: noteLayout ? undefined : '2px solid #B6D4E7',
          borderBottom: noteLayout ? '2px solid #C8DCE9' : undefined,
          borderRadius: noteLayout ? 0 : 12, opacity: progress,
          transform: 'translateY(' + (1 - progress) * 8 + 'px)'}}>
          {noteLayout
            ? <span style={{fontSize: 27, color: accent, fontWeight: 700}}>{String(i + 1).padStart(2, '0')}</span>
            : <span style={{width: 10, height: 10, flexShrink: 0, background: accent, borderRadius: '50%'}}/>}
          <span style={{fontSize: noteLayout ? 36 : 30, overflowWrap: 'anywhere'}}>{node}</span>
        </div>;
      })}
    </div>
    {!pictureOnly && <div style={{position: 'absolute', top: bottom - 190, left, width, height: 108,
      display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center',
      fontSize: captionSize, lineHeight: 1.22, whiteSpace: 'pre-line', overflowWrap: 'anywhere'}}>{cue?.text}</div>}
    <div style={{position: 'absolute', top: bottom - 63, left, width, display: 'flex', gap: 8}}>
      {chapters.map((c, i) => {
        const end = chapters[i + 1]?.start ?? duration;
        const progress = interpolate(frame + 1, [c.start, Math.max(c.start + 1, end)], [0, 1], clamp);
        return <div key={i} style={{flex: Math.max(1, end - c.start), minWidth: 0}}>
          <div style={{height: 4, background: '#D6E5F0'}}>
            <div style={{width: progress * 100 + '%', height: '100%', background: accent}}/>
          </div>
          <div style={{marginTop: 7, fontSize: 22, textAlign: 'center', whiteSpace: 'nowrap',
            color: i === chapterIndex ? accent : '#476277'}}>{c.label}</div>
        </div>;
      })}
    </div>
    {!pictureOnly && asset && <Audio src={staticFile(asset)}/>}
  </AbsoluteFill>;
};
