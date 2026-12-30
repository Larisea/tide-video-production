import React from 'react';
import {AbsoluteFill, Composition, registerRoot} from 'remotion';
import {CoverComposition, CoverVisual, type CoverContent, type CoverId, type CoverProps} from './tide-cover';
import {usePilotFonts} from './fonts';

const Board = () => {
  usePilotFonts();
  const ids: CoverId[] = ['evolution','attention','hallucination'];
  const labels = ['01  ·  深色主视觉','02  ·  浅色机制拆解','03  ·  警示强调'];
  const scale = 460 / 1080;
  return <AbsoluteFill style={{background:'#E6EDF0',color:'#073452',
    fontFamily:'NotoSans, "Microsoft YaHei", sans-serif'}}>
    <div style={{position:'absolute',left:80,top:35,fontSize:40,fontWeight:900}}>潮序 TIDE · 视频封面模板</div>
    <div style={{position:'absolute',right:80,top:51,fontSize:20,color:'#527382'}}>9:16  /  科普系列</div>
    {ids.map((id,i) => <React.Fragment key={id}>
      <div style={{position:'absolute',left:80+i*490,top:105,fontSize:23,fontWeight:700,color:'#37576B'}}>{labels[i]}</div>
      <div style={{position:'absolute',left:80+i*490,top:155,width:460,height:1920*scale,
        borderRadius:12,overflow:'hidden',boxShadow:'0 16px 35px rgba(7,40,60,.19)'}}>
        <div style={{position:'absolute',left:0,top:0,width:1080,height:1920,
          transform:`scale(${scale})`,transformOrigin:'top left'}}>
          <CoverVisual templateId={id} layout="portrait"/>
        </div>
      </div>
    </React.Fragment>)}
    <div style={{position:'absolute',left:80,top:1015,right:80,height:1,background:'#B7CBD4'}}/>
    <div style={{position:'absolute',left:80,top:1030,fontSize:20,color:'#527382'}}>统一字标与海潮线条 · 主图和标题可按选题替换</div>
  </AbsoluteFill>;
};
const variants: {id: CoverId; name: string}[] = [
  {id:'evolution',name:'Evolution'}, {id:'attention',name:'Attention'}, {id:'hallucination',name:'Hallucination'},
];
const defaults = (templateId: CoverId, layout: CoverProps['layout']): CoverProps => ({templateId,layout});
const standardCover: CoverContent = {
  series:'AI 科普', titleA:'AI 是怎么', titleB:'进化的？',
  deck:'从规则推理到生成模型', theme:'dark', issue:'01', art:null,
};
const Root = () => <>
  <Composition id="TideCoverPortrait" component={CoverComposition} width={1080} height={1920}
    fps={30} durationInFrames={1} defaultProps={{cover:standardCover,layout:'portrait'}}/>
  <Composition id="TideCoverLandscape" component={CoverComposition} width={1920} height={1080}
    fps={30} durationInFrames={1} defaultProps={{cover:standardCover,layout:'landscape'}}/>
  {variants.map(({id,name}) => <React.Fragment key={id}>
    <Composition id={name+'V'} component={CoverComposition} width={1080} height={1920} fps={30}
      durationInFrames={1} defaultProps={defaults(id,'portrait')}/>
    <Composition id={name+'H'} component={CoverComposition} width={1920} height={1080} fps={30}
      durationInFrames={1} defaultProps={defaults(id,'landscape')}/>
  </React.Fragment>)}
  <Composition id="CoverBoard" component={Board} width={1600} height={1100} fps={30} durationInFrames={1}/>
</>;
registerRoot(Root);
