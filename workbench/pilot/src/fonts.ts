import {useEffect, useState} from 'react';
import {cancelRender, continueRender, delayRender, staticFile} from 'remotion';

export function usePilotFonts() {
  const [handle] = useState(() => delayRender('Loading bundled Chinese fonts'));
  useEffect(() => {
    let mounted = true;
    Promise.all([
      new FontFace('Headline', `url("${staticFile('brand/title.ttf')}")`, {weight: '900'}).load(),
      new FontFace('NotoSans', `url("${staticFile('brand/body.otf')}")`, {weight: '500'}).load(),
    ]).then((fonts) => {
      if (!mounted) return;
      fonts.forEach((font) => document.fonts.add(font));
      continueRender(handle);
    }).catch(cancelRender);
    return () => {mounted = false;};
  }, [handle]);
}
