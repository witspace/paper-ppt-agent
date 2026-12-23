// Build one revision from a reviewed talk plan. Run via build.py.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [input, out] = process.argv.slice(2);
const { RUNTIME_NODE_MODULES: modules, RUNTIME_PYTHON: python, PRESENTATIONS_SKILL_DIR: host } = process.env;
const runtime = createRequire(path.join(modules, 'entry.cjs'));
const toolsDir = path.join(host, 'container_tools');
const load = name => import(pathToFileURL(path.join(toolsDir, name)).href);
const { Presentation, PresentationFile, FileBlob } = await import(pathToFileURL(runtime.resolve('@oai/artifact-tool')).href);
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = await load('native_layout_slots.mjs');
const { finalizePresentation, makeSpeakerNotesParagraphs, applyPresentationChartFont } = await load('artifact_tool_utils.mjs');
const plan = JSON.parse((await fs.readFile(input, 'utf8')).replace(/^\uFEFF/, ''));
const work = path.join(out, '.build');
const delivery = path.join(work, 'verified');
const previews = path.join(out, 'previews');
const font = plan.font || (!/[\u3400-\u9fff]/.test(plan.slides?.map(s=>s?.title).join(''))?'Cambria':process.platform === 'win32' ? 'Microsoft YaHei' : process.platform === 'darwin' ? 'PingFang SC' : 'Noto Sans CJK SC');
const fontPolicy = {basis: 'design', families: [font]};
const ink = '#181715', secondary = '#56534E', accent = plan.accent || '#A73620';
const none = {style:'solid', width:0, fill:'none'};
const rect = (left, top, width, height) => ({left, top, width, height});
const style = (pt, color = ink, bold = false, extra = {}) => ({
  typeface:font, fontSize:pt+'pt', color, bold, alignment:'left', verticalAlignment:'middle',
  autoFit:'none', wrap:'square', insets:0, ...extra,
});
const chinese = /^zh(?:$|[-_])/i.test((process.env.PAPER_PPT_LANG || '').trim());
const tr = (en, zh) => chinese ? zh : en;
function error(en, zh) { throw new Error(tr(en, zh)); }
function fail(i, en, zh) { error('Slide '+(i+1)+': '+en, '第 '+(i+1)+' 页：'+zh); }
const content = s => typeof s === 'string' && !!s.trim();
const list = a => Array.isArray(a) && a.length && a.every(content);
const specific = {
  cover: ['byline','image','alt','crop','dark'],
  detail: ['image','alt','crop','aside','caption'],
  close: ['image','alt','crop','lead','body','dark','pairs'],
  contrast: ['headers','pairs','caption'],
  views: ['image','alt','headers','pairs','crops','mask','caption'],
  strip: ['image','alt','labels','crop','caption'],
  figure: ['image','alt','aside','crop','caption'],
  pair: ['images','labels'],
  table: ['rows','widths','emphasis','align','aside','caption'],
  chart: ['categories','series','format','max','aside','delta','meaning','caption'],
  text: ['lead','body'],
};
const base = ['kind','title','subtitle','credit','notes','sources'];
function validate(s, i) {
  if (!s || !Object.hasOwn(specific,s.kind)) fail(i,'Unknown slide layout.',
      '未知版式');
  const keys = Object.keys(s).filter(k => !base.includes(k) && !specific[s.kind].includes(k));
  if (keys.length) fail(i,'Unknown fields: '+keys.join(', '),
      '未识别的字段 '+keys.join(', '));
  if ((s.kind === 'cover') !== (i === 0)) fail(i,'Use the cover layout on the first slide only.',
      '第一张为封面，后续用正文版式');
  if (!content(s.title) || /[.。]\s*$/.test(s.title) || /[.。]\s*$/.test(s.subtitle||'')) fail(i,'Supply a title and omit the final period from titles and subtitles.',
      '请核对标题及末尾句号');
  if (!list(s.notes) || (s.sources !== undefined && !list(s.sources))) fail(i,'Provide notes and any sources as nonempty arrays of strings.',
      '请填写 notes 和所用 sources 字符串数组');
  if ((['chart','table','figure','pair','detail','close','views','strip','contrast'].includes(s.kind)||s.image) && !list(s.sources)) fail(i,'Identify the evidence in sources.',
      '请在 sources 写出证据位置');
  for (const k of ['subtitle','credit','aside','byline']) if (k in s && !content(s[k])) fail(i,k+' must contain text or be omitted.',
      k+' 请写非空文本或省略');
  if ((['detail','close','figure','views','strip'].includes(s.kind) || s.image || s.crop || s.alt) && (!content(s.image) || !content(s.alt))) fail(i,'Supply both image and alt.',
      '需要 image 和 alt');
  if (s.kind === 'pair' && ![s.labels,s.images].every(a=>list(a) && a.length===2)) fail(i,'Supply two images and two labels.',
      '需要两幅 images 及两个 labels');
  const cropOK = c => Array.isArray(c) && c.length===4 && c.every(n=>Number.isFinite(n)&&n>=0&&n<1) && c[0]+c[2]<1 && c[1]+c[3]<1;
  if (s.crop && !cropOK(s.crop)) fail(i,'Specify crop fractions in left, top, right, bottom order.',
      'crop 按左、上、右、下排列');
  if (s.pairs!==undefined || ['contrast','views'].includes(s.kind)) {
    const count=s.kind==='contrast'?[2,3]:[2];
    if (!Array.isArray(s.pairs)||!count.includes(s.pairs.length)||!s.pairs.every(r=>list(r)&&r.length===2)) fail(i,'Each row in pairs needs two text entries. Check the row count for this layout.',
      'pairs 中每行给出两段文字');
    if (s.kind!=='close' && (!list(s.headers)||s.headers.length!==2)) fail(i,'Supply two column names in headers.',
      '请给出两个列名 headers');
    if (s.lead) fail(i,'Use either pairs or lead.',
      'pairs 与 lead 选一个');
  }
  if (s.kind==='strip' && (!list(s.labels)||![2,3,4].includes(s.labels.length))) fail(i,'Supply labels for 2 to 4 equal-width panels.',
      'labels 需与 2-4 个等宽子图对应');
  if (s.kind==='views') {
    if(!Array.isArray(s.crops)||s.crops.length!==4||!s.crops.every(cropOK)) fail(i,'Supply four crops for the two-by-two layout.',
      'crops 为两行两列的四个图像裁切框');
    if(s.mask&&(!Array.isArray(s.mask)||s.mask.length!==4||!s.mask.every(n=>Number.isFinite(n)&&n>=0&&n<=1)||s.mask[0]+s.mask[2]>1||s.mask[1]+s.mask[3]>1||!s.mask[2]||!s.mask[3])) fail(i,'Specify mask as fractional x, y, width, and height within the fourth image.',
      'mask 为第四幅图内的 x、y、宽、高比例');
  }
  if (s.kind==='detail' && (!content(s.aside)||s.subtitle)) fail(i,'For detail, explain the image in aside and omit subtitle.',
      'detail 用 aside 解释图像，省略 subtitle');
  if (s.kind==='close' && s.subtitle) fail(i,'For close, put the qualifications in body and omit subtitle.',
      'close 请将条件写入 body');
  if (s.caption!==undefined && !content(s.caption)) fail(i,'The caption must contain text.',
      'caption 需要文字');
  if ((s.delta!==undefined||s.meaning!==undefined)&&(!content(s.delta)||!content(s.meaning)||s.aside)) fail(i,'Use delta and meaning together and omit aside.',
      'delta 和 meaning 搭配使用，省略 aside');
  if (['text','close'].includes(s.kind) && ((!s.pairs && !content(s.lead)) || !content(s.body))) fail(i,'Supply body and either lead or a supported set of pairs.',
      '需要 lead 和 body');
  if (s.kind === 'table') {
    const n = s.rows?.[0]?.length;
    if (!Array.isArray(s.rows) || s.rows.length<2 || !n || !s.rows.every(r=>list(r) && r.length===n))
      fail(i,'Use equal-length rows of nonempty strings. The first row contains headers.',
      'rows 须为等长的非空字符串数组，首行为表头');
    if (s.widths && (s.widths.length!==n || !s.widths.every(x=>Number.isFinite(x)&&x>0))) fail(i,'Provide one positive width per column in widths.',
      'widths 需逐列给正数');
    if (s.align && (s.align.length!==n || !s.align.every(x=>['left','center','right'].includes(x)))) fail(i,'Provide one alignment per column in align.',
      'align 需逐列给出对齐方式');
    if (s.emphasis && !s.emphasis.every(rc=>Array.isArray(rc) && rc.length===2 && rc.every(Number.isInteger) && s.rows[rc[0]]?.[rc[1]]!==undefined)) fail(i,'Check the row and column indices in emphasis.',
      'emphasis 中的行列坐标无效');
  }
  if (s.kind === 'chart') {
    if (!list(s.categories) || !Array.isArray(s.series) || ![1,2,3].includes(s.series.length) ||
        !s.series.every(a=>content(a.name) && Array.isArray(a.values) && a.values.length===s.categories.length &&
          a.values.every(x=>Number.isFinite(x) && x>=0))) fail(i,'Supply 1 to 3 named series with one nonnegative value per category.',
      '图表需要 1 至 3 组非负数，数量与类别相等');
    if (s.max!=null && !(Number.isFinite(s.max)&&s.max>0&&s.series.every(a=>a.values.every(x=>x<=s.max)))) fail(i,'Set max to a positive number at least as large as the highest value.',
      'max 小于数据上界或无效');
  }
}
if (!Array.isArray(plan.slides) || !plan.slides.length) error('Supply a nonempty slides array.',
      '请提供 slides 数组');
if (!/^#[\da-f]{6}$/i.test(accent) || !content(font)) error('Check accent (#RRGGBB) and font.',
      '请核对 accent (#RRGGBB) 和 font');
plan.slides.forEach(validate);
const deck = Presentation.create({slideSize:{width:1280,height:720}});
const layouts = new Map();
const masters = [deck.masters.add('Body'), deck.masters.add('Cover')];
if (plan.numbers !== false) addSlideNumber(masters[0], {
  position:rect(1144,655,64,32),style:style(11,secondary,false,{alignment:'right'}),
});
function page(s) {
  const cover = s.kind==='cover';
  const end = s.kind==='close';
  const color=s.dark?'#FFFFFF':ink, muted=s.dark?'#C7C7C7':secondary;
  const key = [s.kind, s.pairs?.length||'',...['subtitle','credit','byline','aside','dark','image','caption','delta'].filter(k=>s[k])].join(' ');
  if (!layouts.has(key)) {
    const layout = deck.layouts.add(key);
    layout.setParentLayoutId(masters[+(cover||end)].id);
    const roles = {};
    function role(name, type, k, position, style) {
      if (s[k]) roles[k] = defineLayoutSlot(layout,{name,type,index:Object.keys(roles).length,position,style,...(type==='body'&&style.verticalAlignment==='top'?{bodySubtitle:true}:{})});
    }
    if (cover) {
      const scale = plan.coverPt ?? (s.image?68:57);
      if (!(scale>=32 && scale<=100 && Number.isInteger(scale*2))) error('Use whole or half points from 32 to 100 for coverPt.',
      'coverPt 请用 32 至 100 的整磅或半磅');
      const w=s.image?570:1120;
      role('Title','title','title',rect(72,76,w,220),style(scale,color,true,{verticalAlignment:'bottom'}));
      role('Subtitle','subtitle','subtitle',rect(77,310,w-4,165),style(28,color));
      role('Byline','body','byline',rect(77,525,w,105),style(17,muted));
    } else if (s.kind==='detail') {
      role('Title','title','title',rect(757,73,454,197),style(33,ink,false,{verticalAlignment:'bottom'}));
      role('Caption','body','caption',rect(759,280,450,58),style(18,accent,false,{italic:true}));
      role('Comment','body','aside',rect(759,s.caption?357:308,448,225),style(20,ink,false,{verticalAlignment:'top'}));
    } else if (end) {
      role('Title','title','title',rect(76,93,580,72),style(30,color));
      role('Finding','body','lead',rect(72,178,580,180),style(88,color));
      role('Explanation','body','body',s.pairs?rect(77,457,570,168):rect(78,364,570,236),style(s.pairs?19:21,muted,false,{verticalAlignment:'top'}));
    } else {
      role('Title','title','title',rect(70,42,1140,80),style(36,ink));
      role('Subtitle','subtitle','subtitle',rect(73,132,1134,52),style(19,secondary));
      role('Comment','body','aside',rect(872,201,336,376),style(19,ink));
      role('Finding','body','lead',rect(72,208,1136,180),style(39,accent,true));
      role('Explanation','body','body',rect(74,400,1110,169),style(21,ink,false,{verticalAlignment:'top'}));
      role('Caption','body','caption',rect(73,558,s.aside?739:1134,80),style(19,ink));
      role('Difference','body','delta',rect(63,242,341,126),style(77,accent));
      role('Interpretation','body','meaning',rect(74,375,317,186),style(20,ink,false,{verticalAlignment:'top'}));
    }
    if(s.pairs) {
      const lines=s.pairs.length;
      const h=lines===3?(s.caption?102:124):157;
      const pairRole=(name,selector,bounds,fmt)=> {
        roles[selector]=defineLayoutSlot(layout,{name,type:'body',index:Object.keys(roles).length,position:bounds,style:fmt,bodySubtitle:fmt.verticalAlignment==='top'});
      };
      if(!end) {
        const left=s.kind==='views'?[72,300]:[73,575];
        for(const j of [0,1]) pairRole('Column '+j,'headers.'+j,rect(left[j],s.subtitle?183:143,s.kind==='views'?210:j?630:463,47),style(18,accent,false,{italic:true,alignment:s.kind==='views'?'center':'left'}));
      }
      for(let i=0;i<lines;i++){
        const key='pairs.'+i+'.';
        if(end){
          pairRole('Score '+i,key+0,rect(74,192+i*113,230,99),style(49,color));
          pairRole('Measure '+i,key+1,rect(315,200+i*113,330,85),style(19,muted));
        }else if(s.kind==='views'){
          const y=(s.subtitle?230:191)+i*164;
          pairRole('Objective '+i,key+0,rect(571,y+5,640,48),style(23,ink,true));
          pairRole('Target '+i,key+1,rect(571,y+58,634,98),style(18,secondary,false,{verticalAlignment:'top'}));
        }else{
          const top=(s.subtitle?(s.caption?239:250):207)+i*h;
          pairRole('Left '+i,key+0,rect(73,top,457,h-8),style(20,ink,true,{verticalAlignment:'top'}));
          pairRole('Right '+i,key+1,rect(575,top,632,h-8),style(19,ink,false,{verticalAlignment:'top'}));
        }
      }
    }
    role('Source','body','credit',rect(74,655,1045,32),style(11,muted,false,{italic:true}));
    layouts.set(key,{layout,roles});
  }
  const {layout,roles}=layouts.get(key);
  const slide=deck.slides.add({layoutId:layout.id});
  slide.background.fill=s.dark?'#000000':'#FFFFFF';
  for(const [k,slot] of Object.entries(roles)) fillLayoutSlot(slide,slot,k.split('.').reduce((obj,f)=>obj[f],s));
  slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues:s.notes,sources:s.sources||[]});
  return slide;
}
async function picture(slide, src, alt, position, crop) {
  const ext = path.extname(src).toLowerCase();
  const contentType = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.svg':'image/svg+xml'}[ext];
  if(!contentType) error('Supply a PNG, JPEG, or SVG image: '+src,
      '请提供 PNG、JPEG 或 SVG 原图：'+src);
  const root=await fs.realpath(path.dirname(input));
  const file=await fs.realpath(path.resolve(root,src));
  const rel=path.relative(root,file);
  if(path.isAbsolute(rel)||rel.startsWith('..'+path.sep)) error('Keep source images inside the project directory.',
      '请把原图放入项目目录');
  const blob=await fs.readFile(file);
  if (crop) {
    // Frame the requested region without stretching it. Keep the original embedded.
    const meta=await runtime('sharp')(blob).metadata();
    const w=meta.width*(1-crop[0]-crop[2]),h=meta.height*(1-crop[1]-crop[3]);
    if(!(w>0 && h>0)) error('Cannot read the original image dimensions.',
      '无法读取裁切前的图片尺寸');
    const scale=Math.min(position.width/w,position.height/h);
    position=rect(position.left+(position.width-w*scale)/2,position.top+(position.height-h*scale)/2,w*scale,h*scale);
  }
  const im=slide.images.add({blob,contentType,fit:'contain',position,alt});
  if (crop) {
    const [left,top,right,bottom]=crop;
    im.fit='cover';
    im.crop={left,top,right,bottom};
  }
  return position;
}
function table(slide,s,box) {
  const rows=s.rows.length, columns=s.rows[0].length;
  const weights=s.widths || Array(columns).fill(1);
  const columnWidths=weights.map(w=>box.width*w/weights.reduce((a,b)=>a+b,0));
  const h=Math.min(84,Math.floor(box.height/rows));
  if(h<46) error('The table has too many rows. Split it across slides.',
      '表格行数过多，请拆页。');
  const t=slide.tables.add({rows,columns,...box,top:box.top+(box.height-h*rows)/2,
    height:h*rows,columnWidths,values:s.rows});
  t.styleOptions={headerRow:false,bandedRows:false,bandedColumns:false,firstColumn:false,lastColumn:false,totalRow:false};
  const ruling={style:'solid',width:1.7,fill:ink};
  for(let r=0;r<rows;r++) {
    t.rows[r].height=h;
    for(let c=0;c<columns;c++) {
      const emph=s.emphasis?.some(([i,j])=>i===r&&j===c);
      const cell=t.getCell(r,c);
      cell.fill='#FFFFFF';
      cell.margins={left:10,right:10,top:3,bottom:3};
      cell.anchor='center';
      cell.text.style=style(r===0?17:(columns<=4&&rows<6&&!s.aside?21:17),emph?accent:ink,!!emph,{italic:r===0,alignment:s.align?.[c] || (c===0?'left':'right')});
      cell.borders={top:r===0?ruling:none,bottom:r===rows-1?ruling:r===0?{...ruling,width:1}:none,left:none,right:none};
    }
  }
}
function chart(slide,s,box) {
  const textStyle={typeface:font,fontSize:'15pt',fill:ink};
  const fmt=s.format||'0.0';
  const shades=['#C4C1BA','#706F6E',accent].slice(-s.series.length);
  if(shades.length===2) shades[0]='#BDBAB4';
  const chart=slide.charts.add('bar',{
    position:box,categories:s.categories,hasLegend:true,
    series:s.series.map((a,i)=>({name:a.name,values:a.values,fill:shades[i],valuesFormatCode:fmt})),
    barOptions:{direction:'column',grouping:'clustered',gapWidth:82},
    chartLine:none,plotAreaLine:none,legend:{position:'top',textStyle},
    xAxis:{textStyle,line:{style:'solid',width:1,fill:'#CDD4D5'}},
    yAxis:{textStyle:{...textStyle,fontSize:'12pt',fill:secondary},min:0,...(s.max===1&&fmt.includes('%')?{majorUnit:0.2}:{}),...(s.max?{max:s.max}:{}),
      numberFormatCode:fmt.includes('%')?'0%':'0.##',numberFormatSourceLinked:false,line:none,majorGridlines:s.delta?none:{style:'solid',width:0.8,fill:'#E4E8E8'},tickLabelPosition:s.delta?'none':'nextTo'},
    dataLabels:{showValue:true,showSeriesName:false,showCategoryName:false,showLegendKey:false,showPercent:false,
      showBubbleSize:false,position:'outEnd',numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle},
  });
  applyPresentationChartFont(chart,{fontFamily:font});
}
const tables=[],charts=[];
for (const [i,s] of plan.slides.entries()) {
  const slide=page(s), top=s.subtitle?189:141;
  const box=s.delta?rect(406,top+10,800,(s.caption?536:608)-top):rect(72,top,s.aside?739:1136,(s.caption?542:633)-top);
  if(s.kind==='detail') await picture(slide,s.image,s.alt,rect(72,86,625,509),s.crop);
  if(s.image && ['cover','close'].includes(s.kind)) await picture(slide,s.image,s.alt,rect(659,102,598,485),s.crop);
  if(s.kind==='figure') await picture(slide,s.image,s.alt,box,s.crop);
  if(s.kind==='views') for (const [idx,crop] of s.crops.entries()) {
    const px=await picture(slide,s.image,s.alt,rect(72+(idx%2)*228,(s.subtitle?234:195)+Math.floor(idx/2)*164,210,143),crop);
    if(idx===3 && s.mask) {
      // The mask deliberately covers a subset of the fourth input only.
      const [x,y,w,h]=s.mask;
      slide.shapes.add({name:'Illustrative hidden patch',geometry:'rect',line:{style:'solid',width:1.6,fill:accent},fill:'#FFFFFF',
        position:rect(px.left+x*px.width,px.top+y*px.height,px.width*w,px.height*h)});
    }
  }
  if(s.kind==='strip') {
    const area=rect(72,top,1136,490-top);
    const frame=await picture(slide,s.image,s.alt,area,s.crop);
    const w=frame.width/s.labels.length;
    for(const [j,label] of s.labels.entries()){
      const a=slide.shapes.add({name:'Subfigure '+(j+1),geometry:'textbox',position:rect(frame.left+j*w,497,w,48),fill:'none',line:none});
      a.text=label;
      a.text.style=style(18,ink,false,{alignment:'center',italic:true});
    }
  }
  if(s.kind==='pair') for(const [j,src] of s.images.entries()){
    await picture(slide,src,s.labels[j],rect(72+j*584,top,552,box.height-64));
    const label=slide.shapes.add({name:'Caption '+(j+1),geometry:'textbox',position:rect(72+j*584,586,552,48),fill:'none',line:none});
    label.text=s.labels[j];
    label.text.style=style(17,ink,false,{alignment:'center'});
  }
  if(s.kind==='table') {table(slide,s,box);tables.push(i+1);}
  if(s.kind==='chart') {chart(slide,s,box);charts.push(i+1);}
}

await fs.mkdir(delivery,{recursive:true});
await fs.mkdir(previews,{recursive:true});
const candidatePath=path.join(work,'draft.pptx');
const finalPath=path.join(delivery,'deck.pptx');
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
execFileSync(python,['-B',fileURLToPath(new URL('./verify_export.py',import.meta.url)),candidatePath,input,font],{stdio:'inherit',windowsHide:true});
await finalizePresentation({
  workspaceDir:out,candidatePath,finalPath,pythonExecutable:python,
  integrityValidatorPath:path.join(toolsDir,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(toolsDir,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    '--cover-role','cover',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],
  explicitTotalSlideCount:plan.slides.length,requiredNativeTableOwnerSlides:tables,
  requiredNativeChartOwnerSlides:charts,fontPolicy,verifyArtifactToolImport:true,
  receiptPath:path.join(work,'validation.json'),
});
const saved=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for(const [i,slide] of saved.slides.items.entries()) {
  const png=await saved.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(previews,String(i+1).padStart(2,'0')+'.png'),new Uint8Array(await png.arrayBuffer()));
}
await fs.copyFile(finalPath,path.join(out,'deck.pptx'),fs.constants.COPYFILE_EXCL);
