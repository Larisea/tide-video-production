import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import templates from '../../branding/tide/covers/templates.json';
import {usePilotFonts} from './fonts';

export type CoverId = keyof typeof templates;
export type CoverContent = {
  series: string; titleA: string; titleB: string; deck: string;
  art: string | null; theme: string; issue: string;
};
export type CoverProps = {templateId?: CoverId; cover?: CoverContent; layout: 'portrait' | 'landscape'};
const ink = '#073452';
const asset = (p: string) => staticFile('brand/tide/covers/' + p);
const pos = (x: number, y: number, w: number, h: number): React.CSSProperties =>
  ({position:'absolute',left:x,top:y,width:w,height:h});
const units = (s: string) => [...s].reduce((n,c) => n + (/\s/.test(c) ? .32 : /[\u0000-\u007f]/.test(c) ? .65 : 1), 0);
const fit = (s: string, width: number, max: number) => Math.min(max, Math.floor(width / Math.max(1,units(s))));

function Contours({light, alert}: {light: boolean; alert: boolean}) {
  const color = light ? '#438AA5' : '#55C8E1';
  return <svg viewBox="0 0 1080 1920" preserveAspectRatio="none"
    style={{position:'absolute',inset:0,width:'100%',height:'100%',pointerEvents:'none'}}>
    <g fill="none" stroke={color} strokeWidth="1.7" opacity={light ? .19 : .13}>
      {Array.from({length:25},(_,i) => <path key={i}
        d={`M -160 ${1420+i*19} C 140 ${1290+i*19} 320 ${1575+i*19} 560 ${1430+i*19} S 850 ${1040+i*19} 1240 ${1120+i*19}`}/>)}
    </g>
    <path d="M -60 625 C 230 540 400 690 690 605 S 1010 510 1160 560" fill="none"
      stroke={alert ? '#F8A97F' : color} strokeWidth="2" opacity=".16"/>
  </svg>;
}

// A reusable, topic-neutral surface for episodes without a custom illustration.
function TideSurface() {
  const point = (u: number, v: number) => {
    const z = (Math.sin(3.6*u + 2.1*v) + .32*Math.sin(6*u - 2*v)) *
      (.72 + .28*Math.cos(u*1.3));
    return [500 + 365*u + 72*v, 410 + 172*v - 111*z];
  };
  const curve = (points: number[][]) => points.map(([x,y],i) =>
    `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
  const across = (v: number) => Array.from({length:81},(_,i) => point(-1 + i/40,v));
  return <svg viewBox="0 0 1000 760" style={{width:'100%',height:'100%',overflow:'visible'}}>
    <defs>
      <linearGradient id="tide-surface" x1="0" y1="0" x2=".85" y2="1">
        <stop stopColor="#0D446F"/><stop offset=".28" stopColor="#087CA5"/>
        <stop offset=".48" stopColor="#50E6F3"/><stop offset=".62" stopColor="#08779F"/>
        <stop offset="1" stopColor="#09395D"/>
      </linearGradient>
      <filter id="tide-glow" x="-30%" y="-50%" width="160%" height="200%">
        <feGaussianBlur stdDeviation="9"/>
      </filter>
    </defs>
    <g opacity=".55" filter="url(#tide-glow)">
      {[-.6,-.1,.4].map(v => <path key={v} d={curve(across(v))} stroke="#22CBEF" strokeWidth="15" fill="none"/>)}
    </g>
    {Array.from({length:36},(_,i) => {
      const v = -1 + i/18;
      const shape = curve(across(v)) + ' ' + curve(across(v+1/18).reverse()).replace(/^M/,'L') + ' Z';
      return <path key={i} d={shape} fill="url(#tide-surface)" opacity={.82}/>;
    })}
    {Array.from({length:37},(_,i) => <path key={i} d={curve(across(-1+i/18))}
      fill="none" stroke={i % 6 === 0 ? '#75F0FF' : '#36BBD8'} strokeWidth={i % 6 === 0 ? 2.4 : 1.1} opacity=".8"/>)}
    {Array.from({length:27},(_,i) => <path key={i}
      d={curve(Array.from({length:41},(_,j) => point(-1+i/13,-1+j/20)))}
      fill="none" stroke="#9DF7FF" strokeWidth="1.2" opacity=".52"/>)}
  </svg>;
}

export function CoverVisual({templateId, cover, layout}: CoverProps) {
  const t = cover ?? templates[templateId ?? 'evolution'];
  const white = t.theme === 'white';
  const light = t.theme === 'light' || white, alert = t.theme === 'alert', wide = layout === 'landscape';
  const w = wide ? 1920 : 1080, h = wide ? 1080 : 1920;
  const fg = light ? ink : '#F4FAFF';
  const accent = light ? '#007B99' : alert ? '#FFAB83' : '#42DCF0';
  const logo = staticFile('brand/tide/' + (light ? 'tide-logo.svg' : 'tide-logo-dark.svg'));
  const margin = wide ? 92 : 72;
  const titleX = margin, titleY = wide ? 300 : 275;
  const titleWidth = wide ? 770 : 936;
  const fsA = fit(t.titleA,titleWidth,wide ? 103 : 142);
  const fsB = fit(t.titleB,titleWidth,wide ? 103 : 142);
  const titleFont = 'NotoSans, "Microsoft YaHei", sans-serif';
  const artBox = light && !white ? (wide ? pos(905,210,900,650) : pos(76,745,928,710)) :
    (wide ? pos(875,128,975,790) : pos(37,665,1006,840));
  return <AbsoluteFill style={{width:w,height:h,overflow:'hidden',color:fg,fontFamily:titleFont,
    background: white ? '#FFFFFF' : light ? 'linear-gradient(145deg,#FCFBF7 0%,#E3F1F6 100%)' :
      alert ? 'radial-gradient(ellipse at 65% 62%,#173C57 0%,#101D30 55%,#101A2B 100%)' :
      'radial-gradient(ellipse at 58% 62%,#104F73 0%,#0A304D 38%,#071D32 76%,#06192B 100%)'}}>
    {!wide && <Contours light={light} alert={alert}/>}
    {wide && <svg viewBox="0 0 1920 1080" style={{position:'absolute',inset:0,width:'100%',height:'100%'}}>
      <g fill="none" stroke={light ? '#438AA5' : '#55C8E1'} strokeWidth="1.8" opacity=".18">
        {Array.from({length:22},(_,i) => <path key={i}
          d={`M 680 ${790+i*17} C 940 ${640+i*17} 1120 ${910+i*17} 1410 ${700+i*17} S 1780 ${450+i*17} 2010 ${580+i*17}`}/>)}
      </g></svg>}
    <Img src={logo} style={{...pos(margin,65,150,46),objectFit:'contain'}}/>
    <div style={{...pos(margin+170,71,150,42),fontSize:30,fontWeight:700,letterSpacing:2}}>潮序</div>
    <div style={{...pos(w-margin-230,74,230,35),fontSize:24,fontWeight:700,letterSpacing:3,
      textAlign:'right',color:light ? '#527382' : '#A6C5D6'}}>AI 科普专栏</div>
    <div style={{...pos(margin,145,w-margin*2,2),background:light ? '#AFCBD4' : 'rgba(152,203,224,.32)'}}/>
    <div style={{...pos(margin,wide ? 202 : 199,245,48),display:'flex',alignItems:'center',gap:14,
      fontSize:30,fontWeight:700,color:accent,whiteSpace:'nowrap'}}>
      <span style={{width:27,height:7,borderRadius:5,background:accent}}/>{t.series}
    </div>
    <div style={{...pos(w-margin-105,wide ? 210 : 207,105,34),fontSize:24,letterSpacing:2,
      textAlign:'right',color:light ? '#527382' : '#A6C5D6'}}>NO.{t.issue}</div>
    <div style={{...pos(titleX,titleY,titleWidth,wide ? 130 : 165),fontSize:fsA,fontWeight:900,
      letterSpacing:wide ? -3 : -6,lineHeight:1.08,whiteSpace:'nowrap'}}>{t.titleA}</div>
    <div style={{...pos(titleX,titleY+(wide ? 125 : 157),titleWidth,wide ? 135 : 165),
      fontSize:fsB,fontWeight:900,letterSpacing:wide ? -3 : -6,lineHeight:1.08,whiteSpace:'nowrap',
      color:accent}}>{t.titleB}</div>
    {light && !white && <div style={{...(wide ? pos(875,180,960,720) : pos(55,690,970,820)),
      borderRadius:wide ? 32 : 38,background:'radial-gradient(ellipse at 55% 40%,#145379,#092C48 62%,#08243A)',
      boxShadow:'0 22px 45px rgba(20,67,87,.18)',border:'2px solid rgba(72,150,180,.35)'}}/>}
    {t.art ? <Img src={cover ? staticFile(t.art) : asset(t.art)} style={{...artBox,objectFit:'contain',
      filter:light ? 'drop-shadow(0 15px 22px rgba(0,20,35,.25))' : 'drop-shadow(0 18px 32px rgba(0,15,25,.25))'}}/> :
      <div style={artBox}><TideSurface/></div>}
    <div style={{...pos(margin,wide ? 817 : 1585,wide ? 710 : w-margin*2,2),
      background:light ? '#AFCBD4' : 'rgba(152,203,224,.38)'}}/>
    <div style={{...pos(margin,wide ? 850 : 1620,wide ? 745 : w-margin*2,65),
      fontSize:wide ? 39 : 48,fontWeight:700,letterSpacing:wide ? 0 : 1,color:fg}}>{t.deck}</div>
    {!wide && <div style={{...pos(margin,1755,520,38),fontSize:24,fontWeight:700,letterSpacing:3,
      color:light ? '#527382' : '#A6C5D6'}}>潮序 TIDE　·　图解系列</div>}
  </AbsoluteFill>;
}

export const CoverComposition: React.FC<CoverProps> = (props) => {
  usePilotFonts();
  return <CoverVisual {...props}/>;
};
