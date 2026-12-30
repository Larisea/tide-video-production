import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {KnowledgeEpisode, type EpisodeProps} from './episode';

const initial: EpisodeProps = {
  asset: '', duration: 30, chapters: [{label: '正文', title: '知识讲解', nodes: [], start: 0}], cues: [],
};

const Root = () => <Composition
  id="KnowledgeEpisode"
  component={KnowledgeEpisode}
  width={1080} height={1920} fps={30}
  durationInFrames={30}
  defaultProps={initial}
  calculateMetadata={({props}) => ({durationInFrames: props.duration})}
/>;

registerRoot(Root);
