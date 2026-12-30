import {createRequire} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {dirname, join, resolve} from 'node:path';
import {mkdir, access, writeFile} from 'node:fs/promises';
import {spawn} from 'node:child_process';

const root=dirname(fileURLToPath(import.meta.url));
const repo=resolve(root,'../../..');
const args=process.argv.slice(2);
const kind=args[0], layout=args[1] || 'portrait';
if(!['intro','outro'].includes(kind) || !['portrait','landscape'].includes(layout))
  throw Error('用法：node render.mjs intro|outro portrait|landscape [--cover 图片] [--output 视频] [--stills]');
const option=name=>{const i=args.indexOf(name);return i<0?null:args[i+1]};
const require=createRequire(import.meta.url);
let playwright;
try {playwright=require('playwright');}
catch {playwright=require(process.env.PLAYWRIGHT_PATH || 'playwright');}
const ff=process.env.FFMPEG_PATH || 'ffmpeg';
const chrome=process.env.CHROME_PATH || undefined;
const output=resolve(option('--output') || join(root,'renders',`${kind}-${layout}-picture.mp4`));
await mkdir(dirname(output),{recursive:true});
if(!args.includes('--stills') && !args.includes('--overwrite')){
  const exists=await access(output).then(()=>true,()=>false);
  if(exists) throw Error(`输出已存在，请指定新路径：${output}`);
}
const browser=await playwright.chromium.launch({executablePath:chrome,headless:true,
  args:['--no-sandbox','--allow-file-access-from-files','--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try {
  const page=await browser.newPage();
  page.on('pageerror',error=>console.error(error));
  const url=pathToFileURL(join(root,kind,'scene.html'));
  url.searchParams.set('layout',layout);
  if(option('--cover'))url.searchParams.set('cover',pathToFileURL(resolve(option('--cover'))).href);
  await page.goto(url.href);
  await page.waitForFunction(()=>window.ready,null,{timeout:60000});
  if(args.includes('--stills')){
    for(const frame of [0,120,kind==='intro'?210:420]){
      const png=await page.evaluate(f=>{window.renderFrame(f);return document.querySelectorAll('canvas')[1].toDataURL('image/png').split(',')[1]},frame);
      await writeFile(join(dirname(output),`${kind}-${layout}-${frame}.png`),Buffer.from(png,'base64'));
    }
  } else {
    const total=kind==='intro'?360:480;
    const start=option('--start')===null?0:Number(option('--start'));
    const end=option('--end')===null?total:Number(option('--end'));
    if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end>total||start>=end)
      throw Error(`帧范围须满足 0 <= start < end <= ${total}`);
    const size=layout==='portrait'?'1080:1920':'1920:1080';
    const encoder=spawn(ff,['-y','-loglevel','error','-f','image2pipe','-vcodec','mjpeg','-framerate','60','-i','-',
      '-vf',`scale=${size}:flags=lanczos`,'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',output]);
    const done=new Promise((resolve,reject)=>{encoder.on('error',reject);encoder.on('exit',code=>code===0?resolve():reject(Error(`FFmpeg ${code}`)));});
    encoder.stderr.on('data',data=>process.stderr.write(data));
    for(let frame=start;frame<end;frame++){
      const jpeg=await page.evaluate(f=>{window.renderFrame(f);return document.querySelectorAll('canvas')[1].toDataURL('image/jpeg',.96).split(',')[1]},frame);
      if(!encoder.stdin.write(Buffer.from(jpeg,'base64')))await new Promise(resolve=>encoder.stdin.once('drain',resolve));
      if(frame%60===0)console.log(`${kind} ${layout} ${frame}`);
    }
    encoder.stdin.end();await done;
  }
} finally {await browser.close();}
